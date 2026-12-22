#pragma once

#include "Type/GameCache_s.hpp"
#include "../Config/Type/Revision_e.hpp"

class CacheCrcs
{
public:
    CacheCrcs() = delete;

    [[nodiscard]] static std::array<s32, GameCache_s::CRC_COUNT> Decode(std::span<const u8> bytes, Revision_e revision);
};
