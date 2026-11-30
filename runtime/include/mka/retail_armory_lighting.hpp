#pragma once
#include "mka/retail_renderer_frames.hpp"
#include <array>
#include <cstdint>
#include <optional>
namespace mka::retail {
// Source-selected unskinned Armory material inputs; no device/register state.
struct RetailArmoryLightingMaterial {
    std::array<std::uint8_t,4> color;
    float ambient,diffuse;
    bool textured;
};
enum class RetailArmoryBlend { opaque,source_over };
// Explicit caller binding. No unproved retail defaults are synthesized.
struct RetailArmoryRasterState {
    bool depth_write;
    RetailArmoryBlend blend;
    bool alpha_test_ge_one;
};
struct RetailArmoryLitDraw {
    RetailArmoryLightingMaterial material;
    RetailArmoryRasterState raster;
};
struct RetailArmoryLightingEnvironment {
    RetailRendererAffine inverse_object_frame;
    std::array<float,3> ambient;
    std::array<float,3> directional_color;
    RetailRendererPoint3 directional_at;
};
struct RetailArmoryLightingVertex {
    std::array<std::int8_t,3> normal;
    std::array<std::uint8_t,4> color;
};
struct RetailArmoryLightingFailure { const char* operation=""; };
struct RetailSsfGeometryData;
bool admit_retail_armory_geometry(const RetailSsfGeometryData&,RetailArmoryLightingFailure&) noexcept;
// Quantized source per-vertex RGBA, prior to texture modulation/blending.
std::optional<std::array<std::uint8_t,4>> shade_retail_armory_unskinned(
    const RetailArmoryLightingVertex&,const RetailArmoryLightingMaterial&,
    const RetailArmoryLightingEnvironment&,RetailArmoryLightingFailure&) noexcept;
} // namespace mka::retail
