#pragma once
#include "mka/retail_renderer_color_types.hpp"
#include "mka/retail_renderer_frames.hpp"
#include "mka/retail_renderer_textures.hpp"
#include <cstdint>
#include <memory>
#include <optional>

namespace mka::retail {
// The source field points to an RpLight, not its game wrapper. Its producer
// and lighting implementation remain separate owners; no guest pointer or
// diagnostic light identifier can manufacture this native identity.
class NativeRetailRendererLight;
class NativeRetailRendererLights;
class NativeRetailSpecularLightHandle final {
public:
    NativeRetailSpecularLightHandle() noexcept = default;
    bool empty() const noexcept { return !assigned_; }
    bool same_identity(const NativeRetailSpecularLightHandle& other) const noexcept {
        return assigned_ && other.assigned_ &&
            !record_.owner_before(other.record_) && !other.record_.owner_before(record_);
    }
private:
    friend class NativeRetailRendererLights;
    explicit NativeRetailSpecularLightHandle(std::weak_ptr<NativeRetailRendererLight> record) noexcept
        : record_(std::move(record)), assigned_(true) {}
    std::weak_ptr<NativeRetailRendererLight> record_;
    bool assigned_{};
};

// Logical fields established by 2DFB70/2DFC20 and their consumers. This is
// deliberately not the source48-byte extension layout. The optional saved
// surface is unproduced until the actual218520 producer captures it.
struct NativeRetailSpecularMaterialValues {
    NativeRetailSpecularLightHandle light;
    NativeRetailRendererFrameHandle camera_frame;
    NativeRetailTextureHandle texture;
    NativeRetailTextureHandle saved_texture;
    std::optional<RetailRendererSurfaceProperties> saved_surface;
    std::uint32_t auxiliary_state{};
    std::uint32_t gloss_bits{};
    RetailRendererRgbaColor tint;
    std::uint32_t auxiliary_word{};
    std::uint32_t flags{};
};

void initialize_specular_material_2dfb70(NativeRetailSpecularMaterialValues&) noexcept;
void copy_specular_material_2dfc20(NativeRetailSpecularMaterialValues& destination,
                                 const NativeRetailSpecularMaterialValues& source) noexcept;

// Logical fields established by 2DFA80/2DFAB0/2DFB00 (Geometry 0x01FF).
struct NativeRetailSpecularGeometryValues {
    std::shared_ptr<const void> precomputed_buffer;
    std::int32_t material_index{-1};
};

void initialize_specular_geometry_2dfa80(NativeRetailSpecularGeometryValues&) noexcept;
void destroy_specular_geometry_2dfab0(NativeRetailSpecularGeometryValues&) noexcept;
void copy_specular_geometry_2dfb00(NativeRetailSpecularGeometryValues& destination,
                                 const NativeRetailSpecularGeometryValues& source) noexcept;
} // namespace mka::retail
