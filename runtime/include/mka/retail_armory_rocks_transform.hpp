#pragma once
#include "mka/retail_armory_rocks_motion.hpp"
#include "mka/retail_renderer_matrix.hpp"
namespace mka::retail {
// Source158050 placement-reset or complete157F40 X-Z-Y/scale/translation math.
// retained_aot_finite: finite normal-or-zero inputs; small/medium source angle
// reduction only. Large-angle reduction refuses explicitly, never substitutes
// host trig or an identity matrix. No original padding/cache flags are retained.
std::optional<RetailRendererMatrixValue> evaluate_retail_armory_rock_pose(
    const RetailArmoryRockPoseIntent&,RetailArmoryRocksMotionPolicy,
    RetailArmoryRocksMotionFailure&) noexcept;
}
