#pragma once
#include "mka/retail_renderer_frames.hpp"
#include <optional>

namespace mka::retail {
struct RetailArmoryAxisWallStates {
    bool inverse_b1{};
    bool inverse_b2{};
};
struct RetailSceneVisibilityFailure { const char* operation{""}; };
// Only the two authenticated +/-X plane predicates from Armory's ID30.
// Positions must be finite normal binary32 values or signed zero, |v|<=2^60.
// In that domain an active plane implies x*x>=64, so the source radius<5
// gate cannot change the result. No general MADD/trig policy is installed.
// This pure value calculation performs no task, FX, callback or owner effects;
// it is not the full14A890 update or permission to skip those dependencies.
std::optional<RetailArmoryAxisWallStates> evaluate_retail_armory_axis_wall_states(
    RetailRendererPoint3 follow_position, RetailSceneVisibilityFailure&) noexcept;
} // namespace mka::retail
