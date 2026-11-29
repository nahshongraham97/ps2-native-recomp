#pragma once
#include <array>
#include <optional>

namespace mka::retail {
// Recovered 159F70 control flow for finite packed quaternion components in
// [-1,1]. The weight belongs to previous; zero selects next. Input weight is
// clamped. Outputs retain retail's conditional normalization policy.
// Native float evaluation is component-tested, not EE bit-equivalence proof.
std::optional<std::array<float, 4>> interpolate_retail_mka_rotation(
    const std::array<float, 4>& previous,
    const std::array<float, 4>& next,
    float previous_weight) noexcept;
}
