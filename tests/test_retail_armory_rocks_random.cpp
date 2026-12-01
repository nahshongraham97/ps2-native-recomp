#include "native_test_sha256.hpp"
#include "mka/retail_armory_rocks_random.hpp"

#include <array>
#include <bit>
#include <cfenv>
#include <cstdint>
#include <iostream>
#include <limits>
#include <optional>
#include <stdexcept>
#include <thread>

#pragma STDC FENV_ACCESS ON

// Retained-AOT-policy component, not physical EE or whole-game equivalence.
// Each SHA below hashes exactly65536 LE32 output words, ascending low16 input.
// Expected bytes were frozen BEFORE candidate authoring; raw vector SHA256:
// d725d1576cae371f0ad1ff05717c171ba30cd8f2d12bdae67d4d006a40d3ec15
// Portable test has no AOT, CPU, FPU, original payload or private-data includes.
namespace {
using namespace mka::retail;
using Adapter = RetailArmoryRocksRandomAdapter;
using Error = RetailArmoryRocksRandomError;
constexpr auto policy = RetailArmoryRocksRandomPolicy::pinned_aot_finite;
static_assert(sizeof(float) == sizeof(std::uint32_t) &&
              std::numeric_limits<float>::is_iec559 &&
              std::numeric_limits<float>::digits == 24 &&
              std::numeric_limits<float>::max_exponent == 128 &&
              std::numeric_limits<float>::min_exponent == -125);
std::size_t checks = 0;
void require(bool condition, const char* message) {
    ++checks;
    if (!condition) throw std::runtime_error(message);
}
float from_bits(std::uint32_t value) { return std::bit_cast<float>(value); }
std::uint32_t bits(float value) { return std::bit_cast<std::uint32_t>(value); }

struct Pair {
    Adapter adapter;
    std::uint32_t amplitude;
    const char* sha256;
    std::uint32_t first_sample;
};
constexpr std::array<Pair, 13> pairs{{
    {Adapter::offset, 0x3D4CCCCDu, "faa1190a580e294ddbbceb4e4beec20ba3e3f74bdf18ca928f5c512f04e1d38e", 0xBD4BE4CCu},
    {Adapter::offset, 0x3E4CCCCDu, "596543c965c9fa53684a18a3a788917cb4056fc96b7439c2a51a7526e954db84", 0xBE4BE4CCu},
    {Adapter::offset, 0x3ECCCCCDu, "2c509141a1771b3a3064c73668bb6efa400101f13f899ec63abf29be074dd639", 0xBECBE4CCu},
    {Adapter::offset, 0x3F000000u, "b388e8d5f06218098112c679d78a6d6fa123321383bf2fb9f61e733598b3b179", 0xBEFEDDFFu},
    {Adapter::offset, 0x3F19999Au, "0a0f4579add3413a95edd2db80a15cd8c681a72d8b8125a02d18bbb3e478ad1f", 0xBF18EB99u},
    {Adapter::offset, 0x41200000u, "f01dee4801d58b19979db62148ff9397f595bdada549013c45cb76d759bc40a0", 0xC11F4ABFu},
    {Adapter::offset, 0x41700000u, "aa05cdd2714101f7fbac889fd7e589199d74e29c2659737135a584b9b58f7cbe", 0xC16EF01Fu},
    {Adapter::offset, 0x41A00000u, "98683b0412e4abdea1cc0734c578174017eccafb4816f73bc8b16801bdb8b2d3", 0xC19F4ABFu},
    {Adapter::nonnegative, 0x3DCCCCCDu, "2706ae7a142e341fb992685cfb0a2114011e426d48b37f15004f17d2830b1bf7", 0x396800E8u},
    {Adapter::nonnegative, 0x3E4CCCCDu, "49d5382e34d59309f51d03195204e7ee495144c846188bcb32c58716c157f870", 0x39E800E8u},
    {Adapter::nonnegative, 0x40400000u, "76bb47fba30c75345ed6e957bc6a71e27bc5a87911228ec8dc500735abd3c270", 0x3BD980DAu},
    {Adapter::nonnegative, 0x40840000u, "3b13f777f5d05c38803f9baca74eb915cd26e3bc4d0c0136dc4fedccfa2b6248", 0x3C158896u},
    {Adapter::nonnegative, 0x41200000u, "ae73a652b900ec621c2c6a9d519a80ceac23e56bd3e3bdae2258073731ab4ea2", 0x3CB540B5u},
}};
struct NearestDifference {
    Adapter adapter;
    std::uint32_t amplitude, word, reference, ordinary_nearest;
};
constexpr std::array<NearestDifference, 3> nearest_differences{{
    {Adapter::offset, 0x3F19999Au, 149u, 0xBF18E6CDu, 0xBF18E6CCu},
    {Adapter::offset, 0x3F000000u, 65u, 0xBEFF7E00u, 0xBEFF7DFFu},
    {Adapter::nonnegative, 0x3DCCCCCDu, 3u, 0x36999A33u, 0x36999A34u},
}};

void check_digests(std::uint32_t high_bits) {
    for (const auto& pair : pairs) {
        NativeTestSha256 digest;
        std::array<unsigned char, 4096> block{};
        std::size_t used = 0;
        for (std::uint32_t low = 0; low < 65536u; ++low) {
            RetailArmoryRocksRandomFailure failure;
            const auto value = map_retail_armory_rocks_random_word(
                pair.adapter, from_bits(pair.amplitude), high_bits | low,
                policy, failure);
            require(value && failure.kind == Error::none,
                    "admitted source random pair refused");
            const auto word = bits(*value);
            for (unsigned byte = 0; byte < 4; ++byte)
                block[used++] = static_cast<unsigned char>(word >> (byte * 8));
            if (used == block.size()) {
                digest.add(block.data(), used);
                used = 0;
            }
        }
        if (used != 0) digest.add(block.data(), used);
        require(digest.finish() == pair.sha256,
                "frozen independent random output SHA256 mismatch");
    }
}

void check_nearest_differences_and_zero() {
    for (const auto& item : nearest_differences) {
        RetailArmoryRocksRandomFailure failure;
        const auto value = map_retail_armory_rocks_random_word(
            item.adapter, from_bits(item.amplitude), item.word, policy, failure);
        require(value && failure.kind == Error::none &&
                bits(*value) == item.reference &&
                item.reference != item.ordinary_nearest,
                "retained policy differs from ordinary nearest golden");
    }
    for (const auto adapter : {Adapter::offset, Adapter::nonnegative})
        for (const auto amplitude : {0u, 0x80000000u})
            for (const auto word : {0u, 65535u, 0xA5A50000u, 0xFFFFFFFFu}) {
                RetailArmoryRocksRandomFailure failure;
                const auto value = map_retail_armory_rocks_random_word(
                    adapter, from_bits(amplitude), word, policy, failure);
                require(value && failure.kind == Error::none && bits(*value) == 0,
                        "signed-zero random mapping bits");
            }
}

// Independent existing integer-RNG fixture case1: fresh owner, SEED1, then NEXT.
// Frozen historical TSV SHA2564077398f...951f94 supplies these three raw words.
constexpr std::uint32_t first_raw = 0x00400091u;
constexpr std::uint32_t second_raw = 0x6708F7F1u;
constexpr std::uint32_t third_raw = 0x53CDC634u;
static_assert(first_raw != second_raw && second_raw != third_raw &&
              first_raw != third_raw);
void seed_one(NativeRetailRandom& random) {
    RetailRandomFailure failure;
    require(random.seed(1u, failure) && failure.kind == RetailRandomError::none,
            "random control seed");
}
void require_next(NativeRetailRandom& random, std::uint32_t expected,
                  const char* message) {
    RetailRandomFailure failure;
    const auto value = random.next(failure);
    require(value && failure.kind == RetailRandomError::none && *value == expected,
            message);
}
void check_shared_sampling() {
    for (const auto& pair : pairs) {
        NativeRetailRandom random;
        seed_one(random);
        RetailArmoryRocksRandomFailure failure;
        const auto value = sample_retail_armory_rocks_random(
            random, pair.adapter, from_bits(pair.amplitude), policy, failure);
        require(value && failure.kind == Error::none &&
                bits(*value) == pair.first_sample,
                "shared first draw maps frozen reference word");
        require_next(random, second_raw, "sample consumes exactly one shared draw");
    }
    for (const auto adapter : {Adapter::offset, Adapter::nonnegative})
        for (const auto amplitude : {0u, 0x80000000u}) {
            NativeRetailRandom random;
            seed_one(random);
            RetailArmoryRocksRandomFailure failure;
            const auto value = sample_retail_armory_rocks_random(
                random, adapter, from_bits(amplitude), policy, failure);
            require(value && failure.kind == Error::none && bits(*value) == 0,
                    "zero sample retains source output bits");
            require_next(random, second_raw,
                         "signed-zero amplitude still consumes exactly one draw");
        }
}

void check_refusals() {
    struct Refusal {
        Adapter adapter;
        std::uint32_t amplitude;
        RetailArmoryRocksRandomPolicy selected_policy;
        Error error;
    };
    const std::array<Refusal, 9> cases{{
        {Adapter::offset, 0x7F800000u, policy, Error::invalid_value},
        {Adapter::offset, 0xFF800000u, policy, Error::invalid_value},
        {Adapter::offset, 0x7FC00001u, policy, Error::invalid_value},
        {Adapter::offset, 1u, policy, Error::invalid_value},
        {Adapter::offset, 0xBF800000u, policy, Error::negative_amplitude},
        {Adapter::offset, 0x3F800000u, policy, Error::unadmitted_amplitude},
        {Adapter::nonnegative, 0x41700000u, policy, Error::unadmitted_amplitude},
        {static_cast<Adapter>(99), 0u, policy, Error::invalid_adapter},
        {Adapter::offset, 0u, static_cast<RetailArmoryRocksRandomPolicy>(99),
         Error::unbound_policy},
    }};
    // These are native boundary refusals outside the admitted source domain,
    // not a claim that the original source adapter refused these arguments.
    for (const auto& item : cases) {
        NativeRetailRandom random;
        seed_one(random);
        RetailArmoryRocksRandomFailure failure;
        const auto value = sample_retail_armory_rocks_random(
            random, item.adapter, from_bits(item.amplitude),
            item.selected_policy, failure);
        require(!value && failure.kind == item.error,
                "named random parameter refusal");
        require_next(random, first_raw, "refused parameter consumes no entropy");
    }
    NativeRetailRandom random;
    seed_one(random);
    RetailArmoryRocksRandomFailure failure;
    std::optional<float> value;
    std::thread other([&] {
        value = sample_retail_armory_rocks_random(
            random, Adapter::offset, from_bits(0x3F000000u), policy, failure);
    });
    other.join();
    require(!value && failure.kind == Error::random &&
            failure.random.kind == RetailRandomError::wrong_thread,
            "shared random wrong-thread refusal");
    require_next(random, first_raw, "wrong thread consumes no entropy");
}
struct RestoreRounding {
    int saved{std::fegetround()};
    ~RestoreRounding() { if (saved != -1) std::fesetround(saved); }
};
} // namespace

int main() {
    std::cout << "NATIVE_ARMORY_ROCKS_RANDOM_READY\n" << std::flush;
    try {
        RestoreRounding restore;
        require(restore.saved != -1, "read host rounding mode");
        require(std::fesetround(FE_TONEAREST) == 0, "set nearest rounding mode");
        check_digests(0u);
        check_nearest_differences_and_zero();
        check_shared_sampling();
        check_refusals();
        require(std::fesetround(FE_DOWNWARD) == 0, "set downward rounding mode");
        // Same frozen digests, now with different host rounding and high bits.
        check_digests(0xA5A50000u);
        std::cout << "PASS retained-AOT random policy: 13 pairs x65536, "
                     "nearest/downward, controls; checks=" << checks << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "ARMORY_ROCKS_RANDOM_ASSERTION: " << error.what() << '\n';
        return 1;
    }
}
