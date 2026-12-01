#pragma once

#include "mka/retail_armory_rocks_random.hpp"
#include "mka/retail_renderer_math.hpp"

#include <cstdint>
#include <optional>

namespace mka::retail {

enum class RetailArmoryRockMode { flight = 0, falling = 1 };
enum class RetailArmoryRockPoseStage { placement_reset, scaled_euler };
enum class RetailArmoryRocksMotionPolicy { retained_aot_finite };

// Source parameter order is X, Z, Y. These are degree parameters; neither this
// data nor the spin triple is a conventional X/Y/Z Euler vector.
struct RetailArmoryRockRotationParameters {
    float about_x{};
    float about_z{};
    float about_y{};
    bool operator==(const RetailArmoryRockRotationParameters&) const = default;
};

struct RetailArmoryRockParticle {
    RetailArmoryRockMode mode{RetailArmoryRockMode::flight};
    std::int32_t bounce_count{};
    RetailRendererPoint3 position{};
    RetailRendererPoint3 displacement_per_update{};
    RetailRendererPoint3 scale{};
    RetailArmoryRockRotationParameters spin_per_update{};
    RetailArmoryRockRotationParameters angle_parameters_degrees{};
    RetailArmoryRockPoseStage pose_stage{RetailArmoryRockPoseStage::placement_reset};
};

// Source pose intent only. This layer supplies no invented/default matrix and
// does not claim that the full scaled-Euler basis has been implemented.
struct RetailArmoryRockPoseIntent {
    RetailArmoryRockPoseStage stage;
    RetailRendererPoint3 position;
    RetailRendererPoint3 scale;
    RetailArmoryRockRotationParameters angle_parameters_degrees;
};

struct RetailArmoryRockMotionResult {
    RetailArmoryRockParticle particle;
    RetailArmoryRockPoseIntent pose;
    bool floor_hit{};
    bool removal_threshold_crossed{};
};

enum class RetailArmoryRocksMotionError {
    none, unbound_policy, invalid_mode, invalid_value, unadmitted_domain,
    random, numeric_bounds
};
struct RetailArmoryRocksMotionFailure {
    RetailArmoryRocksMotionError kind{RetailArmoryRocksMotionError::none};
    const char* operation{""};
    RetailArmoryRocksRandomFailure random{};
};

// Call only after the owner admits capacity. Exactly six shared draws; the
// owner's seventh interval draw occurs after append and round-robin advance.
std::optional<RetailArmoryRockParticle> make_retail_armory_primary_rock(
    NativeRetailRandom&, RetailArmoryRocksMotionPolicy,
    RetailArmoryRocksMotionFailure&) noexcept;

// One admitted fragment, eight shared draws. The owner controls requested count,
// capacity, append order and lifetime; this does not impose a console pool size.
std::optional<RetailArmoryRockParticle> make_retail_armory_rock_fragment(
    RetailRendererPoint3 impact_position, NativeRetailRandom&,
    RetailArmoryRocksMotionPolicy, RetailArmoryRocksMotionFailure&) noexcept;

// Per-update source business program, not a delta-time integrator. On the
// nonexhausted floor branch consume exactly five ordered shared draws.
std::optional<RetailArmoryRockMotionResult> advance_retail_armory_rock_flight(
    RetailArmoryRockParticle, NativeRetailRandom&,
    RetailArmoryRocksMotionPolicy, RetailArmoryRocksMotionFailure&) noexcept;

// Position and threshold projection only. Owner performs the source impact FX,
// fragment creation and swap-removal effects after the returned threshold event.
std::optional<RetailArmoryRockMotionResult> advance_retail_armory_rock_falling(
    RetailArmoryRockParticle, RetailArmoryRocksMotionPolicy,
    RetailArmoryRocksMotionFailure&) noexcept;

struct RetailArmoryRocksEmissionTimerResult {
    float remaining;
    bool elapsed;
};
// One ordered source subtraction; particles themselves are not step-scaled.
std::optional<RetailArmoryRocksEmissionTimerResult>
advance_retail_armory_rocks_emission_timer(
    float remaining, float current_session_step, RetailArmoryRocksMotionPolicy,
    RetailArmoryRocksMotionFailure&) noexcept;

// Exactly one nonnegative .2 draw, then captured-base plus sampled offset.
std::optional<float> sample_retail_armory_rocks_impact_height(
    float captured_base, NativeRetailRandom&, RetailArmoryRocksMotionPolicy,
    RetailArmoryRocksMotionFailure&) noexcept;

} // namespace mka::retail
