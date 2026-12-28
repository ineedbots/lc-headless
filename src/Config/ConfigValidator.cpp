#include "pch.hpp"
#include "ConfigValidator.hpp"

#include "../Console/Logger.hpp"
#include "../Utils/BigUInt.hpp"
#include "../Utils/StringUtils.hpp"
#include "Type/AccountConfig_s.hpp"
#include "Type/Config_s.hpp"
#include "Error/ConfigError.hpp"
#include "Type/HttpSettings_s.hpp"
#include "Type/ProxySettings_s.hpp"
#include "Type/Revision_e.hpp"
#include "Type/ServerSettings_s.hpp"
#include "Type/Transport_e.hpp"
#include <boost/asio/ip/address.hpp>

namespace
{
    constexpr auto MAX_USERNAME_LENGTH = std::size_t{12};
    constexpr auto MAX_PASSWORD_LENGTH = std::size_t{20};
    constexpr auto MAX_IDLE_SECONDS = std::chrono::seconds{24 * 60 * 60};
    constexpr auto MIN_CALL_TIMEOUT = 10ms;
    constexpr auto MAX_CALL_TIMEOUT = 60000ms;
    constexpr auto MIN_POLL_INTERVAL = 1ms;
    constexpr auto MAX_POLL_INTERVAL = 1000ms;
    constexpr auto MAX_LOGIN_INTERVAL = 60s;
    constexpr auto MAX_KILL_GRACE = 600s;
    constexpr auto MAX_RELOGIN_DELAY = 3600s;
    constexpr auto MAX_RETRY_DELAY = 3600s;
    constexpr auto MAX_PROGRESS_REPORT_INTERVAL = std::chrono::minutes{24 * 60};
    constexpr auto MAX_EXPERIENCE_INTERVAL = std::chrono::minutes{24 * 60};
    constexpr auto MAX_INVENTORY_INTERVAL = std::chrono::seconds{24 * 60 * 60};
    constexpr auto MAX_STALL_MINUTES = std::chrono::minutes{24 * 60};
    constexpr auto MAX_RUN_ENERGY = 100;
    constexpr auto NO_TLS_VERIFICATION = "NONE"sv;
    constexpr auto MAX_HOST_LENGTH = std::size_t{253};
    constexpr auto MAX_PORT = 65535;
    // RFC 1929's limit on the proxy's username and password.
    constexpr auto MAX_PROXY_CREDENTIAL_LENGTH = std::size_t{255};

    void Check(bool valid, std::string_view path, std::string_view rule)
    {
        if (valid)
        {
            return;
        }

        throw ConfigError{std::format("{}: {}", path, rule)};
    }

    void CheckHttpRange(s64 value, std::string_view path, const std::pair<s64, s64>& range)
    {
        const auto [low, high] = range;
        Check(value >= low && value <= high, path, std::format("must be from {} to {}", low, high));
    }

    bool IsCredential(std::string_view text, std::size_t maxLength)
    {
        return !text.empty() && text.size() <= maxLength && StringUtils::IsPrintableAscii(text);
    }

    // A host name or an IPv4 address: no scheme, port, path, space or IPv6 literal gets through.
    bool IsHost(std::string_view text)
    {
        const auto isHostCharacter = [](char c)
        {
            return std::isalnum(static_cast<unsigned char>(c)) != 0 || c == '-' || c == '.';
        };

        return !text.empty() && text.size() <= MAX_HOST_LENGTH && std::ranges::all_of(text, isHostCharacter);
    }

    bool IsSupported(Revision_e revision)
    {
        const auto& revisions = LoginSettings_s::SUPPORTED_REVISIONS;
        return std::ranges::find(revisions, revision) != revisions.end();
    }

    // "must be 225, 274, 289 or 291", from the supported list.
    std::string DescribeSupportedRevisions()
    {
        const auto& revisions = LoginSettings_s::SUPPORTED_REVISIONS;
        auto text = "must be "s;
        for (auto i = std::size_t{0}; i < revisions.size(); ++i)
        {
            if (i > 0)
            {
                text += i + 1 == revisions.size() ? " or " : ", ";
            }

            text += std::to_string(static_cast<u16>(revisions[i]));
        }

        return text;
    }

    void ValidateServer(const ServerSettings_s& server)
    {
        Check(IsHost(server.host), "server.host", std::format("must be a host name or IPv4 address of 1 to {} letters, digits, '-' and '.'", MAX_HOST_LENGTH));
        Check(server.port >= 1 && server.port <= MAX_PORT, "server.port", std::format("must be from 1 to {}", MAX_PORT));
        Check(server.crcPort >= 0 && server.crcPort <= MAX_PORT, "server.crcPort", std::format("must be from 0 to {}", MAX_PORT));
        Check(server.crcEndpoint.starts_with("/") && !server.crcEndpoint.starts_with("//") && StringUtils::IsPrintableAscii(server.crcEndpoint) && server.crcEndpoint.find_first_of(" ?#") == std::string::npos, "server.crcEndpoint", "must be an absolute endpoint path without spaces, query or fragment");
        Check(server.world >= 0, "server.world", "must be zero (unknown) or a positive world number");
        Check(server.origin.empty() || StringUtils::IsPrintableAscii(server.origin), "server.origin", "must be empty or printable ASCII");
        Check(!server.tlsCaFile.empty(), "server.tlsCaFile", "must be a PEM file path, SYSTEM or NONE");
    }

    // The rules never quote the credentials, which are secrets.
    void ValidateProxy(const ProxySettings_s& proxy)
    {
        Check(proxy.host.empty() || IsHost(proxy.host), "proxy.host", std::format("must be empty (no proxy), or a host name or IPv4 address of 1 to {} letters, digits, '-' and '.'", MAX_HOST_LENGTH));
        Check(proxy.port >= 1 && proxy.port <= MAX_PORT, "proxy.port", std::format("must be from 1 to {}", MAX_PORT));
        Check(proxy.username.empty() || IsCredential(proxy.username, MAX_PROXY_CREDENTIAL_LENGTH), "proxy.username", std::format("must be empty (no authentication) or 1 to {} printable ASCII characters", MAX_PROXY_CREDENTIAL_LENGTH));
        if (proxy.username.empty())
        {
            Check(proxy.password.empty(), "proxy.password", "must be empty when proxy.username is");
        }
        else
        {
            Check(IsCredential(proxy.password, MAX_PROXY_CREDENTIAL_LENGTH), "proxy.password", std::format("must be 1 to {} printable ASCII characters when proxy.username is set", MAX_PROXY_CREDENTIAL_LENGTH));
        }
    }
}

void ConfigValidator::Validate(const Config_s& config)
{
    const auto& http = config.http;
    auto addressError = boost::system::error_code{};
    if (!http.host.empty() && http.host != "localhost")
    {
        const auto address = boost::asio::ip::make_address(http.host, addressError);
        const auto embeddedPort = !addressError && address.is_v4() && http.host.find(':') != std::string::npos;
        const auto invalidSyntax = http.host.find_first_of("[]/\\ \t\r\n") != std::string::npos || http.host.find('\0') != std::string::npos;
        Check(!addressError && !embeddedPort && !invalidSyntax, "http.host", "must be an IPv4/IPv6 address, localhost or empty");
    }

    CheckHttpRange(http.port, "http.port", HttpSettings_s::PORT_RANGE);
    CheckHttpRange(http.requestTimeoutMs.count(), "http.requestTimeoutMs", HttpSettings_s::REQUEST_TIMEOUT_MS_RANGE);
    CheckHttpRange(http.maxPendingRequests, "http.maxPendingRequests", HttpSettings_s::PENDING_REQUESTS_RANGE);
    CheckHttpRange(http.maxRequestBodyBytes, "http.maxRequestBodyBytes", HttpSettings_s::REQUEST_BODY_BYTES_RANGE);
    CheckHttpRange(http.maxOutputBytes, "http.maxOutputBytes", HttpSettings_s::OUTPUT_BYTES_RANGE);
    ValidateServer(config.server);
    ValidateProxy(config.proxy);

    const auto& login = config.login;
    const auto one = BigUInt::Parse("1");
    Check(login.rsaModulus > one, "login.rsaModulus", "must be greater than 1");
    Check(login.rsaExponent > BigUInt{}, "login.rsaExponent", "must be greater than 0");
    Check(IsSupported(login.revision), "login.revision", DescribeSupportedRevisions());

    const auto& client = config.client;
    Check(!client.cacheDirectory.empty(), "client.cacheDirectory", "must not be empty");
    Check(!client.navDirectory.empty(), "client.navDirectory", "must not be empty");

    const auto& scripting = config.scripting;
    Check(!scripting.accountsDirectory.empty(), "scripting.accountsDirectory", "must be a folder path");
    Check(!scripting.scriptsDirectory.empty(), "scripting.scriptsDirectory", "must be a folder path");
    Check(scripting.callTimeoutMs == 0ms || (scripting.callTimeoutMs >= MIN_CALL_TIMEOUT && scripting.callTimeoutMs <= MAX_CALL_TIMEOUT), "scripting.callTimeoutMs", std::format("must be 0 (disabled) or from {} to {}", MIN_CALL_TIMEOUT.count(), MAX_CALL_TIMEOUT.count()));
    Check(scripting.pollIntervalMs >= MIN_POLL_INTERVAL && scripting.pollIntervalMs <= MAX_POLL_INTERVAL, "scripting.pollIntervalMs", std::format("must be from {} to {}", MIN_POLL_INTERVAL.count(), MAX_POLL_INTERVAL.count()));
    Check(scripting.loginIntervalSeconds >= 0s && scripting.loginIntervalSeconds <= MAX_LOGIN_INTERVAL, "scripting.loginIntervalSeconds", std::format("must be from 0 to {}", MAX_LOGIN_INTERVAL.count()));
    Check(scripting.killGraceSeconds >= 0s && scripting.killGraceSeconds <= MAX_KILL_GRACE, "scripting.killGraceSeconds", std::format("must be from 0 to {}", MAX_KILL_GRACE.count()));
    Check(scripting.connectAttempts >= 0 && scripting.connectAttempts <= ScriptingSettings_s::MAX_CONNECT_ATTEMPTS, "scripting.connectAttempts", std::format("must be from 0 to {}", ScriptingSettings_s::MAX_CONNECT_ATTEMPTS));
    Check(scripting.minRetryDelaySeconds >= 1s && scripting.minRetryDelaySeconds <= MAX_RETRY_DELAY, "scripting.minRetryDelaySeconds", std::format("must be from 1 to {}", MAX_RETRY_DELAY.count()));
    Check(scripting.maxRetryDelaySeconds >= 1s && scripting.maxRetryDelaySeconds <= MAX_RETRY_DELAY, "scripting.maxRetryDelaySeconds", std::format("must be from 1 to {}", MAX_RETRY_DELAY.count()));
    Check(scripting.maxRetryDelaySeconds >= scripting.minRetryDelaySeconds, "scripting.maxRetryDelaySeconds", "must be at least scripting.minRetryDelaySeconds");
    Check(scripting.reloginDelaySeconds >= 0s && scripting.reloginDelaySeconds <= MAX_RELOGIN_DELAY, "scripting.reloginDelaySeconds", std::format("must be from 0 to {}", MAX_RELOGIN_DELAY.count()));
    Check(!scripting.progressDirectory.empty(), "scripting.progressDirectory", "must be a folder path");
    Check(scripting.inventoryIntervalSeconds >= std::chrono::seconds{0} && scripting.inventoryIntervalSeconds <= MAX_INVENTORY_INTERVAL, "scripting.inventoryIntervalSeconds",
          std::format("must be from 0 (every change) to {}", MAX_INVENTORY_INTERVAL.count()));
    Check(scripting.accountDataIntervalSeconds >= 0s && scripting.accountDataIntervalSeconds <= MAX_INVENTORY_INTERVAL, "scripting.accountDataIntervalSeconds",
          std::format("must be from 0 (every change) to {}", MAX_INVENTORY_INTERVAL.count()));
    Check(scripting.experienceIntervalMinutes >= 1min && scripting.experienceIntervalMinutes <= MAX_EXPERIENCE_INTERVAL, "scripting.experienceIntervalMinutes",
          std::format("must be from 1 to {}", MAX_EXPERIENCE_INTERVAL.count()));

    const auto validateRetention = [](const FleetRecordRetention_s& retention, std::string_view path)
    {
        const auto valid = retention.maxRecords >= 0 && retention.pruneRecords >= 0 &&
            ((retention.maxRecords == 0 && retention.pruneRecords == 0) ||
             (retention.maxRecords > 0 && retention.pruneRecords > 0 && retention.pruneRecords < retention.maxRecords));
        Check(valid, path, "maxRecords and pruneRecords must both be zero to disable pruning, or pruneRecords must be less than a positive maxRecords");
    };
    validateRetention(scripting.fleetRetention.accountData, "scripting.fleetRetention.accountData");
    validateRetention(scripting.fleetRetention.experience, "scripting.fleetRetention.experience");
    validateRetention(scripting.fleetRetention.bank, "scripting.fleetRetention.bank");
    validateRetention(scripting.fleetRetention.inventory, "scripting.fleetRetention.inventory");
    validateRetention(scripting.fleetRetention.equipment, "scripting.fleetRetention.equipment");
}

void ConfigValidator::ValidateAccount(const AccountConfig_s& account)
{
    const auto& credentials = account.credentials;
    Check(IsCredential(credentials.username, MAX_USERNAME_LENGTH), "username", std::format("must be 1 to {} printable ASCII characters", MAX_USERNAME_LENGTH));
    Check(IsCredential(credentials.password, MAX_PASSWORD_LENGTH), "password", std::format("must be 1 to {} printable ASCII characters", MAX_PASSWORD_LENGTH));
    Check(account.idleSeconds >= 0s && account.idleSeconds <= MAX_IDLE_SECONDS, "idleSeconds", std::format("must be from 0 (idle until interrupted) to {}", MAX_IDLE_SECONDS.count()));
    Check(account.stallMinutes >= std::chrono::minutes{0} && account.stallMinutes <= MAX_STALL_MINUTES, "stallMinutes", std::format("must be from 0 to {}", MAX_STALL_MINUTES.count()));
    Check(account.runEnergyMin >= 0 && account.runEnergyMin <= MAX_RUN_ENERGY, "runEnergyMin", std::format("must be from 0 to {}", MAX_RUN_ENERGY));

    if (account.server)
    {
        ValidateServer(*account.server);
    }

    if (account.proxy)
    {
        ValidateProxy(*account.proxy);
    }

    if (account.script)
    {
        const auto& script = *account.script;
        Check(!script.file.empty(), "script.file", "must name a script file in the scripts directory");
        Check(script.progressReportMinutes >= std::chrono::minutes{0} && script.progressReportMinutes <= MAX_PROGRESS_REPORT_INTERVAL, "script.progressReportMinutes",
              std::format("must be from 0 (no reports) to {}", MAX_PROGRESS_REPORT_INTERVAL.count()));
    }
}

void ConfigValidator::Warn(const Config_s& config, Logger& logger)
{
    if (config.server.transport != Transport_e::Wss || config.server.tlsCaFile != NO_TLS_VERIFICATION)
    {
        return;
    }

    logger.Warning("Config disables TLS certificate verification (server.tlsCaFile is NONE)");
}
