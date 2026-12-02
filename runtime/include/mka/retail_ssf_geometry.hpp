#pragma once
#include "mka/retail_renderer_frames.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <span>
#include <string>
#include <vector>

namespace mka::retail {
namespace ssf_geometry_detail {
// Host-sized serialized extent arithmetic, independently testable without a
// multi-gigabyte allocation. A 32-bit source length must not wrap at length+12.
constexpr std::optional<std::size_t> bounded_chunk_end(std::size_t begin,
    std::uint32_t length, std::size_t parent_end) noexcept {
    if(begin>parent_end||parent_end-begin<12||std::size_t(length)>parent_end-begin-12)return {};
    return begin+12+std::size_t(length);
}
}
enum class RetailSsfGeometryError {
    none, range, chunk, version, selection, frame, geometry, material,
    native_geometry_required, unsupported_plugin, topology, allocation, native_exception,
    dma_chain, vif_bounds, unsupported_vif_opcode, unsupported_unpack_format,
    skinned_native_pipe_unsupported
};
struct RetailSsfGeometryFailure {
    RetailSsfGeometryError kind{RetailSsfGeometryError::none};
    const char* operation{""};
    std::size_t offset{};
};
// The optimized profile is a proved serialized attribute/topology format only.
// It does not execute a microprogram or admit its clip, light or raster policy.
enum class RetailSsfNativeTopologyProfile { contiguous, armory_background_single_dual_copy };
struct RetailSsfGeometrySelection {
    std::size_t atomic_index{}, morph_index{};
    // Serialized section coordinate, never a host pointer or inferred PAK base.
    std::uint64_t clump_offset_in_section{};
    RetailSsfNativeTopologyProfile native_topology{RetailSsfNativeTopologyProfile::contiguous};
};
struct RetailSsfGeometryFrame {
    RetailRendererAffine modelling{};
    std::int32_t parent{-1};
    std::uint32_t flags{};
    std::optional<std::uint32_t> hanim_node_id{};
    std::optional<std::uint32_t> hanim_flags{};
};
struct RetailSsfHAnimNode {
    std::uint32_t id{}, index{}, flags{};
};
struct RetailSsfGeometryVertex {
    RetailRendererPoint3 position{}, normal{};
    std::array<float, 2> uv{};
    std::array<std::uint8_t, 4> stored_color{};
    std::array<std::uint16_t, 4> bone_indices{};
    std::array<float, 4> bone_weights{};
    // Keep the signed asset components for source-selected lighting. The
    // diagnostic float normal is retained independently; it uses /127.
    std::optional<std::array<std::int8_t, 3>> quantized_normal;
};
struct RetailSsfSkinData {
    std::uint32_t bone_count{}, used_bone_count{}, max_weights_per_vertex{};
    std::vector<std::uint8_t> used_bones;
    std::vector<RetailRendererAffine> inv_bind_matrices;
    std::vector<std::array<float,16>> full_inverse_bind_matrices;
    std::array<std::uint32_t,4> vertices_by_secondary_influences{};
};
struct RetailSsfGeometryTriangle {
    std::array<std::size_t, 3> vertices{};
    std::size_t material{};
};
// Serialized895303 v5 fields in the read order proved at2136D0. These are
// owned input values, never the retail object's pointers or native draw policy.
// Control bits and scalar meanings need their own consumers before admission.
struct RetailSsfMaterialExtension {
    std::uint16_t version{}, storage_flags{};
    std::uint32_t control_bits{}, color_word{}, tail_word{};
    float scalar_04{}, scalar_0c{}, scalar_10{};
    bool indexed_mode{};
    std::vector<std::uint32_t> indices;
    std::optional<std::array<float, 4>> vector_14;
};
struct RetailSsfGeometryMaterial {
    std::array<std::uint8_t, 4> stored_color{};
    std::array<float, 3> surface{};
    std::uint32_t flags{}, filter_addressing{};
    std::uint32_t texture_mip_metadata{};
    bool textured{};
    std::string texture_name, mask_name;
    // Raw serialized prefix, not the runtime2136D0 field offsets: variable
    // index data can occupy these words. Use source_extension for typed data.
    std::array<std::uint32_t, 7> plugin_words{};
    RetailSsfMaterialExtension source_extension;
    std::array<float, 4> material_ext_vec4{};
    bool has_material_ext_vec4{};
};
struct RetailSsfMorphBound {RetailRendererPoint3 center{};float radius{};};
struct RetailSsfGeometryData {
    std::uint32_t source_atomic_count{},source_light_count{},source_camera_count{};
    std::size_t atomic_index{}, geometry_index{}, frame_index{}, morph_index{}, morph_count{};
    std::uint32_t geometry_flags{}, atomic_flags{};
    std::array<std::uint32_t, 4> atomic_plugin_words{};
    std::vector<RetailSsfGeometryFrame> frames;
    // Preserve serialized node order. The selected retail skin consumer uses
    // this row ordinal for matrices; index is retained as separate metadata.
    std::vector<RetailSsfHAnimNode> hanim_nodes;
    std::optional<std::uint32_t> hanim_hierarchy_flags;
    std::uint32_t hanim_keyframe_size{};
    std::vector<RetailSsfGeometryVertex> vertices;
    std::vector<RetailSsfGeometryTriangle> triangles;
    std::vector<RetailSsfGeometryMaterial> materials;
    std::vector<RetailSsfMorphBound> source_morph_bounds;
    RetailRendererPoint3 bound_center{};
    float bound_radius{};
    bool has_colors{}, has_uv{}, has_normals{};
    bool is_native_ps2_vif{};
    std::size_t adc_strip_breaks{};
    std::uint32_t native_declared_vertex_count{};
    std::uint32_t native_declared_triangle_count{}; // Metadata, not the native packet draw count.
    RetailSsfNativeTopologyProfile native_topology{RetailSsfNativeTopologyProfile::contiguous};
    // Bounded serialized asset data consumed by the real source callbacks.
    // Compact22AEB0 includes its STRUCT header and no generic split trailer.
    std::vector<std::byte> serialized_geometry,geometry_skin_stream,compact_skin_stream,atomic_skin_stream;
    std::optional<RetailSsfSkinData> skin;
    std::optional<std::array<std::uint32_t, 2>> right_to_render;
    std::vector<std::uint32_t> atomic_userdata_words;
};
// CPU decoding of explicitly selected authentic non-native RW geometry inside
// a complete SSF clump. No RW wrapper manufacture, GPU work, animation producer,
// material effect policy, color normalization or retail draw equivalence.
std::optional<RetailSsfGeometryData> decode_retail_ssf_geometry(
    std::span<const std::byte>, RetailSsfGeometrySelection, RetailSsfGeometryFailure&) noexcept;
} // namespace mka::retail
