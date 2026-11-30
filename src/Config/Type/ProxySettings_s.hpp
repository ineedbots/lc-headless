#pragma once

#include <nlohmann/json.hpp>

// A SOCKS5 proxy. An empty host connects directly.
struct ProxySettings_s
{
    std::string host;
    // An s32, not a u16, so 70000 fails validation instead of wrapping to a valid port.
    s32 port = 1080;
    // Empty for no authentication. Neither is ever logged or put in an error message.
    std::string username;
    std::string password;
};

template <typename TJson>
    requires nlohmann::detail::is_basic_json<TJson>::value
void to_json(TJson& value, const ProxySettings_s& settings)
{
    value["host"] = settings.host;
    value["port"] = settings.port;
    value["username"] = settings.username;
    value["password"] = settings.password;
}

template <typename TJson>
    requires nlohmann::detail::is_basic_json<TJson>::value
void from_json(const TJson& value, ProxySettings_s& settings)
{
    const auto defaults = ProxySettings_s{};
    settings.host = value.value("host", defaults.host);
    settings.port = value.value("port", defaults.port);
    settings.username = value.value("username", defaults.username);
    settings.password = value.value("password", defaults.password);
}
