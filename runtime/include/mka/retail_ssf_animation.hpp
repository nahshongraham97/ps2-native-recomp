#pragma once
#include "mka/retail_ssf_geometry.hpp"
#include "mka/retail_ssf_skin_binding.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <span>
#include <string>
#include <vector>

namespace mka::retail {

enum class RetailSsfAnimationError {
    none, range, chunk, version, format, duration, track, keyframe,
    interpolation, hierarchy, allocation, native_exception,
    unsupported_keyframe_compression, unsupported_track_type,
    unsupported_sampling_mode, unbound_retail_bone_mapping
};

struct RetailSsfAnimationFailure {
    RetailSsfAnimationError kind{RetailSsfAnimationError::none};
    const char* operation{""};
    std::size_t offset{};
};

// A single keyframe for one bone track: time + rotation quaternion + translation.
struct RetailSsfKeyframe {
    float time{};
    std::array<float, 4> rotation{}; // quaternion (x, y, z, w)
    std::array<float, 3> translation{};
};

// One animated bone track: a sequence of keyframes.
struct RetailSsfAnimationTrack {
    // 15A310: low16 selects the retail model slot; bits16..19 select
    // another model. Neither is a FrameList index or an HAnim node ID.
    std::uint32_t node_id{};
    std::uint32_t raw_target{};
    std::uint32_t target_model{};
    std::uint32_t track_type{};
    std::vector<RetailSsfKeyframe> keyframes;
};

// A decoded retail animation clip.
struct RetailSsfAnimationData {
    std::string name;
    std::uint32_t duration_frames{};
    std::uint32_t format_flags{};
    std::uint32_t track_count{};
    std::vector<RetailSsfAnimationTrack> tracks;
    std::size_t serialized_bytes{};
    std::size_t track_payload_end{};
    std::array<std::uint32_t, 7> opaque_header_words{}; // +20..+38
};

// Evaluate all tracks at frame index t. Returns per-track interpolated
// rotation and translation. Fail-closed on out-of-range or non-finite results.
struct RetailSsfPoseSample {
    std::uint32_t node_id{};
    std::uint32_t target_model{};
    std::uint32_t track_type{};
    std::array<float, 4> rotation{}; // interpolated quaternion
    std::array<float, 3> translation{};
};

std::optional<std::vector<RetailSsfPoseSample>> evaluate_retail_ssf_animation(
    const RetailSsfAnimationData&, float frame, RetailSsfAnimationFailure&) noexcept;

// Explicit MKA v0B sparse type1/type4 input, obtained from a bounded named
// SEC class3/type5 record. Art SEC type3 is texture data and is refused.
// Unknown versions, tracks and frame-packed sampling remain named errors.
std::optional<RetailSsfAnimationData> decode_retail_ssf_animation(
    std::span<const std::byte>, RetailSsfAnimationFailure&) noexcept;

// The source model-slot/remap/resource-row-to-HAnim/RpSkin join must be
// recovered first. This boundary currently refuses by name, rather than
// equating source model slots, FrameList order and palette indices.
std::optional<std::vector<RetailRendererAffine>> compose_retail_ssf_skin_palette(
    const RetailSsfAnimationData&,
    const std::vector<RetailSsfGeometryFrame>& frames,
    const RetailSsfSkinData& skin,
    float frame,
    RetailSsfAnimationFailure&) noexcept;

// Source-node basis: constructor identity local quaternion, negative
// SkinToBone segment offsets, parent quaternion product and alias matrix copy.
// Only the explicitly selected unmirrored/no-remap diagnostic is admitted.
std::optional<std::vector<RetailRendererAffine>> evaluate_retail_ssf_bound_world(
    const RetailSsfAnimationData&, const RetailSsfSkinBinding&, const RetailSsfSkinData&,
    float frame, RetailSsfAnimationFailure&) noexcept;
std::optional<std::vector<RetailRendererAffine>> compose_retail_ssf_skin_palette(
    const RetailSsfAnimationData&, const RetailSsfSkinBinding&, const RetailSsfSkinData&,
    float frame, RetailSsfAnimationFailure&) noexcept;

} // namespace mka::retail
