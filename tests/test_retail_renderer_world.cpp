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
thread_local int fail_after = -1; thread_local void (*scene_allocation_hook)() = nullptr; thread_local void* scene_allocation_context = nullptr;
}

void* operator new(std::size_t n) { if(scene_allocation_hook){auto hook=scene_allocation_hook;scene_allocation_hook=nullptr;hook();}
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

void verify_light_mutation_boundaries(NativeRetailWorld&); void verify_scene_object_submission_boundaries(const std::filesystem::path&); void verify_source_scene_value_kernels(); void verify_scene_submission_scope(const std::filesystem::path&);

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

int main() { std::puts("SOURCE_SCENE_SUBMISSION_INPUT_READY"); std::fflush(stdout);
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

        verify_scene_object_submission_boundaries(root); verify_source_scene_value_kernels(); verify_scene_submission_scope(root); std::puts("PASS: test_native_retail_renderer_world passed all 9 scoped verification stages plus scene-object submission lifetime checks.");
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

namespace {
// Native lifetime/admission checks only; no retail wall-task or queue-depth claim.
struct SceneObjectFixture {
    Fixture fixture;
    std::shared_ptr<NativeRetailRendererCore> core;
    std::shared_ptr<NativeRetailRendererWorldModule> module;
    std::shared_ptr<NativeRetailRendererFrames> frames;
    NativeRetailRendererFrameHandle frame;
    NativeRetailWorldHandle handle;
    std::shared_ptr<NativeRetailWorld> world;
    explicit SceneObjectFixture(const std::filesystem::path& root) : fixture(root) {
        RetailRendererCoreFailure cf;
        core=NativeRetailRendererCore::for_session(fixture.startup.game_session,
            fixture.allocator,fixture.startup.content,cf);
        check(bool(core)&&renderer_required::construct_core_plugin_0403(*core,cf)&&
            renderer_required::construct_core_plugin_0412(*core,cf),"scene submission actual modules");
        frames=core->frames(cf);module=core->world_module(cf);
        RetailRendererFrameFailure ff;
        auto created=frames->create_base_frame(ff);
        check(bool(created),"scene submission actual frame");frame=*created;
        RetailRendererWorldFailure wf;
        auto wh=module->create_world(wf);check(bool(wh),"scene submission actual world");handle=*wh;
        world=module->resolve_world(handle,wf);check(bool(world),"scene submission resolve world");
    }
    RetailWorldSceneObject object(std::uint64_t id) const {
        RetailWorldSceneObject value;value.id=id;value.frame=frame;
        value.triangles.resize(3);value.triangles[1].position.x=1;value.triangles[2].position.y=1;
        return value;
    }
};

void verify_scene_object_submission_boundaries(const std::filesystem::path& root) {
    SceneObjectFixture x(root);RetailRendererWorldFailure f;
    check(x.world->add_scene_object(x.object(7),f)&&x.world->add_scene_object(x.object(8),f),
        "scene submission fixture insertions");
    const auto first=x.world->scene_objects()[0].identity;
    const auto second=x.world->scene_objects()[1].identity;
    check(!first.empty()&&!second.empty()&&!first.same_identity(second),"scene objects own distinct opaque lifetimes");
    const std::array handles{first,second};
    const auto* stable=&x.world->scene_objects()[0];
    const auto* triangles=stable->triangles.data();
    fail_after=0;
    const bool changed=x.world->set_scene_object_submission(handles,{false,-17},f);
    fail_after=-1;
    check(changed&&&x.world->scene_objects()[0]==stable&&stable->triangles.data()==triangles&&
        !stable->visible&&stable->source_queue_key==-17&&x.world->scene_objects()[1].source_queue_key==-17&&
        x.world->scene_objects()[0].id==7&&x.world->scene_objects()[1].id==8&&
        stable->identity.same_identity(first)&&stable->frame.same_identity(x.frame),
        "validated scene submission is allocation-free and preserves geometry identity and list order");
    check(x.world->set_scene_object_submission(handles,{true,{}},f)&&stable->visible&&
        !stable->source_queue_key&&x.world->scene_objects()[1].visible,
        "null queue key is an explicit native policy and clears prior key");
    const std::array mixed_empty{first,NativeRetailWorldSceneObjectHandle{}};
    check(!x.world->set_scene_object_submission(mixed_empty,{false,45},f)&&
        f.kind==RetailRendererWorldError::invalid_handle&&stable->visible&&!stable->source_queue_key,
        "invalid trailing batch identity cannot partially publish visibility or key");
    check(!x.world->add_scene_object(x.object(7),f)&&f.kind==RetailRendererWorldError::reentrant&&
        x.world->scene_objects()[0].identity.same_identity(first),"duplicate scene insertion preserves identity");

    auto other_handle=x.module->create_world(f);check(bool(other_handle),"second submission world");
    auto other=x.module->resolve_world(*other_handle,f);check(bool(other)&&other->add_scene_object(x.object(7),f),
        "same numeric scene ID in another world");
    const std::array mixed_foreign{first,other->scene_objects()[0].identity};
    check(!x.world->set_scene_object_submission(mixed_foreign,{false,4},f)&&
        f.kind==RetailRendererWorldError::foreign_owner&&stable->visible&&!stable->source_queue_key&&
        other->scene_objects()[0].visible,"same-session foreign world handle cannot substitute same numeric ID");
    {
        SceneObjectFixture foreign(root);check(foreign.world->add_scene_object(foreign.object(7),f),"foreign Session scene object");
        const std::array cross_session{first,foreign.world->scene_objects()[0].identity};
        check(!x.world->set_scene_object_submission(cross_session,{false,4},f)&&
            f.kind==RetailRendererWorldError::foreign_owner&&stable->visible,
            "foreign Session batch rejects before publishing any object");
    }
    bool wrong_thread=false;
    std::thread([&]{RetailRendererWorldFailure tf;wrong_thread=
        !x.world->set_scene_object_submission(handles,{false,6},tf)&&tf.kind==RetailRendererWorldError::wrong_thread;}).join();
    check(wrong_thread&&stable->visible&&!stable->source_queue_key,"foreign thread submission is refused atomically");
    const std::array repeated{first,first};
    check(x.world->set_scene_object_submission(repeated,{true,12},f)&&stable->source_queue_key==12,
        "repeated same-lifetime handles have the same idempotent batch state");
    check(x.world->set_scene_object_submission({}, {false,99},f)&&stable->visible&&stable->source_queue_key==12,
        "empty live batch changes no objects");

    check(x.world->remove_scene_object(7,f),"scene lifetime removal");
    auto replacement=x.object(7);replacement.identity=first;
    check(x.world->add_scene_object(std::move(replacement),f),"same-ID scene replacement");
    const auto replacement_handle=x.world->scene_objects()[1].identity;
    check(!replacement_handle.same_identity(first),"insertion ignores supplied stale identity and allocates fresh lifetime");
    const std::array mixed_stale{second,first};
    check(!x.world->set_scene_object_submission(mixed_stale,{false,1},f)&&
        f.kind==RetailRendererWorldError::invalid_handle&&x.world->scene_objects()[0].visible&&
        x.world->scene_objects()[1].visible,"retired same-ID identity refuses entire batch without ABA");
    x.world->clear_scene_objects();
    check(x.world->scene_objects().empty()&&x.world->add_scene_object(x.object(7),f),"clear then replace scene object");
    const std::array cleared{replacement_handle};
    check(!x.world->set_scene_object_submission(cleared,{false,1},f)&&f.kind==RetailRendererWorldError::invalid_handle&&
        x.world->scene_objects()[0].visible,"clear retires all old scene identities");

    unsigned allocation_cuts=0;bool allocation_success=false;
    for(int cut=0;cut<8&&!allocation_success;++cut){
        auto wh=x.module->create_world(f);check(bool(wh),"allocation-cut world");
        auto world=x.module->resolve_world(*wh,f);check(bool(world)&&world->add_scene_object(x.object(1),f),"allocation-cut baseline");
        const auto identity=world->scene_objects()[0].identity;
        auto candidate=x.object(2);candidate.identity=identity;
        fail_after=cut;const bool inserted=world->add_scene_object(std::move(candidate),f);fail_after=-1;
        if(!inserted){
            ++allocation_cuts;
            check(f.kind==RetailRendererWorldError::allocation&&world->scene_objects().size()==1&&
                world->scene_objects()[0].identity.same_identity(identity),"failed scene insertion preserves original objects and tokens");
            check(world->add_scene_object(x.object(2),f),"failed scene insertion leaves no phantom ID or token");
        }else allocation_success=true;
        check(!world->scene_objects()[1].identity.same_identity(identity),"allocation rollback cannot reuse supplied identity");
        const std::array owned{world->scene_objects()[0].identity,world->scene_objects()[1].identity};
        fail_after=0;const bool submitted=world->set_scene_object_submission(owned,{false,31},f);fail_after=-1;
        check(submitted&&!world->scene_objects()[0].visible&&!world->scene_objects()[1].visible,
            "successful or retried insertion publishes complete usable lifetime ownership");
        check(x.module->destroy_world(*wh,f),"allocation-cut world teardown");
    }
    check(allocation_success&&allocation_cuts>=3,"scene insertion covers record and both vector allocation cuts");
    {
        const auto live=x.world->scene_objects()[0].identity;
        struct ReentryContext{NativeRetailWorld* world;NativeRetailWorldSceneObjectHandle identity;bool rejected;};
        ReentryContext context{x.world.get(),live,false};auto candidate=x.object(10);
        scene_allocation_context=&context;
        scene_allocation_hook=+[]{auto& value=*static_cast<ReentryContext*>(scene_allocation_context);
            RetailRendererWorldFailure rf;const std::array batch{value.identity};
            value.rejected=!value.world->set_scene_object_submission(batch,{false,9},rf)&&
                rf.kind==RetailRendererWorldError::reentrant;
            value.world->clear_scene_objects();
            value.rejected=value.rejected&&!value.world->remove_scene_object(7,rf)&&
                rf.kind==RetailRendererWorldError::reentrant;};
        const bool inserted=x.world->add_scene_object(std::move(candidate),f);
        scene_allocation_hook=nullptr;scene_allocation_context=nullptr;
        check(inserted&&context.rejected&&x.world->scene_objects().size()==2&&
            x.world->scene_objects()[0].identity.same_identity(live)&&x.world->scene_objects()[0].visible,
            "allocation reentry cannot clear remove or mutate the insertion's existing owners");
    }
    const auto retired_identity=x.world->scene_objects()[0].identity;
    check(x.module->destroy_world(x.handle,f),"retire world while external world reference survives");
    const std::array retired_batch{retired_identity};
    check(!x.world->set_scene_object_submission(retired_batch,{false,1},f)&&
        f.kind==RetailRendererWorldError::retired_world&&x.world->scene_objects()[0].visible,
        "retired World rejects submission despite retained native object and external handles");
    auto rejected=x.object(9);
    check(!x.world->add_scene_object(std::move(rejected),f)&&f.kind==RetailRendererWorldError::retired_world,
        "retired World rejects new scene-object ownership");
    check(x.module->destroy_world(*other_handle,f),"foreign world teardown");

    {
        SceneObjectFixture revoked(root);
        auto candidate=revoked.object(1);
        scene_allocation_context=&revoked;
        scene_allocation_hook=+[]{auto& value=*static_cast<SceneObjectFixture*>(scene_allocation_context);
            value.fixture.startup.game_record_reset.reset();value.fixture.startup.game_session.reset();};
        const bool inserted=revoked.world->add_scene_object(std::move(candidate),f);
        scene_allocation_hook=nullptr;scene_allocation_context=nullptr;
        check(!inserted&&f.kind==RetailRendererWorldError::owner&&revoked.world->scene_objects().empty(),
            "Session expiry during identity allocation is revalidated before publication");
        check(!revoked.world->set_scene_object_submission({}, {false,1},f)&&f.kind==RetailRendererWorldError::owner,
            "even empty batch requires a live Session");
    }
    {
        SceneObjectFixture revoked(root);check(revoked.world->add_scene_object(revoked.object(1),f),"revoked-world baseline");
        auto candidate=revoked.object(2);
        struct RetireContext{SceneObjectFixture* fixture;bool retired;};RetireContext context{&revoked,false};
        scene_allocation_context=&context;
        scene_allocation_hook=+[]{auto& value=*static_cast<RetireContext*>(scene_allocation_context);RetailRendererWorldFailure rf;
            value.retired=value.fixture->module->destroy_world(value.fixture->handle,rf);};
        const bool inserted=revoked.world->add_scene_object(std::move(candidate),f);
        scene_allocation_hook=nullptr;scene_allocation_context=nullptr;
        check(context.retired&&!inserted&&f.kind==RetailRendererWorldError::retired_world&&revoked.world->scene_objects().size()==1,
            "World retirement during allocation cannot publish a scene object or retain a fresh token");
    }
    std::printf("scene-object submission: allocation cuts=%u; batch/thread/Session/World/lifetime checks passed\n",allocation_cuts);
}
} // namespace

#include "mka/retail_scene_queue.hpp"
#include "mka/retail_scene_visibility.hpp"
#include <bit>
#include <cfenv>

namespace {
void verify_source_scene_value_kernels() {
    std::puts("SOURCE_SCENE_SUBMISSION_INPUT_READY");
    std::fflush(stdout);
    const std::array<std::int32_t,9> keys{56,std::numeric_limits<std::int32_t>::max(),-1,42,
        std::numeric_limits<std::int32_t>::min(),56,0,42,12};
    std::vector<RetailConstantDepthSceneQueuePosition> queue;
    for(std::size_t i=0;i<keys.size();++i)queue.push_back({keys[i],i});
    std::sort(queue.begin(),queue.end(),retail_constant_depth_scene_precedes);
    constexpr std::array<std::size_t,9> expected{4,2,6,8,3,7,0,5,1};
    for(std::size_t i=0;i<expected.size();++i)
        check(queue[i].enqueue_order==expected[i],"source signed queue keys and equal-key enqueue order");
    queue.clear();
    for(std::size_t i=1024;i>0;--i)queue.push_back({56,i-1});
    std::sort(queue.begin(),queue.end(),retail_constant_depth_scene_precedes);
    for(std::size_t i=0;i<queue.size();++i)
        check(queue[i].enqueue_order==i,"native queue preserves ties beyond original fixed pool size");
    check(!retail_scene_key_has_constant_depth(45)&&retail_scene_key_has_constant_depth(44)&&
        retail_scene_key_has_constant_depth(46)&&retail_scene_key_has_constant_depth(-1),
        "source key45 depth remains separate from constant-depth family");
    struct AxisCase{std::uint32_t x;bool b1,b2;};
    constexpr std::array cases{
        AxisCase{0x411f1687,false,false},AxisCase{0x411f1686,false,false},AxisCase{0x411f1688,true,false},
        AxisCase{0xc11f1687,false,false},AxisCase{0xc11f1686,false,false},AxisCase{0xc11f1688,false,true},
        AxisCase{0,false,false},AxisCase{0x80000000,false,false},AxisCase{0x41000000,false,false},
        AxisCase{0xc1000000,false,false},AxisCase{0x00800000,false,false},AxisCase{0x80800000,false,false},
        AxisCase{0x5d800000,true,false},AxisCase{0xdd800000,false,true}};
    struct RoundGuard{int prior{std::fegetround()};~RoundGuard(){std::fesetround(prior);}} rounding;
    std::size_t axis_checks{};
    for(const auto mode:std::array{FE_TONEAREST,FE_DOWNWARD,FE_UPWARD,FE_TOWARDZERO}){
        check(std::fesetround(mode)==0,"constructed axis cases set host rounding mode");
        for(const auto& c:cases){
            RetailSceneVisibilityFailure f;
            const auto state=evaluate_retail_armory_axis_wall_states({std::bit_cast<float>(c.x),0,0},f);
            check(state&&state->inverse_b1==c.b1&&state->inverse_b2==c.b2,
                "source axis strict threshold equality adjacent sign and domain edges");
            ++axis_checks;
        }
        RetailSceneVisibilityFailure f;
        const auto extreme=std::bit_cast<float>(std::uint32_t{0x5d800000});
        const auto state=evaluate_retail_armory_axis_wall_states({11,extreme,-extreme},f);
        check(state&&state->inverse_b1&&!state->inverse_b2,"axis reduction remains valid at proved square-accumulation bounds");
        for(const auto bits:std::array<std::uint32_t,8>{1,0x80000001,0x007fffff,0x807fffff,0x7f800000,0xff800000,0x7fc12345,0x5d800001}){
            const auto value=std::bit_cast<float>(bits);
            check(!evaluate_retail_armory_axis_wall_states({value,0,0},f)&&
                !evaluate_retail_armory_axis_wall_states({11,value,0},f)&&
                !evaluate_retail_armory_axis_wall_states({-11,0,value},f),
                "unproved denormal nonfinite or oversized position refuses on every component");
        }
    }
    std::printf("PASS_NATIVE_SOURCE_SCENE_VALUES queue_vectors=%zu stable_ties=1024 axis_vectors=%zu scope=source_derived_component\n",expected.size(),axis_checks);
}
} // namespace

namespace {
void verify_scene_submission_scope(const std::filesystem::path& root) {
    SceneObjectFixture x(root);RetailRendererWorldFailure f;
    check(x.world->add_scene_object(x.object(1),f),"scope fixture scene object");
    RetailHudSubmission hud;hud.logical_width=64;hud.logical_height=48;
    check(x.world->set_hud_submission(hud,f),"scope fixture HUD");
    RetailWorldBspSector sector;sector.id=1;
    auto sector_index=x.world->add_bsp_sector(sector,f);
    check(sector_index&&*sector_index==0,"scope fixture BSP");x.world->set_bsp_root(0);
    const auto identity=x.world->scene_objects()[0].identity;
    const std::array handles{identity};
    const auto* objects=x.world->scene_objects().data();
    const auto* sectors=x.world->bsp_sectors().data();
    const auto* hud_address=&*x.world->hud_submission();
    const auto worlds_before=x.module->active_count();
    fail_after=0;auto scope=x.world->begin_scene_submission(x.world,f);fail_after=-1;
    check(scope&&scope->validate(f),"scene submission acquire and validation allocate nothing");
    check(!x.world->begin_scene_submission(x.world,f)&&f.kind==RetailRendererWorldError::reentrant,
        "nested scene submission acquisition refuses");
    auto candidate=x.object(2);
    check(!x.world->add_scene_object(std::move(candidate),f)&&f.kind==RetailRendererWorldError::reentrant,
        "scene submission scope refuses object addition");
    check(!x.world->remove_scene_object(1,f)&&f.kind==RetailRendererWorldError::reentrant,
        "scene submission scope refuses object removal");
    check(!x.world->set_scene_object_submission(handles,{false,45},f)&&f.kind==RetailRendererWorldError::reentrant,
        "scene submission scope refuses queue and visibility mutation");
    x.world->clear_scene_objects();x.world->clear_hud_submission();x.world->clear_bsp_sectors();x.world->set_bsp_root(-1);
    check(!x.world->set_hud_submission(hud,f)&&f.kind==RetailRendererWorldError::reentrant&&
        !x.world->add_bsp_sector(sector,f)&&f.kind==RetailRendererWorldError::reentrant,
        "scene submission scope refuses HUD and BSP insertion");
    check(!x.world->release_gpu_resources(f)&&f.kind==RetailRendererWorldError::reentrant&&
        std::string_view(f.operation).find("scope")!=std::string_view::npos,
        "scene submission scope refuses even otherwise-empty explicit GPU resource release by name");
    x.world->release_gpu_resources();
    check(!x.module->destroy_world(x.handle,f)&&f.kind==RetailRendererWorldError::reentrant&&
        x.module->active_count()==worlds_before&&x.module->resolve_world(x.handle,f)==x.world,
        "module destruction refuses before removing or retiring active scope World");
    check(x.world->scene_objects().data()==objects&&x.world->scene_objects().size()==1&&
        x.world->scene_objects()[0].visible&&!x.world->scene_objects()[0].source_queue_key&&
        x.world->scene_objects()[0].identity.same_identity(identity)&&x.world->bsp_sectors().data()==sectors&&
        x.world->bsp_root_sector()==0&&x.world->hud_submission()&&&*x.world->hud_submission()==hud_address&&scope->validate(f),
        "all borrowed scene vectors HUD lifetime and queue values remain stable across refused callout mutations");
    bool wrong_thread=false;
    std::thread([&]{RetailRendererWorldFailure tf;wrong_thread=!scope->validate(tf)&&
        tf.kind==RetailRendererWorldError::wrong_thread&&!x.world->begin_scene_submission(x.world,tf)&&
        tf.kind==RetailRendererWorldError::wrong_thread;}).join();
    check(wrong_thread&&scope->validate(f),"scope validation and reacquisition require owner thread");
    NativeRetailWorldSceneSubmissionScope moved(std::move(*scope));
    check(!scope->validate(f)&&f.kind==RetailRendererWorldError::invalid_handle&&moved.validate(f),
        "move transfers scene submission flag ownership and invalidates source scope");
    scope.reset();
    check(!x.world->set_scene_object_submission(handles,{false,56},f)&&f.kind==RetailRendererWorldError::reentrant,
        "moved-from scope destruction cannot unlock another scope");
    moved=std::move(moved);check(moved.validate(f),"scope self move preserves ownership");
    {
        auto second_handle=x.module->create_world(f);check(bool(second_handle),"scope second world");
        auto second=x.module->resolve_world(*second_handle,f);check(bool(second),"scope second world resolve");
        check(!x.world->begin_scene_submission(second,f)&&f.kind==RetailRendererWorldError::foreign_owner,
            "scope acquire rejects another World's self owner");
        auto second_scope=second->begin_scene_submission(second,f);check(bool(second_scope),"independent World borrow");
        moved=std::move(*second_scope);
        check(moved.validate(f)&&x.world->set_scene_object_submission(handles,{false,56},f),
            "move assignment releases old World flag and retains only new World flag");
        check(!x.module->destroy_world(*second_handle,f)&&f.kind==RetailRendererWorldError::reentrant,
            "move-assigned scope continues protecting target World");
        second_scope.reset();
    }
    // moved still owns the second World. Reacquiring x proves its previous
    // flag was released; destruction of this local scope restores it again.
    {
        auto reacquired=x.world->begin_scene_submission(x.world,f);check(bool(reacquired),"released World can be reacquired");
    }
    check(x.world->set_scene_object_submission(handles,{true,{}},f)&&
        x.world->set_hud_submission(hud,f)&&x.world->release_gpu_resources(f),
        "ordinary scope release restores scene/HUD/GPU mutation");
    std::shared_ptr<NativeRetailWorld> false_owner(x.world.get(),[](NativeRetailWorld*){});
    check(!x.world->begin_scene_submission(false_owner,f)&&f.kind==RetailRendererWorldError::foreign_owner,
        "same pointer with a forged ownership control block cannot acquire scene scope");
    {
        SceneObjectFixture revoked(root);check(revoked.world->add_scene_object(revoked.object(1),f)&&
            revoked.world->set_hud_submission(hud,f),"forced-retirement scope fixture");
        auto held=revoked.world->begin_scene_submission(revoked.world,f);check(bool(held),"forced-retirement acquire");
        const auto* prior=revoked.world->scene_objects().data();const auto* prior_hud=&*revoked.world->hud_submission();
        revoked.module->retire();
        check(!held->validate(f)&&f.kind==RetailRendererWorldError::retired_world&&
            revoked.world->scene_objects().data()==prior&&revoked.world->scene_objects().size()==1&&
            revoked.world->hud_submission()&&&*revoked.world->hud_submission()==prior_hud,
            "forced Module retirement revokes admission immediately but retains borrowed storage");
        held.reset();
        check(!revoked.world->hud_submission(),"scope release completes deferred World retirement rather than last-owner cleanup");
    }
    {
        SceneObjectFixture expired(root);auto held=expired.world->begin_scene_submission(expired.world,f);
        check(bool(held),"Session expiry scope fixture");
        expired.fixture.startup.game_record_reset.reset();expired.fixture.startup.game_session.reset();
        check(!held->validate(f)&&f.kind==RetailRendererWorldError::owner,"scope never extends Session lifetime");
        held.reset();
    }
    {
        SceneObjectFixture retained(root);check(retained.world->add_scene_object(retained.object(1),f)&&
            retained.world->set_hud_submission(hud,f),"strong scope fixture");
        std::weak_ptr<NativeRetailWorld> weak_world=retained.world;
        std::weak_ptr<NativeRetailRendererWorldModule> weak_module=retained.module;
        auto held=retained.world->begin_scene_submission(retained.world,f);check(bool(held),"strong scope acquire");
        renderer_required::destroy_core_plugin_0412(*retained.core);
        retained.world.reset();retained.module.reset();retained.core.reset();
        check(!weak_world.expired()&&!weak_module.expired(),"scope strongly retains actual World and module across all external owner resets");
        {
            const auto world=weak_world.lock();
            check(world&&world->scene_objects().size()==1&&world->hud_submission(),
                "strong scope preserves borrowed records and HUD across Core forced retirement");
        }
        check(!held->validate(f),"Core retirement invalidates retained scope admission");
        held.reset();
        check(weak_world.expired()&&weak_module.expired(),"scope and module graph leaves no strong ownership cycle after release");
    }
    {
        SceneObjectFixture inserting(root);auto candidate=inserting.object(1);
        struct Context{SceneObjectFixture* value;bool refused;};Context context{&inserting,false};
        scene_allocation_context=&context;
        scene_allocation_hook=+[]{auto& c=*static_cast<Context*>(scene_allocation_context);RetailRendererWorldFailure rf;
            c.refused=!c.value->world->begin_scene_submission(c.value->world,rf)&&rf.kind==RetailRendererWorldError::reentrant;};
        const bool inserted=inserting.world->add_scene_object(std::move(candidate),f);
        scene_allocation_hook=nullptr;scene_allocation_context=nullptr;
        check(inserted&&context.refused,"scope acquire cannot enter a scene insertion allocation callout");
    }
    std::puts("PASS_NATIVE_SCENE_SUBMISSION_SCOPE lifetime_mutation_move_revocation_checks=passed");
}
} // namespace
