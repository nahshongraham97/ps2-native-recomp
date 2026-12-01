#pragma once

#include "mka/retail_random.hpp"

#include <cstdint>
#include <optional>

namespace mka::retail {

enum class RetailArmoryRocksRandomAdapter { offset, nonnegative };
enum class RetailArmoryRocksRandomPolicy { pinned_aot_finite };
enum class RetailArmoryRocksRandomError {
    none, unbound_policy, invalid_adapter, invalid_value,
    negative_amplitude, unadmitted_amplitude, random, numeric_bounds
};
struct RetailArmoryRocksRandomFailure {
    RetailArmoryRocksRandomError kind{RetailArmoryRocksRandomError::none};
    const char* operation{""};
    RetailRandomFailure random{};
};

// Closed scalar mapping for the authenticated rocks amplitudes under an explicit
// retained-AOT numeric policy. This is neither general floating-point arithmetic
// nor a claim of physical EE equivalence. Unknown amplitudes refuse by name.
std::optional<float> map_retail_armory_rocks_random_word(
    RetailArmoryRocksRandomAdapter, float amplitude, std::uint32_t word,
    RetailArmoryRocksRandomPolicy, RetailArmoryRocksRandomFailure&) noexcept;

// Validate before consuming entropy, then consume exactly one shared raw draw,
// including either signed-zero amplitude. No seed, retry or private generator.
std::optional<float> sample_retail_armory_rocks_random(
    NativeRetailRandom&, RetailArmoryRocksRandomAdapter, float amplitude,
    RetailArmoryRocksRandomPolicy, RetailArmoryRocksRandomFailure&) noexcept;

} // namespace mka::retail
