#include "mka/retail_specular_state.hpp"

namespace mka::retail {
void initialize_specular_material_2dfb70(NativeRetailSpecularMaterialValues& value) noexcept {
    value.texture = {};
    value.saved_texture = {};
    value.light = {};
    value.camera_frame = {};
    // The original does not write its three saved-surface fields.
    value.auxiliary_state = 0;
    value.gloss_bits = 0;
    value.tint = {255, 255, 255, 255};
    value.auxiliary_word = 0;
    value.flags = 0;
}

void copy_specular_material_2dfc20(NativeRetailSpecularMaterialValues& destination,
                                 const NativeRetailSpecularMaterialValues& source) noexcept {
    // Preserve the source store order and shallow native identities. Neither
    // this callback nor the source literal no-effect destructor adds/releases
    // a Texture reference. The remaining destination fields are untouched.
    destination.camera_frame = source.camera_frame;
    destination.light = source.light;
    destination.texture = source.texture;
    destination.gloss_bits = source.gloss_bits;
    destination.tint = source.tint;
    destination.flags = source.flags;
}

void initialize_specular_geometry_2dfa80(NativeRetailSpecularGeometryValues& value) noexcept {
    value.precomputed_buffer.reset();
    value.material_index = -1;
}

void destroy_specular_geometry_2dfab0(NativeRetailSpecularGeometryValues& value) noexcept {
    value.precomputed_buffer.reset();
}

void copy_specular_geometry_2dfb00(NativeRetailSpecularGeometryValues& destination,
                                 const NativeRetailSpecularGeometryValues& source) noexcept {
    // 2DFB00 frees destination's existing precomputed buffer (resetting the
    // shared handle) and copies both slots shallowly from source.
    destination.precomputed_buffer.reset();
    destination.precomputed_buffer = source.precomputed_buffer;
    destination.material_index = source.material_index;
}
} // namespace mka::retail
