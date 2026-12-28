#include "pch.hpp"
#include "LocTypeResolver.hpp"

#include "Type/GameCache_s.hpp"
#include "Type/LocType_s.hpp"
#include "TransformSelector.hpp"

s32 LocTypeResolver::ResolveId(const GameCache_s& cache, const std::unordered_map<u16, s32>& varps, s32 id)
{
    const auto* const type = cache.FindLoc(id);
    if (type == nullptr || type->multiloc.empty())
    {
        return id;
    }

    const auto index = TransformSelector::Read(cache, varps, type->multivarbit, type->multivarp);
    if (!index || *index >= type->multiloc.size() || cache.FindLoc(type->multiloc[*index]) == nullptr)
    {
        return -1;
    }

    return type->multiloc[*index];
}
