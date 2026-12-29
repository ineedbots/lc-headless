#pragma once

#include "Type/GameCache_s.hpp"

class TransformSelector
{
public:
    TransformSelector() = delete;

    [[nodiscard]] static std::optional<u32> Read(const GameCache_s& cache, const std::unordered_map<u16, s32>& varps, u16 varbit, u16 varp);
};
