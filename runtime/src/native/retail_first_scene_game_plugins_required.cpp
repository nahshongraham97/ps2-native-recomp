#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_movie_controller.hpp"
#include "native_retail_startup.hpp"

namespace mka::retail::scene_bootstrap_required {
RetailStartupGate continue_first_scene_at_126420(NativeRetailMainState& main,
    std::shared_ptr<NativeRetailRendererCore>, StartupFailure& failure) {
    record_placeholder_hit(0, "continue_first_scene_at_126420", main.iteration);
    failure = {StartupError::memory_owners,
        "127260: native game-plugin setup 126420 and later engine effects are unbound"};
    return RetailStartupGate::native_failure;
}
} // namespace mka::retail::scene_bootstrap_required
