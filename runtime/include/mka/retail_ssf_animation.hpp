#pragma once
#include "mka/retail_ssf_geometry.hpp"
#include "mka/retail_ssf_skin_binding.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <memory>
#include <span>
#include <string>
#include <vector>
#include <variant>

namespace mka::retail {

enum class RetailSsfAnimationError {
    none, range, chunk, version, format, duration, track, keyframe,
    interpolation, hierarchy, allocation, native_exception,
    unsupported_keyframe_compression, unsupported_track_type,
    unsupported_sampling_mode, unbound_retail_bone_mapping,
    unbound_linked_animation_control, unbound_selector_lookup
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

// MKA directory track5, not SEC resource type5 or the clip's event table.
// 15A310 consumes LHU time, then byte+3 as selector. Byte+2 participates
// only in the FFFF marker test and must not be discarded or interpreted.
struct RetailMkaSelectorKey {
    std::uint16_t time{};
    std::uint8_t marker_low{}, selector{};
    bool is_marker() const noexcept { return marker_low==0xff && selector==0xff; }
    bool operator==(const RetailMkaSelectorKey&) const = default;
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
    std::vector<RetailMkaSelectorKey> selector_keys;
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

struct RetailMkaSelectorSample {
    std::uint32_t node_id{}, target_model{};
    RetailMkaSelectorKey previous{}, next{};
    float next_weight{1.0f};
    bool crossfade{};
};
using RetailMkaSample = std::variant<RetailSsfPoseSample, RetailMkaSelectorSample>;

// Samples in serialized directory order. This does not execute controls.
// The pose-only API refuses track5; a caller must resolve/dispatch its
// linked-animation effects before treating a complete frame as applied.
std::optional<std::vector<RetailMkaSample>> sample_retail_ssf_animation_frame(
    const RetailSsfAnimationData&, float frame, RetailSsfAnimationFailure&) noexcept;

using RetailMkaClip = std::shared_ptr<const RetailSsfAnimationData>;
struct RetailMkaLinkedSelectionState {
    RetailMkaClip current_clip, pending_previous, pending_next;
    float next_weight{1.0f}, layer_weight{1.0f};
    std::uint32_t options{};
};
struct RetailMkaLinkedSelectionPair {
    std::shared_ptr<RetailMkaLinkedSelectionState> primary, secondary;
};
struct RetailMkaLinkedSelectionBindings {
    // Unknown native state must never stand in for a proved absent source
    // owner/model. A real supplier is still required for gameplay admission.
    bool source_context_bound{};
    bool owner_present{}, model_present{}, node_present{};
    std::size_t source_slot_count{};
    bool secondary_pass{}, mirrored_or_remapped{};
    RetailMkaLinkedSelectionPair channel_10, channel_18, channel_19, channel_48, channel_55;
    std::span<const RetailMkaClip> shared_clips, local_clips;
};
enum class RetailMkaSelectionDisposition { source_skipped, requires_native_dispatch };
struct RetailMkaLinkedSelectionRequest {
    RetailMkaSelectionDisposition disposition{RetailMkaSelectionDisposition::source_skipped};
    std::shared_ptr<RetailMkaLinkedSelectionState> destination;
    RetailMkaClip previous_clip, next_clip;
    float next_weight{}, layer_weight{};
    std::uint32_t options{};
};

// Pure request preparation: keep existing pending fields for selectors that
// fail the source's unsigned table limit. A request is NOT a completed
// 159660 task, recursive sampling or a dispatched native gameplay effect.
std::optional<RetailMkaLinkedSelectionRequest> prepare_retail_mka_linked_selection(
    const RetailMkaSelectorSample&, std::uint32_t playback_flags, float layer_weight,
    const RetailMkaLinkedSelectionBindings&, RetailSsfAnimationFailure&) noexcept;

std::optional<std::vector<RetailSsfPoseSample>> evaluate_retail_ssf_animation(
    const RetailSsfAnimationData&, float frame, RetailSsfAnimationFailure&) noexcept;

// Explicit MKA v0B sparse type1/type4/type5 input, obtained from a bounded named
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
