#include "pch.hpp"
#include "../Support/Game/FakeGameServer.hpp"
#include "../Support/Game/TestWorld.hpp"
#include "../Support/Io/FakeSocks5Proxy.hpp"
#include "../Support/Io/TestServer.hpp"
#include "../Support/LogCapture.hpp"
#include "../Support/Script/ScriptTestRuntime.hpp"

#include "Accounts/AccountRunner.hpp"
#include "Cache/ServerCrcCache.hpp"
#include "Config/Type/Config_s.hpp"
#include "Config/Type/Transport_e.hpp"
#include "Game/GameClient.hpp"
#include "Io/Packet.hpp"
#include "Io/NetLoop.hpp"

#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>

namespace
{
    constexpr auto LOGIN_TIMEOUT = 5s;
    constexpr auto WAIT = 3 * LOGIN_TIMEOUT;

    std::array<s32, GameCache_s::CRC_COUNT> Crcs(s32 base)
    {
        return {0, base, 2, 3, 4, 5, 6, 7, -1};
    }

    GameClientOptions_s Options()
    {
        return {.retryDelay = 10ms, .loginTimeout = LOGIN_TIMEOUT};
    }

    // 0 and 1 are fresh valid tables; 2 is malformed, 3 is refused and 4 times out.
    TestServer WebServer(std::atomic<int>& mode, Revision_e revision = Revision_e::Rev289)
    {
        return TestServer{[&mode, revision](ServerSession& session) -> boost::asio::awaitable<void>
        {
            auto request = std::string{};
            while (request.find("\r\n\r\n") == std::string::npos)
            {
                const auto chunk = co_await session.Receive();
                if (!chunk)
                {
                    co_return;
                }

                request.append(chunk->begin(), chunk->end());
            }

            const auto response = mode.load();
            if (response == 4)
            {
                co_await session.ReceiveUntilClosed();
                co_return;
            }

            auto body = Packet{};
            auto checksum = u32{1234};
            for (const auto crc : Crcs(response == 1 ? 200 : 100))
            {
                body.P4(crc);
                checksum = (checksum << 1) + static_cast<u32>(crc);
            }

            if (revision >= Revision_e::Rev274)
            {
                body.P4(std::bit_cast<s32>(checksum));
            }

            auto payload = std::vector<u8>{body.GetData().begin(), body.GetData().end()};
            if (response == 2)
            {
                payload.pop_back();
            }

            const auto header = std::format("HTTP/1.1 {}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", response == 3 ? "403 Forbidden" : "200 OK", payload.size());
            auto bytes = std::vector<u8>{header.begin(), header.end()};
            bytes.insert(bytes.end(), payload.begin(), payload.end());
            co_await session.Send(std::move(bytes));
        }, ServerMode_e::Tcp};
    }
}

TEST_CASE("GameClient reconnects with previously fetched CRCs after endpoint failures", "[GameClient][CacheCrcs]")
{
    const auto revision = GENERATE(Revision_e::Rev225, Revision_e::Rev274, Revision_e::Rev289);
    const auto transport = GENERATE(Transport_e::Ws, Transport_e::Tcp);
    const auto failure = GENERATE(2, 3, 4, 5);
    CAPTURE(revision, transport, failure);
    auto mode = std::atomic<int>{0};
    auto web = WebServer(mode, revision);
    auto capture = LogCapture{};
    auto proxy = FakeSocks5Proxy{};
    auto server = FakeGameServer{{}, revision, transport};
    auto config = server.MakeConfig();
    config.server.crcPort = web.GetPort();
    config.proxy.host = "127.0.0.1";
    config.proxy.port = proxy.GetPort();

    const auto cache = FakeGameServer::MakeCache(revision);
    auto client = GameClient{std::make_shared<const Config_s>(config), cache, FakeGameServer::MakeAccount(), capture.GetLogger(), Options()};
    client.Login();

    for (const auto& entry : capture.GetEntries())
    {
        UNSCOPED_INFO(entry.message);
    }

    REQUIRE(server.GetLoginCrcs() == Crcs(100));

    mode = failure;
    proxy.SetStalled(failure == 5);
    server.SetLoginStatus(15);
    server.Close();

    const auto deadline = std::chrono::steady_clock::now() + WAIT;
    while (client.GetLoginCount() < 2 && std::chrono::steady_clock::now() < deadline)
    {
        client.Pump(20ms);

        if (failure == 5 && proxy.GetRecord().accepted >= 3)
        {
            // Leave only the CRC connection stalled; the following game connection must succeed.
            proxy.SetStalled(false);
        }
    }

    REQUIRE(client.GetLoginCount() == 2);
    CHECK(client.IsInGame());
    CHECK(server.GetLoginCrcs() == Crcs(100));
    CHECK(cache->crcs == std::array<s32, GameCache_s::CRC_COUNT>{});
    CHECK(web.GetRecord().accepted == (failure == 5 ? std::size_t{1} : std::size_t{2}));
    CHECK(proxy.GetRecord().accepted == 4);
    CHECK(std::ranges::any_of(capture.GetEntries(), [](const CapturedLog_s& entry)
    {
        return entry.message.find("using previously fetched server cache CRCs") != std::string::npos;
    }));
}

TEST_CASE("Fresh CRC responses replace saved tables and invalid responses do not", "[GameClient][CacheCrcs]")
{
    auto mode = std::atomic<int>{0};
    auto web = WebServer(mode);
    auto capture = LogCapture{};
    auto server = FakeGameServer{};
    auto config = server.MakeConfig();
    config.server.crcPort = web.GetPort();

    auto client = GameClient{std::make_shared<const Config_s>(config), FakeGameServer::MakeCache(), FakeGameServer::MakeAccount(), capture.GetLogger(), Options()};
    for (const auto response : {0, 2, 1, 3})
    {
        mode = response;
        client.Login();
        CHECK(server.GetLoginCrcs() == Crcs(response == 0 || response == 2 ? 100 : 200));
        client.Disconnect();
    }

    CHECK(web.GetRecord().accepted == 4);
}

TEST_CASE("Accounts share endpoint CRC fallback but disabled fetching uses local CRCs", "[GameClient][CacheCrcs]")
{
    const auto disabled = GENERATE(false, true);
    auto mode = std::atomic<int>{0};
    auto web = WebServer(mode);
    auto capture = LogCapture{};
    auto options = Options();
    const auto serverCrcCache = std::make_shared<ServerCrcCache>();

    {
        auto firstServer = FakeGameServer{};
        auto config = firstServer.MakeConfig();
        config.server.crcPort = web.GetPort();

        auto first = GameClient{std::make_shared<const Config_s>(config), FakeGameServer::MakeCache(), FakeGameServer::MakeAccount(), capture.GetLogger(), options, NetLoop::Create(), nullptr, serverCrcCache};
        first.Login();
        REQUIRE(firstServer.GetLoginCrcs() == Crcs(100));
    }

    mode = 3;

    auto secondServer = FakeGameServer{};
    auto config = secondServer.MakeConfig();
    config.server.crcPort = disabled ? 0 : web.GetPort();

    const auto cache = FakeGameServer::MakeCache();
    auto second = GameClient{std::make_shared<const Config_s>(config), cache, FakeGameServer::MakeAccount(), capture.GetLogger(), options, NetLoop::Create(), nullptr, serverCrcCache};
    second.Login();
    CHECK(secondServer.GetLoginCrcs() == (disabled ? cache->crcs : Crcs(100)));
    CHECK(web.GetRecord().accepted == (disabled ? std::size_t{1} : std::size_t{2}));
}

TEST_CASE("Server CRC fallback is isolated by endpoint and revision", "[CacheCrcs]")
{
    auto saved = ServerCrcCache{};
    auto server = ServerSettings_s{.host = "world.example", .crcPort = 80};
    saved.Store(server, Revision_e::Rev289, Crcs(100));

    auto other = server;
    SECTION("host")
    {
        other.host = "other.example";
    }

    SECTION("web port")
    {
        other.crcPort = 8080;
    }

    SECTION("path")
    {
        other.crcEndpoint = "/other";
    }

    SECTION("HTTPS")
    {
        other.transport = Transport_e::Wss;
    }

    CHECK_FALSE(saved.Find(other, Revision_e::Rev289));
    CHECK_FALSE(saved.Find(server, Revision_e::Rev225));
    CHECK_FALSE(saved.Find(server, Revision_e::Rev274));
    REQUIRE(saved.Find(server, Revision_e::Rev289));
    CHECK(*saved.Find(server, Revision_e::Rev289) == Crcs(100));
    server.transport = Transport_e::Tcp;
    CHECK(saved.Find(server, Revision_e::Rev289).has_value());
}

TEST_CASE("AccountRunner retains CRC responses across account login attempts", "[AccountRunner][CacheCrcs]")
{
    auto mode = std::atomic<int>{0};
    auto web = WebServer(mode);
    auto capture = LogCapture{};
    auto firstServer = FakeGameServer{TestWorld::Send};
    auto secondServer = FakeGameServer{TestWorld::Send};
    auto config = firstServer.MakeConfig();
    config.server.crcPort = web.GetPort();
    config.scripting.loginIntervalSeconds = 1s;

    auto secondSettings = secondServer.MakeServerSettings();
    secondSettings.crcPort = web.GetPort();

    auto accounts = std::vector<AccountConfig_s>{
        {.name = "first", .credentials = {.username = "first", .password = "secret"}},
        {.name = "second", .credentials = {.username = "second", .password = "secret"}, .server = secondSettings},
    };
    auto options = AccountOptions_s{.client = Options()};
    auto runner = AccountRunner{std::make_shared<const Config_s>(config), FakeGameServer::MakeCache(), std::move(accounts), ScriptTestRuntime::Get(), capture.GetLogger(), options};
    auto bothLoggedIn = false;
    const auto deadline = std::chrono::steady_clock::now() + WAIT;
    const auto succeeded = runner.Run([&]
    {
        if (runner.GetAccount(0).GetClient().IsInGame())
        {
            mode = 3;
        }

        bothLoggedIn = bothLoggedIn || (runner.GetAccount(0).GetClient().IsInGame() && runner.GetAccount(1).GetClient().IsInGame());
        return bothLoggedIn || std::chrono::steady_clock::now() >= deadline ? 1u : 0u;
    });

    CHECK(succeeded);
    CHECK(bothLoggedIn);
    CHECK(firstServer.GetLoginCrcs() == Crcs(100));
    CHECK(secondServer.GetLoginCrcs() == Crcs(100));
    CHECK(web.GetRecord().accepted == 2);
}
