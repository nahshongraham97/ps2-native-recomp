#include "mka/retail_mka_interpolation.hpp"
#include <array>
#include <bit>
#include <cmath>
#include <cstdio>
#include <limits>

using mka::retail::interpolate_retail_mka_rotation;
namespace {
int checks{};
void check(bool condition, const char* message) {
    ++checks;
    if (!condition) { std::fprintf(stderr, "FAIL: %s\n", message); throw message; }
}
bool close(float a, float b, float tolerance = 0.000001f) {
    return std::abs(a - b) <= tolerance;
}
}
int main() {
    try {
        std::puts("MKA_INTERPOLATION_INPUT_READY");std::fflush(stdout);
        using Q = std::array<float, 4>;
        const Q axis{1.0f, 0.0f, 0.0f, 0.0f};
        // 159F70 linear branch: dot >= 0.999 and <= 1.001 means no
        // normalizer. Nonunit output is observable and must be retained.
        const Q nearby{0.9995f, 0.0f, 0.0f, 0.0f};
        const auto linear = interpolate_retail_mka_rotation(axis, nearby, 0.25f);
        check(linear && close((*linear)[0], 0.999625f), "first quaternion owns weight");
        check((*linear)[0] < 0.9999f, "linear output is not unconditionally normalized");
        check(interpolate_retail_mka_rotation(axis, nearby, -2.0f) == nearby,
              "negative weight clamps to next");
        check(interpolate_retail_mka_rotation(axis, nearby, 2.0f) == axis,
              "large weight clamps to previous");
        const auto antipodal = interpolate_retail_mka_rotation(axis, Q{-1,0,0,0}, 0.25f);
        check(antipodal == axis, "negative dot changes next contribution sign");
        const auto normalized = interpolate_retail_mka_rotation(Q{0.8f,0.8f,0,0},
                                                               Q{0.8f,0.8f,0,0}, 0.25f);
        check(normalized && close((*normalized)[0], 0.70710678f) &&
              close((*normalized)[1], 0.70710678f), "dot above 1.001 selects normalizer");
        // Polynomial path, orthogonal keys: the geometric quarter angle
        // bounds the source approximation without copying its implementation.
        const auto quarter = interpolate_retail_mka_rotation(axis, Q{0,1,0,0}, 0.25f);
        check(quarter && close((*quarter)[0], 0.38268343f, 0.0001f) &&
              close((*quarter)[1], 0.92387953f, 0.0001f), "folded polynomial quarter-angle");
        const auto reverse = interpolate_retail_mka_rotation(Q{0,1,0,0}, axis, 0.75f);
        check(reverse && quarter && close((*reverse)[0], (*quarter)[0]) &&
              close((*reverse)[1], (*quarter)[1]), "complementary first weights");
        // Independently evaluated original constant/phase equations. At
        // weight .2 the first phase truncates 52428.8 to 52428; nearest
        // conversion and libm slerp both miss these literal components.
        const auto fifth = interpolate_retail_mka_rotation(axis, Q{0,1,0,0}, 0.2f);
        check(fifth && std::bit_cast<unsigned>((*fifth)[0]) == 0x3e9e36e2u &&
              std::bit_cast<unsigned>((*fifth)[1]) == 0x3f737930u,
              "source-derived toward-zero phase vector");
        check(quarter && std::bit_cast<unsigned>((*quarter)[0]) == 0x3ec3ef17u &&
              std::bit_cast<unsigned>((*quarter)[1]) == 0x3f6c83f9u,
              "source polynomial retains its nonunit quarter-angle result");
        const float nan = std::numeric_limits<float>::quiet_NaN();
        const float infinity = std::numeric_limits<float>::infinity();
        check(!interpolate_retail_mka_rotation(axis, nearby, nan), "nonfinite weight refuses");
        check(!interpolate_retail_mka_rotation(Q{infinity,0,0,0}, axis, 0.5f),
              "nonfinite quaternion refuses");
        check(!interpolate_retail_mka_rotation(Q{1.1f,0,0,0}, axis, 0.5f),
              "outside packed component domain refuses");
        // Exact threshold is inclusive at 0.999; the output retains the
        // direct weighted component, instead of taking acos/sine.
        const float threshold = std::bit_cast<float>(0x3f7fbe77u);
        const auto boundary = interpolate_retail_mka_rotation(axis, Q{threshold,0,0,0}, 0.0f);
        check(boundary && (*boundary)[0] == threshold, "exact linear threshold inclusive");
        const float normalizer_threshold = std::bit_cast<float>(0x3f8020c5u);
        const Q at_normalizer{0.5f, normalizer_threshold - 0.5f, 0, 0};
        const auto at = interpolate_retail_mka_rotation(Q{1,1,0,0}, at_normalizer, 0.0f);
        check(at == at_normalizer, "normalization threshold comparison is strict");
        Q above_normalizer = at_normalizer;
        above_normalizer[1] += 0.000001f;
        const auto above = interpolate_retail_mka_rotation(Q{1,1,0,0}, above_normalizer, 0.0f);
        check(above && close((*above)[0]*(*above)[0]+(*above)[1]*(*above)[1], 1.0f),
              "dot selects normalization even when output is shorter than one");
        std::printf("retail MKA interpolation: %d checks passed\n", checks);
        return 0;
    } catch (...) { return 1; }
}
