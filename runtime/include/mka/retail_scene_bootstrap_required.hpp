#pragma once
#include <memory>
namespace mka::retail {
struct NativeRetailMainState;
struct StartupFailure;
class NativeRetailRendererAllocatorService;
class NativeRetailRendererCore;
enum class RetailStartupGate;
namespace scene_bootstrap_required {
// Native181A30 camera/world-link detach and the complete125D60 scalar reset,
// then the remaining1861B0 suffix. A fixture cannot close that remainder.
bool continue_scene_reset_at_181a30(NativeRetailMainState&, StartupFailure&);
// Entire remaining127260 after its count1 store; starts at220900.
RetailStartupGate continue_first_scene_at_220900(NativeRetailMainState&, StartupFailure&);
// Entire remaining127260 after allocator220900;includes1A6DD0 and every
// later renderer/plugin/engine effect and error unwind. Retain this real
// native allocation service with the actual renderer owner;no arena ceiling.
RetailStartupGate continue_first_scene_at_1a6dd0(NativeRetailMainState&,
    std::shared_ptr<NativeRetailRendererAllocatorService>,StartupFailure&);
// Real127260 after CoreInit:225D40 registration,225DA0 flag, then required
// game-plugin setup126420 and every EngineOpen/Start/unwind/finalgame effect.
RetailStartupGate continue_first_scene_after_core_init(NativeRetailMainState&,
    std::shared_ptr<NativeRetailRendererCore>,StartupFailure&);
// Required remainder beginning126420. A diagnostic scene is not a substitute.
RetailStartupGate continue_first_scene_at_126420(NativeRetailMainState&,
    std::shared_ptr<NativeRetailRendererCore>,StartupFailure&);
// Remaining126420 after inactive131 registration and five pending definitions.
RetailStartupGate continue_first_scene_at_1cdbe0(NativeRetailMainState&,
    std::shared_ptr<NativeRetailRendererCore>,StartupFailure&);
// Remaining126420 after the complete World metadata registration batch.
RetailStartupGate continue_first_scene_at_21a630(NativeRetailMainState&,
    std::shared_ptr<NativeRetailRendererCore>,StartupFailure&);
// Remaining126420 after actual Skin, animation-type and HAnim registration.
RetailStartupGate continue_first_scene_at_2dfd70(NativeRetailMainState&,
    std::shared_ptr<NativeRetailRendererCore>,StartupFailure&);
// Remaining126420 after actual Specular 00FF / Geometry-Material 01FF registration.
RetailStartupGate continue_first_scene_at_218fa0(NativeRetailMainState&,
    std::shared_ptr<NativeRetailRendererCore>,StartupFailure&);
// Source1861D4/1861DC clears and live auxiliary cleanup21F9C0; the real126F90
// native queue/deferred-effect owner remains a named required boundary.
bool continue_scene_reset_after_125d60(NativeRetailMainState&,StartupFailure&);
// Historical name: follows native181A30 and125D60 scalar effects. The current
// implementation is a diagnostic resource-release seam, not the full1861B0
// suffix (including21F9C0,126F90 and later effects), which remains required.
bool continue_scene_reset_at_125d60(NativeRetailMainState&, StartupFailure&);
}
namespace scene_diagnostics {
// Authored asset/renderer component seam. Not original225D40,127260 or a
// successful retail EngineOpen/Start. Asset-less ready applies only here.
RetailStartupGate initialize_native_scene(NativeRetailMainState&,
    std::shared_ptr<NativeRetailRendererCore>,StartupFailure&);
}
}
