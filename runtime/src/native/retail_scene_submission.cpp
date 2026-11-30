#include "mka/retail_scene_queue.hpp"
#include "mka/retail_scene_visibility.hpp"
#include <array>
#include <bit>
#include <cstdint>
#include <limits>

namespace mka::retail {
bool retail_constant_depth_scene_precedes(
    RetailConstantDepthSceneQueuePosition left,
    RetailConstantDepthSceneQueuePosition right) noexcept {
    return left.key != right.key ? left.key < right.key
                                : left.enqueue_order < right.enqueue_order;
}

std::optional<RetailArmoryAxisWallStates> evaluate_retail_armory_axis_wall_states(
    RetailRendererPoint3 position, RetailSceneVisibilityFailure& failure) noexcept {
    static_assert(sizeof(float)==sizeof(std::uint32_t)&&std::numeric_limits<float>::is_iec559);
    failure={};
    for(const auto value:std::array{position.x,position.y,position.z}) {
        const auto magnitude=std::bit_cast<std::uint32_t>(value)&0x7fffffffu;
        if((magnitude!=0&&magnitude<0x00800000u)||magnitude>0x5d800000u) {
            failure.operation="Armory axis visibility numeric input is outside the proved finite domain";
            return {};
        }
    }
    constexpr float plane=std::bit_cast<float>(std::uint32_t{0x411f1687u});
    return RetailArmoryAxisWallStates{position.x>plane,position.x< -plane};
}
} // namespace mka::retail
