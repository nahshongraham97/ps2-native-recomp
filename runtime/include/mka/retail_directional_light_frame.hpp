#pragma once
#include "mka/retail_scene_light_owners.hpp"

namespace mka::retail {
// Explicit component policy only. Agreement with18 authenticated saved AT
// observations and12 fixed initial Euler observations is bounded evidence,
// not general EE hardware equivalence or a default numeric binding.
enum class RetailDirectionalLightFramePolicy {bounded_truncating_binary32};
enum class RetailDirectionalLightEulerStage {
    // Immediately before13C540: initial record Euler, or retained Euler with
    // task-written Y. One invocation quantizes all three components once.
    authored,
    // Read-only projection of already produced source Euler; no new update.
    normalized_snapshot
};
enum class RetailDirectionalLightFrameTopology {unparented_without_children,unsupported};

// Source1A7580/1A90B0 root-only projection. A dirty root copies model to world
// before1D2670 consumes AT. No parent composition, velocity/scale, MADD,
// scheduler, register/device state, or exceptional-arithmetic fallback.
std::optional<RetailSceneDirectionalLightFrame> evaluate_retail_directional_light_frame(
    const std::array<float,3>&,RetailDirectionalLightEulerStage,
    RetailDirectionalLightFramePolicy,RetailSceneLightingFailure&) noexcept;
std::optional<RetailSceneDirectionalLightFrame> evaluate_retail_directional_light_frame(
    const std::array<float,3>&,RetailDirectionalLightEulerStage,
    RetailDirectionalLightFramePolicy,RetailDirectionalLightFrameTopology,
    RetailSceneLightingFailure&) noexcept;

// No default construction or installation. The owner supplies actual task
// resumptions and source-corresponding player heading separately.
class NativeRetailBoundedSceneLightFrameProvider final : public NativeRetailSceneLightFrameProvider {
public:
    explicit NativeRetailBoundedSceneLightFrameProvider(RetailDirectionalLightFramePolicy policy) noexcept:policy_(policy){}
    std::optional<RetailSceneDirectionalLightFrame> evaluate(
        const std::array<float,3>&,RetailSceneLightingFailure&) noexcept override;
    std::optional<float> compose_player_yaw(float player_yaw,float captured_offset,
        bool opposed,RetailSceneLightingFailure&) noexcept override;
private:
    RetailDirectionalLightFramePolicy policy_;
};
}
