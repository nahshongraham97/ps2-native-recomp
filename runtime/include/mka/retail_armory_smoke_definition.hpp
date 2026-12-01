#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <span>
#include <string_view>

namespace mka::retail {
enum class RetailArmorySmokeDefinitionError {
    none, truncated, unsupported_header, invalid_table_range, invalid_name,
    invalid_schema, invalid_link, unsupported_definition, unsupported_literal,
    unsupported_program, unsupported_module, verification_unavailable,
    allocation, native_exception
};
struct RetailArmorySmokeDefinitionFailure {
    RetailArmorySmokeDefinitionError kind{RetailArmorySmokeDefinitionError::none};
    const char* operation{""};
};

// Original words, not host floating-point results. The fixed smoke program's
// retained-AOT numeric policy separately constructs and samples the ranges.
struct RetailArmorySmokeDefinitionValues {
    std::uint32_t emitter_count{}, particle_capacity{};
    std::int32_t source_queue_key{};
    std::array<std::uint32_t,3> emitter_origin_words{};
    std::array<std::uint32_t,3> position_center_words{}, position_spread_words{};
    std::array<std::uint32_t,3> velocity_center_words{}, velocity_spread_words{};
    std::uint32_t duration_word{}, rate_word{};
    std::uint32_t size_center_word{}, size_span_word{};
    std::uint32_t angle_center_word{}, angle_span_word{};
    std::array<std::uint32_t,4> rgba_words{};
    std::array<std::uint32_t,2> initial_uv_words{};
    std::uint32_t size_delta_word{}, frame_period_word{}, frame_count{}, frame_mode{};
    std::uint32_t fade_start_word{}, fade_duration_word{}, fade_from{}, fade_to{};
    std::uint32_t kill_age_word{}, atlas_width_fraction_word{}, atlas_scale_word{};
};

// Only decode can create this capability. It copies values and keeps no view
// of the caller's module bytes. Copies remain authenticated definitions.
class NativeRetailArmorySmokeDefinition final {
public:
    NativeRetailArmorySmokeDefinition(const NativeRetailArmorySmokeDefinition& other) noexcept : values_(other.values_) {}
    NativeRetailArmorySmokeDefinition& operator=(const NativeRetailArmorySmokeDefinition&) noexcept = default;
    static std::optional<NativeRetailArmorySmokeDefinition> decode(
        std::span<const std::byte>, RetailArmorySmokeDefinitionFailure&) noexcept;
    const RetailArmorySmokeDefinitionValues& values() const & noexcept { return values_; }
    const RetailArmorySmokeDefinitionValues& values() const && = delete;
    // The art directory owns this name; the source texture wrapper is empty.
    static constexpr std::string_view texture_directory_name() noexcept { return "ARMORY_SMOKEPUFF"; }
    static constexpr std::string_view resource_name() noexcept { return "rock_crush_smoke"; }
private:
    explicit NativeRetailArmorySmokeDefinition(RetailArmorySmokeDefinitionValues values) noexcept : values_(values) {}
    RetailArmorySmokeDefinitionValues values_;
};
} // namespace mka::retail
