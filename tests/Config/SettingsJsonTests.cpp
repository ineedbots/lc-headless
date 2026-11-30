#include "pch.hpp"

#include "Config/Type/AccountConfig_s.hpp"
#include "Config/Type/ProxySettings_s.hpp"

#include <catch2/catch_template_test_macros.hpp>
#include <catch2/catch_test_macros.hpp>
#include <nlohmann/json.hpp>

TEMPLATE_TEST_CASE("Credential and proxy serializers preserve defaults and JSON object types", "[Config][SettingsJson]", nlohmann::json, nlohmann::ordered_json)
{
    const auto credentialsJson = TestType{{"username", "probe"}, {"password", "synthetic"}, {"unknown", true}};
    const auto credentials = credentialsJson.template get<AccountSettings_s>();
    CHECK(credentials.username == "probe");
    CHECK(credentials.password == "synthetic");

    const TestType writtenCredentials = credentials;
    CHECK(writtenCredentials == TestType{{"username", "probe"}, {"password", "synthetic"}});

    auto reusedCredentials = credentials;
    TestType{{"username", "replacement"}}.get_to(reusedCredentials);
    CHECK(reusedCredentials.username == "replacement");
    CHECK(reusedCredentials.password.empty());
    TestType::object().get_to(reusedCredentials);
    CHECK(reusedCredentials.username.empty());
    CHECK(reusedCredentials.password.empty());

    const auto proxyJson = TestType{{"host", "localhost"}, {"port", 9050}, {"username", "proxy"}, {"password", "synthetic"}, {"unknown", true}};
    const auto proxy = proxyJson.template get<ProxySettings_s>();
    CHECK(proxy.host == "localhost");
    CHECK(proxy.port == 9050);
    CHECK(proxy.username == "proxy");
    CHECK(proxy.password == "synthetic");

    const TestType writtenProxy = proxy;
    CHECK(writtenProxy == TestType{{"host", "localhost"}, {"port", 9050}, {"username", "proxy"}, {"password", "synthetic"}});

    auto reusedProxy = proxy;
    TestType{{"host", "replacement"}}.get_to(reusedProxy);
    CHECK(reusedProxy.host == "replacement");
    CHECK(reusedProxy.port == 1080);
    CHECK(reusedProxy.username.empty());
    CHECK(reusedProxy.password.empty());
    TestType::object().get_to(reusedProxy);
    CHECK(reusedProxy.host.empty());
    CHECK(reusedProxy.port == 1080);

    for (const auto key : {"username", "password"})
    {
        auto invalid = credentialsJson;
        invalid[key] = nullptr;
        CHECK_THROWS_AS(invalid.template get<AccountSettings_s>(), nlohmann::json::type_error);
        invalid[key] = 42;
        CHECK_THROWS_AS(invalid.template get<AccountSettings_s>(), nlohmann::json::type_error);
    }

    for (const auto key : {"host", "port", "username", "password"})
    {
        auto invalid = proxyJson;
        invalid[key] = nullptr;
        CHECK_THROWS_AS(invalid.template get<ProxySettings_s>(), nlohmann::json::type_error);
        invalid[key] = TestType::array();
        CHECK_THROWS_AS(invalid.template get<ProxySettings_s>(), nlohmann::json::type_error);
    }
}
