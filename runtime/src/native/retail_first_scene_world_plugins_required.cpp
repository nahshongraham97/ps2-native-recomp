#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_movie_controller.hpp"
#include "mka/retail_renderer_core.hpp"
#include "native_retail_startup.hpp"

namespace mka::retail::scene_bootstrap_required {
RetailStartupGate continue_first_scene_at_1cdbe0(NativeRetailMainState& main,
    std::shared_ptr<NativeRetailRendererCore> core,StartupFailure& failure) {
    failure={};
    if(!main.lifetime||!main.lifetime->active_on_owner_thread()||!main.startup.game_session||
       !core||!core->same_session(main.startup.game_session)) {
        failure={StartupError::game_session,"1CDBE0 actual Main/Session/Core identity"};
        return RetailStartupGate::native_failure;
    }
    const auto session=main.startup.game_session;
    RetailRendererCoreFailure detail;
    if(!core->initialize_world_plugins(detail)) {
        failure={detail.kind==RetailRendererCoreError::allocation?StartupError::allocation:
            StartupError::memory_owners,detail.operation};
        return RetailStartupGate::native_failure;
    }
    if(!main.lifetime->active_on_owner_thread()||main.startup.game_session!=session) {
        failure={StartupError::game_session,"1CDBE0 Main identity changed during registration"};
        return RetailStartupGate::native_failure;
    }
    return continue_first_scene_at_21a630(main,std::move(core),failure);
}
RetailStartupGate continue_first_scene_at_21a630(NativeRetailMainState& main,
    std::shared_ptr<NativeRetailRendererCore>,StartupFailure& failure) {
    record_placeholder_hit(0,"continue_first_scene_at_21a630",main.iteration);
    failure={StartupError::memory_owners,
        "126420: native pipeline setup 21A630 and later engine effects are unbound"};
    return RetailStartupGate::native_failure;
}
} // namespace mka::retail::scene_bootstrap_required
