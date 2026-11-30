#pragma once
#include "mka/retail_scene_lighting.hpp"
#include <memory>
#include <span>

namespace mka::retail {
enum class RetailSceneLightOwnerError {
    none,invalid_asset,unbound_common,unbound_frame,unbound_player,unbound_task,
    unbound_scene_yield,unsupported_mode,owner,wrong_thread,retired,reentrant,
    allocation,native_exception
};
struct RetailSceneLightOwnerFailure {
    RetailSceneLightOwnerError kind{RetailSceneLightOwnerError::none};
    const char* operation{""};
    RetailSceneLightingFailure binding{};
    RetailRendererWorldFailure world{};
};
struct RetailSceneDirectionalLightFrame {
    std::array<float,3> normalized_euler{};
    RetailRendererPoint3 world_at{};
};
// Explicit native numeric boundary for13C540/157C10/26DD20, root frame only.
// Integrators must establish the provider's numeric domain/evidence separately.
// No approximate/default evaluator is installed by this owner. Providers must
// be side-effect-free with respect to this owner and its native world.
class NativeRetailSceneLightFrameProvider {
public:
    virtual ~NativeRetailSceneLightFrameProvider()=default;
    virtual std::optional<RetailSceneDirectionalLightFrame> evaluate(
        const std::array<float,3>& euler,RetailSceneLightingFailure&) noexcept=0;
    // Source1514B0: playerYaw+capturedOffset.151550: subtract source PI
    // first, then add capturedOffset. Arithmetic policy is an explicit part
    // of the frame binding; the owner supplies the source branch/arguments.
    virtual std::optional<float> compose_player_yaw(float,float,bool,
        RetailSceneLightingFailure& failure) noexcept {
        failure={RetailSceneLightingError::unbound_frame,"source light player-yaw numeric composition is unbound"};
        return {};
    }
};
class NativeRetailSceneLightPlayerProvider {
public:
    virtual ~NativeRetailSceneLightPlayerProvider()=default;
    virtual std::optional<std::array<float,3>> player_zero_euler(
        RetailSceneLightingFailure&) noexcept=0;
};
class NativeRetailSceneLightOwners;
class NativeRetailSceneLightTickSubscription {
public:
    // Destruction must invalidate any callback; callbacks retain only a weak
    // light-owner reference. Explicit close reports retryable provider refusal.
    virtual ~NativeRetailSceneLightTickSubscription()=default;
    virtual bool close(RetailSceneLightingFailure&) noexcept=0;
};
class NativeRetailSceneLightTickProvider {
public:
    virtual ~NativeRetailSceneLightTickProvider()=default;
    // Register a native update callback under an independently bound scheduler
    // policy. No cadence is synthesized and attach must not invoke it inline.
    virtual std::unique_ptr<NativeRetailSceneLightTickSubscription> attach(
        std::weak_ptr<NativeRetailSceneLightOwners>,RetailSceneLightingFailure&) noexcept=0;
};
enum class RetailSceneLightOwnerMode { unbound,ordinary,mode_seven_unbound };
enum class RetailSceneLightScheduling { unbound,manual_component_updates,source_tick_provider };
struct RetailSceneLightOwnerBindings {
    RetailSceneLightOwnerMode mode{RetailSceneLightOwnerMode::unbound};
    RetailSceneLightScheduling scheduling{RetailSceneLightScheduling::unbound};
    std::shared_ptr<NativeRetailSceneLightFrameProvider> frames;
    std::shared_ptr<NativeRetailSceneLightPlayerProvider> players;
    std::shared_ptr<NativeRetailSceneLightTickProvider> ticks;
};
struct RetailSceneCommonLightGroupBinding {
    std::uint64_t mask{};
    // Existing same-world native owners. Explicit empty membership is distinct
    // from an absent required common owner. Membership may overlap groups.
    std::vector<std::uint64_t> light_ids;
};
struct RetailSceneLightOwnedObservation {
    std::size_t definition{};
    std::uint64_t world_light_id{},group_mask{};
    std::array<float,4> color{};
    std::array<float,3> normalized_euler{};
    RetailRendererPoint3 world_at{};
    float captured_y_offset{};
    bool enabled{};
    NativeRetailWorldLightHandle identity;
};

class NativeRetailSceneLightOwners final:
    public std::enable_shared_from_this<NativeRetailSceneLightOwners> {
public:
    static std::shared_ptr<NativeRetailSceneLightOwners> create(
        std::shared_ptr<NativeRetailWorld>,const RetailSceneLightingAsset&,
        std::uint64_t first_world_light_id,
        std::span<const RetailSceneCommonLightGroupBinding>,RetailSceneLightOwnerBindings,
        RetailSceneLightOwnerFailure&) noexcept;
    ~NativeRetailSceneLightOwners();
    NativeRetailSceneLightOwners(const NativeRetailSceneLightOwners&)=delete;
    NativeRetailSceneLightOwners& operator=(const NativeRetailSceneLightOwners&)=delete;

    bool same_world(const NativeRetailWorld*) const noexcept;
    bool contains_light(std::uint64_t) const noexcept;
    bool active() const noexcept;
    bool continued() const noexcept;
    bool closed() const noexcept;
    // Creation attaches disabled owners. The scene yield is a separate caller
    // obligation; only this explicit continuation may attach native tick work.
    bool continue_after_scene_yield(RetailSceneLightOwnerFailure&) noexcept;
    bool update(RetailSceneLightOwnerFailure&) noexcept;
    bool activate(std::uint64_t object_mask,RetailSceneLightOwnerFailure&) noexcept;
    // Source13F6E0(null): every explicit bound group member is disabled.
    // Common owners survive; unrelated native lights remain untouched.
    bool deactivate(RetailSceneLightOwnerFailure&) noexcept;
    bool set_color(std::size_t definition,const std::array<float,4>&,
        RetailSceneLightOwnerFailure&) noexcept;
    // Close removes only owned occurrences, disables activated common members, and closes
    // the tick subscription. Must be called on the original owner thread.
    // A retired world is reported by name; no writes to it are attempted.
    bool close(RetailSceneLightOwnerFailure&) noexcept;
    std::optional<std::vector<RetailSceneLightOwnedObservation>> observe(
        RetailSceneLightOwnerFailure&) const noexcept;
private:
    struct State;
    explicit NativeRetailSceneLightOwners(std::unique_ptr<State>) noexcept;
    std::unique_ptr<State> state_;
};
} // namespace mka::retail
