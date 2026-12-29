#pragma once

#include "Type/GameCache_s.hpp"
#include "../Config/Type/Revision_e.hpp"
#include "../Config/Type/ServerSettings_s.hpp"

// Validated endpoint responses retained for the application's lifetime, on its account loop thread.
class ServerCrcCache
{
public:
    [[nodiscard]] std::optional<std::array<s32, GameCache_s::CRC_COUNT>> Find(const ServerSettings_s& server, Revision_e revision) const;
    void Store(const ServerSettings_s& server, Revision_e revision, const std::array<s32, GameCache_s::CRC_COUNT>& crcs);

private:
    [[nodiscard]] static std::string MakeKey(const ServerSettings_s& server, Revision_e revision);

    std::map<std::string, std::array<s32, GameCache_s::CRC_COUNT>> m_entries;
};
