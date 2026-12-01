#include "mka/retail_main.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "native_retail_startup.hpp"
#include <bit>

namespace mka::retail::main_binding {
namespace {
bool require_main(NativeRetailMainState& main, StartupFailure& failure) {
    failure = {};
    if (!main.lifetime || !main.lifetime->active_on_owner_thread()) {
        failure = {StartupError::game_session, "1861B0 Main lifetime/thread"};
        return false;
    }
    if (!main.startup.game_session ||
        !main.startup.game_session->validate_current_thread(failure.game)) {
        failure.kind = StartupError::game_session;
        failure.operation = "1861B0 actual retained game Session";
        return false;
    }
    return true;
}
}
bool refresh_retail_timing_factors_122ad0(NativeRetailMainState& main,
    StartupFailure& failure) {
    if (!require_main(main, failure)) return false;
    const auto session=main.startup.game_session;
    if(!session->refresh_game_step_from_122ad0(failure.game)){
        failure.kind=StartupError::game_session;
        failure.operation="122AD0 actual Session current game-step owner";
        return false;
    }
    // No per-loop refresh or snapshot-time settings query. Existing material
    // and later effect callers retain this same live native value owner.
    if(!require_main(main,failure))return false;
    if(main.startup.game_session!=session){
        failure={StartupError::game_session,"122AD0 Session changed during native owner construction"};return false;
    }
    return true;
}
bool initialize_retail_post_scene_timing(NativeRetailMainState& main,
    StartupFailure& failure) {
    if (!require_main(main, failure)) return false;
    auto* words = main.startup.game_session->game_records_values(failure.game);
    if (!words) {
        failure.kind = StartupError::game_session;
        failure.operation = "1861B0 persistent source phase owner";
        return false;
    }
    //1861C0 is the122AD0 call delay slot. Keep this effect on ordinary
    // failure or NativeMainReentry; neither rewinds original stores.
    words->word_64e2a0 = 1;
    if (!refresh_retail_timing_factors_122ad0(main, failure)) return false;
    return scene_bootstrap_required::continue_scene_reset_at_181a30(main, failure);
}
}
