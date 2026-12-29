#include "pch.hpp"
#include "NpcTypeResolver.hpp"

#include "TransformSelector.hpp"
#include "Type/GameCache_s.hpp"
#include "Type/NpcType_s.hpp"

s32 NpcTypeResolver::ResolveId(const GameCache_s& cache, const std::unordered_map<u16, s32>& varps, s32 id)
{
    const auto* const type = cache.FindNpc(id);
    if (type == nullptr || type->multinpc.empty())
    {
        return id;
    }

    const auto index = TransformSelector::Read(cache, varps, type->multivarbit, type->multivarp);
    if (!index || *index >= type->multinpc.size() || cache.FindNpc(type->multinpc[*index]) == nullptr)
    {
        return -1;
    }

    return type->multinpc[*index];
}
