#pragma once

#include "Type/NavPoint_s.hpp"
#include "WorldPathFinder.hpp"

struct NavRequest_s
{
    NavPoint_s from;
    NavPoint_s to;
    NavFindOptions_s options;
};

// The stdlib's walker asks for routes and reads them as JSON, which keeps the options' many optional fields
// out of the bindings. Names are snake_case:
//
//     {"from": [x, z, level], "to": [x, z, level], "max_expansions": 1200000, "avoid_doors": [[x, z]],
//      "use_teleport_catalog": true, "avoid_zones": [{"min_x", "max_x", "min_z", "max_z", "level"}],
//      "policy": {"use_teleports", "use_ships", "use_shortcuts", "distance_before_teleport",
//                 "allow_teleport_ids", "deny_teleport_ids", "deny_transport_names"},
//      "state": {"members", "skills": {name: level}, "items": {name: count}, "worn": {name: count},
//                "quests": {name: status}, "free_slots", "entrana_restricted_gear", "can_slash_web"}}
//
// A route comes back as {"ok", "reason", "cost", "expanded", "waypoints": [{"x", "z", "level",
// "transport": {"kind", "loc_name", "action", "loc_x", "loc_z", "loc_id", "open_loc_id", "to_level",
// "to_tile": [x, z], "accept_any_landing", "teleport_id", "edge_cost"}}]}, a waypoint's transport being the
// hop that arrives there.
class NavJson
{
public:
    NavJson() = delete;

    [[nodiscard]] static NavRequest_s ParseRequest(std::string_view json);
    [[nodiscard]] static std::string ToJson(const NavPath_s& path);
};
