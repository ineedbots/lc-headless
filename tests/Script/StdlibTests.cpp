#include "pch.hpp"
#include "../Support/Game/FakeGameServer.hpp"
#include "../Support/LogCapture.hpp"
#include "../Support/Script/Rs2b0tSpecs.hpp"
#include "../Support/Script/ScriptCoverage.hpp"
#include "../Support/Script/ScriptTestRuntime.hpp"

#include "Cache/Type/GameCache_s.hpp"
#include "Config/Type/Config_s.hpp"
#include "Game/GameActions.hpp"
#include "Game/GameClient.hpp"
#include "Game/Map/WorldMap.hpp"
#include "Game/Protocol/WordPack.hpp"
#include "Game/State/Type/GameState_s.hpp"
#include "Script/Bindings/ScriptBindings.hpp"
#include "Script/Convert/PyValue.hpp"
#include "Script/Error/ScriptError.hpp"
#include "Script/ScriptContext.hpp"
#include "Script/ScriptVm.hpp"
#include "Script/Stdlib.hpp"
#include "Utils/StringUtils.hpp"

#include <catch2/catch_test_macros.hpp>
#include <catch2/catch_test_case_info.hpp>
#include <catch2/interfaces/catch_interfaces_registry_hub.hpp>
#include <catch2/interfaces/catch_interfaces_testcase.hpp>

#include <pocketpy.h>

namespace
{
    const auto TEST_FOLDER = std::filesystem::path{RS2004_SOURCE_DIR} / "tests" / "Stdlib";
    const auto SCRIPTS_FOLDER = std::filesystem::path{RS2004_SOURCE_DIR} / "scripts";

    bool CollectTestName(py_Name name, py_Ref value, void* context) noexcept
    {
        const auto text = py_name2sv(name);
        const auto view = std::string_view{text.data, static_cast<std::size_t>(text.size)};
        if (view.starts_with("test_") && py_callable(value))
        {
            static_cast<std::vector<std::string>*>(context)->emplace_back(view);
        }

        return true;
    }

    // A VM with the API bound over an empty, unplaced state, in which a test module runs. Tests are the
    // module's test_* functions, each a function of plain asserts, since pocketpy has no unittest.
    class StdlibFixture
    {
    public:
        explicit StdlibFixture(const std::filesystem::path& scripts = TEST_FOLDER, std::chrono::milliseconds callTimeout = 1000ms)
            : cache{std::make_shared<const GameCache_s>()}
            , map{cache}
            , client{std::make_shared<const Config_s>(), cache, FakeGameServer::MakeAccount(), capture.GetLogger()}
            , actions{client}
            , api{state, map, actions}
            // Trace callbacks add work to long-running Python tests. Deadline-specific VM tests
            // use ScriptVm directly and keep their original watchdog limits.
            , vm{ScriptTestRuntime::Get(),
                 {.scriptsDirectory = scripts, .callTimeout = ScriptCoverage::AdjustTimeout(callTimeout)},
                 capture.GetLogger()}
        {
            ScriptBindings::Bind(vm, api);
            ScriptBindings::SetSettings(vm, "{}");
        }

        ~StdlibFixture()
        {
            ScriptBindings::Unbind(vm);
        }

        StdlibFixture(const StdlibFixture&) = delete;
        StdlibFixture& operator=(const StdlibFixture&) = delete;

        [[nodiscard]] std::vector<std::string> GetTests()
        {
            auto names = std::vector<std::string>{};
            py_applydict(vm.GetMain(), CollectTestName, &names);
            std::ranges::sort(names);
            return names;
        }

        LogCapture capture;
        std::shared_ptr<const GameCache_s> cache;
        GameState_s state;
        WorldMap map;
        GameClient client;
        GameActions actions;
        ScriptContext api;
        ScriptVm vm;
    };
}

TEST_CASE("The standard library is embedded", "[Stdlib]")
{
    CHECK(Stdlib::Find("rs2004/bot.py").has_value());
    CHECK(Stdlib::Find("rs2004\\bot.py").has_value());
    CHECK_FALSE(Stdlib::Find("rs2004/missing.py").has_value());
}

namespace
{
    void RunPlainSpec(const std::filesystem::path& file, std::chrono::milliseconds timeout = 1000ms)
    {
        auto fixture = StdlibFixture{TEST_FOLDER, timeout};
        REQUIRE_NOTHROW(fixture.vm.RunFile(file));

        const auto tests = fixture.GetTests();
        REQUIRE_FALSE(tests.empty());

        for (const auto& test : tests)
        {
            CAPTURE(test);
            CHECK_NOTHROW(fixture.vm.Call(test));
        }
    }

    void RunPortedSpec(const std::filesystem::path& file, std::chrono::milliseconds timeout, std::optional<std::string_view> selectedSpec = std::nullopt)
    {
        // Each file gets a fresh VM. The watchdog still bounds the whole run_specs call.
        auto fixture = StdlibFixture{SCRIPTS_FOLDER, timeout};
        DYNAMIC_SECTION(file.filename().string())
        {
            Rs2b0tSpecs::Run(fixture.vm, TEST_FOLDER / file, selectedSpec);
        }
    }

    constexpr std::pair<std::string_view, std::string_view> GROUPED_SPECS[] = {
#define PORTED_SPEC_CASE(file, name) {file, name},
#include "../Support/Script/PortedSpecCases.inc"
#undef PORTED_SPEC_CASE
    };
}

#include "StdlibSpecs.inc"

#define PORTED_SPEC_CASE(file, name)                                  \
    TEST_CASE("Python spec: " file ": " name, "[Stdlib][PortedSpec]") \
    {                                                                 \
        RunPortedSpec(file, 60s, name);                               \
    }
#include "../Support/Script/PortedSpecCases.inc"
#undef PORTED_SPEC_CASE

TEST_CASE("Every Python spec has exactly one primary registered case", "[Stdlib][SpecInventory]")
{
    auto expected = std::vector<std::string>{};
    for (const auto& folder : {TEST_FOLDER, Rs2b0tSpecs::GetFolder(), Rs2b0tSpecs::GetFolder() / "quests", Rs2b0tSpecs::GetFolder() / "slow"})
    {
        for (const auto& file : Rs2b0tSpecs::GetFiles(folder))
        {
            const auto relative = file.lexically_relative(TEST_FOLDER).generic_string();
            if (std::ranges::none_of(GROUPED_SPECS, [&relative](const auto& group)
            {
                return group.first == relative;
            }))
            {
                expected.push_back("Python spec: " + relative);
            }
        }
    }

    auto groupedFiles = std::map<std::string, std::vector<std::string>>{};
    for (const auto& [file, name] : GROUPED_SPECS)
    {
        groupedFiles[std::string{file}].emplace_back(name);
        expected.push_back("Python spec: " + std::string{file} + ": " + std::string{name});
    }

    for (auto& [file, names] : groupedFiles)
    {
        CAPTURE(file);

        auto fixture = StdlibFixture{SCRIPTS_FOLDER, 60s};
        auto registered = Rs2b0tSpecs::GetNames(fixture.vm, TEST_FOLDER / file);
        std::ranges::sort(names);
        std::ranges::sort(registered);
        CHECK(names == registered);
    }

    for (const auto& file : Rs2b0tSpecs::GetFiles(Rs2b0tSpecs::GetFolder() / "nav"))
    {
        if (file.filename() != "test_account_leveler_cache.py")
        {
            expected.push_back("Walker data: " + file.filename().string());
        }
    }

    auto actual = std::vector<std::string>{};
    auto levelerGroups = std::size_t{0};
    for (const auto& test : Catch::getRegistryHub().getTestCaseRegistry().getAllTests())
    {
        const auto& info = test.getTestCaseInfo();
        if (info.name.starts_with("Python spec: ") || info.name.starts_with("Walker data: test_"))
        {
            actual.push_back(info.name);
            CHECK(info.isHidden() == info.name.starts_with("Python spec: rs2b0t/slow/"));
        }

        if (info.name.starts_with("Walker data: account leveler: "))
        {
            ++levelerGroups;
        }
    }

    std::ranges::sort(expected);
    std::ranges::sort(actual);
    CHECK(actual == expected);
    CHECK(levelerGroups == 14);
}

TEST_CASE("Market replies survive the native chat wire without becoming commands", "[Stdlib][WordPack]")
{
    auto fixture = StdlibFixture{SCRIPTS_FOLDER, 60s};
    Rs2b0tSpecs::Run(fixture.vm, Rs2b0tSpecs::GetFolder() / "test_market_chat_echo.py");
    fixture.vm.RunSource("def replies():\n    return EVERY_REPLY\n", "chat_replies.py");
    const auto replies = fixture.vm.Call("replies");
    REQUIRE(py_list_len(replies) > 0);

    for (auto index = 0; index < py_list_len(replies); ++index)
    {
        const auto line = PyValue::ToString(py_list_getitem(replies, index), "reply");
        CAPTURE(line);
        CHECK(line.size() <= WordPack::MAX_PACK_LENGTH);
        const auto decoded = StringUtils::ToLower(WordPack::Unpack(WordPack::Pack(line)));
        CHECK(StringUtils::Trim(decoded) == StringUtils::ToLower(StringUtils::Trim(line)));
    }

    CHECK(StringUtils::Trim(WordPack::Unpack(WordPack::Pack("18/22"))) == "18 22");
    CHECK(WordPack::Unpack(WordPack::Pack("18-22")) == "18-22");
    const auto numberedReply = WordPack::Unpack(WordPack::Pack("2 matches: 'maple longbow' #851. which?"));
    CHECK(StringUtils::ToLower(StringUtils::Trim(numberedReply)) == "2 matches: 'maple longbow' #851. which?");
}
