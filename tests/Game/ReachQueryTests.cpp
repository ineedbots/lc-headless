#include "pch.hpp"
#include "../Support/Game/QueryWorld.hpp"

#include "Game/Query/ReachQuery.hpp"
#include "Game/Type/Tile_s.hpp"

#include <catch2/catch_test_macros.hpp>

namespace
{
    using W = QueryWorld;
}

TEST_CASE("ReachQuery finds routes from the local player", "[ReachQuery]")
{
    const auto world = QueryWorld{};
    const auto query = ReachQuery{world.state, world.map};

    CHECK(query.IsReachable(W::Offset(0, 5)));
    CHECK_FALSE(query.IsReachable(W::Offset(3, 0)));
    CHECK(query.FindPath(W::Offset(0, 5)) == std::vector<Tile_s>{W::Offset(0, 5)});
    CHECK_FALSE(query.FindPath(W::Offset(3, 0)).has_value());
    CHECK(query.CanStep(W::Offset(0, 0), W::Offset(0, 1)));
    CHECK_FALSE(query.CanStep(W::Offset(1, 0), W::Offset(2, 0)));
}

TEST_CASE("ReachQuery reaches each kind of target by its own rule", "[ReachQuery]")
{
    const auto world = QueryWorld{};
    const auto query = ReachQuery{world.state, world.map};

    CHECK_FALSE(query.CanReachEntity(W::Offset(3, 0)));
    CHECK(query.CanReachEntity(W::Offset(-3, 2)));
    CHECK(query.CanReachGroundItem(W::Offset(2, 2)));
    CHECK(query.CanReachLoc(W::Offset(1, -2), W::DOOR));
    CHECK_FALSE(query.CanReachLoc(W::Offset(1, -2), W::TREE));
}

TEST_CASE("ReachQuery batches bounded distances and observes movement", "[ReachQuery]")
{
    auto world = QueryWorld{};
    const auto query = ReachQuery{world.state, world.map};
    const auto targets = std::array{W::Offset(0, 0), W::Offset(0, 5), W::Offset(0, 5, 1), W::Offset(3, 0)};
    CHECK(query.CanReachMany(targets, false, 0) == std::vector<bool>{true, false, false, false});
    CHECK_FALSE(query.CanReachMany(targets, false, 4)[1]);
    CHECK(query.CanReachMany(targets, false, 5)[1]);
    CHECK_FALSE(query.CanReachMany(targets, false, 100)[3]);
    CHECK(query.CanReachMany(targets, true, 4)[1]);

    const auto detour = std::array{W::Offset(5, 0)};
    CHECK_FALSE(query.CanReachMany(detour, false, 5)[0]);
    CHECK(query.CanReachMany(detour, false, 10)[0]);
    world.state.localPlayer.tile = W::Offset(0, 5);
    CHECK(query.CanReachMany(targets, false, 0) == std::vector<bool>{false, true, false, false});
    world.map.Clear();
    CHECK(query.CanReachMany(targets, false, 100) == std::vector<bool>{false, false, false, false});
}
