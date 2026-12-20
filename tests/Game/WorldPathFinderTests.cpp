#include "pch.hpp"
#include "../Support/TempFolder.hpp"

#include "Cache/Type/GameCache_s.hpp"
#include "Cache/MapSquare.hpp"
#include "Game/Nav/NavJson.hpp"
#include "Game/Nav/Type/NavPoint_s.hpp"
#include "Game/Nav/Type/NavRequires_s.hpp"
#include "Game/Nav/Type/NavState_s.hpp"
#include "Game/Nav/Navigation.hpp"
#include "Game/Nav/WorldPathFinder.hpp"

#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>
#include <catch2/matchers/catch_matchers_string.hpp>
#include <nlohmann/json.hpp>

using Catch::Matchers::ContainsSubstring;

namespace
{
    constexpr auto SQUARE = 50;
    constexpr auto BASE = SQUARE * MapSquare::SIZE;
    constexpr auto BOOTH = 40;

    NavPoint_s At(s32 x, s32 z, s32 level = 0)
    {
        return {.x = BASE + x, .z = BASE + z, .level = level};
    }

    // One open square with a floor on every level, but for one blocked tile, the booth.
    GameCache_s MakeCache()
    {
        auto cache = GameCache_s{};
        auto blocked = MapSquare::BlockedTiles{};
        blocked.set(MapSquare::GetBit(0, BOOTH, BOOTH));
        cache.squares.try_emplace(MapSquare::GetId(SQUARE, SQUARE), static_cast<u8>(SQUARE), static_cast<u8>(SQUARE), blocked, std::vector<MapLoc_s>{});
        return cache;
    }

    // A staircase up to level 1 from (10, 10), which needs Agility 10, and a spell that lands far off, which
    // needs a law rune. The square is (3200, 3200) to (3263, 3263).
    constexpr auto EDGES = R"json([
        {"kind": "stair", "from": {"x": 3210, "z": 3210, "level": 0}, "to": {"x": 3210, "z": 3211, "level": 1}, "cost": 6,
         "locName": "Staircase", "action": "Climb-up", "locX": 3210, "locZ": 3209, "toLevel": 1,
         "requires": {"skills": [{"name": "agility", "level": 10}]}}
    ])json";

    constexpr auto TELEPORTS = R"json([
        {"teleportId": "far", "family": "spell", "label": "Far teleport", "to": {"x": 3262, "z": 3202, "level": 0}, "cost": 10,
         "requires": {"items": [{"name": "Law rune", "count": 1}]}}
    ])json";

    NavState_s MakeState(s32 agility, s32 laws)
    {
        auto state = NavState_s{};
        state.skills["agility"] = agility;
        state.items["law rune"] = laws;
        return state;
    }

    class Fixture
    {
    public:
        Fixture()
            : m_navigation{m_cache, EDGES, TELEPORTS}
        {
        }

        [[nodiscard]] NavPath_s Find(NavPoint_s from, NavPoint_s to, NavFindOptions_s options = {}) const
        {
            if (!options.policy.useTeleports)
            {
                options.policy.useTeleports = false;
            }

            return WorldPathFinder::FindPath(m_navigation, from, to, options);
        }

    private:
        GameCache_s m_cache = MakeCache();
        Navigation m_navigation;
    };

    bool Visits(const NavPath_s& path, const std::function<bool(const NavPoint_s&)>& test)
    {
        for (auto i = std::size_t{1}; i < path.waypoints.size(); ++i)
        {
            auto from = path.waypoints[i - 1].point;
            const auto to = path.waypoints[i].point;
            if (from.level != to.level || path.waypoints[i].edge != nullptr)
            {
                continue;
            }

            while (true)
            {
                if (test(from))
                {
                    return true;
                }

                if (from == to)
                {
                    break;
                }

                from.x += (to.x > from.x) - (to.x < from.x);
                from.z += (to.z > from.z) - (to.z < from.z);
            }
        }

        return false;
    }
}

TEST_CASE("WorldPathFinder excludes named transports while retaining unrelated crossings", "[WorldPathFinder]")
{
    const auto fixture = Fixture{};
    auto options = NavFindOptions_s{};
    CHECK(fixture.Find(At(10, 10), At(10, 11, 1), options).ok);

    options.policy.denyTransportNames = {"Staircase"};
    CHECK_FALSE(fixture.Find(At(10, 10), At(10, 11, 1), options).ok);

    options.policy.denyTransportNames = {"Web"};
    CHECK(fixture.Find(At(10, 10), At(10, 11, 1), options).ok);
}

TEST_CASE("Navigation names missing data files and distinguishes an unknown data name", "[Navigation][CompletionCoverage]")
{
    const auto cache = MakeCache();
    const auto folder = TempFolder{"rs2004-navigation-missing-files"};
    folder.WriteFile("edges.json", "[]");
    for (const auto name : Navigation::DATA_FILES)
    {
        folder.WriteFile(std::format("{}.json", name), "[]");
    }
    const auto missing = GENERATE("edges"sv, "teleports"sv, "crossings"sv, "banks"sv, "danger_zones"sv);
    const auto path = folder.GetPath() / std::format("{}.json", missing);
    std::filesystem::remove(path);
    CHECK_THROWS_WITH(Navigation(cache, folder.GetPath()), path.string() + ": can't be read");
    folder.WriteFile(std::format("{}.json", missing), "[]");
    const auto navigation = Navigation{cache, folder.GetPath()};
    CHECK(navigation.GetData(missing).has_value() == (missing != "edges"));
    CHECK_FALSE(navigation.GetData("missing").has_value());
    CHECK_FALSE(Navigation(cache, "[]", "[]").GetData("banks").has_value());
}

TEST_CASE("Navigation reports which graph file contains malformed JSON", "[Navigation][CompletionCoverage]")
{
    const auto cache = MakeCache();
    CHECK_THROWS_WITH(Navigation(cache, "{", "[]"), ContainsSubstring("edges.json:"));
    CHECK_THROWS_WITH(Navigation(cache, "[]", "{"), ContainsSubstring("teleports.json:"));
}

TEST_CASE("Navigation enforces free inventory slots on graph edges", "[Navigation][CompletionCoverage]")
{
    const auto cache = MakeCache();
    const auto navigation = Navigation{cache, R"json([
        {"kind":"stair", "from":{"x":3210,"z":3210,"level":0}, "to":{"x":3210,"z":3211,"level":1}, "cost":1,
         "requires":{"freeSlots":2}}
    ])json",
                                       "[]"};
    auto options = NavFindOptions_s{.maxExpansions = 5000, .state = NavState_s{}};
    options.state->freeSlots = 1;
    CHECK_FALSE(WorldPathFinder::FindPath(navigation, At(10, 10), At(10, 20, 1), options).ok);
    options.state->freeSlots = 2;
    CHECK(WorldPathFinder::FindPath(navigation, At(10, 10), At(10, 20, 1), options).ok);
}

TEST_CASE("WorldPathFinder applies teleport policy to graph edges without a teleport catalog", "[WorldPathFinder][FramingCoverage]")
{
    const auto cache = MakeCache();
    const auto navigation = Navigation{cache, R"json([
        {"kind":"teleport", "from":{"x":3210,"z":3210,"level":0}, "to":{"x":3210,"z":3211,"level":1}, "cost":1}
    ])json",
                                       "[]"};
    auto options = NavFindOptions_s{.maxExpansions = 5000, .useTeleportCatalog = false};
    const auto allowed = WorldPathFinder::FindPath(navigation, At(10, 10), At(10, 20, 1), options);
    REQUIRE(allowed.ok);
    REQUIRE(allowed.waypoints.size() >= 2);
    REQUIRE(allowed.waypoints[1].edge != nullptr);
    CHECK(allowed.waypoints[1].edge->kind == "teleport");
    CHECK(allowed.cost == 10);

    options.policy.useTeleports = false;
    const auto denied = WorldPathFinder::FindPath(navigation, At(10, 10), At(10, 20, 1), options);
    CHECK_FALSE(denied.ok);
    CHECK(denied.reason == "unreachable");
    CHECK(denied.waypoints.empty());
}

TEST_CASE("WorldPathFinder refuses a hop landing in an avoided zone and uses another stair", "[WorldPathFinder][FramingCoverage]")
{
    const auto cache = MakeCache();
    const auto navigation = Navigation{cache, R"json([
        {"kind":"stair", "from":{"x":3210,"z":3210,"level":0}, "to":{"x":3210,"z":3211,"level":1}, "cost":1},
        {"kind":"stair", "from":{"x":3210,"z":3210,"level":0}, "to":{"x":3220,"z":3211,"level":1}, "cost":20}
    ])json",
                                       "[]"};
    auto options = NavFindOptions_s{};
    const auto normal = WorldPathFinder::FindPath(navigation, At(10, 10), At(10, 20, 1), options);
    REQUIRE(normal.ok);
    REQUIRE(normal.waypoints.size() >= 2);
    CHECK(normal.waypoints[1].point == At(10, 11, 1));
    options.avoidZones.push_back({.minX = BASE + 10, .maxX = BASE + 10, .minZ = BASE + 11, .maxZ = BASE + 11, .level = 1});
    const auto avoiding = WorldPathFinder::FindPath(navigation, At(10, 10), At(10, 20, 1), options);
    REQUIRE(avoiding.ok);
    REQUIRE(avoiding.waypoints.size() >= 2);
    REQUIRE(avoiding.waypoints[1].edge != nullptr);
    CHECK(avoiding.waypoints[1].point == At(20, 11, 1));
    CHECK(avoiding.cost > normal.cost);
    CHECK(avoiding.waypoints.back().point == At(10, 20, 1));
}

TEST_CASE("WorldPathFinder walks across open ground, keeping only the turns", "[WorldPathFinder]")
{
    const auto fixture = Fixture{};
    const auto path = fixture.Find(At(5, 5), At(20, 5));
    REQUIRE(path.ok);
    // A step costs the same straight or diagonal, so a route of the least cost may weave.
    CHECK(path.cost == 15);
    CHECK(path.waypoints.size() <= 4);
    CHECK(path.waypoints.front().point == At(5, 5));
    CHECK(path.waypoints.back().point == At(20, 5));
}

TEST_CASE("WorldPathFinder routes round avoided zones, though it may leave one it starts in", "[WorldPathFinder]")
{
    const auto fixture = Fixture{};
    auto options = NavFindOptions_s{};
    options.avoidZones.push_back({.minX = BASE + 15, .maxX = BASE + 15, .minZ = BASE + 0, .maxZ = BASE + 20, .level = 0});

    const auto path = fixture.Find(At(5, 10), At(25, 10), options);
    REQUIRE(path.ok);
    CHECK(path.cost > 20);
    CHECK_FALSE(Visits(path, [](const NavPoint_s& tile)
    {
        return tile.x == BASE + 15 && tile.z <= BASE + 20;
    }));

    const auto escaping = fixture.Find(At(15, 10), At(25, 10), options);
    REQUIRE(escaping.ok);
    CHECK(escaping.cost == 10);
}

TEST_CASE("WorldPathFinder takes a hop to another level when the account meets its requirements", "[WorldPathFinder]")
{
    const auto fixture = Fixture{};
    auto options = NavFindOptions_s{.state = MakeState(10, 0)};
    const auto path = fixture.Find(At(5, 5), At(10, 20, 1), options);
    REQUIRE(path.ok);

    const auto hop = std::ranges::find_if(path.waypoints, [](const NavWaypoint_s& waypoint)
    {
        return waypoint.edge != nullptr;
    });
    REQUIRE(hop != path.waypoints.end());
    CHECK(hop->edge->action == "Climb-up");
    CHECK((hop - 1)->point == At(10, 10));
    CHECK(hop->point == At(10, 11, 1));
    CHECK(path.waypoints.back().point == At(10, 20, 1));

    SECTION("an unmet requirement fails closed")
    {
        options.state = MakeState(9, 0);

        const auto refused = fixture.Find(At(5, 5), At(10, 20, 1), options);
        CHECK_FALSE(refused.ok);
        CHECK(refused.reason == "unreachable");
    }

    SECTION("without a state, gated hops are planned, as rs2b0t plans offline")
    {
        CHECK(fixture.Find(At(5, 5), At(10, 20, 1)).ok);
    }

    SECTION("a refused hop can be avoided by its loc")
    {
        options.avoidDoors.emplace_back(BASE + 10, BASE + 9);
        CHECK_FALSE(fixture.Find(At(5, 5), At(10, 20, 1), options).ok);
    }
}

TEST_CASE("WorldPathFinder plans a teleport only when the policy and the account allow it", "[WorldPathFinder]")
{
    const auto fixture = Fixture{};
    auto options = NavFindOptions_s{.state = MakeState(1, 1)};
    options.policy.useTeleports = true;

    const auto path = fixture.Find(At(1, 1), At(60, 1), options);
    REQUIRE(path.ok);
    REQUIRE(path.waypoints.size() >= 2);
    CHECK(path.waypoints[1].teleport != nullptr);
    CHECK(path.cost < 20);

    options.state = MakeState(1, 0);

    const auto walking = fixture.Find(At(1, 1), At(60, 1), options);
    REQUIRE(walking.ok);
    CHECK(walking.cost == 59);

    options.state = MakeState(1, 1);
    options.policy.denyTeleportIds = {"far"};
    CHECK(fixture.Find(At(1, 1), At(60, 1), options).cost == 59);
}

TEST_CASE("WorldPathFinder applies quest point gates decoded from graph data", "[WorldPathFinder]")
{
    const auto cache = MakeCache();
    const auto navigation = Navigation{cache, R"json([
        {"kind":"stair", "from":{"x":3210,"z":3210,"level":0},
         "to":{"x":3210,"z":3210,"level":1}, "cost":1,
         "requires":{"minQuestPoints":32}}
    ])json",
                                       "[]"};
    const auto points = GENERATE(0, 31, 32);
    auto options = NavFindOptions_s{.state = NavState_s{.questPoints = points}};
    options.policy.useTeleports = false;

    const auto path = WorldPathFinder::FindPath(navigation, At(10, 10), At(10, 10, 1), options);
    CHECK(path.ok == (points >= 32));
}

TEST_CASE("WorldPathFinder prefers a cheaper shortcut even with a teleport available", "[WorldPathFinder]")
{
    const auto cache = MakeCache();
    const auto navigation = Navigation{cache, R"json([
        {"kind":"shortcut", "from":{"x":3201,"z":3211,"level":0},
         "to":{"x":3250,"z":3210,"level":0}, "cost":1,
         "locName":"Tunnel", "action":"Enter"}
    ])json",
                                       R"json([
        {"teleportId":"goal", "family":"spell", "to":{"x":3250,"z":3210,"level":0}, "cost":10}
    ])json"};
    const auto shortcuts = GENERATE(true, false);
    auto options = NavFindOptions_s{};
    options.policy.useTeleports = true;
    options.policy.useShortcuts = shortcuts;

    const auto path = WorldPathFinder::FindPath(navigation, At(1, 10), At(50, 10), options);
    REQUIRE(path.ok);
    CHECK(path.cost == (shortcuts ? 2 : 10));
}

TEST_CASE("WorldPathFinder follows cheaper chained shortcuts whose first landing is farther from the goal", "[WorldPathFinder]")
{
    const auto cache = MakeCache();
    const auto navigation = Navigation{cache, R"json([
        {"kind":"shortcut", "from":{"x":3201,"z":3210,"level":0},
         "to":{"x":3201,"z":3260,"level":0}, "cost":1},
        {"kind":"shortcut", "from":{"x":3201,"z":3260,"level":0},
         "to":{"x":3250,"z":3210,"level":0}, "cost":1}
    ])json",
                                       R"json([
        {"teleportId":"goal", "family":"spell", "to":{"x":3250,"z":3210,"level":0}, "cost":10}
    ])json"};
    const auto shortcuts = GENERATE(true, false);
    const auto teleports = GENERATE(true, false);
    auto options = NavFindOptions_s{};
    options.policy.useShortcuts = shortcuts;
    options.policy.useTeleports = teleports;

    const auto path = WorldPathFinder::FindPath(navigation, At(1, 10), At(50, 10), options);
    REQUIRE(path.ok);
    CHECK(path.cost == (shortcuts ? 2 : (teleports ? 10 : 49)));

    if (shortcuts)
    {
        REQUIRE(path.waypoints.size() == 3);
        CHECK(path.waypoints[1].point == At(1, 60));
        CHECK(path.waypoints.back().point == At(50, 10));
    }
}

TEST_CASE("WorldPathFinder ends beside a goal that can't be stood on, and reports what stops it", "[WorldPathFinder]")
{
    const auto fixture = Fixture{};
    const auto booth = fixture.Find(At(30, 40), At(BOOTH, BOOTH));
    REQUIRE(booth.ok);

    const auto end = booth.waypoints.back().point;
    CHECK(std::max(std::abs(end.x - (BASE + BOOTH)), std::abs(end.z - (BASE + BOOTH))) == 1);

    auto options = NavFindOptions_s{.maxExpansions = 10};
    const auto budget = fixture.Find(At(1, 1), At(60, 60), options);
    CHECK_FALSE(budget.ok);
    CHECK_THAT(budget.reason, ContainsSubstring("budget"));

    const auto offMap = fixture.Find(At(1, 1), {.x = 100, .z = 100, .level = 0});
    CHECK_FALSE(offMap.ok);

    const auto start = fixture.Find({.x = 100, .z = 100, .level = 0}, At(1, 1));
    CHECK_THAT(start.reason, ContainsSubstring("not walkable"));
}

TEST_CASE("WorldPathFinder applies jewellery inventory and catalog requirements", "[WorldPathFinder][WorldPathCoverage]")
{
    const auto cache = MakeCache();
    const auto navigation = Navigation{cache, "[]", R"json([
        {"teleportId":"ring", "family":"jewellery", "to":{"x":3260,"z":3201,"level":0},
         "cost":8, "itemNameMatch":["Ring of dueling", "Games necklace"]}
    ])json"};
    const auto [catalog, hasState, name, count, permitted] = GENERATE(
        std::tuple{std::optional<bool>{true}, true, "ring of dueling(8)", 1, true},
        std::tuple{std::optional<bool>{true}, true, "games necklace(1)", 1, true},
        std::tuple{std::optional<bool>{true}, true, "ring of dueling(8)", 0, false},
        std::tuple{std::optional<bool>{true}, true, "gold ring", 1, false},
        std::tuple{std::optional<bool>{true}, false, "ring of dueling(8)", 1, false},
        std::tuple{std::optional<bool>{}, true, "ring of dueling(8)", 1, false},
        std::tuple{std::optional<bool>{false}, true, "ring of dueling(8)", 1, false});
    auto options = NavFindOptions_s{};
    options.useTeleportCatalog = catalog;
    if (hasState)
    {
        options.state.emplace().items[name] = count;
    }
    const auto path = WorldPathFinder::FindPath(navigation, At(1, 1), At(60, 1), options);
    REQUIRE(path.ok);
    CHECK(path.cost == (permitted ? 8 : 59));
    REQUIRE(path.waypoints.size() >= 2);
    CHECK((path.waypoints[1].teleport != nullptr) == permitted);
    CHECK(path.waypoints.back().point == At(60, 1));
}

TEST_CASE("WorldPathFinder filters teleport IDs and minimum journey distance", "[WorldPathFinder][WorldPathCoverage]")
{
    const auto fixture = Fixture{};
    auto options = NavFindOptions_s{.state = MakeState(1, 1)};
    options.policy.useTeleports = true;
    const auto [allowed, minimum, usesTeleport] = GENERATE(
        std::tuple{"far", 59, true}, std::tuple{"far", 60, false}, std::tuple{"other", 0, false});
    options.policy.allowTeleportIds = {allowed};
    options.policy.distanceBeforeTeleport = minimum;
    const auto path = fixture.Find(At(1, 1), At(60, 1), options);
    REQUIRE(path.ok);
    CHECK((path.cost < 20) == usesTeleport);
    CHECK(path.waypoints.back().point == At(60, 1));
}

TEST_CASE("WorldPathFinder rejects teleport landings without a floor", "[WorldPathFinder][WorldPathCoverage]")
{
    const auto cache = MakeCache();
    const auto navigation = Navigation{cache, "[]", R"json([
        {"teleportId":"missing", "to":{"x":3300,"z":3201,"level":0}, "cost":1}
    ])json"};
    const auto path = WorldPathFinder::FindPath(navigation, At(1, 1), At(60, 1), {});
    REQUIRE(path.ok);
    CHECK(path.cost == 59);
    CHECK(std::ranges::none_of(path.waypoints, [](const NavWaypoint_s& point)
    {
        return point.teleport != nullptr;
    }));
}

TEST_CASE("WorldPathFinder respects inclusive wilderness teleport limits", "[WorldPathFinder][WorldPathCoverage]")
{
    auto cache = GameCache_s{};
    cache.squares.try_emplace(MapSquare::GetId(50, 55), u8{50}, u8{55}, MapSquare::BlockedTiles{}, std::vector<MapLoc_s>{});
    const auto navigation = Navigation{cache, "[]", R"json([
        {"teleportId":"wild", "to":{"x":3260,"z":3521,"level":0}, "cost":1,
         "origin":{"maxWildernessLevel":1}}
    ])json"};
    const auto [startZ, permitted] = GENERATE(std::pair{3527, true}, std::pair{3528, false});
    const auto path = WorldPathFinder::FindPath(navigation, {.x = 3201, .z = startZ}, {.x = 3260, .z = 3521}, {});
    REQUIRE(path.ok);
    CHECK(path.cost == (permitted ? 1 : 59));
    CHECK((path.waypoints[1].teleport != nullptr) == permitted);
}

TEST_CASE("WorldPathFinder reports wilderness bands at map and level boundaries", "[WorldPathFinder][WorldPathCoverage]")
{
    const auto [x, z, level, expected] = GENERATE(
        std::tuple{2943, 3520, 0, 0}, std::tuple{2944, 3520, 0, 1},
        std::tuple{3391, 3527, 3, 1}, std::tuple{3392, 3520, 0, 0},
        std::tuple{3200, 3519, 0, 0}, std::tuple{3200, 3528, 0, 2},
        std::tuple{3200, 6399, 0, 360}, std::tuple{3200, 6400, 0, 0},
        std::tuple{3200, 3520, -1, 0}, std::tuple{3200, 3520, 4, 0},
        std::tuple{3200, 9919, 0, 0}, std::tuple{3200, 9920, 0, 1},
        std::tuple{3200, 9928, 0, 2}, std::tuple{3200, 9920, 1, 0},
        std::tuple{3200, 12799, 0, 360}, std::tuple{3200, 12800, 0, 0});
    CAPTURE(x, z, level);
    CHECK(WorldPathFinder::GetWildernessLevel({.x = x, .z = z, .level = level}) == expected);
}

TEST_CASE("WorldPathFinder honors ship and shortcut policies on cross-level hops", "[WorldPathFinder][WorldPathCoverage]")
{
    const auto kind = GENERATE("ship", "gangplank", "shortcut");
    const auto cache = MakeCache();
    auto edges = nlohmann::json::parse(EDGES);
    edges[0]["kind"] = kind;
    edges[0].erase("requires");
    const auto navigation = Navigation{cache, edges.dump(), "[]"};
    auto options = NavFindOptions_s{};
    const auto allowed = WorldPathFinder::FindPath(navigation, At(10, 10), At(10, 11, 1), options);
    REQUIRE(allowed.ok);
    CHECK(allowed.cost == 6);
    REQUIRE(allowed.waypoints.back().edge != nullptr);
    CHECK(allowed.waypoints.back().edge->kind == kind);
    options.policy.useShips = false;
    options.policy.useShortcuts = false;
    const auto refused = WorldPathFinder::FindPath(navigation, At(10, 10), At(10, 11, 1), options);
    CHECK_FALSE(refused.ok);
    CHECK(refused.reason == "unreachable");
}

TEST_CASE("WorldPathFinder snaps blocked starts and preserves isolated walkable starts", "[WorldPathFinder][WorldPathCoverage]")
{
    SECTION("a blocked start snaps to a nearby tile with an exit")
    {
        const auto cache = MakeCache();
        const auto navigation = Navigation{cache, "[]", "[]"};
        const auto path = WorldPathFinder::FindPath(navigation, At(BOOTH, BOOTH), At(45, 40), {});
        REQUIRE(path.ok);
        const auto start = path.waypoints.front().point;
        CHECK(start != At(BOOTH, BOOTH));
        CHECK(navigation.GetMap().IsWalkable(start.x, start.z, start.level));
        CHECK(std::max(std::abs(start.x - (BASE + BOOTH)), std::abs(start.z - (BASE + BOOTH))) == 1);
        CHECK(path.waypoints.back().point == At(45, 40));
    }
    SECTION("an isolated tile remains a valid zero-length route")
    {
        auto cache = GameCache_s{};
        auto blocked = MapSquare::BlockedTiles{};
        blocked.set();
        blocked.reset(MapSquare::GetBit(0, 10, 10));
        blocked.reset(MapSquare::GetBit(0, 50, 50));
        cache.squares.try_emplace(MapSquare::GetId(SQUARE, SQUARE), u8{SQUARE}, u8{SQUARE}, blocked, std::vector<MapLoc_s>{});
        const auto navigation = Navigation{cache, "[]", "[]"};
        const auto here = WorldPathFinder::FindPath(navigation, At(10, 10), At(10, 10), {});
        REQUIRE(here.ok);
        CHECK(here.cost == 0);
        REQUIRE(here.waypoints.size() == 1);
        CHECK(here.waypoints.front().point == At(10, 10));
        const auto unreachable = WorldPathFinder::FindPath(navigation, At(10, 10), At(50, 50), {});
        CHECK_FALSE(unreachable.ok);
        CHECK(unreachable.reason == "unreachable");
    }
}

TEST_CASE("WorldPathFinder falls back to nearby floor around a large blocked goal", "[WorldPathFinder][WorldPathCoverage]")
{
    auto cache = GameCache_s{};
    auto blocked = MapSquare::BlockedTiles{};
    for (auto x = 37; x <= 43; ++x)
    {
        for (auto z = 37; z <= 43; ++z)
        {
            blocked.set(MapSquare::GetBit(0, x, z));
        }
    }
    cache.squares.try_emplace(MapSquare::GetId(SQUARE, SQUARE), u8{SQUARE}, u8{SQUARE}, blocked, std::vector<MapLoc_s>{});
    const auto navigation = Navigation{cache, "[]", "[]"};
    const auto path = WorldPathFinder::FindPath(navigation, At(20, 40), At(40, 40), {});
    REQUIRE(path.ok);
    CHECK(path.cost == 15);
    const auto end = path.waypoints.back().point;
    CHECK(navigation.GetMap().IsWalkable(end.x, end.z, end.level));
    CHECK(std::max(std::abs(end.x - (BASE + 40)), std::abs(end.z - (BASE + 40))) == 5);
}

TEST_CASE("WorldPathFinder does not jump to an unreachable island beside a blocked goal", "[WorldPathFinder]")
{
    auto cache = GameCache_s{};
    auto blocked = MapSquare::BlockedTiles{};
    blocked.set();
    for (const auto [x, z] : {std::pair{10, 10}, {10, 11}, {40, 41}, {41, 41}, {41, 40}})
    {
        blocked.reset(MapSquare::GetBit(0, x, z));
    }
    cache.squares.try_emplace(MapSquare::GetId(SQUARE, SQUARE), u8{SQUARE}, u8{SQUARE}, blocked, std::vector<MapLoc_s>{});
    const auto navigation = Navigation{cache, "[]", "[]"};
    const auto path = WorldPathFinder::FindPath(navigation, At(10, 10), At(40, 40), {});
    CHECK_FALSE(path.ok);
    CHECK(path.reason == "unreachable");
    CHECK(path.waypoints.empty());
}

TEST_CASE("NavGraph preserves door metadata and gates parsed currency and quest requirements", "[WorldPathFinder][NavGraph]")
{
    const auto cache = MakeCache();
    const auto navigation = Navigation{cache, R"json([
        {"kind":"door", "from":{"x":3210,"z":3210}, "to":{"x":3210,"z":3211,"level":1}, "cost":6,
         "locId":1530, "openLocId":1531, "toTile":{"x":3210,"z":3211},
         "requires":{"currency":{"name":"Coins","amount":10},
                     "quests":[{"quest":"Cook's Assistant","minStatus":"started","maxStatus":"complete"}]}},
        {"kind":"door", "from":{"x":-1,"z":-1}, "to":{"x":3210,"z":3211}, "cost":1},
        {"kind":"door", "from":{"x":3210,"z":3210}, "to":{"x":-1,"z":-1}, "cost":1}
    ])json",
                                       "[]"};
    const auto& graph = navigation.GetGraph();
    CHECK(graph.GetEdgeCount() == 1);
    CHECK(graph.GetDoorCount() == 1);
    const auto edges = graph.GetEdgesFrom(NavGraph::GetNodeId(BASE + 10, BASE + 10, 0));
    REQUIRE(edges.size() == 1);
    CHECK(edges[0]->locId == 1530);
    CHECK(edges[0]->openLocId == 1531);
    CHECK(edges[0]->toTile == std::pair{BASE + 10, BASE + 11});
    REQUIRE(edges[0]->requirement.has_value());
    auto state = NavState_s{};
    state.items["coins"] = 9;
    state.quests["cook's assistant"] = "started";
    CHECK(edges[0]->requirement->Check(state) == "need 10 Coins (have 9)");
    state.items["coins"] = 10;
    CHECK_FALSE(edges[0]->requirement->Check(state).has_value());
    state.quests.clear();
    CHECK(edges[0]->requirement->Check(state).has_value());
}

TEST_CASE("NavJson reads route requests and writes routes", "[WorldPathFinder]")
{
    const auto request = NavJson::ParseRequest(R"json({
        "from": [3205, 3205, 0], "to": [3210, 3211, 1], "max_expansions": 500, "avoid_doors": [[3210, 3209]],
        "use_teleport_catalog": null, "avoid_zones": [{"min_x": 1, "max_x": 2, "min_z": 3, "max_z": 4, "level": null}],
        "policy": {"use_teleports": false, "deny_teleport_ids": ["varrock"]},
        "state": {"members": true, "skills": {"Agility": 10}, "items": {"Coins": 5, "coins": 5}, "quests": {"Cook's Assistant": "complete"}, "free_slots": 3}
    })json");
    CHECK(request.from == At(5, 5));
    CHECK(request.to == At(10, 11, 1));
    CHECK(request.options.maxExpansions == 500);
    CHECK(request.options.avoidDoors == std::vector<std::pair<s32, s32>>{{3210, 3209}});
    CHECK_FALSE(request.options.useTeleportCatalog.has_value());
    REQUIRE(request.options.avoidZones.size() == 1);
    CHECK_FALSE(request.options.avoidZones[0].level.has_value());
    CHECK(request.options.policy.useTeleports == false);
    CHECK(request.options.policy.denyTeleportIds == std::vector<std::string>{"varrock"});
    REQUIRE(request.options.state.has_value());
    CHECK(request.options.state->skills.at("agility") == 10);
    CHECK(request.options.state->items.at("coins") == 10);
    CHECK(request.options.state->quests.at("cook's assistant") == "complete");
    CHECK_THROWS_AS(NavJson::ParseRequest(R"json({"from": [1, 2]})json"), std::invalid_argument);

    const auto fixture = Fixture{};
    auto options = NavFindOptions_s{.state = MakeState(10, 0)};
    const auto json = NavJson::ToJson(fixture.Find(At(5, 5), At(10, 20, 1), options));
    CHECK_THAT(json, ContainsSubstring(R"("ok":true)"));
    CHECK_THAT(json, ContainsSubstring(R"("action":"Climb-up")"));
    CHECK_THAT(json, ContainsSubstring(R"("to_level":1)"));
}

TEST_CASE("An essence mine exit opens for its own return, or while the return isn't known", "[WorldPathFinder]")
{
    const auto exit = NavRequires_s{.essenceExitReturn = "aubury"};
    CHECK(exit.IsGated());

    auto state = NavState_s{};
    CHECK_FALSE(exit.Check(state).has_value());

    state.essenceExitReturn = "aubury";
    CHECK_FALSE(exit.Check(state).has_value());

    state.essenceExitReturn = "sedridor";
    CHECK(exit.Check(state) == "essence exit returns to sedridor, not aubury");

    const auto request = NavJson::ParseRequest(R"json({"from": [1, 2, 0], "to": [3, 4, 0], "state": {"essence_exit_return": "cromperty"}})json");
    REQUIRE(request.options.state.has_value());
    CHECK(request.options.state->essenceExitReturn == "cromperty");
}
