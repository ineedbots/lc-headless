#include "pch.hpp"
#include "../Support/DefaultLoggerScope.hpp"
#include "../Support/LogCapture.hpp"
#include "../Support/TempFolder.hpp"

#include "Config/AccountFile.hpp"
#include "Config/ConfigFile.hpp"
#include "Config/ConfigJson.hpp"
#include "Config/ConfigValidator.hpp"
#include "Config/Type/Config_s.hpp"
#include "Config/Error/ConfigError.hpp"
#include "Config/Type/Revision_e.hpp"
#include "Config/Type/ServerSettings_s.hpp"
#include "Config/Type/Transport_e.hpp"
#include "Console/Type/LogLevel_e.hpp"
#include "Console/Logger.hpp"
#include "Utils/BigUInt.hpp"
#include "Utils/FileUtils.hpp"

#include <catch2/catch_test_macros.hpp>
#include <catch2/catch_tostring.hpp>
#include <catch2/matchers/catch_matchers_string.hpp>
#include <nlohmann/json.hpp>

TEST_CASE("ConfigFile reports a config path that exists but cannot be read as a file", "[ConfigFile][CompletionCoverage]")
{
    const auto folder = TempFolder{"rs2004-config-directory"};
    auto capture = LogCapture{};
    CHECK_THROWS_WITH(ConfigFile::Load(folder.GetPath(), *capture.GetLogger()), "Failed to read config file " + folder.GetPath().string());
}

namespace
{
    constexpr auto EXAMPLE = R"json({
    "server": {
        "transport": "ws",
        "host": "localhost",
        "port": 80,
        // "host": "127.0.0.1",
        // "origin": "http://localhost",
        // "transport": "wss", "host": "w1.rs2b2t.com", "port": 443,
        "origin": "https://w1.rs2b2t.com",
        "tlsCaFile": "SYSTEM"
    },
    "proxy": {
        "host": "127.0.0.1",
        "port": 9050,
        "username": "",
        "password": ""
    },
    "login": {
        "rsaModulus": "0x88c38748a58228f7261cdc340b5691d7d0975dee0ecdb717609e6bf971eb3fe723ef9d130e4686813739768ad9472eb46d8bfcc042c1a5fcb05e931f632eea5d",
        "rsaExponent": "0x81f390b2cf8ca7039ee507975951d5a0b15a87bf8b3f99c966834118c50fd94d",
        /*
        "rsaModulus": "0xa7366d28aee360c6a5a49fadaac884826573f09870f3a031aece6d146277d85b6f79dae141769b16210046f6739d23b4b0d1160ef94c44771b9e6ecbd1917ba64eca7aab1c0265c8ef0205ab4f1033440fd9fe719f01554b9c50aa17cb8bd6cc5c7602831f94ae49121a8755ee9e76697b9af7848c85da834ca6ae9a1e33d32d",
        "rsaExponent": "0x10001",
        */
        "lowMemory": false,
        "revision": 289
    },
    "client": {
        "logLevel": "verbose",
        "cacheDirectory": "../289server/engine/data/pack",
        "logFile": "logs/bots.log"
    },
    "scripting": {
        "accountsDirectory": "bots",
        "scriptsDirectory": "my-scripts",
        "callTimeoutMs": 500,
        "pollIntervalMs": 20,
        "loginIntervalSeconds": 5,
        "killGraceSeconds": 60,
        "connectAttempts": 3,
        "minRetryDelaySeconds": 3,
        "maxRetryDelaySeconds": 45,
        "reloginDelaySeconds": 120,
        "progressDirectory": "reports",
        "fleetDatabasePath": "data/fleet.sqlite",
        "accountDataLogEnabled": true,
        "experienceLogEnabled": true,
        "bankLogEnabled": true,
        "inventoryLogEnabled": true,
        "equipmentLogEnabled": true,
        "experienceIntervalMinutes": 15,
        "inventoryIntervalSeconds": 0
    }
}
)json"sv;

    constexpr auto SAMPLE_BODY = R"json({
    "server": {
        "transport": "ws",
        "host": "",
        "port": 0,
        "world": 0,
        "crcPort": 0,
        "crcEndpoint": "/crc",
        "origin": "",
        "tlsCaFile": "SYSTEM"
    },
    "proxy": {
        "host": "",
        "port": 1080,
        "username": "",
        "password": ""
    },
    "login": {
        "rsaModulus": "0x0",
        "rsaExponent": "0x0",
        "lowMemory": false,
        "revision": 289
    },
    "client": {
        "logLevel": "info",
        "cacheDirectory": "data/cache",
        "navDirectory": "data/nav",
        "logFile": ""
    },
    "scripting": {
        "accountsDirectory": "accounts",
        "scriptsDirectory": "scripts",
        "callTimeoutMs": 1000,
        "pollIntervalMs": 10,
        "loginIntervalSeconds": 2,
        "killGraceSeconds": 30,
        "connectAttempts": 10,
        "minRetryDelaySeconds": 2,
        "maxRetryDelaySeconds": 30,
        "reloginDelaySeconds": 60,
        "progressDirectory": "progress",
        "fleetDatabasePath": "data/fleet.sqlite",
        "accountDataLogEnabled": true,
        "experienceLogEnabled": true,
        "bankLogEnabled": true,
        "inventoryLogEnabled": true,
        "equipmentLogEnabled": true,
        "experienceIntervalMinutes": 1,
        "inventoryIntervalSeconds": 5,
        "accountDataIntervalSeconds": 5,
        "fleetRetention": {
            "accountData": {
                "maxRecords": 10000,
                "pruneRecords": 1000
            },
            "experience": {
                "maxRecords": 10000,
                "pruneRecords": 1000
            },
            "bank": {
                "maxRecords": 1000,
                "pruneRecords": 100
            },
            "inventory": {
                "maxRecords": 5000,
                "pruneRecords": 500
            },
            "equipment": {
                "maxRecords": 1000,
                "pruneRecords": 100
            }
        }
    },
    "http": {
        "host": "",
        "port": 8080,
        "requestTimeoutMs": 30000,
        "maxPendingRequests": 64,
        "maxRequestBodyBytes": 16384,
        "maxOutputBytes": 1048576
    }
}
)json"sv;

    constexpr auto MINIMAL = R"json({
    "server": {"host": "localhost", "port": 80},
    "login": {
        "rsaModulus": "0x88c38748a58228f7261cdc340b5691d7d0975dee0ecdb717609e6bf971eb3fe723ef9d130e4686813739768ad9472eb46d8bfcc042c1a5fcb05e931f632eea5d",
        "rsaExponent": "0x81f390b2cf8ca7039ee507975951d5a0b15a87bf8b3f99c966834118c50fd94d"
    }
})json"sv;

    constexpr auto EXAMPLE_MODULUS = "0x88c38748a58228f7261cdc340b5691d7d0975dee0ecdb717609e6bf971eb3fe723ef9d130e4686813739768ad9472eb46d8bfcc042c1a5fcb05e931f632eea5d";
    constexpr auto EXAMPLE_EXPONENT = "0x81f390b2cf8ca7039ee507975951d5a0b15a87bf8b3f99c966834118c50fd94d";
    constexpr auto SECRET_PASSWORD = "s3cret-pw";
    constexpr auto BOM = "\xEF\xBB\xBF"sv;

    struct KeyPath_s
    {
        std::string section;
        std::string key;

        [[nodiscard]] std::string GetPath() const
        {
            return std::format("{}.{}", section, key);
        }
    };

    struct Rejection_s
    {
        KeyPath_s key;
        nlohmann::json value;
    };

    struct WrittenForm_s
    {
        std::string_view description;
        std::function<void(Config_s&)> set;
        std::string pointer;
        std::string written;
    };

    const auto MUST_SET_KEYS = std::vector<KeyPath_s>{
        {"server", "host"},
        {"server", "port"},
        {"login", "rsaModulus"},
        {"login", "rsaExponent"},
    };

    const auto OPTIONAL_KEYS = std::vector<KeyPath_s>{
        {"server", "transport"},
        {"server", "origin"},
        {"server", "tlsCaFile"},
        {"proxy", "host"},
        {"proxy", "port"},
        {"proxy", "username"},
        {"proxy", "password"},
        {"login", "lowMemory"},
        {"login", "revision"},
        {"client", "logLevel"},
        {"client", "cacheDirectory"},
        {"client", "navDirectory"},
        {"client", "logFile"},
        {"scripting", "accountsDirectory"},
        {"scripting", "scriptsDirectory"},
        {"scripting", "callTimeoutMs"},
        {"scripting", "pollIntervalMs"},
        {"scripting", "loginIntervalSeconds"},
        {"scripting", "killGraceSeconds"},
        {"scripting", "connectAttempts"},
        {"scripting", "minRetryDelaySeconds"},
        {"scripting", "maxRetryDelaySeconds"},
        {"scripting", "reloginDelaySeconds"},
        {"scripting", "progressDirectory"},
        {"scripting", "fleetDatabasePath"},
    };

    nlohmann::json ParseJsonWithComments(std::string_view text)
    {
        return nlohmann::json::parse(text, nullptr, true, true);
    }

    nlohmann::json MakeBase()
    {
        return ParseJsonWithComments(EXAMPLE);
    }

    std::string EditBase(const std::function<void(nlohmann::json&)>& edit)
    {
        auto json = MakeBase();
        edit(json);
        return json.dump();
    }

    std::string SetKey(const KeyPath_s& key, nlohmann::json value)
    {
        return EditBase([&](nlohmann::json& json)
        {
            json[key.section][key.key] = std::move(value);
        });
    }

    std::string RemoveKey(const KeyPath_s& key)
    {
        return EditBase([&](nlohmann::json& json)
        {
            json[key.section].erase(key.key);
        });
    }

    std::string ReplaceAll(std::string text, std::string_view from, std::string_view to)
    {
        for (auto pos = text.find(from); pos != std::string::npos; pos = text.find(from, pos + to.size()))
        {
            text.replace(pos, from.size(), to);
        }

        return text;
    }

    std::string ToUpper(std::string text)
    {
        std::ranges::transform(text, text.begin(), [](char character)
        {
            return character >= 'a' && character <= 'z' ? static_cast<char>(character - 'a' + 'A') : character;
        });

        return text;
    }

    bool HasSecret(std::string_view text)
    {
        return text.find(SECRET_PASSWORD) != std::string_view::npos;
    }

    bool HasSecret(const LogCapture& capture)
    {
        return std::ranges::any_of(capture.GetEntries(), [](const CapturedLog_s& entry)
        {
            return HasSecret(entry.message);
        });
    }

    Config_s ParseAccepted(std::string_view text)
    {
        auto capture = LogCapture{};
        auto config = ConfigFile::Parse(text, *capture.GetLogger());
        CHECK(capture.GetEntries().empty());
        return config;
    }

    void CheckRejected(std::string_view text, const std::string& path)
    {
        auto capture = LogCapture{};
        const auto logger = capture.GetLogger();
        CHECK_THROWS_AS(ConfigFile::Parse(text, *logger), ConfigError);
        CHECK_THROWS_WITH(ConfigFile::Parse(text, *logger), Catch::Matchers::ContainsSubstring(path) && !Catch::Matchers::ContainsSubstring(SECRET_PASSWORD));
        CHECK_FALSE(HasSecret(capture));
    }

    void CheckSyntaxError(std::string_view text, std::string_view position = {})
    {
        auto capture = LogCapture{};
        CHECK_THROWS_AS(ConfigFile::Parse(text, *capture.GetLogger()), ConfigError);

        if (!position.empty())
        {
            CHECK_THROWS_WITH(ConfigFile::Parse(text, *capture.GetLogger()), Catch::Matchers::ContainsSubstring(std::string{position}));
        }
    }

    void CheckExampleMembers(const Config_s& config)
    {
        CHECK(config.server.transport == Transport_e::Ws);
        CHECK(config.server.host == "localhost");
        CHECK(config.server.port == 80);
        CHECK(config.server.origin == "https://w1.rs2b2t.com");
        CHECK(config.server.tlsCaFile == "SYSTEM");
        CHECK(config.proxy.host == "127.0.0.1");
        CHECK(config.proxy.port == 9050);
        CHECK(config.proxy.username.empty());
        CHECK(config.proxy.password.empty());
        CHECK(config.login.rsaModulus == BigUInt::Parse(EXAMPLE_MODULUS));
        CHECK(config.login.rsaExponent == BigUInt::Parse(EXAMPLE_EXPONENT));
        CHECK_FALSE(config.login.lowMemory);
        CHECK(config.login.revision == Revision_e::Rev289);
        CHECK(config.client.logLevel == LogLevel_e::Verbose);
        CHECK(config.client.cacheDirectory == "../289server/engine/data/pack");
        CHECK(config.client.logFile == "logs/bots.log");
        CHECK(config.scripting.accountsDirectory == "bots");
        CHECK(config.scripting.scriptsDirectory == "my-scripts");
        CHECK(config.scripting.callTimeoutMs == 500ms);
        CHECK(config.scripting.pollIntervalMs == 20ms);
        CHECK(config.scripting.loginIntervalSeconds == 5s);
        CHECK(config.scripting.killGraceSeconds == 60s);
        CHECK(config.scripting.connectAttempts == 3);
        CHECK(config.scripting.minRetryDelaySeconds == 3s);
        CHECK(config.scripting.maxRetryDelaySeconds == 45s);
        CHECK(config.scripting.reloginDelaySeconds == 120s);
        CHECK(config.scripting.progressDirectory == "reports");
    }

    void CheckScriptingDefaults(const ScriptingSettings_s& scripting)
    {
        CHECK(scripting.accountsDirectory == "accounts");
        CHECK(scripting.scriptsDirectory == "scripts");
        CHECK(scripting.callTimeoutMs == 1000ms);
        CHECK(scripting.pollIntervalMs == 10ms);
        CHECK(scripting.loginIntervalSeconds == 2s);
        CHECK(scripting.killGraceSeconds == 30s);
        CHECK(scripting.connectAttempts == 10);
        CHECK(scripting.minRetryDelaySeconds == 2s);
        CHECK(scripting.maxRetryDelaySeconds == 30s);
        CHECK(scripting.reloginDelaySeconds == 60s);
        CHECK(scripting.progressDirectory == "progress");
    }

    void CheckOptionalDefaults(const Config_s& config)
    {
        CHECK(config.server.origin.empty());
        CHECK(config.server.tlsCaFile == "SYSTEM");
        CHECK(config.proxy.host.empty());
        CHECK(config.proxy.port == 1080);
        CHECK(config.proxy.username.empty());
        CHECK(config.proxy.password.empty());
        CHECK_FALSE(config.login.lowMemory);
        CHECK(config.login.revision == Revision_e::Rev289);
        CHECK(config.client.logLevel == LogLevel_e::Info);
        CHECK(config.client.cacheDirectory == "data/cache");
        CheckScriptingDefaults(config.scripting);
    }

    void WriteFile(const std::filesystem::path& path, std::string_view text)
    {
        auto file = std::ofstream{path, std::ios::binary};
        file << text;
    }
}

CATCH_REGISTER_ENUM(LogLevel_e, LogLevel_e::Verbose, LogLevel_e::Info, LogLevel_e::Warning, LogLevel_e::Error)

TEST_CASE("ConfigFile parses the complete example", "[ConfigFile]")
{
    CheckExampleMembers(ParseAccepted(EXAMPLE));
}

TEST_CASE("ConfigFile parses a file with only the keys that must be set", "[ConfigFile]")
{
    const auto config = ParseAccepted(MINIMAL);

    CHECK(config.server.transport == Transport_e::Ws);
    CHECK(config.server.host == "localhost");
    CHECK(config.server.port == 80);
    CHECK(config.login.rsaModulus == BigUInt::Parse(EXAMPLE_MODULUS));
    CHECK(config.login.rsaExponent == BigUInt::Parse(EXAMPLE_EXPONENT));
    CheckOptionalDefaults(config);
}

TEST_CASE("ConfigFile syntax", "[ConfigFile]")
{
    SECTION("comments on their own lines, after values, and across lines")
    {
        const auto text = ReplaceAll(std::string{EXAMPLE}, "\"tlsCaFile\": \"SYSTEM\"", "\"tlsCaFile\": \"SYSTEM\" // trailing comment\n        /* a comment\n           over two lines */");
        CheckExampleMembers(ParseAccepted(text));
    }

    SECTION("a line comment at the end without a newline")
    {
        CheckExampleMembers(ParseAccepted(std::string{EXAMPLE} + "// the end"));
    }

    SECTION("a UTF-8 byte order mark")
    {
        CheckExampleMembers(ParseAccepted(std::string{BOM} + std::string{EXAMPLE}));
    }

    SECTION("CRLF line endings")
    {
        CheckExampleMembers(ParseAccepted(ReplaceAll(std::string{EXAMPLE}, "\n", "\r\n")));
    }

    SECTION("a # comment is an error")
    {
        CheckSyntaxError("# comment\n" + std::string{EXAMPLE});
    }

    SECTION("JSON5 forms are errors")
    {
        CheckSyntaxError("{'a': 1}");
        CheckSyntaxError("{a: 1}");
        CheckSyntaxError("{\"a\": 1 /* unclosed");
    }

    SECTION("errors give the line and column")
    {
        CheckSyntaxError("", "line 1, column 1");
        CheckSyntaxError("{\n\"a\": 1,\n}", "line 3, column 1");
        CheckSyntaxError("// first\n{\n\"a\": 1,\n}", "line 4, column 1");
        CheckSyntaxError("{\r\n\"a\": 1,\r\n}", "line 3, column 1");
    }

    SECTION("the top level must be an object")
    {
        CheckSyntaxError("[]");
        CheckSyntaxError("5");
        CheckSyntaxError("\"x\"");
        CheckSyntaxError("null");
    }
}

TEST_CASE("ConfigFile structure", "[ConfigFile]")
{
    SECTION("each key that must be set fails when missing")
    {
        for (const auto& key : MUST_SET_KEYS)
        {
            CAPTURE(key.GetPath());
            CheckRejected(RemoveKey(key), key.GetPath());
        }
    }

    SECTION("each other key takes its default when missing")
    {
        for (const auto& key : OPTIONAL_KEYS)
        {
            CAPTURE(key.GetPath());

            const auto config = ParseAccepted(RemoveKey(key));
            if (key.section == "proxy")
            {
                CHECK(config.proxy.host == (key.key == "host" ? "" : "127.0.0.1"));
                CHECK(config.proxy.port == (key.key == "port" ? 1080 : 9050));
                CHECK(config.proxy.username.empty());
                CHECK(config.proxy.password.empty());
            }
            else if (key.key == "origin")
            {
                CHECK(config.server.origin.empty());
            }
            else if (key.key == "tlsCaFile")
            {
                CHECK(config.server.tlsCaFile == "SYSTEM");
            }
            else if (key.key == "lowMemory")
            {
                CHECK_FALSE(config.login.lowMemory);
            }
            else if (key.key == "revision")
            {
                CHECK(config.login.revision == Revision_e::Rev289);
            }
            else if (key.key == "logLevel")
            {
                CHECK(config.client.logLevel == LogLevel_e::Info);
            }
            else if (key.key == "cacheDirectory")
            {
                CHECK(config.client.cacheDirectory == "data/cache");
            }
            else if (key.key == "accountsDirectory")
            {
                CHECK(config.scripting.accountsDirectory == "accounts");
            }
            else if (key.key == "scriptsDirectory")
            {
                CHECK(config.scripting.scriptsDirectory == "scripts");
            }
            else if (key.key == "callTimeoutMs")
            {
                CHECK(config.scripting.callTimeoutMs == 1000ms);
            }
            else if (key.key == "pollIntervalMs")
            {
                CHECK(config.scripting.pollIntervalMs == 10ms);
            }
            else if (key.key == "loginIntervalSeconds")
            {
                CHECK(config.scripting.loginIntervalSeconds == 2s);
            }
            else if (key.key == "killGraceSeconds")
            {
                CHECK(config.scripting.killGraceSeconds == 30s);
            }
            else if (key.key == "connectAttempts")
            {
                CHECK(config.scripting.connectAttempts == 10);
            }
            else if (key.key == "minRetryDelaySeconds")
            {
                CHECK(config.scripting.minRetryDelaySeconds == 2s);
            }
            else if (key.key == "maxRetryDelaySeconds")
            {
                CHECK(config.scripting.maxRetryDelaySeconds == 30s);
            }
            else if (key.key == "reloginDelaySeconds")
            {
                CHECK(config.scripting.reloginDelaySeconds == 60s);
            }
            else if (key.key == "progressDirectory")
            {
                CHECK(config.scripting.progressDirectory == "progress");
            }
            else if (key.key == "navDirectory")
            {
                CHECK(config.client.navDirectory == "data/nav");
            }
            else if (key.key == "logFile")
            {
                CHECK(config.client.logFile.empty());
            }
        }
    }

    SECTION("a missing section fails on the first rule its defaults break")
    {
        const auto removeSection = [](std::string section)
        {
            return EditBase([&](nlohmann::json& json)
            {
                json.erase(section);
            });
        };

        CheckRejected(removeSection("server"), "server.host");
        CheckRejected(removeSection("login"), "login.rsaModulus");

        const auto config = ParseAccepted(removeSection("client"));
        CHECK(config.client.logLevel == LogLevel_e::Info);
        CHECK(config.client.cacheDirectory == "data/cache");

        CheckScriptingDefaults(ParseAccepted(removeSection("scripting")).scripting);
        CHECK(ParseAccepted(removeSection("proxy")).proxy.host.empty());
    }

    SECTION("an empty object fails on server.host")
    {
        CheckRejected("{}", "server.host");
    }

    SECTION("a section that isn't an object")
    {
        // clang-format off
        CheckRejected(EditBase([](nlohmann::json& json)
        {
            json["server"] = nlohmann::json::array();
        }), "server");
        CheckRejected(EditBase([](nlohmann::json& json)
        {
            json["login"] = "x";
        }), "login");
        CheckRejected(EditBase([](nlohmann::json& json)
        {
            json["proxy"] = nlohmann::json::array();
        }), "proxy");
        // clang-format on
    }

    SECTION("a key set to null is a wrong type")
    {
        auto allKeys = MUST_SET_KEYS;
        allKeys.insert(allKeys.end(), OPTIONAL_KEYS.begin(), OPTIONAL_KEYS.end());
        for (const auto& key : allKeys)
        {
            CAPTURE(key.GetPath());
            CheckRejected(SetKey(key, nullptr), key.GetPath());
        }
    }

    SECTION("unknown sections and keys are ignored")
    {
        const auto config = ParseAccepted(EditBase([](nlohmann::json& json)
        {
            json["extra"] = {{"url", "x"}};
        }));
        CheckExampleMembers(config);
    }

    SECTION("a misspelled key is ignored, and its member keeps the default")
    {
        const auto config = ParseAccepted(EditBase([](nlohmann::json& json)
        {
            json["scripting"].erase("killGraceSeconds");
            json["scripting"]["killGraceSecond"] = 5;
        }));
        CHECK(config.scripting.killGraceSeconds == 30s);

        // clang-format off
        CheckRejected(EditBase([](nlohmann::json& json)
        {
            json["server"].erase("host");
            json["server"]["hostname"] = "localhost";
        }), "server.host");
        // clang-format on
    }

    SECTION("section names are case-sensitive")
    {
        // clang-format off
        CheckRejected(EditBase([](nlohmann::json& json)
        {
            json["Server"] = json["server"];
            json.erase("server");
        }), "server.host");
        // clang-format on
    }

    SECTION("a repeated key takes its last value")
    {
        const auto text = ReplaceAll(std::string{EXAMPLE}, "\"tlsCaFile\": \"SYSTEM\"", "\"tlsCaFile\": \"SYSTEM\",\n        \"host\": \"other\"");
        CHECK(ParseAccepted(text).server.host == "other");
    }

    SECTION("wss with TLS verification turned off logs a warning")
    {
        const auto text = EditBase([](nlohmann::json& json)
        {
            json["server"]["transport"] = "wss";
            json["server"]["tlsCaFile"] = "NONE";
        });

        auto capture = LogCapture{};
        const auto config = ConfigFile::Parse(text, *capture.GetLogger());
        CHECK(config.server.tlsCaFile == "NONE");

        const auto entries = capture.GetEntries();
        REQUIRE(entries.size() == 1);
        CHECK(entries[0].level == LogLevel_e::Warning);
        CHECK_THAT(entries[0].message, Catch::Matchers::ContainsSubstring("server.tlsCaFile"));
    }

    SECTION("wss with the system trust store logs nothing")
    {
        ParseAccepted(SetKey({"server", "transport"}, "wss"));
    }

    SECTION("ws stores tlsCaFile as written, without a warning")
    {
        for (const auto* const caFile : {"NONE", "certs/ca.pem"})
        {
            CAPTURE(caFile);
            CHECK(ParseAccepted(SetKey({"server", "tlsCaFile"}, caFile)).server.tlsCaFile == caFile);
        }
    }
}

TEST_CASE("ConfigFile accepts valid values", "[ConfigFile]")
{
    SECTION("server")
    {
        CHECK(ParseAccepted(SetKey({"server", "transport"}, "ws")).server.transport == Transport_e::Ws);
        CHECK(ParseAccepted(SetKey({"server", "transport"}, "wss")).server.transport == Transport_e::Wss);
        CHECK(ParseAccepted(SetKey({"server", "transport"}, "tcp")).server.transport == Transport_e::Tcp);

        for (const auto& host : {"localhost"s, "127.0.0.1"s, "w1.2004scape.org"s, std::string(253, 'a')})
        {
            CHECK(ParseAccepted(SetKey({"server", "host"}, host)).server.host == host);
        }

        for (const auto port : {1, 65535})
        {
            CHECK(ParseAccepted(SetKey({"server", "port"}, port)).server.port == port);
        }

        for (const auto* const origin : {"", "http://localhost"})
        {
            CHECK(ParseAccepted(SetKey({"server", "origin"}, origin)).server.origin == origin);
        }

        for (const auto* const caFile : {"SYSTEM", "NONE", "certs/ca.pem"})
        {
            CHECK(ParseAccepted(SetKey({"server", "tlsCaFile"}, caFile)).server.tlsCaFile == caFile);
        }
    }

    SECTION("proxy")
    {
        for (const auto& host : {""s, "127.0.0.1"s, "proxy.example.com"s, std::string(253, 'a')})
        {
            CHECK(ParseAccepted(SetKey({"proxy", "host"}, host)).proxy.host == host);
        }

        for (const auto port : {1, 65535})
        {
            CHECK(ParseAccepted(SetKey({"proxy", "port"}, port)).proxy.port == port);
        }

        for (const auto length : {std::size_t{1}, std::size_t{255}})
        {
            const auto config = ParseAccepted(EditBase([length](nlohmann::json& json)
            {
                json["proxy"]["username"] = std::string(length, 'u');
                json["proxy"]["password"] = std::string(length, 'p');
            }));
            CHECK(config.proxy.username.size() == length);
            CHECK(config.proxy.password.size() == length);
        }
    }

    SECTION("scripting")
    {
        CHECK(ParseAccepted(SetKey({"scripting", "accountsDirectory"}, "C:/bots/accounts")).scripting.accountsDirectory == "C:/bots/accounts");
        CHECK(ParseAccepted(SetKey({"scripting", "scriptsDirectory"}, "../scripts")).scripting.scriptsDirectory == "../scripts");
        CHECK(ParseAccepted(SetKey({"scripting", "callTimeoutMs"}, 0)).scripting.callTimeoutMs == 0ms);
        CHECK(ParseAccepted(SetKey({"scripting", "callTimeoutMs"}, 10)).scripting.callTimeoutMs == 10ms);
        CHECK(ParseAccepted(SetKey({"scripting", "callTimeoutMs"}, 60000)).scripting.callTimeoutMs == 60000ms);
        CHECK(ParseAccepted(SetKey({"scripting", "pollIntervalMs"}, 1)).scripting.pollIntervalMs == 1ms);
        CHECK(ParseAccepted(SetKey({"scripting", "pollIntervalMs"}, 1000)).scripting.pollIntervalMs == 1000ms);
        CHECK(ParseAccepted(SetKey({"scripting", "loginIntervalSeconds"}, 0)).scripting.loginIntervalSeconds == 0s);
        CHECK(ParseAccepted(SetKey({"scripting", "loginIntervalSeconds"}, 60)).scripting.loginIntervalSeconds == 60s);
        CHECK(ParseAccepted(SetKey({"scripting", "killGraceSeconds"}, 0)).scripting.killGraceSeconds == 0s);
        CHECK(ParseAccepted(SetKey({"scripting", "killGraceSeconds"}, 600)).scripting.killGraceSeconds == 600s);
        CHECK(ParseAccepted(SetKey({"scripting", "connectAttempts"}, 0)).scripting.connectAttempts == 0);
        CHECK(ParseAccepted(SetKey({"scripting", "connectAttempts"}, 1)).scripting.connectAttempts == 1);
        CHECK(ParseAccepted(SetKey({"scripting", "connectAttempts"}, 100)).scripting.connectAttempts == 100);
        CHECK(ParseAccepted(SetKey({"scripting", "minRetryDelaySeconds"}, 1)).scripting.minRetryDelaySeconds == 1s);
        CHECK(ParseAccepted(SetKey({"scripting", "maxRetryDelaySeconds"}, 3600)).scripting.maxRetryDelaySeconds == 3600s);
        CHECK(ParseAccepted(SetKey({"scripting", "reloginDelaySeconds"}, 0)).scripting.reloginDelaySeconds == 0s);
        CHECK(ParseAccepted(SetKey({"scripting", "reloginDelaySeconds"}, 3600)).scripting.reloginDelaySeconds == 3600s);
        CHECK(ParseAccepted(SetKey({"scripting", "progressDirectory"}, "logs/progress")).scripting.progressDirectory == "logs/progress");
    }

    SECTION("login RSA values")
    {
        for (const auto* const modulus : {"3233", "0xca1", "0xCA1", "0XcA1"})
        {
            CAPTURE(modulus);
            CHECK(ParseAccepted(SetKey({"login", "rsaModulus"}, modulus)).login.rsaModulus == BigUInt::Parse("3233"));
        }

        for (const auto* const exponent : {"1", "0x10001"})
        {
            CAPTURE(exponent);
            CHECK(ParseAccepted(SetKey({"login", "rsaExponent"}, exponent)).login.rsaExponent == BigUInt::Parse(exponent));
        }
    }

    SECTION("login flags and revision")
    {
        CHECK(ParseAccepted(SetKey({"login", "lowMemory"}, true)).login.lowMemory);
        CHECK_FALSE(ParseAccepted(SetKey({"login", "lowMemory"}, false)).login.lowMemory);
        CHECK(ParseAccepted(SetKey({"login", "revision"}, 289)).login.revision == Revision_e::Rev289);
        CHECK(ParseAccepted(SetKey({"login", "revision"}, 291)).login.revision == Revision_e::Rev291);
        CHECK(ParseAccepted(SetKey({"login", "revision"}, 225)).login.revision == Revision_e::Rev225);
        CHECK(ParseAccepted(SetKey({"login", "revision"}, 274)).login.revision == Revision_e::Rev274);
    }

    SECTION("client")
    {
        CHECK(ParseAccepted(SetKey({"client", "logLevel"}, "verbose")).client.logLevel == LogLevel_e::Verbose);
        CHECK(ParseAccepted(SetKey({"client", "logLevel"}, "info")).client.logLevel == LogLevel_e::Info);
        CHECK(ParseAccepted(SetKey({"client", "logLevel"}, "warning")).client.logLevel == LogLevel_e::Warning);
        CHECK(ParseAccepted(SetKey({"client", "logLevel"}, "error")).client.logLevel == LogLevel_e::Error);

        CHECK(ParseAccepted(SetKey({"client", "cacheDirectory"}, "C:/rs/pack")).client.cacheDirectory == "C:/rs/pack");
    }
}

TEST_CASE("ConfigFile validates the retry backoff range", "[ConfigFile]")
{
    for (const auto seconds : {1, 3600})
    {
        const auto config = ParseAccepted(EditBase([seconds](nlohmann::json& json)
        {
            json["scripting"]["minRetryDelaySeconds"] = seconds;
            json["scripting"]["maxRetryDelaySeconds"] = seconds;
        }));
        CHECK(config.scripting.minRetryDelaySeconds == std::chrono::seconds{seconds});
        CHECK(config.scripting.maxRetryDelaySeconds == std::chrono::seconds{seconds});
    }

    CheckRejected(SetKey({"scripting", "minRetryDelaySeconds"}, 46), "scripting.maxRetryDelaySeconds");
}

TEST_CASE("ConfigFile names the revisions it supports", "[ConfigFile]")
{
    auto capture = LogCapture{};
    CHECK_THROWS_WITH(ConfigFile::Parse(SetKey({"login", "revision"}, 226), *capture.GetLogger()), "login.revision: must be 225, 274, 289 or 291");
}

TEST_CASE("ConfigFile rejects invalid values", "[ConfigFile]")
{
    const auto rejections = std::vector<Rejection_s>{
        {{"server", "transport"}, "WS"},
        {{"server", "transport"}, "wws"},
        {{"server", "transport"}, ""},
        {{"server", "transport"}, 5},
        {{"server", "host"}, ""},
        {{"server", "host"}, "ws://localhost"},
        {{"server", "host"}, "localhost:80"},
        {{"server", "host"}, "local host"},
        {{"server", "host"}, "::1"},
        {{"server", "host"}, "\xC3\xA9"},
        {{"server", "host"}, std::string(254, 'a')},
        {{"server", "host"}, 80},
        {{"server", "port"}, 0},
        {{"server", "port"}, 65536},
        {{"server", "port"}, -1},
        {{"server", "port"}, "80"},
        {{"server", "origin"}, "http://ex\xC3\xA4mple"},
        {{"server", "origin"}, "a\tb"},
        {{"server", "origin"}, true},
        {{"server", "tlsCaFile"}, ""},
        {{"server", "tlsCaFile"}, 5},
        {{"proxy", "host"}, "local host"},
        {{"proxy", "host"}, "\xC3\xA9"},
        {{"proxy", "host"}, "socks5://proxy"},
        {{"proxy", "host"}, std::string(254, 'a')},
        {{"proxy", "host"}, 5},
        {{"proxy", "port"}, 0},
        {{"proxy", "port"}, 65536},
        {{"proxy", "port"}, -1},
        {{"proxy", "port"}, "1080"},
        {{"proxy", "username"}, std::string(256, 'u')},
        {{"proxy", "username"}, "a\tb"},
        {{"proxy", "password"}, SECRET_PASSWORD},
        {{"login", "rsaModulus"}, "0"},
        {{"login", "rsaModulus"}, "1"},
        {{"login", "rsaModulus"}, ""},
        {{"login", "rsaModulus"}, "0xzz"},
        {{"login", "rsaModulus"}, 3233},
        {{"login", "rsaExponent"}, "0"},
        {{"login", "rsaExponent"}, ""},
        {{"login", "rsaExponent"}, 65537},
        {{"login", "lowMemory"}, 0},
        {{"login", "lowMemory"}, 1},
        {{"login", "lowMemory"}, "true"},
        {{"login", "revision"}, 224},
        {{"login", "revision"}, 226},
        {{"login", "revision"}, 273},
        {{"login", "revision"}, 275},
        {{"login", "revision"}, 288},
        {{"login", "revision"}, 290},
        {{"login", "revision"}, "289"},
        {{"login", "revision"}, true},
        {{"client", "logLevel"}, "warn"},
        {{"client", "logLevel"}, "Info"},
        {{"client", "logLevel"}, "debug"},
        {{"client", "logLevel"}, ""},
        {{"client", "logLevel"}, 2},
        {{"client", "cacheDirectory"}, ""},
        {{"client", "cacheDirectory"}, 5},
        {{"scripting", "accountsDirectory"}, ""},
        {{"scripting", "accountsDirectory"}, 5},
        {{"scripting", "scriptsDirectory"}, ""},
        {{"scripting", "callTimeoutMs"}, -1},
        {{"scripting", "callTimeoutMs"}, 1},
        {{"scripting", "callTimeoutMs"}, 9},
        {{"scripting", "callTimeoutMs"}, 60001},
        {{"scripting", "callTimeoutMs"}, "1000"},
        {{"scripting", "pollIntervalMs"}, 0},
        {{"scripting", "pollIntervalMs"}, 1001},
        {{"scripting", "loginIntervalSeconds"}, -1},
        {{"scripting", "loginIntervalSeconds"}, 61},
        {{"scripting", "killGraceSeconds"}, -1},
        {{"scripting", "killGraceSeconds"}, 601},
        {{"scripting", "connectAttempts"}, -1},
        {{"scripting", "connectAttempts"}, 101},
        {{"scripting", "minRetryDelaySeconds"}, 0},
        {{"scripting", "minRetryDelaySeconds"}, -1},
        {{"scripting", "minRetryDelaySeconds"}, 3601},
        {{"scripting", "minRetryDelaySeconds"}, "2"},
        {{"scripting", "maxRetryDelaySeconds"}, 0},
        {{"scripting", "maxRetryDelaySeconds"}, -1},
        {{"scripting", "maxRetryDelaySeconds"}, 3601},
        {{"scripting", "maxRetryDelaySeconds"}, 2},
        {{"scripting", "maxRetryDelaySeconds"}, "30"},
        {{"scripting", "reloginDelaySeconds"}, -1},
        {{"scripting", "reloginDelaySeconds"}, 3601},
        {{"scripting", "progressDirectory"}, ""},
        {{"scripting", "progressDirectory"}, 5},
    };

    for (const auto& rejection : rejections)
    {
        CAPTURE(rejection.key.GetPath(), rejection.value.dump());
        CheckRejected(SetKey(rejection.key, rejection.value), rejection.key.GetPath());
    }

    SECTION("a proxy username needs a password, of 255 characters at most")
    {
        CheckRejected(SetKey({"proxy", "username"}, "user"), "proxy.password");
        CheckRejected(EditBase([](nlohmann::json& json)
        {
            json["proxy"]["username"] = "user";
            json["proxy"]["password"] = std::string(256, 'p');
        }),
                      "proxy.password");
    }

    SECTION("a rejected proxy names neither credential")
    {
        CheckRejected(EditBase([](nlohmann::json& json)
        {
            json["proxy"]["username"] = SECRET_PASSWORD;
            json["proxy"]["password"] = SECRET_PASSWORD;
            json["proxy"]["port"] = 0;
        }),
                      "proxy.port");
        CheckRejected(EditBase([](nlohmann::json& json)
        {
            json["proxy"]["username"] = std::string{SECRET_PASSWORD} + std::string(255, 'u');
            json["proxy"]["password"] = SECRET_PASSWORD;
        }),
                      "proxy.username");
    }
}

TEST_CASE("ConfigFile::Serialize", "[ConfigFile]")
{
    SECTION("the defaults serialize to the sample")
    {
        CHECK(ConfigFile::Serialize(Config_s{}) == SAMPLE_BODY);
    }

    SECTION("a parsed file round-trips")
    {
        const auto serialized = ConfigFile::Serialize(ParseAccepted(EXAMPLE));
        const auto reparsed = ParseAccepted(serialized);
        CheckExampleMembers(reparsed);
        CHECK(ConfigFile::Serialize(reparsed) == serialized);
    }

    SECTION("each type has its written form")
    {
        // clang-format off
        const auto forms = std::vector<WrittenForm_s>{
            {"modulus 0", [](Config_s& config) { config.login.rsaModulus = BigUInt{}; }, "/login/rsaModulus", "0x0"},
            {"modulus 3233", [](Config_s& config) { config.login.rsaModulus = BigUInt::Parse("3233"); }, "/login/rsaModulus", "0xca1"},
            {"no leading zeros", [](Config_s& config) { config.login.rsaModulus = BigUInt::Parse("0x0000ff"); }, "/login/rsaModulus", "0xff"},
            {"no sign padding", [](Config_s& config) { config.login.rsaModulus = BigUInt::Parse("0x80"); }, "/login/rsaModulus", "0x80"},
            {"example modulus", [](Config_s& config) { config.login.rsaModulus = BigUInt::Parse(EXAMPLE_MODULUS); }, "/login/rsaModulus", EXAMPLE_MODULUS},
            {"verbose", [](Config_s& config) { config.client.logLevel = LogLevel_e::Verbose; }, "/client/logLevel", "verbose"},
            {"info", [](Config_s& config) { config.client.logLevel = LogLevel_e::Info; }, "/client/logLevel", "info"},
            {"warning", [](Config_s& config) { config.client.logLevel = LogLevel_e::Warning; }, "/client/logLevel", "warning"},
            {"error", [](Config_s& config) { config.client.logLevel = LogLevel_e::Error; }, "/client/logLevel", "error"},
        };
        // clang-format on

        for (const auto& form : forms)
        {
            CAPTURE(form.description);

            auto config = ParseAccepted(EXAMPLE);
            form.set(config);

            const auto serialized = ConfigFile::Serialize(config);
            CHECK(nlohmann::json::parse(serialized).at(nlohmann::json::json_pointer{form.pointer}) == form.written);

            // A modulus of 0 is a valid written form but breaks Validate, so it reads back through BigUInt directly.
            if (form.pointer == "/login/rsaModulus")
            {
                CHECK(BigUInt::Parse(form.written) == config.login.rsaModulus);
                continue;
            }

            const auto reparsed = ParseAccepted(serialized);
            CHECK(reparsed.client.logLevel == config.client.logLevel);
        }

        auto config = ParseAccepted(EXAMPLE);
        config.scripting.killGraceSeconds = 600s;

        const auto serialized = ConfigFile::Serialize(config);
        CHECK(nlohmann::json::parse(serialized).at("scripting").at("killGraceSeconds") == 600);
        CHECK(ParseAccepted(serialized).scripting.killGraceSeconds == 600s);
    }

    SECTION("hex is read in any case and written in lower case")
    {
        const auto upper = ReplaceAll(std::string{EXAMPLE}, EXAMPLE_MODULUS, ToUpper(EXAMPLE_MODULUS));
        const auto config = ParseAccepted(upper);
        CheckExampleMembers(config);

        const auto serialized = ConfigFile::Serialize(config);
        CHECK_THAT(serialized, Catch::Matchers::ContainsSubstring(std::format("\"{}\"", EXAMPLE_MODULUS)));
    }

    SECTION("the sample works once filled in")
    {
        auto sample = ParseJsonWithComments(SAMPLE_BODY);
        sample["server"]["host"] = "localhost";
        sample["server"]["port"] = 80;
        sample["login"]["rsaModulus"] = "3233";
        sample["login"]["rsaExponent"] = "17";

        const auto config = ParseAccepted(sample.dump());
        CHECK(config.server.host == "localhost");
        CHECK(config.server.port == 80);
        CHECK(config.login.rsaModulus == BigUInt::Parse("3233"));
        CHECK(config.login.rsaExponent == BigUInt::Parse("17"));
        CheckOptionalDefaults(config);
    }
}

TEST_CASE("ConfigFile logs through the default logger when given none", "[ConfigFile]")
{
    auto capture = LogCapture{};
    const auto scope = DefaultLoggerScope{capture.GetLogger()};
    const auto text = EditBase([](nlohmann::json& json)
    {
        json["server"]["transport"] = "wss";
        json["server"]["tlsCaFile"] = "NONE";
    });

    SECTION("Parse")
    {
        static_cast<void>(ConfigFile::Parse(text));
    }

    SECTION("Load")
    {
        const auto folder = TempFolder{"rs2004-config-tests"};
        const auto path = folder.GetPath() / "client.jsonc";
        WriteFile(path, text);
        static_cast<void>(ConfigFile::Load(path));
    }

    const auto entries = capture.GetEntries();
    REQUIRE(entries.size() == 1);
    CHECK(entries[0].level == LogLevel_e::Warning);
    CHECK_THAT(entries[0].message, Catch::Matchers::ContainsSubstring("server.tlsCaFile"));
}

TEST_CASE("ConfigFile::Load", "[ConfigFile]")
{
    const auto folder = TempFolder{"rs2004-config-tests"};
    const auto path = folder.GetPath() / "client.jsonc";
    auto capture = LogCapture{};
    auto& logger = *capture.GetLogger();

    SECTION("loads a file")
    {
        WriteFile(path, EXAMPLE);
        CheckExampleMembers(ConfigFile::Load(path, logger));
    }

    SECTION("loads a file with CRLF line endings and a byte order mark")
    {
        WriteFile(path, std::string{BOM} + ReplaceAll(std::string{EXAMPLE}, "\n", "\r\n"));
        CheckExampleMembers(ConfigFile::Load(path, logger));
    }

    SECTION("puts the file's path in front of the message")
    {
        auto json = ParseJsonWithComments(EXAMPLE);
        json["scripting"]["callTimeoutMs"] = 9;
        WriteFile(path, json.dump());

        CHECK_THROWS_AS(ConfigFile::Load(path, logger), ConfigError);
        CHECK_THROWS_WITH(ConfigFile::Load(path, logger), Catch::Matchers::StartsWith(path.string() + ": ") && Catch::Matchers::ContainsSubstring("scripting.callTimeoutMs"));
    }

    SECTION("a missing file is an error, and nothing is written")
    {
        CHECK_THROWS_AS(ConfigFile::Load(path, logger), ConfigError);
        CHECK_THROWS_WITH(ConfigFile::Load(path, logger), Catch::Matchers::ContainsSubstring(path.string()) && Catch::Matchers::ContainsSubstring("not found"));
        CHECK_FALSE(std::filesystem::exists(path));
    }

    CHECK(capture.GetEntries().empty());
}

TEST_CASE("Server world numbers round trip and reject negative values", "[ConfigFile]")
{
    auto json = ParseJsonWithComments(EXAMPLE);
    CHECK(ConfigFile::Parse(json.dump()).server.world == 0);

    json["server"]["world"] = 1;
    const auto config = ConfigFile::Parse(json.dump());
    CHECK(config.server.world == 1);
    CHECK(ConfigFile::Parse(ConfigFile::Serialize(config)).server.world == 1);

    json["server"]["world"] = -1;
    CHECK_THROWS_WITH(ConfigFile::Parse(json.dump()), Catch::Matchers::ContainsSubstring("server.world"));
}

TEST_CASE("The shipped sample includes every fleet setting with its default", "[ConfigFile]")
{
    const auto text = FileUtils::ReadText(std::filesystem::path{RS2004_SOURCE_DIR} / "client.jsonc.sample");
    REQUIRE(text.has_value());
    const auto sample = ParseJsonWithComments(*text);
    const auto defaults = nlohmann::json::parse(ConfigFile::Serialize(Config_s{}));
    for (const auto key : {"fleetDatabasePath", "accountDataLogEnabled", "experienceLogEnabled", "bankLogEnabled",
                           "inventoryLogEnabled", "equipmentLogEnabled", "experienceIntervalMinutes",
                           "inventoryIntervalSeconds", "accountDataIntervalSeconds", "fleetRetention"})
    {
        CAPTURE(key);
        REQUIRE(sample.at("scripting").contains(key));
        CHECK(sample.at("scripting").at(key) == defaults.at("scripting").at(key));
    }
}

TEST_CASE("Account data settings round trip and validate intervals", "[ConfigFile]")
{
    const auto defaults = ConfigFile::Parse(EXAMPLE);
    CHECK(defaults.scripting.fleetDatabasePath == "data/fleet.sqlite");
    CHECK(defaults.scripting.accountDataLogEnabled);
    CHECK(defaults.scripting.accountDataIntervalSeconds == 5s);
    for (const auto interval : {0, 86400})
    {
        auto json = ParseJsonWithComments(EXAMPLE);
        json["scripting"]["accountDataLogEnabled"] = false;
        json["scripting"]["accountDataIntervalSeconds"] = interval;
        const auto config = ConfigFile::Parse(json.dump());
        const auto roundTrip = ConfigFile::Parse(ConfigFile::Serialize(config));
        CHECK_FALSE(roundTrip.scripting.accountDataLogEnabled);
        CHECK(roundTrip.scripting.accountDataIntervalSeconds.count() == interval);
    }

    for (const auto interval : {-1, 86401})
    {
        auto json = ParseJsonWithComments(EXAMPLE);
        json["scripting"]["accountDataIntervalSeconds"] = interval;
        CHECK_THROWS_WITH(ConfigFile::Parse(json.dump()), Catch::Matchers::ContainsSubstring("scripting.accountDataIntervalSeconds"));
    }
}

TEST_CASE("Experience logging requires a positive sample interval independently of its enable flag", "[ConfigFile]")
{
    auto json = ParseJsonWithComments(EXAMPLE);
    json["scripting"].erase("experienceIntervalMinutes");
    CHECK(ConfigFile::Parse(json.dump()).scripting.experienceIntervalMinutes == 1min);

    for (const auto enabled : {false, true})
    {
        json["scripting"]["experienceLogEnabled"] = enabled;

        for (const auto interval : {1, 1440})
        {
            CAPTURE(enabled, interval);
            json["scripting"]["experienceIntervalMinutes"] = interval;

            const auto config = ConfigFile::Parse(json.dump());
            const auto roundTrip = ConfigFile::Parse(ConfigFile::Serialize(config));
            CHECK(roundTrip.scripting.experienceLogEnabled == enabled);
            CHECK(roundTrip.scripting.experienceIntervalMinutes.count() == interval);
        }

        for (const auto interval : {-1, 0, 1441})
        {
            CAPTURE(enabled, interval);
            json["scripting"]["experienceIntervalMinutes"] = interval;
            CHECK_THROWS_WITH(ConfigFile::Parse(json.dump()), Catch::Matchers::ContainsSubstring("scripting.experienceIntervalMinutes") && Catch::Matchers::ContainsSubstring("must be from 1 to 1440"));
        }
    }
}

TEST_CASE("Fleet retention settings round trip and validate pruning limits", "[ConfigFile]")
{
    const auto defaults = ConfigFile::Parse(EXAMPLE);
    CHECK(defaults.scripting.fleetRetention.accountData.maxRecords == 10000);
    CHECK(defaults.scripting.fleetRetention.accountData.pruneRecords == 1000);
    CHECK(defaults.scripting.fleetRetention.experience.maxRecords == 10000);
    CHECK(defaults.scripting.fleetRetention.bank.maxRecords == 1000);
    CHECK(defaults.scripting.fleetRetention.inventory.maxRecords == 5000);
    CHECK(defaults.scripting.fleetRetention.equipment.maxRecords == 1000);

    auto json = ParseJsonWithComments(EXAMPLE);
    json["scripting"]["fleetRetention"]["bank"]["maxRecords"] = 250;
    json["scripting"]["fleetRetention"]["bank"]["pruneRecords"] = 25;
    json["scripting"]["fleetRetention"]["inventory"]["maxRecords"] = 0;
    json["scripting"]["fleetRetention"]["inventory"]["pruneRecords"] = 0;
    const auto configured = ConfigFile::Parse(json.dump());
    const auto roundTrip = ConfigFile::Parse(ConfigFile::Serialize(configured));
    CHECK(roundTrip.scripting.fleetRetention.bank.maxRecords == 250);
    CHECK(roundTrip.scripting.fleetRetention.bank.pruneRecords == 25);
    CHECK(roundTrip.scripting.fleetRetention.inventory.maxRecords == 0);
    CHECK(roundTrip.scripting.fleetRetention.inventory.pruneRecords == 0);

    for (const auto [maxRecords, pruneRecords] : {std::pair{0, 1}, std::pair{10, 0}, std::pair{10, 10}, std::pair{-1, 1}, std::pair{10, -1}})
    {
        json = ParseJsonWithComments(EXAMPLE);
        json["scripting"]["fleetRetention"]["bank"]["maxRecords"] = maxRecords;
        json["scripting"]["fleetRetention"]["bank"]["pruneRecords"] = pruneRecords;
        CHECK_THROWS_WITH(ConfigFile::Parse(json.dump()), Catch::Matchers::ContainsSubstring("scripting.fleetRetention.bank"));
    }
}

TEST_CASE("Legacy fleet directory settings are ignored", "[ConfigFile]")
{
    for (const auto key : {"accountDataDirectory", "experienceDirectory", "bankLogDirectory", "inventoryDirectory", "equipmentDirectory"})
    {
        const auto text = EditBase([&](nlohmann::json& json)
        {
            json["scripting"][key] = "old-folder";
        });
        CHECK_NOTHROW(ConfigFile::Parse(text));
    }

    auto json = ParseJsonWithComments(EXAMPLE);
    json["scripting"]["fleetDatabasePath"] = "";
    CHECK(ConfigFile::Parse(json.dump()).scripting.fleetDatabasePath.empty());
}

TEST_CASE("HTTP settings trim hosts and round trip with strict numeric bounds", "[Http][Config][ConfigFile]")
{
    using Json = nlohmann::json;

    CHECK(ConfigJson::ParseConfig("{}").http.host.empty());
    CHECK(ConfigJson::ParseConfig(R"({"http":{"host":" \t "}})").http.host.empty());

    const auto config = ConfigJson::ParseConfig(R"({"http":{"host":" ::1 ","port":12345,"requestTimeoutMs":100,"maxPendingRequests":1,"maxRequestBodyBytes":1,"maxOutputBytes":1}})");
    const auto copy = ConfigJson::ParseConfig(ConfigJson::SerializeConfig(config));
    CHECK(copy.http.host == "::1");
    CHECK(copy.http.port == 12345);
    CHECK(copy.http.requestTimeoutMs == 100ms);

    const auto expectedRanges = std::array{
        std::tuple{"port", 1, 65535},
        std::tuple{"requestTimeoutMs", 100, 120000},
        std::tuple{"maxPendingRequests", 1, 1024},
        std::tuple{"maxRequestBodyBytes", 1, 1048576},
        std::tuple{"maxOutputBytes", 1, 16777216},
    };
    for (const auto& [key, low, high] : expectedRanges)
    {
        INFO(key);

        for (const auto value : {low, high})
        {
            CHECK_NOTHROW(ConfigJson::ParseConfig(Json{{"http", {{key, value}}}}.dump()));
        }

        for (const auto& value : std::vector<Json>{-1, low - 1, high + 1, 18446744073709551615ull, 1.5, "42", true, nullptr})
        {
            INFO(value.dump());
            CHECK_THROWS_AS(ConfigJson::ParseConfig(Json{{"http", {{key, value}}}}.dump()), ConfigError);
        }
    }

    const auto baseConfig = ConfigFile::Parse(EXAMPLE);
    for (const auto host : {"127.0.0.1", "::1", "localhost", ""})
    {
        auto valid = baseConfig;
        valid.http.host = host;
        CHECK_NOTHROW(ConfigValidator::Validate(valid));
    }

    for (const auto host : {"http://localhost", "127.0.0.1:8080", "example.com", "localhost/path", "*", "[::1]:8080", "[::1]"})
    {
        INFO(host);

        auto invalid = baseConfig;
        invalid.http.host = host;
        CHECK_THROWS_AS(ConfigValidator::Validate(invalid), ConfigError);
    }
}

TEST_CASE("Server CRC endpoint ports round trip and validate", "[ConfigFile][CacheCrcs]")
{
    auto json = ParseJsonWithComments(EXAMPLE);
    CHECK(ConfigFile::Parse(json.dump()).server.crcPort == 0);

    for (const auto port : {0, 80, 8888, 65535})
    {
        json["server"]["crcPort"] = port;

        const auto config = ConfigFile::Parse(json.dump());
        CHECK(config.server.crcPort == port);
        CHECK(ConfigFile::Parse(ConfigFile::Serialize(config)).server.crcPort == port);
    }

    for (const auto port : {-1, 65536})
    {
        json["server"]["crcPort"] = port;
        CHECK_THROWS_WITH(ConfigFile::Parse(json.dump()), Catch::Matchers::ContainsSubstring("server.crcPort"));
    }
}

TEST_CASE("Server CRC endpoint paths default and round trip", "[ConfigFile][CacheCrcs]")
{
    auto json = ParseJsonWithComments(EXAMPLE);
    CHECK(ConfigFile::Parse(json.dump()).server.crcEndpoint == "/crc");

    for (const auto endpoint : {"/crc", "/custom/cache-crcs"})
    {
        json["server"]["crcEndpoint"] = endpoint;

        const auto config = ConfigFile::Parse(json.dump());
        CHECK(config.server.crcEndpoint == endpoint);
        CHECK(ConfigFile::Parse(ConfigFile::Serialize(config)).server.crcEndpoint == endpoint);
    }

    for (const auto endpoint : {"", "crc", "//example.com/crc", "https://example.com/crc", "/crc?x=", "/crc#fragment", "/crc path", "/crc\r\n"})
    {
        json["server"]["crcEndpoint"] = endpoint;
        CHECK_THROWS_WITH(ConfigFile::Parse(json.dump()), Catch::Matchers::ContainsSubstring("server.crcEndpoint"));
    }
}
