#include "pch.hpp"
#include "GameClient.hpp"

#include "../Cache/Type/GameCache_s.hpp"
#include "../Cache/ServerCrcCache.hpp"
#include "../Cache/MapDecoder.hpp"
#include "../Cache/MapSquare.hpp"
#include "../Config/Type/AccountConfig_s.hpp"
#include "../Config/Type/Config_s.hpp"
#include "../Config/Type/ProxySettings_s.hpp"
#include "../Config/Type/Revision_e.hpp"
#include "../Config/Type/ServerSettings_s.hpp"
#include "../Config/Type/Transport_e.hpp"
#include "../Console/Logger.hpp"
#include "../Io/Connection.hpp"
#include "../Io/Type/ConnectionOptions_s.hpp"
#include "../Io/Error/ConnectionError.hpp"
#include "../Io/NetLoop.hpp"
#include "../Cache/CacheCrcs.hpp"
#include "Decode/ServerPacketDecoder.hpp"
#include "Error/ConnectionLostError.hpp"
#include "Error/ProtocolError.hpp"
#include "InputTracker.hpp"
#include "Map/WorldMap.hpp"
#include "Net/ClientPacketWriter.hpp"
#include "Net/Error/LoginError.hpp"
#include "Net/LoginHandshake.hpp"
#include "Net/RetrySchedule.hpp"
#include "Net/ServerPacketReader.hpp"
#include "Protocol/Type/ClientPacket_s.hpp"
#include "Protocol/ClientPackets.hpp"
#include "Protocol/ClientProt.hpp"
#include "Protocol/Protocol.hpp"
#include "Protocol/ServerProt.hpp"
#include "State/Type/BuildArea_s.hpp"
#include "State/Type/GameState_s.hpp"
#include "State/Type/Social_s.hpp"
#include "Type/Tile_s.hpp"

namespace
{
    constexpr auto LOGIN_POLL = 10ms;
    constexpr auto LOGOUT_POLL = 100ms;
    constexpr auto LOGOUT_RETRY = 2s;

    std::string_view DescribeMessageType(MessageType_e type)
    {
        switch (type)
        {
        case MessageType_e::Game:
            return "game";
        case MessageType_e::Public:
            return "public";
        case MessageType_e::Say:
            return "say";
        case MessageType_e::Private:
            return "private";
        case MessageType_e::TradeRequest:
            return "trade request";
        case MessageType_e::DuelRequest:
            return "duel request";
        }

        assert(false && "Unhandled MessageType_e");
        return "message";
    }

    // Whether the cache's copy of a file differs from the server's. A server CRC of 0 means it has no file,
    // and the cache's open ground is right.
    bool IsStale(s32 serverCrc, std::optional<s32> cacheCrc)
    {
        return serverCrc != 0 && cacheCrc != serverCrc;
    }

    std::string_view DescribeStaleFiles(bool land, bool locs)
    {
        if (land && locs)
        {
            return "land and locs differ";
        }

        return land ? "land differs" : "locs differ";
    }

    std::chrono::milliseconds GetRemaining(std::chrono::steady_clock::time_point deadline)
    {
        const auto remaining = std::chrono::duration_cast<std::chrono::milliseconds>(deadline - std::chrono::steady_clock::now());
        return std::max(remaining, 0ms);
    }

    // The ports were validated, so they fit a u16.
    std::optional<Socks5Proxy_s> MakeProxy(const ProxySettings_s& proxy)
    {
        if (proxy.host.empty())
        {
            return std::nullopt;
        }

        return Socks5Proxy_s{
            .host = proxy.host,
            .port = static_cast<u16>(proxy.port),
            .username = proxy.username,
            .password = proxy.password,
        };
    }

    ConnectionOptions_s MakeOptions(const Config_s& config)
    {
        const auto& server = config.server;
        return {
            .transport = server.transport,
            .host = server.host,
            .port = static_cast<u16>(server.port),
            .origin = server.origin,
            .tlsCaFile = server.tlsCaFile,
            .proxy = MakeProxy(config.proxy),
        };
    }
}

GameClient::GameClient(std::shared_ptr<const Config_s> config, std::shared_ptr<const GameCache_s> cache, AccountSettings_s account, std::shared_ptr<Logger> logger, GameClientOptions_s options, std::shared_ptr<NetLoop> net, std::shared_ptr<LoginQueue> loginQueue, std::shared_ptr<ServerCrcCache> serverCrcCache)
    : m_config{std::move(config)}
    , m_cache{std::move(cache)}
    , m_account{std::move(account)}
    , m_logger{std::move(logger)}
    , m_options{options}
    , m_protocol{m_config->login.revision}
    , m_packets{m_protocol}
    , m_net{std::move(net)}
    , m_loginQueue{std::move(loginQueue)}
    , m_serverCrcCache{serverCrcCache ? std::move(serverCrcCache) : std::make_shared<ServerCrcCache>()}
    , m_decoder{m_protocol, m_logger}
    , m_map{m_cache}
    , m_retries{options.connectAttempts, options.retryDelay, options.maxRetryDelay}
{
    assert(m_config && "GameClient needs a config");
    assert(m_cache && "GameClient needs a cache");
    assert(m_cache->revision == m_protocol.GetRevision() && "The cache must be read in the protocol's revision");
    assert(m_logger && "GameClient needs a logger");
    assert(m_net && "GameClient needs a loop");
}

void GameClient::BeginLogin()
{
    assert((m_status == ClientStatus_e::Disconnected || m_status == ClientStatus_e::LoggedOut) && "BeginLogin called during a session");
    m_reconnecting = false;
    m_retries.Reset();
    m_status = ClientStatus_e::Connecting;

    const auto now = Clock::now();
    if (const auto turn = TakeTurn(now); turn > now)
    {
        m_retries.ScheduleAt(turn);
        return;
    }

    try
    {
        StartAttempt();
    }
    catch (const std::exception&)
    {
        Disconnect();
        throw;
    }
}

void GameClient::Login()
{
    BeginLogin();

    while (m_status == ClientStatus_e::Connecting)
    {
        Pump(LOGIN_POLL);
    }
}

void GameClient::Pump(std::chrono::milliseconds maxWait)
{
    switch (m_status)
    {
    case ClientStatus_e::Connecting:
        PumpConnecting(maxWait);
        break;
    case ClientStatus_e::InGame:
    case ClientStatus_e::LoggingOut:
        PumpSession(maxWait);
        break;
    case ClientStatus_e::Disconnected:
    case ClientStatus_e::LoggedOut:
        break;
    }

    m_map.Update(m_state);
}

void GameClient::RequestLogout(std::chrono::milliseconds timeout)
{
    if (m_status == ClientStatus_e::Connecting)
    {
        m_logger->Info("Login abandoned");
        Disconnect();
        return;
    }

    if (m_status != ClientStatus_e::InGame)
    {
        return;
    }

    m_logger->Info("Logging out");
    Send(m_packets.IfButton(m_cache->logoutComponent));
    m_status = ClientStatus_e::LoggingOut;
    m_logoutTimeout = timeout;
    m_logoutDeadline = Clock::now() + timeout;
    m_nextLogoutClick = Clock::now() + LOGOUT_RETRY;
}

void GameClient::Logout(std::chrono::milliseconds timeout)
{
    RequestLogout(timeout);

    while (m_status == ClientStatus_e::LoggingOut)
    {
        Pump(std::min(GetRemaining(m_logoutDeadline), LOGOUT_POLL));
    }

    Disconnect();
}

void GameClient::Disconnect() noexcept
{
    m_connection.reset();
    m_crcConnection.reset();
    m_handshake.reset();
    m_reader.reset();
    m_writer.reset();
    m_outgoing.clear();

    if (m_status != ClientStatus_e::LoggedOut)
    {
        m_status = ClientStatus_e::Disconnected;
    }
}

ClientStatus_e GameClient::GetStatus() const
{
    return m_status;
}

bool GameClient::IsInGame() const
{
    return m_status == ClientStatus_e::InGame;
}

u32 GameClient::GetLoginCount() const
{
    return m_loginCount;
}

const GameState_s& GameClient::GetState() const
{
    return m_state;
}

GameState_s GameClient::TakeSnapshot() const
{
    return m_state;
}

const GameCache_s& GameClient::GetCache() const
{
    return *m_cache;
}

const WorldMap& GameClient::GetMap() const
{
    return m_map;
}

Logger& GameClient::GetLogger() const
{
    return *m_logger;
}

const Protocol& GameClient::GetProtocol() const
{
    return m_protocol;
}

const ClientPackets& GameClient::GetPackets() const
{
    return m_packets;
}

void GameClient::Send(ClientPacket_s packet)
{
    if (m_status != ClientStatus_e::InGame)
    {
        throw std::runtime_error{std::format("Can't send {} while not in game", ClientProt::GetName(packet.prot))};
    }

    ClientPacketWriter::Validate(m_protocol, packet);
    m_outgoing.push_back(std::move(packet));

    if (m_tracker.IsActive())
    {
        m_tracker.RecordClick(Clock::now());
        SendReports(m_tracker.TakeFullReports());
    }
}

void GameClient::SendMove(MoveKind_e kind, std::span<const Tile_s> waypoints, bool run)
{
    Send(m_packets.Move(kind, waypoints, run));

    auto destination = waypoints.back();
    destination.level = m_state.localPlayer.tile.level;
    m_state.walkDestination = destination;
    m_state.walkRequestTick = m_state.tick;
}

void GameClient::Flush()
{
    if (m_outgoing.empty() || !m_writer)
    {
        return;
    }

    auto bytes = std::vector<u8>{};
    for (const auto& packet : m_outgoing)
    {
        m_writer->Write(packet, bytes);
        m_logger->Verbose("Sending {} ({} bytes)", ClientProt::GetName(packet.prot), packet.payload.size());
    }

    m_outgoing.clear();
    m_lastSend = Clock::now();

    try
    {
        m_connection->Send(bytes);
    }
    catch (const ConnectionError& e)
    {
        LoseConnection(e.what());
    }
}

void GameClient::PumpSession(std::chrono::milliseconds maxWait)
{
    auto lostReason = std::optional<std::string>{};
    try
    {
        if (maxWait > 0ms && m_connection->Available() == 0)
        {
            static_cast<void>(m_connection->WaitAvailable(1, maxWait));
        }

        const auto connectionState = m_connection->Pump();
        ProcessInput();

        if (m_status == ClientStatus_e::LoggedOut)
        {
            Disconnect();
            return;
        }

        if (connectionState != ConnectionState_e::Open)
        {
            lostReason = "the server closed the connection";
        }
        else if (Clock::now() - m_lastReceive > m_options.serverSilenceTimeout)
        {
            lostReason = std::format("nothing from the server for {} ms", m_options.serverSilenceTimeout.count());
        }
        else
        {
            if (m_status == ClientStatus_e::LoggingOut && !ContinueLogout())
            {
                return;
            }

            SendKeepaliveIfIdle();
            Flush();
        }
    }
    catch (const ConnectionError& e)
    {
        lostReason = e.what();
    }
    catch (const ProtocolError&)
    {
        // The ciphers are out of step with the server, so this connection can't continue.
        Disconnect();
        throw;
    }

    if (lostReason)
    {
        LoseConnection(*lostReason);
    }
}

// A connection lost during a logout ends the session as the logout would have; any other is reconnected.
void GameClient::LoseConnection(std::string_view reason)
{
    if (m_status == ClientStatus_e::LoggingOut)
    {
        m_status = ClientStatus_e::LoggedOut;
        Disconnect();
        return;
    }

    BeginReconnect(reason);
}

// The server refuses a logout during combat and for 10 seconds after it, so the button is clicked again
// every few seconds until the server agrees, as a player would, or the deadline passes.
bool GameClient::ContinueLogout()
{
    const auto now = Clock::now();
    if (now >= m_logoutDeadline)
    {
        m_logger->Warning("The server didn't confirm the logout within {} ms; closing the connection anyway", m_logoutTimeout.count());
        Disconnect();
        return false;
    }

    if (now >= m_nextLogoutClick)
    {
        m_outgoing.push_back(m_packets.IfButton(m_cache->logoutComponent));
        m_nextLogoutClick = now + LOGOUT_RETRY;
    }

    return true;
}

void GameClient::StartAttempt()
{
    m_retries.BeginAttempt();
    const auto attempt = m_retries.GetAttempt();
    const auto maxAttempts = m_retries.GetMaxAttempts() == ScriptingSettings_s::MAX_CONNECT_ATTEMPTS ? "unlimited"s : std::to_string(m_retries.GetMaxAttempts());

    if (m_reconnecting)
    {
        m_logger->Info("Reconnecting as {} (attempt {} of {})", m_account.username, attempt, maxAttempts);
    }
    else if (attempt > 1)
    {
        m_logger->Info("Logging in as {} (attempt {} of {})", m_account.username, attempt, maxAttempts);
    }
    else
    {
        m_logger->Info("Logging in as {}", m_account.username);
    }

    m_reader.reset();
    m_writer.reset();
    m_outgoing.clear();
    m_connection.reset();
    m_handshake.reset();
    m_crcConnection.reset();
    m_loginCrcs = m_cache->crcs;
    m_attemptDeadline = Clock::now() + m_options.loginTimeout;

    if (m_config->server.crcPort != 0)
    {
        auto options = MakeOptions(*m_config);
        options.port = static_cast<u16>(m_config->server.crcPort);
        options.transport = options.transport == Transport_e::Wss ? Transport_e::Wss : Transport_e::Ws;
        options.httpTarget = std::format("{}{}", m_config->server.crcEndpoint, std::chrono::system_clock::now().time_since_epoch().count());
        options.connectTimeout = std::min(5000ms, m_options.loginTimeout);
        m_crcConnection.emplace(*m_net, options, m_logger);
        return;
    }

    StartGameConnection();
}

void GameClient::PumpConnecting(std::chrono::milliseconds maxWait)
{
    if (const auto retryAt = m_retries.GetScheduled())
    {
        const auto remaining = GetRemaining(*retryAt);
        if (remaining > 0ms)
        {
            // Waiting on the loop, not sleeping, so a close still in progress keeps moving.
            m_net->Wait(Clock::now() + std::min(maxWait, remaining));
            return;
        }

        StartAttempt();
    }

    try
    {
        AdvanceAttempt(maxWait);
    }
    catch (const LoginError& e)
    {
        Disconnect();

        if (!ScheduleRetry(e.what(), e.IsRetryable()))
        {
            throw;
        }
    }
    catch (const std::runtime_error& e)
    {
        Disconnect();

        if (!ScheduleRetry(e.what(), true))
        {
            throw;
        }
    }
}

void GameClient::StartGameConnection()
{
    m_connection.emplace(*m_net, MakeOptions(*m_config), m_logger);
    m_handshake.emplace(m_protocol, m_account, m_config->login, m_loginCrcs, m_reconnecting);
    m_attemptDeadline = Clock::now() + m_options.loginTimeout;
}

bool GameClient::AdvanceCrcRequest(std::chrono::milliseconds maxWait)
{
    try
    {
        m_net->Wait(Clock::now() + std::min(maxWait, GetRemaining(m_attemptDeadline)));

        const auto state = m_crcConnection->Pump();
        if (state == ConnectionState_e::Connecting)
        {
            return false;
        }

        auto bytes = std::vector<u8>(m_crcConnection->Available());
        m_crcConnection->Read(bytes);
        m_loginCrcs = CacheCrcs::Decode(bytes, m_protocol.GetRevision());
        m_serverCrcCache->Store(m_config->server, m_protocol.GetRevision(), m_loginCrcs);

        for (auto index = std::size_t{0}; index < m_loginCrcs.size(); ++index)
        {
            if (m_loginCrcs[index] != m_cache->crcs[index])
            {
                m_logger->Warning("Cache CRC mismatch for archive {}: local {}, server {}; using the server CRC for login. Update client.cacheDirectory to match the server", index, m_cache->crcs[index], m_loginCrcs[index]);
            }
        }
    }
    catch (const std::runtime_error& error)
    {
        const auto saved = m_serverCrcCache->Find(m_config->server, m_protocol.GetRevision());
        if (saved)
        {
            m_loginCrcs = *saved;
            m_logger->Warning("Could not fetch server cache CRCs: {}; using previously fetched server cache CRCs", error.what());
        }
        else
        {
            m_logger->Warning("Could not fetch server cache CRCs: {}; using local cache CRCs", error.what());
        }
    }

    m_crcConnection.reset();
    StartGameConnection();
    return true;
}

void GameClient::AdvanceAttempt(std::chrono::milliseconds maxWait)
{
    if (m_crcConnection)
    {
        if (!AdvanceCrcRequest(maxWait))
        {
            return;
        }

        maxWait = 0ms;
    }

    const auto wait = std::min(maxWait, GetRemaining(m_attemptDeadline));
    if (wait > 0ms && m_connection->Available() == 0)
    {
        static_cast<void>(m_connection->WaitAvailable(1, wait));
    }

    const auto connectionState = m_connection->Pump();
    if (connectionState != ConnectionState_e::Connecting)
    {
        // A server that refuses a login closes the connection straight after the status, so what
        // arrived is read before the close counts as the failure.
        if (const auto result = m_handshake->Advance(*m_connection))
        {
            FinishLogin(*result);
            return;
        }

        if (connectionState != ConnectionState_e::Open)
        {
            throw ConnectionError{"The connection closed during login"};
        }
    }

    if (Clock::now() >= m_attemptDeadline)
    {
        const auto waitingFor = connectionState == ConnectionState_e::Open ? m_handshake->GetWaitingFor() : "connection to open"sv;
        throw std::runtime_error{std::format("Login timed out after {} ms waiting for the {}", m_options.loginTimeout.count(), waitingFor)};
    }
}

void GameClient::FinishLogin(const LoginResult_s& result)
{
    if (!result.reconnected)
    {
        // The tick and the numbering carry on, so a tick or a message mark a script kept from before,
        // as across a server restart, stays in the past rather than hours ahead.
        auto fresh = GameState_s{};
        fresh.tick = m_state.tick;
        fresh.updateCount = m_state.updateCount;
        fresh.messageCount = m_state.messageCount;
        fresh.eventCount = m_state.eventCount;
        fresh.staffLevel = result.staffLevel;
        m_state = std::move(fresh);
        // The fresh state's scene count starts over, so the map forgets the old one rather than risk
        // the count coming round to where it was built.
        m_map.Clear();
        m_decoder.Reset();
        m_tracker = InputTracker{};
    }

    m_handshake.reset();
    m_state.walkDestination.reset();
    m_writer.emplace(result.seed, m_protocol);
    m_reader.emplace(LoginHandshake::GetInboundSeed(result.seed), m_protocol);
    m_status = ClientStatus_e::InGame;
    m_reconnecting = false;
    m_retries.Reset();
    ++m_loginCount;
    m_lastReceive = Clock::now();
    m_lastSend = m_lastReceive;

    if (result.reconnected)
    {
        m_logger->Info("Reconnected to the existing session");
        return;
    }

    m_logger->Info("Logged in (staff level {})", result.staffLevel);
}

void GameClient::BeginReconnect(std::string_view reason)
{
    Disconnect();
    m_logger->Warning("Connection lost: {}", reason);

    if (!m_options.autoReconnect || m_options.connectAttempts == 0)
    {
        throw ConnectionLostError{std::format("Connection lost: {}", reason)};
    }

    m_lostReason = reason;
    m_reconnecting = true;
    m_retries.Reset();
    m_retries.ScheduleAt(TakeTurn(Clock::now()));
    m_status = ClientStatus_e::Connecting;
}

// Schedules the next attempt, or returns false so a failed login rethrows its error. A reconnect that
// gives up throws ConnectionLostError instead, because the session it was restoring is gone.
bool GameClient::ScheduleRetry(std::string_view error, bool retryable)
{
    const auto attempt = m_retries.GetAttempt();
    const auto maxAttempts = m_retries.GetMaxAttempts() == ScriptingSettings_s::MAX_CONNECT_ATTEMPTS ? "unlimited"s : std::to_string(m_retries.GetMaxAttempts());
    if (m_reconnecting)
    {
        m_logger->Warning("Reconnect attempt {} of {} failed: {}", attempt, maxAttempts, error);

        if (!retryable)
        {
            throw ConnectionLostError{std::format("Connection lost ({}), and reconnecting failed: {}", m_lostReason, error)};
        }

        if (!m_retries.HasAttemptsLeft())
        {
            throw ConnectionLostError{std::format("Connection lost ({}), and {} reconnect attempts failed", m_lostReason, maxAttempts)};
        }
    }
    else
    {
        if (!retryable || !m_retries.HasAttemptsLeft())
        {
            return false;
        }

        m_logger->Warning("Login attempt {} of {} failed: {}", attempt, maxAttempts, error);
    }

    const auto now = Clock::now();
    const auto retryAt = TakeTurn(now + m_retries.GetDelay());
    m_logger->Info("Trying again in {} ms", std::chrono::duration_cast<std::chrono::milliseconds>(retryAt - now).count());
    m_retries.ScheduleAt(retryAt);
    m_status = ClientStatus_e::Connecting;
    return true;
}

GameClient::Clock::time_point GameClient::TakeTurn(Clock::time_point earliest) const
{
    return m_loginQueue ? m_loginQueue->Reserve(earliest) : earliest;
}

void GameClient::ProcessInput()
{
    const auto available = m_connection->Available();
    if (available > 0)
    {
        auto bytes = std::vector<u8>(available);
        m_connection->Read(bytes);
        m_reader->Append(bytes);
    }

    while (const auto packet = m_reader->Next())
    {
        m_lastReceive = Clock::now();
        m_logger->Verbose("Received {} ({} bytes)", ServerProt::GetName(packet->prot), packet->payload.size());
        if (packet->prot == ServerProt_e::Logout)
        {
            m_logger->Info("The server ended the session");
            m_status = ClientStatus_e::LoggedOut;
            break;
        }

        m_decoder.Decode(packet->prot, packet->payload, m_state);
        ++m_state.updateCount;
        Reply(packet->prot);
    }

    LogNewMessages();
}

void GameClient::Reply(ServerProt_e prot)
{
    switch (prot)
    {
    case ServerProt_e::RebuildNormal:
        // The webclient asks for each map file it doesn't have stored, and the server sends them as DATA_LAND
        // and DATA_LOC. This client reads every square from its cache, so it asks for none.
        if (m_protocol.Has(ClientProt_e::RebuildGetMaps))
        {
            WarnAboutStaleSquares();
            m_outgoing.push_back(m_packets.RebuildGetMaps({}));
        }

        return;
    case ServerProt_e::EnableTracking:
        if (m_protocol.Has(ClientProt_e::EventTracking))
        {
            m_tracker.Start(Clock::now());
        }

        return;
    case ServerProt_e::FinishTracking:
        // The server logs out as idle a player that sent no report for the window.
        if (m_protocol.Has(ClientProt_e::EventTracking))
        {
            SendReports(m_tracker.Finish(Clock::now()));
        }

        return;
    default:
        return;
    }
}

void GameClient::SendReports(const std::vector<std::vector<u8>>& reports)
{
    for (const auto& report : reports)
    {
        m_outgoing.push_back(m_packets.EventTracking(report));
    }
}

void GameClient::WarnAboutStaleSquares()
{
    for (const auto& square : m_state.buildArea.squares)
    {
        const auto id = MapSquare::GetId(square.x, square.z);
        const auto found = m_cache->mapCrcs.find(id);
        const auto cached = found == m_cache->mapCrcs.end() ? MapCrcs_s{} : found->second;
        const auto staleLand = IsStale(square.landCrc, cached.land);
        const auto staleLocs = IsStale(square.locCrc, cached.locs);
        if ((!staleLand && !staleLocs) || !m_warnedSquares.insert(id).second)
        {
            continue;
        }

        m_logger->Warning("Map square {}'s {} from the server's; walks there may route through changed scenery", MapDecoder::DescribeSquare(id), DescribeStaleFiles(staleLand, staleLocs));
    }
}

void GameClient::SendKeepaliveIfIdle()
{
    if (!m_outgoing.empty() || Clock::now() - m_lastSend < m_options.keepaliveInterval)
    {
        return;
    }

    m_outgoing.push_back(m_packets.NoTimeout());
}

void GameClient::LogNewMessages()
{
    for (const auto* const message : m_state.GetMessagesAfter(m_loggedMessageCount))
    {
        if (message->sender.empty())
        {
            m_logger->Info("[{}] {}", DescribeMessageType(message->type), message->text);
            continue;
        }

        m_logger->Info("[{}] {}: {}", DescribeMessageType(message->type), message->sender, message->text);
    }

    m_loggedMessageCount = m_state.messageCount;
}
