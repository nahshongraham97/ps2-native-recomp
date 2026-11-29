#include "mka/retail_mka_interpolation.hpp"
#include <bit>
#include <cmath>
#include <cstdint>

namespace mka::retail {
namespace {
constexpr float constant(std::uint32_t bits) noexcept {
    return std::bit_cast<float>(bits);
}
// Explicit stages preserve instruction ordering without compiler contraction.
// These are native arithmetic, with no guest FPU state or instruction executor.
float multiply(float a, float b) noexcept { volatile float v = a * b; return v; }
float add(float a, float b) noexcept { volatile float v = a + b; return v; }
float polynomial_step(float x, float slope, float intercept) noexcept {
    return add(multiply(x, slope), intercept);
}

// Positive half of 159C70; 159F70 takes abs(dot) before its call.
float angle_from_dot(float x) noexcept {
    if (constant(0x3f533333u) < x) {
        if (x <= constant(0x3f69374cu))
            return polynomial_step(x, constant(0xc0029ac8u), constant(0x40122fecu));
        if (x <= constant(0x3f733333u))
            return polynomial_step(x, constant(0xc030690du), constant(0x403bea8fu));
        if (x <= constant(0x3f7c6a7fu))
            return polynomial_step(x, constant(0xc0856c14u), constant(0x4088ea0eu));
        if (x < 1.0f)
            return polynomial_step(x, constant(0xc13f6db8u), constant(0x413f6db8u));
        return 0.0f;
    }
    const float square = multiply(x, x);
    float p = polynomial_step(square, constant(0xbc8e2762u), constant(0xbcb745d1u));
    p = polynomial_step(square, p, constant(0xbcf8e38eu));
    p = polynomial_step(square, p, constant(0xbd36db6eu));
    p = polynomial_step(square, p, constant(0xbd99999au));
    p = polynomial_step(square, p, constant(0xbe2aaaabu));
    p = polynomial_step(square, p, -1.0f);
    return polynomial_step(x, p, constant(0x3fc90fdbu));
}

float folded_sine(float angle) noexcept {
    // CVT.W.S is toward zero (EE manual v6 p356), not nearest integer.
    // Callers provide angle in [0,pi/2], so the conversion cannot overflow.
    const auto phase = static_cast<std::uint32_t>(
        static_cast<std::int32_t>(multiply(angle, constant(0x4822f983u))));
    std::uint32_t reduced = phase & 0x3ffffu;
    if ((phase & 0x40000u) != 0) reduced = 0x40000u - reduced;
    const float unit = constant((phase & 0x80000u) != 0 ? 0xb6c90fdbu : 0x36c90fdbu);
    const float x = multiply(static_cast<float>(reduced), unit);
    const float square = multiply(x, x);
    float p = polynomial_step(square, constant(0xb9491414u), constant(0x3c088889u));
    p = polynomial_step(square, p, constant(0xbe2aaaabu));
    p = polynomial_step(square, p, 1.0f);
    return multiply(x, p);
}
}

std::optional<std::array<float, 4>> interpolate_retail_mka_rotation(
    const std::array<float, 4>& previous,
    const std::array<float, 4>& next,
    float previous_weight) noexcept {
    if (!std::isfinite(previous_weight)) return {};
    for (unsigned i = 0; i < 4; ++i)
        if (!std::isfinite(previous[i]) || !std::isfinite(next[i]) ||
            std::abs(previous[i]) > 1.0f || std::abs(next[i]) > 1.0f) return {};
    if (previous_weight < 0.0f) previous_weight = 0.0f;
    if (previous_weight > 1.0f) previous_weight = 1.0f;
    const float next_fraction = 1.0f - previous_weight;
    float dot = multiply(previous[0], next[0]);
    for (unsigned i = 1; i < 4; ++i) dot = add(dot, multiply(previous[i], next[i]));
    float next_sign = 1.0f;
    if (dot < 0.0f) { dot = -dot; next_sign = -1.0f; }
    float first = previous_weight;
    float second = multiply(next_fraction, next_sign);
    if (dot < constant(0x3f7fbe77u)) {
        const float angle = angle_from_dot(dot);
        const float denominator = folded_sine(angle);
        if (denominator == 0.0f || !std::isfinite(denominator)) return {};
        const float inverse_sine = 1.0f / denominator;
        first = multiply(inverse_sine, folded_sine(multiply(previous_weight, angle)));
        second = multiply(multiply(inverse_sine,
                                  folded_sine(multiply(next_fraction, angle))), next_sign);
    }
    std::array<float, 4> out{};
    for (unsigned i = 0; i < 4; ++i)
        out[i] = add(multiply(previous[i], first), multiply(next[i], second));
    // 159C70 does not overwrite f12. The predicate uses abs(input dot),
    // not the output length. Direct/exact-key sampling bypasses this helper.
    if (constant(0x3f8020c5u) < dot) {
        float squared_length = multiply(out[0], out[0]);
        for (unsigned i = 1; i < 4; ++i)
            squared_length = add(squared_length, multiply(out[i], out[i]));
        if (squared_length > 0.0f) {
            const float inverse_length = 1.0f / std::sqrt(squared_length);
            for (auto& component : out) component = multiply(component, inverse_length);
        }
    }
    for (const float component : out) if (!std::isfinite(component)) return {};
    return out;
}
}
