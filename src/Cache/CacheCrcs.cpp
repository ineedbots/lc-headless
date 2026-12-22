#include "pch.hpp"
#include "CacheCrcs.hpp"

#include "Type/GameCache_s.hpp"
#include "../Config/Type/Revision_e.hpp"
#include "../Io/Packet.hpp"

std::array<s32, GameCache_s::CRC_COUNT> CacheCrcs::Decode(std::span<const u8> bytes, Revision_e revision)
{
    const auto hasChecksum = revision >= Revision_e::Rev274;
    const auto expectedSize = (GameCache_s::CRC_COUNT + (hasChecksum ? 1 : 0)) * sizeof(s32);
    if (bytes.size() != expectedSize)
    {
        throw std::runtime_error{std::format("CRC response for revision {} must contain nine CRCs{} ({} bytes)", static_cast<u16>(revision), hasChecksum ? " and a checksum" : "", expectedSize)};
    }

    auto packet = Packet{bytes};
    auto crcs = std::array<s32, GameCache_s::CRC_COUNT>{};
    auto checksum = u32{1234};
    for (auto& crc : crcs)
    {
        crc = packet.G4();
        checksum = (checksum << 1) + static_cast<u32>(crc);
    }

    if (hasChecksum && static_cast<u32>(packet.G4()) != checksum)
    {
        throw std::runtime_error{"CRC response checksum mismatch"};
    }

    return crcs;
}
