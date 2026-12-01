#pragma once
#include "mka/retail_fx_random.hpp"
#include "mka/retail_renderer_math.hpp"
#include <array>
#include <cstdint>
#include <optional>
namespace mka::retail {
enum class RetailArmorySmokeNumericPolicy {retained_aot_finite};
enum class RetailArmorySmokeRange {duration,position_component,velocity_x,velocity_y,velocity_z,size,rotation};
enum class RetailArmorySmokeProgramError {none,unbound_policy,invalid_range,invalid_value,unadmitted_domain,numeric_bounds,random};
struct RetailArmorySmokeProgramFailure {RetailArmorySmokeProgramError kind{RetailArmorySmokeProgramError::none};const char* operation{""};RetailFxRandomFailure random{};};
// Only the authenticated fixed effect's seven source-constructed ranges.
std::optional<float> map_retail_armory_smoke_range(RetailArmorySmokeRange,std::uint32_t unit_mantissa,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
std::optional<float> sample_retail_armory_smoke_range(RetailArmorySmokeRange,NativeRetailFxRandom&,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
struct RetailArmorySmokeParticle {
 RetailRendererPoint3 position{},velocity{};
 float size{},rotation{},age{};
 std::array<std::uint32_t,4> rgba{};
 std::uint32_t uv_frame{}; // source hold animation frame0..5; atlas layout is separate
};
struct RetailArmorySmokeParticleUpdate {RetailArmorySmokeParticle particle;bool kill;};
// Owner admits capacity first. Exactly eight shared FX draws, then separate
// source origin additions. Only the proved fixed definition without a local
// optional transform is admitted. No matrix/default transform is manufactured.
std::optional<RetailArmorySmokeParticle> make_retail_armory_smoke_particle(RetailRendererPoint3 emitter_position,NativeRetailFxRandom&,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
// Existing particles only: AGE FIRST, then ordered position MADD, size, UV,
// alpha and strict age>24 kill. Caller supplies the SAME Session step snapshot;
// this function does not refresh a clock or choose scheduling cadence.
std::optional<RetailArmorySmokeParticleUpdate> advance_retail_armory_smoke_particle(RetailArmorySmokeParticle,float current_session_step,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
struct RetailArmorySmokeEmitterProgress {
 // Source residual is in(-1,epsilon], epsilon word3727C5AC. Small positive
 // carry is retained rather than rounded up to another birth.
 float emitted_time{},elapsed{},emission_carry{},chosen_duration{};
 std::uint32_t emitted_particles{},completed_repeats{};
 bool inactive{},emission_started{};
};
struct RetailArmorySmokeEmissionProgress {
 RetailArmorySmokeEmitterProgress emitter;
 std::uint32_t requested_particles{};
 bool emission_finished{};
};
// Fresh native owner initializes progress fields to zero. Reset consumes one
// shared draw even for fixed duration2, preserves cumulative emitted_time, and
// clears the source reset counters, sets inactive and clears started.
std::optional<RetailArmorySmokeEmitterProgress> reset_retail_armory_smoke_emitter(RetailArmorySmokeEmitterProgress,NativeRetailFxRandom&,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
// Fixed rate1,duration2,repeats1. available_particles is native shared capacity,
// not a private per-slot pool. Budget clipping occurs AFTER source carry/time
// advancement. Owner commits actual births to emitted_particles and marks
// emission_started only after births, preserving original2E2350 ordering.
std::optional<RetailArmorySmokeEmissionProgress> advance_retail_armory_smoke_emission(RetailArmorySmokeEmitterProgress,float current_session_step,std::uint32_t available_particles,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
}
