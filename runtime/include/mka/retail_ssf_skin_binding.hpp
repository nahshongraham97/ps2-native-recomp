#pragma once
#include "mka/retail_ssf_geometry.hpp"
#include <optional>
#include <span>
#include <string>
#include <vector>

namespace mka::retail {
// A diagnostic selects these otherwise live playback/model predicates explicitly.
// No value here claims to recover the player's mirror/remap state.
enum class RetailSsfSkinBindingPolicy { unbound_retail, diagnostic_unmirrored_no_remap };
struct RetailSsfSkinBindingSelection {
    std::size_t module_section_index{};
    std::string class_variable_name;
    std::uint32_t expected_class_script_id{};
    std::uint32_t class_field_offset{};
    RetailSsfSkinBindingPolicy policy{RetailSsfSkinBindingPolicy::unbound_retail};
};
struct RetailSsfModelSlotKeys {
    std::string class_variable_name, key_variable_name;
    std::uint32_t class_script_id{}, class_field_offset{};
    std::size_t class_payload_offset{}, key_payload_offset{};
    std::vector<std::uint32_t> keys; // excludes the checked zero terminator
};
struct RetailSsfBoundNode {
    std::size_t model_slot{};
    std::optional<std::size_t> parent_row, alias_row;
};
struct RetailSsfSkinBinding {
    RetailSsfSkinBindingPolicy policy{RetailSsfSkinBindingPolicy::unbound_retail};
    RetailSsfModelSlotKeys source_keys;
    std::vector<RetailSsfBoundNode> nodes; // serialized HAnim row / RpSkin matrix ordinal
    std::vector<std::optional<std::size_t>> model_slot_rows;
};
struct RetailSsfSkinBindingFailure { const char* operation{""}; std::size_t offset{}; };
std::optional<std::vector<std::size_t>> retail_ssf_parent_first_frame_order(
    std::span<const RetailSsfGeometryFrame>, RetailSsfSkinBindingFailure&) noexcept;
std::optional<RetailSsfModelSlotKeys> recover_retail_ssf_model_slot_keys(
    std::span<const std::byte>, const RetailSsfSkinBindingSelection&, RetailSsfSkinBindingFailure&) noexcept;
std::optional<RetailSsfSkinBinding> bind_retail_ssf_skin_rows(
    const RetailSsfGeometryData&, RetailSsfModelSlotKeys,
    RetailSsfSkinBindingPolicy, RetailSsfSkinBindingFailure&) noexcept;
} // namespace mka::retail
