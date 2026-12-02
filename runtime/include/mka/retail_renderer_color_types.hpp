#pragma once
#include <cstdint>

namespace mka::retail {

struct RetailRendererRgbaColor {
    std::uint8_t r{255};
    std::uint8_t g{255};
    std::uint8_t b{255};
    std::uint8_t a{255};

    constexpr bool operator==(const RetailRendererRgbaColor& other) const noexcept {
        return r == other.r && g == other.g && b == other.b && a == other.a;
    }
    constexpr bool operator!=(const RetailRendererRgbaColor& other) const noexcept {
        return !(*this == other);
    }
};

struct RetailRendererSurfaceProperties {
    float ambient{1.0f};
    float specular{1.0f};
    float diffuse{1.0f};

    constexpr bool operator==(const RetailRendererSurfaceProperties& other) const noexcept {
        return ambient == other.ambient && specular == other.specular && diffuse == other.diffuse;
    }
    constexpr bool operator!=(const RetailRendererSurfaceProperties& other) const noexcept {
        return !(*this == other);
    }
};

} // namespace mka::retail
