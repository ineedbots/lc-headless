#include "pch.hpp"
#include "Cache/CacheCrcs.hpp"
#include "Cache/Type/GameCache_s.hpp"
#include "Io/Packet.hpp"
#include "Config/Type/Revision_e.hpp"

#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>
#include <catch2/matchers/catch_matchers_string.hpp>

TEST_CASE("Server CRC tables preserve signed values and validate the complete response", "[CacheCrcs]")
{
    const auto revision = GENERATE(Revision_e::Rev225, Revision_e::Rev274, Revision_e::Rev289, Revision_e::Rev291);
    const auto expected = std::array<s32, GameCache_s::CRC_COUNT>{0, -1, 123, -2147483647 - 1, 2147483647, 5, 6, 7, 8};
    auto packet = Packet{};
    auto checksum = u32{1234};
    for (const auto crc : expected)
    {
        packet.P4(crc);
        checksum = (checksum << 1) + static_cast<u32>(crc);
    }

    if (revision >= Revision_e::Rev274)
    {
        packet.P4(std::bit_cast<s32>(checksum));
    }

    CHECK(CacheCrcs::Decode(packet.GetData(), revision) == expected);

    auto bytes = std::vector<u8>(packet.GetData().begin(), packet.GetData().end());
    if (revision >= Revision_e::Rev274)
    {
        bytes.back() ^= 1;
        CHECK_THROWS_WITH(CacheCrcs::Decode(bytes, revision), "CRC response checksum mismatch");
    }

    bytes.pop_back();
    CHECK_THROWS_AS(CacheCrcs::Decode(bytes, revision), std::runtime_error);
    bytes.resize(41);
    CHECK_THROWS_AS(CacheCrcs::Decode(bytes, revision), std::runtime_error);
    CHECK_THROWS_AS(CacheCrcs::Decode({}, revision), std::runtime_error);
    bytes.resize(revision == Revision_e::Rev225 ? 40 : 36);
    CHECK_THROWS_AS(CacheCrcs::Decode(bytes, revision), std::runtime_error);
}
