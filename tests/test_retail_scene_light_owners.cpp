#include "mka/retail_scene_light_owners.hpp"
#include <bit>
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
RetailStartupGate continue_first_scene_at_126420(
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



namespace {
struct ConstructedFrames final:NativeRetailSceneLightFrameProvider {
    std::size_t calls{},compose_calls{},fail_at{std::numeric_limits<std::size_t>::max()};
    bool refuse_compose{},saw_reentry_refusal{};
    std::weak_ptr<NativeRetailSceneLightOwners> reenter;
    std::array<std::array<float,3>,64> requests{};
    struct Composition {float player{},offset{};bool opposed{};};
    std::array<Composition,64> compositions{};
    std::optional<RetailSceneDirectionalLightFrame> evaluate(
        const std::array<float,3>& euler,RetailSceneLightingFailure& f) noexcept override {
        const auto index=calls++;if(index<requests.size())requests[index]=euler;
        if(index==fail_at){f={RetailSceneLightingError::unbound_frame,"constructed frame refusal"};return {};}
        if(auto owner=reenter.lock()){
            RetailSceneLightOwnerFailure nested;
            saw_reentry_refusal=!owner->activate(1,nested)&&nested.kind==RetailSceneLightOwnerError::reentrant;
        }
        // Constructed provider, intentionally NOT a console Euler evaluator.
        // Adding10 makes post-production Y visibly different from authored Y.
        return RetailSceneDirectionalLightFrame{{euler[0],euler[1]+10.0f,euler[2]},{euler[1],1,euler[0]}};
    }
    std::optional<float> compose_player_yaw(float player,float offset,bool opposed,
        RetailSceneLightingFailure& f) noexcept override {
        const auto index=compose_calls++;if(index<compositions.size())compositions[index]={player,offset,opposed};
        if(refuse_compose){f={RetailSceneLightingError::unbound_frame,"constructed numeric composition refusal"};return {};}
        // Explicit constructed numeric policy; tests verify argument/branch
        // ownership. This is not the source numeric provider or scheduling.
        volatile float y=opposed?player-std::bit_cast<float>(0x40490fdbu):player;
        volatile float result=y+offset;return result;
    }
};
struct FrameWithoutComposition final:NativeRetailSceneLightFrameProvider {
    std::optional<RetailSceneDirectionalLightFrame> evaluate(
        const std::array<float,3>& e,RetailSceneLightingFailure&) noexcept override {
        return RetailSceneDirectionalLightFrame{e,{0,0,1}};
    }
};
struct ConstructedPlayer final:NativeRetailSceneLightPlayerProvider {
    std::array<float,3> euler{0,3,0};bool refuse{};unsigned calls{};
    std::optional<std::array<float,3>> player_zero_euler(RetailSceneLightingFailure& f) noexcept override {
        ++calls;if(refuse){f={RetailSceneLightingError::unbound_player,"constructed player refusal"};return {};}return euler;
    }
};
struct TickState {unsigned attached{},closed{};bool refuse_attach{},refuse_close{};std::weak_ptr<NativeRetailSceneLightOwners> owner;};
struct ConstructedSubscription final:NativeRetailSceneLightTickSubscription {
    std::shared_ptr<TickState> state;
    explicit ConstructedSubscription(std::shared_ptr<TickState> s):state(std::move(s)){}
    ~ConstructedSubscription(){state->owner.reset();}
    bool close(RetailSceneLightingFailure& f) noexcept override {
        if(state->refuse_close){f={RetailSceneLightingError::owner,"constructed subscription close refusal"};return false;}
        ++state->closed;state->owner.reset();return true;
    }
};
struct ConstructedTicks final:NativeRetailSceneLightTickProvider {
    std::shared_ptr<TickState> state=std::make_shared<TickState>();
    NativeRetailStartupState* revoke_startup{};
    NativeRetailWorld* replace_light_world{};
    std::uint64_t replace_light_id{};
    bool replaced_light{};
    std::unique_ptr<NativeRetailSceneLightTickSubscription> attach(
        std::weak_ptr<NativeRetailSceneLightOwners> owner,RetailSceneLightingFailure& f) noexcept override {
        if(state->refuse_attach){f={RetailSceneLightingError::owner,"constructed scheduler refusal"};return {};}
        try {auto token=std::make_unique<ConstructedSubscription>(state);state->owner=std::move(owner);++state->attached;
            if(revoke_startup){
                // initialize_native_retail_game_session installs two strong
                // Session owners. Drop both, rather than merely clearing the
                // public startup pointer while the reset owner retains it.
                revoke_startup->game_record_reset.reset();
                revoke_startup->game_session.reset();
            }
            if(replace_light_world){
                const auto& lights=replace_light_world->lights();
                const auto found=std::find_if(lights.begin(),lights.end(),[&](const auto& l){return l.id==replace_light_id;});
                if(found==lights.end()){f={RetailSceneLightingError::owner,"constructed replacement source is missing"};return {};}
                auto replacement=*found;replacement.color={.875f,.625f,.375f};replacement.enabled=true;
                RetailRendererWorldFailure wf;
                replaced_light=replace_light_world->remove_light(replace_light_id,wf)&&replace_light_world->add_light(replacement,wf);
                if(!replaced_light){f={RetailSceneLightingError::owner,"constructed light replacement failed"};return {};}
            }
            return token;}
        catch(const std::bad_alloc&){f={RetailSceneLightingError::allocation,"constructed subscription allocation"};return {};}
    }
    bool explicit_tick(RetailSceneLightOwnerFailure& f) {
        auto owner=state->owner.lock();return owner&&owner->update(f);
    }
};
RetailSceneLightingAsset constructed_asset() {
    // Source-derived group/slot semantics, constructed light values and frame
    // providers. No original Euler numeric or game scheduler equivalence claim.
    RetailSceneLightingAsset asset;
    asset.background_mask=0x1009;
    asset.definitions={
        {"ambient",RetailWorldLightType::ambient,RetailSceneLightBehavior::fixed,3,{.25f,.5f,.75f,0},{0,0,0}},
        {"follow",RetailWorldLightType::directional,RetailSceneLightBehavior::follow_player_zero,1,{1,.5f,.25f,1},{.25f,2,.5f}},
        {"oppose",RetailWorldLightType::directional,RetailSceneLightBehavior::oppose_player_zero,1,{.5f,1,.75f,1},{.75f,1,0}}
    };
    asset.groups={{0x100,{0,1}},{4,{2}},{1,{std::nullopt,std::nullopt,std::nullopt}}};
    asset.required_common_groups={8,0x1000};return asset;
}
bool equal_light(const RetailWorldLight& a,const RetailWorldLight& b) {
    return a.id==b.id&&a.identity.same_identity(b.identity)&&a.type==b.type&&a.color==b.color&&a.enabled==b.enabled&&
        std::bit_cast<std::uint32_t>(a.direction.x)==std::bit_cast<std::uint32_t>(b.direction.x)&&
        std::bit_cast<std::uint32_t>(a.direction.y)==std::bit_cast<std::uint32_t>(b.direction.y)&&
        std::bit_cast<std::uint32_t>(a.direction.z)==std::bit_cast<std::uint32_t>(b.direction.z);
}
bool equal_world(const NativeRetailWorld& world,const std::vector<RetailWorldLight>& expected) {
    return world.lights().size()==expected.size()&&std::equal(world.lights().begin(),world.lights().end(),expected.begin(),equal_light);
}
const RetailWorldLight& light(const NativeRetailWorld& world,std::uint64_t id) {
    const auto at=std::find_if(world.lights().begin(),world.lights().end(),[&](const auto& l){return l.id==id;});
    check(at!=world.lights().end(),"expected native light owner exists");return *at;
}
RetailSceneLightOwnerBindings manual_bindings(std::shared_ptr<ConstructedFrames> frames,std::shared_ptr<ConstructedPlayer> player) {
    RetailSceneLightOwnerBindings b;b.mode=RetailSceneLightOwnerMode::ordinary;
    b.scheduling=RetailSceneLightScheduling::manual_component_updates;b.frames=std::move(frames);b.players=std::move(player);return b;
}
void seed_world(NativeRetailWorld& world) {
    RetailRendererWorldFailure f;
    check(world.add_light({700,RetailWorldLightType::ambient,{.1f,.2f,.3f},{},true},f),"common owner700");
    check(world.add_light({701,RetailWorldLightType::directional,{.2f,.3f,.4f},{0,0,1},false},f),"common owner701");
    check(world.add_light({799,RetailWorldLightType::ambient,{.7f,.8f,.9f},{},true},f),"unrelated owner799");
}
}

int main(int argc,char** argv) {
    if(argc!=2){std::fputs("usage: test_retail_scene_light_owners <native_asset_volume>\n",stderr);return 2;}
    if(std::puts("NATIVE_SCENE_LIGHT_OWNER_READY")<0||std::fflush(stdout))return 1;
    try {
        Fixture fixture{std::filesystem::path(argv[1])};
        RetailRendererCoreFailure cf;
        auto core=NativeRetailRendererCore::for_session(fixture.startup.game_session,fixture.allocator,fixture.startup.content,cf);
        check(bool(core)&&renderer_required::construct_core_plugin_0412(*core,cf),"actual world module");
        auto module=core->world_module(cf);check(bool(module),"actual world owner module");
        RetailRendererWorldFailure wf;
        auto handle=module->create_world(wf);check(bool(handle),"actual native world creation");
        auto world=module->resolve_world(*handle,wf);check(bool(world),"actual native world resolution");
        seed_world(*world);
        const auto baseline=world->lights();
        const std::array<RetailSceneCommonLightGroupBinding,2> common{{{8,{700}},{0x1000,{700,701}}}};
        auto asset=constructed_asset();
        auto frames=std::make_shared<ConstructedFrames>();
        auto player=std::make_shared<ConstructedPlayer>();
        auto bindings=manual_bindings(frames,player);
        RetailSceneLightOwnerFailure failure;
        auto refused_creation=[&](RetailSceneLightingAsset a,std::span<const RetailSceneCommonLightGroupBinding> groups,
                                  RetailSceneLightOwnerBindings b,RetailSceneLightOwnerError error) {
            auto result=NativeRetailSceneLightOwners::create(world,a,2000,groups,std::move(b),failure);
            check(!result&&failure.kind==error&&failure.operation&&*failure.operation,"named creation binding refusal");
            check(equal_world(*world,baseline),"creation refusal preserves every existing native light");
        };
        refused_creation(asset,{},bindings,RetailSceneLightOwnerError::unbound_common);
        auto missing_common=common;missing_common[1].light_ids={999};
        refused_creation(asset,missing_common,bindings,RetailSceneLightOwnerError::unbound_common);
        auto wrong=bindings;wrong.mode=RetailSceneLightOwnerMode::mode_seven_unbound;
        refused_creation(asset,common,wrong,RetailSceneLightOwnerError::unsupported_mode);
        wrong=bindings;wrong.frames.reset();
        refused_creation(asset,common,wrong,RetailSceneLightOwnerError::unbound_frame);
        wrong=bindings;wrong.players.reset();
        refused_creation(asset,common,wrong,RetailSceneLightOwnerError::unbound_player);
        wrong=bindings;wrong.scheduling=RetailSceneLightScheduling::unbound;
        refused_creation(asset,common,wrong,RetailSceneLightOwnerError::unbound_task);
        wrong=bindings;wrong.scheduling=RetailSceneLightScheduling::source_tick_provider;
        refused_creation(asset,common,wrong,RetailSceneLightOwnerError::unbound_task);
        auto malformed=asset;malformed.groups[0].definitions[0]=99;
        refused_creation(malformed,common,bindings,RetailSceneLightOwnerError::invalid_asset);
        auto owner=NativeRetailSceneLightOwners::create(world,asset,2000,common,bindings,failure);
        check(owner&&owner->same_world(world.get())&&!owner->same_world(nullptr)&&!owner->active()&&!owner->continued(),"source owner created inactive before scene yield");
        check(owner->contains_light(2000)&&owner->contains_light(700)&&!owner->contains_light(799),"bound owner membership excludes unrelated light");
        check(world->lights().size()==6&&world->lights()[0].id==2002&&world->lights()[1].id==2001&&world->lights()[2].id==2000,
              "ordered group/slot creation attaches native world lights at front");
        check(!light(*world,2000).enabled&&!light(*world,2001).enabled&&!light(*world,2002).enabled,"new source occurrences start disabled");
        check(!owner->activate(1,failure)&&failure.kind==RetailSceneLightOwnerError::unbound_scene_yield,"activation requires explicit yield continuation");
        check(!owner->update(failure)&&failure.kind==RetailSceneLightOwnerError::unbound_scene_yield,"update requires explicit yield continuation");
        auto observed=owner->observe(failure);
        check(observed&&observed->size()==3&&(*observed)[1].captured_y_offset==12&&(*observed)[2].captured_y_offset==11,
              "task captures post-produced Y, not authored Euler Y");
        check(owner->continue_after_scene_yield(failure)&&owner->continued(),"explicit component continuation");
        check(owner->activate(1,failure),"empty background group is a bound group");
        check(!light(*world,2000).enabled&&!light(*world,2001).enabled&&!light(*world,2002).enabled,
              "ambient authored object mask3 does not select it outside group100");
        check(owner->activate(8,failure)&&light(*world,700).enabled&&!light(*world,701).enabled,
              "overlapping common membership selects only requested groups");
        check(owner->activate(0x1000,failure)&&light(*world,700).enabled&&light(*world,701).enabled,
              "overlapping common membership uses union rather than last-group overwrite");
        check(light(*world,799).enabled,"unrelated enabled native light remains untouched");
        const auto prior=world->lights();
        check(!owner->activate(2,failure)&&failure.kind==RetailSceneLightOwnerError::unbound_common&&equal_world(*world,prior),
              "unknown group activation has no partial effects");
        check(owner->activate(0x104,failure),"select both authored directional groups");
        const auto* stable=&light(*world,2001);
        frames->calls=0;frames->compose_calls=0;
        fail_after=0;
        const bool updated=owner->update(failure);
        fail_after=-1;
        check(updated && &light(*world,2001)==stable,"native refresh is allocation-free and preserves world order/identity");
        check(frames->calls==2&&frames->requests[0][1]==15&&frames->compositions[0].offset==12&&
              !frames->compositions[0].opposed&&frames->compositions[1].offset==11&&frames->compositions[1].opposed,
              "follow/oppose receive source branch and captured offset");
        check(light(*world,2001).direction.x==15&&light(*world,2000).enabled,"updated directions and selected ambient reach live world owners");
        player->euler[1]=4;
        check(owner->update(failure)&&light(*world,2001).direction.x==16,"captured task offset stays fixed across updates");
        const auto before_refusal=world->lights();
        frames->fail_at=frames->calls+1;
        check(!owner->update(failure)&&failure.kind==RetailSceneLightOwnerError::unbound_frame&&equal_world(*world,before_refusal),
              "later frame refusal rolls back all staged updates");
        frames->fail_at=std::numeric_limits<std::size_t>::max();
        frames->refuse_compose=true;
        check(!owner->update(failure)&&failure.kind==RetailSceneLightOwnerError::unbound_frame&&equal_world(*world,before_refusal),
              "numeric task composition refusal preserves live frames");
        frames->refuse_compose=false;player->refuse=true;
        check(!owner->update(failure)&&failure.kind==RetailSceneLightOwnerError::unbound_player&&equal_world(*world,before_refusal),
              "missing player observation refuses without changing lights");
        player->refuse=false;
        player->euler[1]=std::numeric_limits<float>::quiet_NaN();
        check(!owner->update(failure)&&failure.kind==RetailSceneLightOwnerError::unbound_player&&equal_world(*world,before_refusal),
              "nonfinite player input refuses");
        player->euler[1]=4;frames->reenter=owner;
        check(owner->update(failure)&&frames->saw_reentry_refusal,"frame callback cannot reenter owner mutation");
        frames->reenter.reset();
        bool foreign_thread_refused=false;
        std::thread([&]{RetailSceneLightOwnerFailure f;foreign_thread_refused=!owner->deactivate(f)&&f.kind==RetailSceneLightOwnerError::wrong_thread;}).join();
        check(foreign_thread_refused,"foreign thread cannot mutate source lights");
        check(owner->set_color(1,{.125f,.25f,.5f,.75f},failure)&&light(*world,2001).color==std::array<float,3>{.125f,.25f,.5f},
              "native color update refreshes existing owner");
        check(owner->deactivate(failure)&&!owner->active()&&!light(*world,700).enabled&&!light(*world,701).enabled&&
              !light(*world,2000).enabled&&!light(*world,2001).enabled&&!light(*world,2002).enabled&&light(*world,799).enabled,
              "source null-object cleanup disables explicit bound members and preserves unrelated state");
        check(owner->close(failure)&&owner->closed()&&world->lights().size()==3&&!light(*world,700).enabled&&light(*world,799).enabled,
              "close removes owned occurrences only, common owners survive disabled");
        check(owner->close(failure)&&!owner->contains_light(700),"close is idempotent and closed owner has no bound membership");

        // Missing numeric composition has an explicit default refusal; an
        // Euler evaluator alone cannot silently supply task arithmetic.
        auto no_composition=bindings;no_composition.frames=std::make_shared<FrameWithoutComposition>();
        auto limited=NativeRetailSceneLightOwners::create(world,asset,3000,common,no_composition,failure);
        check(limited&&limited->continue_after_scene_yield(failure)&&!limited->update(failure)&&
              failure.kind==RetailSceneLightOwnerError::unbound_frame,"unbound task numeric policy is named");
        check(limited->close(failure),"close refused numeric component");

        auto ticks=std::make_shared<ConstructedTicks>();
        auto scheduled=bindings;scheduled.scheduling=RetailSceneLightScheduling::source_tick_provider;scheduled.ticks=ticks;
        auto scheduled_owner=NativeRetailSceneLightOwners::create(world,asset,4000,common,scheduled,failure);
        check(scheduled_owner&&ticks->state->attached==0,"creation does not invent an update cadence");
        ticks->state->refuse_attach=true;
        check(!scheduled_owner->continue_after_scene_yield(failure)&&!scheduled_owner->continued()&&
              failure.kind==RetailSceneLightOwnerError::unbound_task,"scheduler refusal leaves source yield uncontinued");
        ticks->state->refuse_attach=false;
        check(scheduled_owner->continue_after_scene_yield(failure)&&ticks->state->attached==1&&ticks->explicit_tick(failure),
              "explicit constructed scheduler invokes one native update");
        check(scheduled_owner->activate(0x1009,failure),"scheduled owner activation");
        ticks->state->refuse_close=true;const auto retained=world->lights();
        check(!scheduled_owner->close(failure)&&!scheduled_owner->closed()&&equal_world(*world,retained),
              "subscription close refusal retains all owner cleanup state");
        ticks->state->refuse_close=false;
        check(scheduled_owner->close(failure)&&ticks->state->closed==1&&ticks->state->owner.expired(),
              "subscription retry and owner teardown complete");

        {
            auto a=NativeRetailSceneLightOwners::create(world,asset,7000,common,bindings,failure);
            auto b=NativeRetailSceneLightOwners::create(world,asset,8000,common,bindings,failure);
            check(a&&b&&world->bind_scene_lights(a,wf)&&world->scene_lights(wf)==a,
                  "world binds the first live same-world source controller");
            check(!world->bind_scene_lights(b,wf)&&wf.kind==RetailRendererWorldError::invalid_handle&&
                  world->scene_lights(wf)==a,"world rejects a competing live source controller");
            auto foreign_handle=module->create_world(wf);check(bool(foreign_handle),"foreign controller native world");
            auto foreign_world=module->resolve_world(*foreign_handle,wf);check(bool(foreign_world),"foreign controller world resolution");
            const std::array<RetailSceneCommonLightGroupBinding,2> empty_common{{{8,{}},{0x1000,{}}}};
            auto foreign=NativeRetailSceneLightOwners::create(foreign_world,asset,9000,empty_common,bindings,failure);
            check(foreign&&!world->bind_scene_lights(foreign,wf)&&wf.kind==RetailRendererWorldError::invalid_handle&&
                  world->scene_lights(wf)==a,"world rejects a foreign-world source controller");
            bool binding_thread_refused=false;
            std::thread([&]{RetailRendererWorldFailure f;binding_thread_refused=!world->bind_scene_lights(a,f)&&
                f.kind==RetailRendererWorldError::wrong_thread;}).join();
            check(binding_thread_refused,"source-controller binding requires original world thread");
            auto retained_closed_observer=a;
            check(a->close(failure)&&retained_closed_observer->closed()&&!world->scene_lights(wf)&&
                  wf.kind==RetailRendererWorldError::invalid_handle,"closed controller is not a live world binding");
            check(world->bind_scene_lights(b,wf)&&world->scene_lights(wf)==b&&retained_closed_observer->closed(),
                  "closed controller retained by an observer cannot block same-world replacement");
            check(b->close(failure)&&!world->scene_lights(wf)&&wf.kind==RetailRendererWorldError::invalid_handle,
                  "replacement controller closes on the same world");
            check(foreign->close(failure)&&module->destroy_world(*foreign_handle,wf),"foreign controller fixture cleanup");
        }

        for(bool refuse_cleanup:{false,true}){
            Fixture revoked_fixture{std::filesystem::path(argv[1])};
            auto revoked_core=NativeRetailRendererCore::for_session(revoked_fixture.startup.game_session,
                revoked_fixture.allocator,revoked_fixture.startup.content,cf);
            check(revoked_core&&renderer_required::construct_core_plugin_0412(*revoked_core,cf),"revocation world module");
            auto revoked_module=revoked_core->world_module(cf);check(bool(revoked_module),"revocation module owner");
            auto revoked_handle=revoked_module->create_world(wf);check(bool(revoked_handle),"revocation native world");
            auto revoked_world=revoked_module->resolve_world(*revoked_handle,wf);check(bool(revoked_world),"revocation world resolution");
            auto revoking_ticks=std::make_shared<ConstructedTicks>();
            revoking_ticks->revoke_startup=&revoked_fixture.startup;
            revoking_ticks->state->refuse_close=refuse_cleanup;
            auto revoking_bindings=bindings;revoking_bindings.scheduling=RetailSceneLightScheduling::source_tick_provider;
            revoking_bindings.ticks=revoking_ticks;
            const std::array<RetailSceneCommonLightGroupBinding,2> empty_common{{{8,{}},{0x1000,{}}}};
            auto revoked_owner=NativeRetailSceneLightOwners::create(revoked_world,asset,4500,empty_common,revoking_bindings,failure);
            check(bool(revoked_owner),"revocation owner created before external callback");
            const auto revoked_prior=revoked_world->lights();
            const std::weak_ptr<NativeRetailGameSession> revoked_session=revoked_fixture.startup.game_session;
            check(!revoked_owner->continue_after_scene_yield(failure)&&!revoked_owner->continued()&&
                  failure.kind==RetailSceneLightOwnerError::owner&&!revoked_fixture.startup.game_session&&revoked_session.expired()&&
                  equal_world(*revoked_world,revoked_prior),
                  "attach success cannot publish continuation after Session revocation");
            if(refuse_cleanup){
                check(revoking_ticks->state->closed==0&&!revoking_ticks->state->owner.expired(),
                      "post-attach cleanup refusal retains its live subscription token");
                check(!revoked_owner->close(failure)&&failure.kind==RetailSceneLightOwnerError::unbound_task&&
                      revoking_ticks->state->closed==0&&!revoking_ticks->state->owner.expired(),
                      "explicit close retries a retained subscription without forgetting it");
                revoking_ticks->state->refuse_close=false;
            }else check(revoking_ticks->state->closed==1&&revoking_ticks->state->owner.expired(),
                       "post-attach validation refusal cleans callback registration");
            check(!revoked_owner->close(failure)&&failure.kind==RetailSceneLightOwnerError::owner&&
                  revoking_ticks->state->closed==1&&revoking_ticks->state->owner.expired(),
                  "subscription cleanup completes while revoked world access remains a named refusal");
            renderer_required::destroy_core_plugin_0412(*revoked_core);
        }

        {
            auto replacement_handle=module->create_world(wf);check(bool(replacement_handle),"post-attach lifetime world");
            auto replacement_world=module->resolve_world(*replacement_handle,wf);check(bool(replacement_world),"post-attach world resolution");
            seed_world(*replacement_world);
            auto replacing_ticks=std::make_shared<ConstructedTicks>();
            replacing_ticks->replace_light_world=replacement_world.get();replacing_ticks->replace_light_id=8500;
            auto replacing_bindings=bindings;replacing_bindings.scheduling=RetailSceneLightScheduling::source_tick_provider;
            replacing_bindings.ticks=replacing_ticks;
            auto replaced_owner=NativeRetailSceneLightOwners::create(replacement_world,asset,8500,common,replacing_bindings,failure);
            check(bool(replaced_owner),"post-attach owner created with live light references");
            const auto old_identity=light(*replacement_world,8500).identity;
            check(!replaced_owner->continue_after_scene_yield(failure)&&!replaced_owner->continued()&&
                  failure.kind==RetailSceneLightOwnerError::owner&&replacing_ticks->replaced_light&&
                  !old_identity.same_identity(light(*replacement_world,8500).identity),
                  "attach success cannot publish continuation after replacing an owned light lifetime");
            check(replacement_world->admit_render_modules(nullptr,nullptr,nullptr,wf)&&
                  replacing_ticks->state->closed==1&&replacing_ticks->state->owner.expired(),
                  "light replacement guard works while World and Session remain valid and cleans callback");
            const auto replacement_snapshot=replacement_world->lights();
            check(!replaced_owner->close(failure)&&failure.kind==RetailSceneLightOwnerError::owner&&
                  equal_world(*replacement_world,replacement_snapshot),"post-attach cleanup cannot destroy the replacement light");
            check(module->destroy_world(*replacement_handle,wf)&&!replaced_owner->close(failure)&&
                  failure.kind==RetailSceneLightOwnerError::retired&&replaced_owner->closed(),"post-attach stale owner retires with its world");
        }

        // Fresh actual world with one spare vector slot forces a possible
        // partial attachment before the next allocation, without capping lights.
        auto allocation_handle=module->create_world(wf);check(bool(allocation_handle),"allocation rollback world");
        auto allocation_world=module->resolve_world(*allocation_handle,wf);check(bool(allocation_world),"resolve allocation world");
        seed_world(*allocation_world);
        if(allocation_world->lights().size()==allocation_world->lights().capacity())
            check(allocation_world->add_light({800,RetailWorldLightType::ambient,{0,0,0},{},false},wf),"grow rollback vector");
        while(allocation_world->lights().size()+1<allocation_world->lights().capacity())
            check(allocation_world->add_light({900+allocation_world->lights().size(),RetailWorldLightType::ambient,{0,0,0},{},false},wf),"fill rollback vector before last spare slot");
        const auto allocation_baseline=allocation_world->lights();
        bool allocation_success=false,world_insertion_failure=false;unsigned cuts{};
        for(int budget=0;budget<128;++budget){
            fail_after=budget;
            auto candidate=NativeRetailSceneLightOwners::create(allocation_world,asset,5000,common,bindings,failure);
            fail_after=-1;
            if(candidate){check(candidate->close(failure),"close successful allocation candidate");allocation_success=true;break;}
            ++cuts;world_insertion_failure|=failure.world.kind==RetailRendererWorldError::allocation;
            check(failure.kind!=RetailSceneLightOwnerError::none&&equal_world(*allocation_world,allocation_baseline),
                  "every construction allocation cut rolls back world ownership and order");
        }
        check(allocation_success&&cuts>0&&world_insertion_failure&&equal_world(*allocation_world,allocation_baseline),
              "allocation cuts include partial world attachment rollback and eventual success");
        check(module->destroy_world(*allocation_handle,wf),"destroy allocation world");

        for(bool replace_common:{false,true}){
            auto stale_handle=module->create_world(wf);check(bool(stale_handle),"light lifetime test world");
            auto stale_world=module->resolve_world(*stale_handle,wf);check(bool(stale_world),"light lifetime world resolution");
            seed_world(*stale_world);
            auto stale_owner=NativeRetailSceneLightOwners::create(stale_world,asset,10000,common,bindings,failure);
            check(stale_owner&&stale_owner->continue_after_scene_yield(failure)&&stale_owner->activate(0x110d,failure),
                  "light lifetime source owner is live and active before replacement");
            const auto id=replace_common?700u:10000u;
            const auto prior_light=light(*stale_world,id);
            auto replacement=prior_light;
            replacement.color={.875f,.625f,.375f};replacement.enabled=true;
            check(stale_world->remove_light(id,wf)&&stale_world->add_light(replacement,wf),
                  "same ID and same kind are recreated with a new native lifetime");
            replacement=light(*stale_world,id);
            check(replacement.type==prior_light.type&&!prior_light.identity.same_identity(replacement.identity)&&
                  !stale_owner->contains_light(id),"reusing a lookup ID cannot revive the source owner's retired reference");
            const auto replacement_snapshot=stale_world->lights();
            const auto expected_failure=replace_common?RetailSceneLightOwnerError::unbound_common:RetailSceneLightOwnerError::owner;
            check(!stale_owner->activate(1,failure)&&failure.kind==expected_failure&&equal_world(*stale_world,replacement_snapshot),
                  "stale owner activation refuses before changing any bound or replacement light");
            check(!stale_owner->update(failure)&&failure.kind==expected_failure&&equal_world(*stale_world,replacement_snapshot),
                  "stale owner frame refresh cannot mutate a same-kind replacement");
            check(!stale_owner->set_color(0,{1,0,0,1},failure)&&failure.kind==expected_failure&&equal_world(*stale_world,replacement_snapshot),
                  "stale owner color publication cannot mutate replacement or other lights");
            check(!stale_owner->deactivate(failure)&&failure.kind==expected_failure&&equal_world(*stale_world,replacement_snapshot),
                  "stale cleanup cannot disable a foreign replacement");
            check(!stale_owner->close(failure)&&failure.kind==expected_failure&&equal_world(*stale_world,replacement_snapshot)&&
                  light(*stale_world,id).identity.same_identity(replacement.identity),
                  "stale close cannot remove or mutate a foreign same-ID same-kind replacement");
            check(module->destroy_world(*stale_handle,wf)&&!stale_owner->close(failure)&&
                  failure.kind==RetailSceneLightOwnerError::retired&&stale_owner->closed(),
                  "world retirement releases a stale controller without touching replacement owners");
        }

        // A retired world cannot be written through a surviving source owner.
        auto retired_owner=NativeRetailSceneLightOwners::create(world,asset,6000,common,bindings,failure);
        check(retired_owner&&module->destroy_world(*handle,wf),"retire world while source owner exists");
        check(!retired_owner->close(failure)&&failure.kind==RetailSceneLightOwnerError::retired&&retired_owner->closed(),
              "already retired world cleanup is named and releases source-owner binding");
        renderer_required::destroy_core_plugin_0412(*core);
        std::printf("PASS_NATIVE_SCENE_LIGHT_OWNERS constructed_frames=1 source_numeric_equivalence=0 native_scheduler_equivalence=0 allocation_cuts=%u\n",cuts);
        return 0;
    } catch(const std::exception& e){fail_after=-1;std::fprintf(stderr,"SCENE_LIGHT_OWNER_ASSERTION: %s\n",e.what());return 1;}
}

