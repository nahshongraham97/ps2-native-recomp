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
    std::shared_ptr<NativeRetailRendererCore> core,StartupFailure& failure) {
    failure={};
    const auto session=main.startup.game_session;
    const auto current=[&]{return main.lifetime&&main.lifetime->active_on_owner_thread()&&
        session&&main.startup.game_session==session&&core&&core->same_session(session);};
    if(!current()){
        failure={StartupError::game_session,"12654C actual Main/Session/Core identity"};
        return RetailStartupGate::native_failure;
    }
    const auto failed=[&](const RetailRendererCoreFailure& detail){
        failure={detail.kind==RetailRendererCoreError::allocation?StartupError::allocation:
            StartupError::memory_owners,detail.operation};
        failure.memory.heap=detail.allocator.heap;return RetailStartupGate::native_failure;
    };
    const auto revoked=[&]{
        failure={StartupError::game_session,"126420 Main identity changed during native plugin registration"};
        return RetailStartupGate::native_failure;
    };
    RetailRendererCoreFailure detail;
    //12654C/126554: actual21A630 registration followed by its source test.
    if(!core->initialize_skin_plugins(detail))return failed(detail);
    if(!current())return revoked();
    //126570 ignores3102F0's result. Native allocation/identity errors instead
    // fail closed before an unusable animation registry can reach EngineOpen.
    if(!core->initialize_animation_types(detail))return failed(detail);
    if(!current())return revoked();
    //126578/126580: actual21B640 HAnim registration and checked result.
    if(!core->initialize_hanim_plugins(detail))return failed(detail);
    if(!current())return revoked();
    return continue_first_scene_at_2dfd70(main,std::move(core),failure);
}
RetailStartupGate continue_first_scene_at_2dfd70(NativeRetailMainState& main,
    std::shared_ptr<NativeRetailRendererCore> core,StartupFailure& failure) {
    RetailRendererCoreFailure detail;
    if(!core||!core->initialize_specular_plugins(detail)) {
        failure={StartupError::memory_owners,
            detail.operation&&*detail.operation
                ? detail.operation
                : "126420: native Specular plugin 2DFD70 registration failed"};
        return RetailStartupGate::native_failure;
    }
    return continue_first_scene_at_218fa0(main,std::move(core),failure);
}
RetailStartupGate continue_first_scene_at_218fa0(NativeRetailMainState& main,
    std::shared_ptr<NativeRetailRendererCore>,StartupFailure& failure) {
    record_placeholder_hit(0,"continue_first_scene_at_218fa0",main.iteration);
    failure={StartupError::memory_owners,
        "126420: native Specskin plugin 218FA0 and later engine effects are unbound"};
    return RetailStartupGate::native_failure;
}
} // namespace mka::retail::scene_bootstrap_required
