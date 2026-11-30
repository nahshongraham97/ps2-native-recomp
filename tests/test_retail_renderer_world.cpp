#include "mka/retail_renderer_world.hpp"
#include "mka/retail_renderer_transforms.hpp"
#include "mka/retail_renderer_matrix.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_task_domain.hpp"
#include "native_retail_startup.hpp"
#include "../runtime/src/native/retail_main_control.hpp"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <memory>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

extern "C" int SDL_InitSubSystem(unsigned) { std::abort(); }

namespace {
thread_local int fail_after = -1;
}

void* operator new(std::size_t n) {
    if (fail_after == 0) throw std::bad_alloc();
    if (fail_after > 0) --fail_after;
    if (auto p = std::malloc(n ? n : 1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }

using namespace mka::retail;

namespace {

void check(bool v, const char* why) {
    if (!v) throw std::runtime_error(why);
}

void verify_light_mutation_boundaries(NativeRetailWorld&);

enum class Later { refuse, transfer, allow };
Later later{Later::refuse};

bool fixture_construct(unsigned id, NativeRetailRendererCore&, RetailRendererCoreFailure&) {
    if (later != Later::allow) return false;
    return true;
}

void fixture_destroy(unsigned) noexcept {}

struct Fixture {
    NativeRetailStartupState startup;
    mka::input::ControllerInput input;
    NativeRetailMainState main;
    StartupFailure sf;
    RetailRendererCoreFailure f;
    RetailRendererAllocatorFailure af;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator;

    explicit Fixture(const std::filesystem::path& root)
        : startup(open(root), {}),
          main(startup, input) {
        check(initialize_native_retail_game_session(startup, sf) &&
              initialize_retail_memory_owners(startup, sf), "actual Session/heaps");
        allocator = NativeRetailRendererAllocatorService::create(*startup.memory_owners, af);
        check(bool(allocator), "actual native Permanent service");
    }

    static mka::content::NativeContentVolume open(const std::filesystem::path& root) {
        mka::content::ContentVolumeFailure cf;
        auto v = mka::content::NativeContentVolume::open(root, cf);
        check(bool(v), "actual native content");
        return std::move(*v);
    }
};

} // namespace

namespace mka::retail::renderer_required {
#define OTHER(ID, HEX) \
    bool construct_core_plugin_##ID(NativeRetailRendererCore& c, RetailRendererCoreFailure& f) { \
        return fixture_construct(HEX, c, f); \
    } \
    void destroy_core_plugin_##ID(NativeRetailRendererCore&) noexcept { \
        fixture_destroy(HEX); \
    }
OTHER(040b, 0x40b)
#undef OTHER

void transform_point_exact(RetailRendererPoint3&, const RetailRendererPoint3&, const RetailRendererAffine&) { std::abort(); }
void transform_points_exact(std::span<RetailRendererPoint3>, std::span<const RetailRendererPoint3>, const RetailRendererAffine&) { std::abort(); }
void transform_vector_exact(RetailRendererPoint3&, const RetailRendererPoint3&, const RetailRendererAffine&) { std::abort(); }
void transform_vectors_exact(std::span<RetailRendererPoint3>, std::span<const RetailRendererPoint3>, const RetailRendererAffine&) { std::abort(); }
bool multiply_affines_19f680(RetailRendererAffine&, const RetailRendererAffine&, const RetailRendererAffine&, RetailRendererMatrixFailure&) { std::abort(); }
bool classify_matrix_1a0240(RetailRendererMatrixValue&, const RetailRendererMatrixTolerances&, RetailRendererMatrixFailure&) { std::abort(); }
bool invert_nonidentity_matrix_1a07a0(RetailRendererMatrixValue&, const RetailRendererMatrixValue&, RetailRendererMatrixFailure&) { std::abort(); }
} // namespace mka::retail::renderer_required

namespace mka::retail::scene_bootstrap_required {
RetailStartupGate continue_first_scene_at_225d40(
    NativeRetailMainState&,
    std::shared_ptr<NativeRetailRendererCore> c,
    StartupFailure& f) {
    RetailRendererCoreFailure cf;
    if (!c->construct_registered(cf)) {
        f = {StartupError::memory_owners, "0412 test scene refusal"};
        return RetailStartupGate::native_failure;
    }
    return RetailStartupGate::ready;
}
bool continue_scene_reset_at_125d60(NativeRetailMainState&, StartupFailure&) { std::abort(); }
} // namespace mka::retail::scene_bootstrap_required

// Verification Classifications:
// - [source-derived]: Directly verified against instructions in Xbox default.xbe or PS2 SLUS_214.10.
// - [native-design-check]: Fail-closed RAII, thread affinity, rollback, or generational handle safety.
// - [oracle-differential]: NONE. None of these stages is oracle-differential because no usable retail
//   oracle execution trace exists for offline isolated component runs.

int main() {
    try {
        const std::filesystem::path root = ".";
        Fixture fix(root);

        // Stage 1 [source-derived]: Initial State: No world module, module count is 0
        {
            RetailRendererCoreFailure cf;
            auto core = NativeRetailRendererCore::for_session(
                fix.startup.game_session, fix.allocator, fix.startup.content, cf);
            check(bool(core), "construct core");

            check(!core->world_module(cf), "no world module initially");
            check(core->module_0412_count(cf).value_or(1) == 0, "0412 initial count is 0");

            // Stage 2 [source-derived]: Core Plugin 0412 Construction (Module Count 0 -> 1)
            // Provenance: Xbox default.xbe 0x002cd7d0 / 0x002c0194, PS2 SLUS_214.10 0x001a3df0 / 0x001a6808
            check(renderer_required::construct_core_plugin_0412(*core, cf), "construct 0412");
            check(core->module_0412_count(cf).value_or(0) == 1, "0412 count is 1 after construction");
            auto world_mgr = core->world_module(cf);
            check(bool(world_mgr), "world module available");

            RetailRendererWorldFailure wf;
            check(world_mgr->active_count() == 0, "active world count initially 0");

            // Stage 3 [source-derived]: World 4-byte Container Creation
            // Provenance: Xbox 0x002cd7d0, PS2 0x001a3df0 (4-byte RwWorld object)
            auto world1 = world_mgr->create_world(wf);
            check(bool(world1) && !world1->empty(), "create world 1");
            check(world_mgr->active_count() == 1, "active world count is 1");

            // Stage 4 [native-design-check]: Resolve Typed NativeRetailWorld and Verify Session Inheritance
            auto concrete_world = world_mgr->resolve_world(*world1, wf);
            check(bool(concrete_world), "resolve concrete world 1");
            check(concrete_world->owner_session() == fix.startup.game_session.get(), "world inherits session");
            verify_light_mutation_boundaries(*concrete_world);

            // Stage 5 [native-design-check]: Multiple World Creation & Distinct Handle Identity
            auto world2 = world_mgr->create_world(wf);
            check(bool(world2) && !world2->empty(), "create world 2");
            check(world_mgr->active_count() == 2, "active world count is 2");
            check(!world1->same_identity(*world2), "worlds have distinct identity");

            // Stage 6 [source-derived]: World Destruction & Active Count Decrement
            // Provenance: Xbox 0x002cd820, PS2 0x001a3e70
            check(world_mgr->destroy_world(*world2, wf), "destroy world 2");
            check(world_mgr->active_count() == 1, "active world count drops to 1");

            // Stage 7 [native-design-check]: Generational Handle Invalidation (Fail-Closed Rollback Safety)
            RetailRendererWorldFailure ret_f;
            check(!world_mgr->resolve_world(*world2, ret_f), "reject resolve retired world");
            check(ret_f.kind == RetailRendererWorldError::retired_world, "reported retired_world error");

            // Stage 8 [native-design-check]: Thread Affinity Checks
            std::thread([&]() {
                RetailRendererWorldFailure thread_f;
                check(!world_mgr->create_world(thread_f), "foreign thread rejected");
                check(thread_f.kind == RetailRendererWorldError::wrong_thread, "wrong_thread error reported");
            }).join();

            // Stage 9 [source-derived]: Core Plugin Teardown & Module Count Decrement (1 -> 0)
            // Provenance: Xbox 0x002cd820, PS2 0x001a3e70
            renderer_required::destroy_core_plugin_0412(*core);
            check(core->module_0412_count(cf).value_or(1) == 0, "0412 count is 0 after destroy");
            check(!core->world_module(cf), "no world module after destroy");
        }

        std::puts("PASS: test_native_retail_renderer_world passed all 9 scoped verification stages.");
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "FAIL: %s\n", e.what());
        return 1;
    }
}

namespace {
void verify_light_mutation_boundaries(NativeRetailWorld& world) {
    RetailRendererWorldFailure failure;
    check(world.add_light({10, RetailWorldLightType::ambient, {.25f,.5f,.75f}, {}, false}, failure),
        "light fixture first owner");
    check(world.prepend_light({20, RetailWorldLightType::directional, {.1f,.2f,.3f}, {0,0,1}, false}, failure) &&
          world.prepend_light({30, RetailWorldLightType::ambient, {.5f,.5f,.5f}, {}, false}, failure),
        "retail light attachment uses world-list front");
    check(world.lights().size()==3 && world.lights()[0].id==30 && world.lights()[1].id==20 &&
          world.lights()[2].id==10, "world prepend preserves reverse creation order");
    const auto* stable_middle=&world.lights()[1];
    const RetailWorldLight refreshed{20,RetailWorldLightType::directional,{.5f,.25f,.125f},{1,0,0},true};
    fail_after=0;
    const bool updated=world.update_light(refreshed,failure);
    fail_after=-1;
    check(updated && &world.lights()[1]==stable_middle && world.lights()[1].id==20 &&
          world.lights()[1].color[0]==.5f && world.lights()[1].direction.x==1 &&
          world.lights()[1].enabled && world.lights()[0].id==30 && world.lights()[2].id==10,
          "live light refresh is allocation-free and preserves owner and order");
    check(!world.add_light(refreshed,failure) && failure.kind==RetailRendererWorldError::reentrant,
          "light refresh does not weaken duplicate insertion refusal");
    auto invalid=refreshed;invalid.color[0]=std::numeric_limits<float>::quiet_NaN();
    check(!world.update_light(invalid,failure) && world.lights()[1].color[0]==.5f,
          "invalid light update cannot publish partial color");
    invalid=refreshed;invalid.type=RetailWorldLightType::ambient;
    check(!world.update_light(invalid,failure) && world.lights()[1].type==RetailWorldLightType::directional,
          "light update preserves native owner kind");
    invalid=refreshed;invalid.id=99;
    check(!world.update_light(invalid,failure) && world.lights().size()==3,
          "light update never invents a missing owner");
    bool wrong_thread_refused=false;
    std::thread([&] {
        RetailRendererWorldFailure thread_failure;
        wrong_thread_refused=!world.update_light(refreshed,thread_failure) &&
            thread_failure.kind==RetailRendererWorldError::wrong_thread;
    }).join();
    check(wrong_thread_refused && &world.lights()[1]==stable_middle,
          "foreign-thread light refresh leaves owner unchanged");
    while(world.lights().size()<world.lights().capacity()) {
        check(world.add_light({1000+world.lights().size(),RetailWorldLightType::ambient,
            {0,0,0},{},false},failure),"fill native light capacity before allocation cut");
    }
    const auto prior=world.lights();
    fail_after=0;
    const bool inserted=world.prepend_light({999,RetailWorldLightType::ambient,{1,1,1},{},false},failure);
    fail_after=-1;
    check(!inserted && failure.kind==RetailRendererWorldError::allocation &&
          world.lights().size()==prior.size(),"failed light front insertion rolls back ownership");
    for(std::size_t i=0;i<prior.size();++i)
        check(world.lights()[i].id==prior[i].id && world.lights()[i].enabled==prior[i].enabled,
              "failed front insertion preserves light order and activation");
    world.clear_lights();
    check(world.lights().empty(),"light fixture owner teardown");
}
} // namespace
