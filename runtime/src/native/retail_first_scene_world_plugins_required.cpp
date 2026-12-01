#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_movie_controller.hpp"
#include "native_retail_startup.hpp"

namespace mka::retail::scene_bootstrap_required {
RetailStartupGate continue_first_scene_at_1cdbe0(NativeRetailMainState& main,
    std::shared_ptr<NativeRetailRendererCore>,StartupFailure& failure) {
    record_placeholder_hit(0,"continue_first_scene_at_1cdbe0",main.iteration);
    failure={StartupError::memory_owners,
        "126420: native world-plugin setup 1CDBE0 and later engine effects are unbound"};
    return RetailStartupGate::native_failure;
}
} // namespace mka::retail::scene_bootstrap_required
