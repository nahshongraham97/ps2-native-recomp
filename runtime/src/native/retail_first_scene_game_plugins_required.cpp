#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_movie_controller.hpp"
#include "mka/retail_renderer_core.hpp"
#include "mka/retail_render_definitions.hpp"
#include "native_retail_startup.hpp"

namespace mka::retail::scene_bootstrap_required {
RetailStartupGate continue_first_scene_at_126420(NativeRetailMainState& main,
    std::shared_ptr<NativeRetailRendererCore> core, StartupFailure& failure) {
    failure={};
    if(!main.lifetime || !main.lifetime->active_on_owner_thread() || !main.startup.game_session ||
       !core || !core->same_session(main.startup.game_session)) {
        failure={StartupError::game_session,"126420 native Main/Session/Core identity"};
        return RetailStartupGate::native_failure;
    }
    const auto session=main.startup.game_session;
    RetailRendererCoreFailure cf;
    const auto definitions=core->initialize_game_render_definitions(cf);
    if(!definitions) {
        failure={cf.kind==RetailRendererCoreError::allocation?StartupError::allocation:
            StartupError::memory_owners,cf.operation};
        failure.memory.heap=cf.allocator.heap;
        return RetailStartupGate::native_failure;
    }
    if(!main.lifetime->active_on_owner_thread() || main.startup.game_session!=session) {
        failure={StartupError::game_session,"126420 Main identity changed during definition owner registration"};
        return RetailStartupGate::native_failure;
    }
    using Kind=RetailRenderDefinitionKind;
    using Recipe=RetailRenderDefinitionTemplate;
    // Original12644C..126524: source registration order differs from deferred
    // activation order. Distinct keys1001/1 share one recipe; neither is merged.
    constexpr RetailPendingRenderDefinition startup_definitions[]{
        {2,0,Kind::source_kind_two,Recipe::startup_a},
        {0x10026,0,Kind::source_kind_one,Recipe::startup_b},
        {0x10006,0,Kind::source_kind_one,Recipe::startup_c},
        {0x1001,0,Kind::source_kind_one,Recipe::startup_d},
        {1,0,Kind::source_kind_one,Recipe::startup_d}};
    for(const auto& definition:startup_definitions) {
        RetailRenderDefinitionsFailure detail;
        if(!definitions->append(definition,detail)) {
            failure={detail.kind==RetailRenderDefinitionsError::allocation?StartupError::allocation:
                StartupError::memory_owners,detail.operation};
            return RetailStartupGate::native_failure;
        }
        if(!main.lifetime->active_on_owner_thread() || main.startup.game_session!=session) {
            failure={StartupError::game_session,"126420 Main identity changed during definition allocation"};
            return RetailStartupGate::native_failure;
        }
    }
    return continue_first_scene_at_1cdbe0(main,std::move(core),failure);
}
} // namespace mka::retail::scene_bootstrap_required
