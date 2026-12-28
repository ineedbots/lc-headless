#include "pch.hpp"
#include "ServerCrcCache.hpp"

#include "../Config/Type/Transport_e.hpp"

std::optional<std::array<s32, GameCache_s::CRC_COUNT>> ServerCrcCache::Find(const ServerSettings_s& server, Revision_e revision) const
{
    const auto found = m_entries.find(MakeKey(server, revision));
    if (found == m_entries.end())
    {
        return std::nullopt;
    }

    return found->second;
}

void ServerCrcCache::Store(const ServerSettings_s& server, Revision_e revision, const std::array<s32, GameCache_s::CRC_COUNT>& crcs)
{
    m_entries.insert_or_assign(MakeKey(server, revision), crcs);
}

std::string ServerCrcCache::MakeKey(const ServerSettings_s& server, Revision_e revision)
{
    return std::format("{}://{}:{}{}#{}", server.transport == Transport_e::Wss ? "https" : "http", server.host, server.crcPort, server.crcEndpoint, static_cast<u16>(revision));
}
