#pragma once
#include "mka/content_volume.hpp"
#include "mka/retail_renderer_world.hpp"
#include <array>
#include <cstdint>
#include <optional>
#include <span>
#include <string>
#include <string_view>
#include <vector>

namespace mka::retail {

// Offline authoring resolves the source module's references into ordinary
// native asset indices and behaviors. No executable address or script token
// crosses this boundary.
enum class RetailSceneLightBehavior : std::uint32_t {
    fixed = 0, follow_player_zero = 1, oppose_player_zero = 2
};
struct RetailSceneLightDefinition {
    std::string key;
    RetailWorldLightType kind{};
    RetailSceneLightBehavior behavior{};
    // Authored metadata retained verbatim. The ambient producer does not
    // consume this field; it is not an ambient object's activation mask.
    std::uint64_t object_light_mask{};
    std::array<float,4> color{};
    std::array<float,3> initial_euler{};
};
struct RetailSceneLightGroup {
    std::uint64_t mask{};
    // Null slots and list order are authored data. An empty triplet is
    // distinct from an absent group or an unbound common owner.
    std::vector<std::optional<std::size_t>> definitions;
};
struct RetailSceneLightingAsset {
    std::uint64_t background_mask{};
    std::vector<RetailSceneLightDefinition> definitions;
    std::vector<RetailSceneLightGroup> groups;
    std::vector<std::uint64_t> required_common_groups;
};
enum class RetailSceneLightingError {
    none, content, format, bounds, unsupported_kind, unsupported_behavior,
    invalid_value, duplicate_key, invalid_group, unbound_common,
    unbound_player, unbound_frame, owner, wrong_thread, retired,
    allocation, native_exception
};
struct RetailSceneLightingFailure {
    RetailSceneLightingError kind{RetailSceneLightingError::none};
    const char* operation{""};
    content::ContentVolumeFailure content{};
};

// MKARLIT1 is a native authoring format, not a serialized console object.
// Every count, string and reference is bounded by this exact resource.
std::optional<RetailSceneLightingAsset> decode_retail_scene_lighting_asset(
    std::span<const std::byte>, RetailSceneLightingFailure&) noexcept;
std::optional<RetailSceneLightingAsset> load_retail_scene_lighting_asset(
    const content::NativeContentVolume&, std::string_view resource_key,
    RetailSceneLightingFailure&) noexcept;

} // namespace mka::retail
