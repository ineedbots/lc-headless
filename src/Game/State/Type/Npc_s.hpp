#pragma once

#include "Entity_s.hpp"

struct Npc_s : Entity_s
{
    u16 type = 0;
    // Resolved on query copies; decoded state retains the wire type. -2 means unresolved.
    s32 visibleId = -2;
};
