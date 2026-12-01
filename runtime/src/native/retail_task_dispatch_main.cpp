#include "mka/retail_main.hpp"
#include "mka/retail_task_domain.hpp"
#include "native_retail_startup.hpp"

namespace mka::retail::main_binding {
bool dispatch_retail_task_lists(NativeRetailMainState& main,StartupFailure& f) {
    f={};
    if(!main.lifetime || !main.lifetime->active_on_owner_thread()) {
        f={StartupError::game_session,"Main12E4E0 owner thread/lifetime"};
        return false;
    }
    const auto session=main.startup.game_session;
    if(!session) {
        f={StartupError::game_session,"Main12E4E0 actual Session missing"};
        return false;
    }
    auto* domain=session->task_domain(f.game);
    if(!domain) {
        f.kind=StartupError::game_session;
        f.operation="Main12E4E0 persistent task domain";
        return false;
    }
    // Historical zero-flags API name: the registry also admits only the
    // separately typed born A010 required-data publication. Its real body,
    // cookie, data and retirement producers are still required; metadata does
    // not create an emitter. Both policies use fixed-one readiness and live
    // next-after-callout order. Other flags/hooks/scaled waits and the second
    // root's12F250 producer remain explicit missing implementations.
    // Domain currently snapshots gates for this component pass. Original
    // reloads them per live node: actual A010/Main ingress across callbacks
    // which can change live controls remains unbound, not a stability claim.
    if(!domain->dispatch_first_root_zero_flags_from_12e4e0(f.game.task_domain)) {
        f.kind=StartupError::game_session;
        f.game.kind=RetailGameSessionError::task_domain;
        f.operation="Main12E4E0 source-born task dispatch";
        return false;
    }
    return true;
}
} // namespace mka::retail::main_binding
