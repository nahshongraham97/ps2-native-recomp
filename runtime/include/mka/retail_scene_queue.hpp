#pragma once
#include <cstddef>
#include <cstdint>

namespace mka::retail {
// 31D230 stores exact zero depth for every key except45. The signed LW/SLT
// ordering at31D3B0 and in-order31CE60 traversal then preserve enqueue order
// for equal keys. This is a native ordering value, not a guest queue/node.
struct RetailConstantDepthSceneQueuePosition {
    std::int32_t key{};
    std::size_t enqueue_order{};
};
constexpr bool retail_scene_key_has_constant_depth(std::int32_t key) noexcept {
    return key != 45;
}
bool retail_constant_depth_scene_precedes(
    RetailConstantDepthSceneQueuePosition left,
    RetailConstantDepthSceneQueuePosition right) noexcept;
} // namespace mka::retail
