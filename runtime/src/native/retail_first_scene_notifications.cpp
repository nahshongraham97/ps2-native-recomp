#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_renderer_notifications.hpp"
#include "mka/retail_renderer_core.hpp"
#include "mka/retail_main.hpp"
#include "native_retail_startup.hpp"

namespace mka::retail::scene_bootstrap_required {
RetailStartupGate continue_first_scene_after_core_init(NativeRetailMainState& main,
    std::shared_ptr<NativeRetailRendererCore> core, StartupFailure& failure) {
    failure = {};
    if (!main.lifetime || !main.lifetime->active_on_owner_thread() ||
        !main.startup.game_session) {
        failure = {StartupError::game_session, "127260: live Main and Session required after CoreInit"};
        return RetailStartupGate::native_failure;
    }
    const auto session = main.startup.game_session;
    if (!core || !core->same_session(session)) {
        failure = {StartupError::memory_owners, "127260: Core must belong to actual Main Session"};
        return RetailStartupGate::native_failure;
    }
    // Original127294/12729C are two calls with NOP delay slots. These leaves
    // do not call out or allocate. Their state survives a later source refusal.
    RetailRendererNotificationFailure detail;
    if (!register_retail_renderer_notifications_225d40(session, detail) ||
        !set_retail_renderer_source_flag_225da0(session, detail)) {
        failure = {StartupError::game_session, detail.operation};
        return RetailStartupGate::native_failure;
    }
    // 1272A4 calls game-plugin setup BEFORE EngineOpen. The diagnostic
    // native scene loader cannot supply this effect or its source error path.
    return continue_first_scene_at_126420(main, std::move(core), failure);
}
} // namespace mka::retail::scene_bootstrap_required
