#include "pch.hpp"
#include "TransformSelector.hpp"

#include "Type/GameCache_s.hpp"
#include "Type/VarbitType_s.hpp"

std::optional<u32> TransformSelector::Read(const GameCache_s& cache, const std::unordered_map<u16, s32>& varps, u16 varbit, u16 varp)
{
    const auto readVarp = [&varps](u16 id)
    {
        const auto value = varps.find(id);
        return value == varps.end() ? u32{0} : static_cast<u32>(value->second);
    };

    if (varbit != 65535)
    {
        if (varbit >= cache.varbits.size())
        {
            return std::nullopt;
        }

        const auto& definition = cache.varbits[varbit];
        assert(definition.startBit <= definition.endBit && definition.endBit < 32 && "Invalid varbit range");

        const auto width = definition.endBit - definition.startBit + 1;
        const auto mask = width == 32 ? std::numeric_limits<u32>::max() : (u32{1} << width) - 1;
        return (readVarp(definition.baseVar) >> definition.startBit) & mask;
    }

    return varp == 65535 ? std::nullopt : std::optional{readVarp(varp)};
}
