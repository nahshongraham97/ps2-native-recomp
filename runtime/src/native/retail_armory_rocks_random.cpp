#include "mka/retail_armory_rocks_random.hpp"

#include <array>
#include <bit>
#include <limits>

namespace mka::retail {
static_assert(sizeof(float) == sizeof(std::uint32_t) &&
              std::numeric_limits<float>::is_iec559 &&
              std::numeric_limits<float>::digits == 24 &&
              std::numeric_limits<float>::max_exponent == 128 &&
              std::numeric_limits<float>::min_exponent == -125);
namespace {
struct Binding {
    RetailArmoryRocksRandomAdapter adapter;
    std::uint32_t amplitude;
    std::uint32_t span;
};
constexpr auto offset = RetailArmoryRocksRandomAdapter::offset;
constexpr auto nonnegative = RetailArmoryRocksRandomAdapter::nonnegative;
// Source literals plus the retained policy's initial doubled range. The .6
// range has one lower mantissa unit; that first multiply is not host doubling.
constexpr std::array<Binding, 13> bindings{{
    {offset, 0x3D4CCCCDu, 0x3DCCCCCDu},
    {offset, 0x3E4CCCCDu, 0x3ECCCCCDu},
    {offset, 0x3ECCCCCDu, 0x3F4CCCCDu},
    {offset, 0x3F000000u, 0x3F800000u},
    {offset, 0x3F19999Au, 0x3F999999u},
    {offset, 0x41200000u, 0x41A00000u},
    {offset, 0x41700000u, 0x41F00000u},
    {offset, 0x41A00000u, 0x42200000u},
    {nonnegative, 0x3DCCCCCDu, 0x3DCCCCCDu},
    {nonnegative, 0x3E4CCCCDu, 0x3E4CCCCDu},
    {nonnegative, 0x40400000u, 0x40400000u},
    {nonnegative, 0x40840000u, 0x40840000u},
    {nonnegative, 0x41200000u, 0x41200000u},
}};

std::optional<Binding> resolve(
    RetailArmoryRocksRandomAdapter adapter, float amplitude,
    RetailArmoryRocksRandomPolicy policy,
    RetailArmoryRocksRandomFailure& failure) noexcept {
    failure = {};
    if (policy != RetailArmoryRocksRandomPolicy::pinned_aot_finite) {
        failure = {RetailArmoryRocksRandomError::unbound_policy,
                   "rocks random numeric policy"};
        return std::nullopt;
    }
    if (adapter != offset && adapter != nonnegative) {
        failure = {RetailArmoryRocksRandomError::invalid_adapter,
                   "rocks random adapter"};
        return std::nullopt;
    }
    const auto bits = std::bit_cast<std::uint32_t>(amplitude);
    const auto magnitude = bits & 0x7FFFFFFFu;
    if (magnitude == 0) return Binding{adapter, bits, 0};
    if ((magnitude >> 23) == 0 || (magnitude >> 23) == 255) {
        failure = {RetailArmoryRocksRandomError::invalid_value,
                   "rocks random nonnormal amplitude"};
        return std::nullopt;
    }
    if (bits >> 31) {
        failure = {RetailArmoryRocksRandomError::negative_amplitude,
                   "rocks random negative amplitude"};
        return std::nullopt;
    }
    for (const auto& binding : bindings)
        if (binding.adapter == adapter && binding.amplitude == bits)
            return binding;
    failure = {RetailArmoryRocksRandomError::unadmitted_amplitude,
               "rocks random source amplitude binding"};
    return std::nullopt;
}

std::optional<float> mapped(
    const Binding& binding, std::uint32_t word,
    RetailArmoryRocksRandomFailure& failure) noexcept {
    if (binding.span == 0) return std::bit_cast<float>(0u);
    const std::uint32_t sample = word & 65535u;
    if (sample == 0)
        return std::bit_cast<float>(binding.adapter == offset
            ? binding.amplitude | 0x80000000u : 0u);

    // A converted low16 integer has at least eight zero trailing significand
    // bits. Its multiply therefore reduces to this exact <=40-bit product,
    // followed by the source product's 24-significant-bit truncation.
    const std::uint64_t product =
        std::uint64_t((binding.span & 0x7FFFFFu) | 0x800000u) * sample;
    const unsigned product_shift = 40u - std::countl_zero(product);
    const auto product_significand = std::uint32_t(product >> product_shift);

    // Fixed denominator 65535: normalize the rational significand, then round
    // its integer quotient to nearest. An odd denominator cannot make a tie.
    const unsigned ratio_shift =
        product_significand < (65535u << 8) ? 16u : 15u;
    const std::uint64_t numerator =
        std::uint64_t(product_significand) << ratio_shift;
    std::uint32_t quotient = std::uint32_t(numerator / 65535u);
    if ((numerator % 65535u) * 2u > 65535u) ++quotient;
    int exponent = int((binding.span >> 23) & 255u) +
                   int(product_shift) - int(ratio_shift);
    if (quotient == 0x1000000u) { quotient >>= 1; ++exponent; }
    const std::uint32_t ratio =
        (std::uint32_t(exponent) << 23) | (quotient & 0x7FFFFFu);
    if (binding.adapter == nonnegative) return std::bit_cast<float>(ratio);

    // Final offset from this fixed positive amplitude. This closed domain
    // bounds the exponent separation to16; keep exactly the source's one
    // alignment guard bit, then normalize the magnitude difference.
    if (ratio == binding.amplitude) return std::bit_cast<float>(0u);
    const bool negative = ratio < binding.amplitude;
    const auto larger = negative ? binding.amplitude : ratio;
    const auto smaller = negative ? ratio : binding.amplitude;
    const unsigned separation = (larger >> 23) - (smaller >> 23);
    if (separation > 16u) {
        failure = {RetailArmoryRocksRandomError::numeric_bounds,
                   "rocks random offset alignment bound"};
        return std::nullopt;
    }
    const std::uint32_t difference =
        (((larger & 0x7FFFFFu) | 0x800000u) << 1) -
        ((((smaller & 0x7FFFFFu) | 0x800000u) << 1) >> separation);
    if (difference == 0) return std::bit_cast<float>(0u);
    const unsigned cancellation_shift = std::countl_zero(difference) - 7u;
    const auto significand = (difference << cancellation_shift) >> 1;
    const auto result_exponent = (larger >> 23) - cancellation_shift;
    return std::bit_cast<float>((negative ? 0x80000000u : 0u) |
        (result_exponent << 23) | (significand & 0x7FFFFFu));
}
} // namespace

std::optional<float> map_retail_armory_rocks_random_word(
    RetailArmoryRocksRandomAdapter adapter, float amplitude, std::uint32_t word,
    RetailArmoryRocksRandomPolicy policy,
    RetailArmoryRocksRandomFailure& failure) noexcept {
    const auto binding = resolve(adapter, amplitude, policy, failure);
    if (!binding) return std::nullopt;
    return mapped(*binding, word, failure);
}

std::optional<float> sample_retail_armory_rocks_random(
    NativeRetailRandom& random, RetailArmoryRocksRandomAdapter adapter,
    float amplitude, RetailArmoryRocksRandomPolicy policy,
    RetailArmoryRocksRandomFailure& failure) noexcept {
    const auto binding = resolve(adapter, amplitude, policy, failure);
    if (!binding) return std::nullopt;
    RetailRandomFailure random_failure;
    const auto word = random.next(random_failure);
    if (!word) {
        failure = {RetailArmoryRocksRandomError::random,
                   "rocks random shared draw", random_failure};
        return std::nullopt;
    }
    return mapped(*binding, *word, failure);
}

} // namespace mka::retail
