#pragma once
#include "mka/retail_renderer_frames.hpp"
#include "mka/retail_renderer_textures.hpp"
#include "mka/retail_ssf_texture.hpp"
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
enum class RetailArmoryDepthComparison { less,less_or_equal };
// Explicit caller binding. No unproved retail defaults are synthesized.
struct RetailArmoryRasterState {
    bool depth_write;
    RetailArmoryBlend blend;
    bool alpha_test_ge_one;
    bool depth_test{true};
    RetailArmoryDepthComparison depth_comparison{RetailArmoryDepthComparison::less};
    bool write_alpha{true};
};
enum class RetailArmorySourceBlendBinding { inherited_source_over,unsupported_override };
// A typed, explicitly supplied background-object descriptor snapshot. The
// source constructor alone does not prove later script mutations are absent.
struct RetailArmorySourceRasterDescriptor {
    RetailSsfTextureAlphaClass texture_alpha_class{RetailSsfTextureAlphaClass::unknown};
    float depth_bias{};
    bool disable_depth_write{},disable_depth_test{},extra_control{},direct_callback{};
    bool fog_override{},alternate_cull{},special_priority{};
    RetailArmorySourceBlendBinding blend{RetailArmorySourceBlendBinding::inherited_source_over};
};
struct RetailArmoryLitDraw {
    RetailArmoryLightingMaterial material;
    RetailArmoryRasterState raster;
    std::optional<RetailArmorySourceRasterDescriptor> source_raster;
    NativeRetailTextureHandle source_texture;
    // Source object group selection, resolved from native scene data. Absence
    // denotes the older explicit TEST-light component policy.
    std::optional<std::uint64_t> source_light_mask;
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
std::optional<RetailArmoryRasterState> bind_retail_armory_source_raster(
    const RetailArmorySourceRasterDescriptor&,std::uint8_t live_material_alpha,
    RetailArmoryLightingFailure&) noexcept;
struct RetailSsfGeometryData;
bool admit_retail_armory_geometry(const RetailSsfGeometryData&,RetailArmoryLightingFailure&) noexcept;
// Quantized source per-vertex RGBA, prior to texture modulation/blending.
std::optional<std::array<std::uint8_t,4>> shade_retail_armory_unskinned(
    const RetailArmoryLightingVertex&,const RetailArmoryLightingMaterial&,
    const RetailArmoryLightingEnvironment&,RetailArmoryLightingFailure&) noexcept;
} // namespace mka::retail
