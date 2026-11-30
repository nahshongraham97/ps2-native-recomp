#include "mka/retail_scene_light_owners.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
#include <new>
#include <thread>
#include <utility>

namespace mka::retail {
namespace {
bool fail(RetailSceneLightOwnerFailure& f,RetailSceneLightOwnerError kind,const char* operation) noexcept {
    f.kind=kind;f.operation=operation;return false;
}
bool bit(std::uint64_t mask) noexcept {return mask&&!(mask&(mask-1));}
bool finite(const std::array<float,3>& v) noexcept {
    return std::all_of(v.begin(),v.end(),[](float x){return std::isfinite(x);});
}
bool valid_color(const std::array<float,4>& v) noexcept {
    return std::all_of(v.begin(),v.end(),[](float x){return std::isfinite(x)&&x>=0;});
}
bool valid_frame(const RetailSceneDirectionalLightFrame& f) noexcept {
    const auto& at=f.world_at;
    const float squared=at.x*at.x+at.y*at.y+at.z*at.z;
    return finite(f.normalized_euler)&&std::isfinite(squared)&&squared>1e-12f;
}
struct Busy {
    bool& value;
    explicit Busy(bool& v) noexcept:value(v){value=true;}
    ~Busy(){value=false;}
};
}

struct NativeRetailSceneLightOwners::State {
    struct Common {std::uint64_t id{},mask{};NativeRetailWorldLightHandle identity;};
    std::shared_ptr<NativeRetailWorld> world;
    RetailSceneLightingAsset asset;
    RetailSceneLightOwnerBindings bindings;
    std::vector<RetailSceneLightOwnedObservation> owned,staged;
    std::vector<Common> common;
    std::vector<RetailWorldLight> before,publication;
    std::unique_ptr<NativeRetailSceneLightTickSubscription> subscription;
    const std::thread::id thread{std::this_thread::get_id()};
    std::uint64_t available_masks{};
    bool busy{},continued{},closed{},active{},touched_common{};

    bool world_access(RetailSceneLightOwnerFailure& f) const noexcept {
        if(!world)return fail(f,RetailSceneLightOwnerError::owner,"scene light native world is missing");
        if(world->admit_render_modules(nullptr,nullptr,nullptr,f.world))return true;
        const auto kind=f.world.kind==RetailRendererWorldError::retired_world?RetailSceneLightOwnerError::retired:
            f.world.kind==RetailRendererWorldError::wrong_thread?RetailSceneLightOwnerError::wrong_thread:RetailSceneLightOwnerError::owner;
        return fail(f,kind,f.world.operation);
    }
    bool access(RetailSceneLightOwnerFailure& f) const noexcept {
        f={};
        if(std::this_thread::get_id()!=thread)return fail(f,RetailSceneLightOwnerError::wrong_thread,"scene light owner requires its original thread");
        if(closed)return fail(f,RetailSceneLightOwnerError::retired,"scene light owner is closed");
        if(busy)return fail(f,RetailSceneLightOwnerError::reentrant,"scene light owner callback reentry refused");
        return world_access(f);
    }
    const RetailWorldLight* find(std::uint64_t id) const noexcept {
        const auto& lights=world->lights();
        const auto at=std::find_if(lights.begin(),lights.end(),[&](const auto& l){return l.id==id;});
        return at==lights.end()?nullptr:&*at;
    }
    bool validate_asset(RetailSceneLightOwnerFailure& f) {
        if(bindings.mode==RetailSceneLightOwnerMode::mode_seven_unbound)
            return fail(f,RetailSceneLightOwnerError::unsupported_mode,"scene light mode7 owner/player/task context is unbound");
        if(bindings.mode!=RetailSceneLightOwnerMode::ordinary)
            return fail(f,RetailSceneLightOwnerError::unsupported_mode,"scene light execution mode is unbound");
        for(std::size_t i=0;i<asset.definitions.size();++i){
            const auto& d=asset.definitions[i];
            if(d.key.empty()||std::any_of(d.key.begin(),d.key.end(),[](unsigned char c){return c<32||c>126;})||
               !valid_color(d.color)||!finite(d.initial_euler))
                return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene light definition key/color/Euler is invalid");
            for(std::size_t j=0;j<i;++j)if(asset.definitions[j].key==d.key)
                return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene light definition key is duplicated");
            if(d.kind!=RetailWorldLightType::ambient&&d.kind!=RetailWorldLightType::directional)
                return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene light point or unknown kind is unsupported");
            if(d.behavior!=RetailSceneLightBehavior::fixed&&d.behavior!=RetailSceneLightBehavior::follow_player_zero&&d.behavior!=RetailSceneLightBehavior::oppose_player_zero)
                return fail(f,RetailSceneLightOwnerError::unbound_task,"scene light update behavior is unsupported");
            if(d.kind==RetailWorldLightType::ambient&&(d.behavior!=RetailSceneLightBehavior::fixed||
               std::any_of(d.initial_euler.begin(),d.initial_euler.end(),[](float x){return x!=0;})))
                return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene ambient light cannot own a frame or update behavior");
        }
        for(const auto& group:asset.groups){
            if(!bit(group.mask)||(available_masks&group.mask))return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene light authored group is invalid or duplicated");
            available_masks|=group.mask;
            for(const auto& d:group.definitions)if(d&&*d>=asset.definitions.size())
                return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene light authored group reference is out of range");
        }
        for(auto mask:asset.required_common_groups){
            if(!bit(mask)||(available_masks&mask))return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene light required common group is invalid or conflicting");
            available_masks|=mask;
        }
        if(!asset.background_mask||(asset.background_mask&~available_masks))
            return fail(f,RetailSceneLightOwnerError::unbound_common,"scene background light mask requests an unbound group");
        return true;
    }
    bool prepare(const RetailSceneLightingAsset& input,std::uint64_t first,
        std::span<const RetailSceneCommonLightGroupBinding> supplied,RetailSceneLightOwnerFailure& f) {
        if(!world_access(f))return false;
        asset=input;
        if(!validate_asset(f))return false;
        for(std::size_t i=0;i<supplied.size();++i){
            const auto& b=supplied[i];
            if(std::find(asset.required_common_groups.begin(),asset.required_common_groups.end(),b.mask)==asset.required_common_groups.end())
                return fail(f,RetailSceneLightOwnerError::unbound_common,"scene common binding is not a declared required group");
            for(std::size_t j=0;j<i;++j)if(supplied[j].mask==b.mask)
                return fail(f,RetailSceneLightOwnerError::unbound_common,"scene common group binding is duplicated");
            for(auto id:b.light_ids){
                const auto actual=find(id);
                if(!id||!actual||actual->identity.empty())return fail(f,RetailSceneLightOwnerError::unbound_common,"scene common group refers to a missing native world light lifetime");
                const auto existing=std::find_if(common.begin(),common.end(),[&](const auto& c){return c.id==id;});
                if(existing==common.end())common.push_back({id,b.mask,actual->identity});else existing->mask|=b.mask;
            }
        }
        for(auto required:asset.required_common_groups)
            if(std::none_of(supplied.begin(),supplied.end(),[&](const auto& b){return b.mask==required;}))
                return fail(f,RetailSceneLightOwnerError::unbound_common,"scene required common light owner was not explicitly supplied");
        std::size_t count{};
        for(const auto& g:asset.groups)for(const auto& slot:g.definitions)if(slot){
            if(count==std::numeric_limits<std::size_t>::max())return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene light occurrence count overflows host extent");
            ++count;
        }
        if(count&&(!first||(count-1)>std::numeric_limits<std::uint64_t>::max()-first))
            return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene light native identity range is invalid");
        owned.reserve(count);
        bool needs_ticks=false;
        for(const auto& g:asset.groups)for(const auto& slot:g.definitions)if(slot){
            const auto& d=asset.definitions[*slot];
            RetailSceneLightOwnedObservation r; r.definition=*slot;r.world_light_id=first+owned.size();r.group_mask=g.mask;r.color=d.color;
            if(find(r.world_light_id))return fail(f,RetailSceneLightOwnerError::owner,"scene light native identity collides with an existing owner");
            if(d.kind==RetailWorldLightType::directional){
                if(!bindings.frames)return fail(f,RetailSceneLightOwnerError::unbound_frame,"scene directional root frame producer is unbound");
                const auto frame=bindings.frames->evaluate(d.initial_euler,f.binding);
                if(!frame||!valid_frame(*frame))return fail(f,RetailSceneLightOwnerError::unbound_frame,"scene directional root frame producer refused or returned invalid values");
                r.normalized_euler=frame->normalized_euler;r.world_at=frame->world_at;r.captured_y_offset=frame->normalized_euler[1];
            }
            if(d.behavior!=RetailSceneLightBehavior::fixed)needs_ticks=true;
            owned.push_back(r);
        }
        if(needs_ticks){
            if(!bindings.players)return fail(f,RetailSceneLightOwnerError::unbound_player,"scene source light behavior requires a player0 Euler owner");
            if(bindings.scheduling!=RetailSceneLightScheduling::manual_component_updates&&
               bindings.scheduling!=RetailSceneLightScheduling::source_tick_provider)
                return fail(f,RetailSceneLightOwnerError::unbound_task,"scene source light task scheduling is unbound");
            if(bindings.scheduling==RetailSceneLightScheduling::source_tick_provider&&!bindings.ticks)
                return fail(f,RetailSceneLightOwnerError::unbound_task,"scene source light native tick provider is missing");
        }
        staged=owned;
        if(common.size()>std::numeric_limits<std::size_t>::max()-owned.size())
            return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene light publication extent overflows host range");
        before.resize(owned.size()+common.size());publication.resize(before.size());
        if(!world_access(f))return false;
        for(const auto& c:common){
            const auto actual=find(c.id);
            if(!actual||!c.identity.same_identity(actual->identity))
                return fail(f,RetailSceneLightOwnerError::unbound_common,"scene common light lifetime changed during creation bindings");
        }
        return true;
    }
    RetailWorldLight light(const RetailSceneLightOwnedObservation& r) const noexcept {
        return {r.world_light_id,asset.definitions[r.definition].kind,{r.color[0],r.color[1],r.color[2]},r.world_at,r.enabled,r.identity};
    }
    bool stage_world(RetailSceneLightOwnerFailure& f) noexcept {
        if(!world_access(f))return false;
        for(std::size_t i=0;i<owned.size();++i){
            const auto actual=find(owned[i].world_light_id);
            if(!actual||actual->type!=asset.definitions[owned[i].definition].kind||
               !owned[i].identity.same_identity(actual->identity))
                return fail(f,RetailSceneLightOwnerError::owner,"scene light native occurrence is missing or its lifetime changed");
            before[i]=*actual;publication[i]=*actual;
        }
        for(std::size_t i=0;i<common.size();++i){
            const auto actual=find(common[i].id);
            if(!actual||!common[i].identity.same_identity(actual->identity))
                return fail(f,RetailSceneLightOwnerError::unbound_common,"scene common light owner disappeared or its lifetime changed");
            before[owned.size()+i]=*actual;publication[owned.size()+i]=*actual;
        }
        return true;
    }
    bool publish(RetailSceneLightOwnerFailure& f) noexcept {
        for(std::size_t i=0;i<publication.size();++i){
            if(!world->update_light(publication[i],f.world)){
                // No callbacks run while publishing. Validated same-thread
                // updates allocate nothing. Preserve the rollback if a native
                // boundary nevertheless refuses a later publication.
                for(std::size_t j=0;j<i;++j){RetailRendererWorldFailure ignored;(void)world->update_light(before[j],ignored);}
                return fail(f,RetailSceneLightOwnerError::owner,"scene light in-place publication refused");
            }
        }
        return true;
    }
    bool deactivate_impl(RetailSceneLightOwnerFailure& f) noexcept {
        if(!stage_world(f))return false;
        for(auto& l:publication)l.enabled=false;
        if(!publish(f))return false;
        for(auto& r:owned)r.enabled=false;
        active=false;touched_common=true;return true;
    }
};

NativeRetailSceneLightOwners::NativeRetailSceneLightOwners(std::unique_ptr<State> state) noexcept:state_(std::move(state)){}
NativeRetailSceneLightOwners::~NativeRetailSceneLightOwners(){RetailSceneLightOwnerFailure ignored;(void)close(ignored);}
std::shared_ptr<NativeRetailSceneLightOwners> NativeRetailSceneLightOwners::create(
    std::shared_ptr<NativeRetailWorld> world,const RetailSceneLightingAsset& asset,std::uint64_t first,
    std::span<const RetailSceneCommonLightGroupBinding> common,RetailSceneLightOwnerBindings bindings,
    RetailSceneLightOwnerFailure& f) noexcept try {
    f={};auto state=std::make_unique<State>();state->world=std::move(world);state->bindings=std::move(bindings);
    if(!state->prepare(asset,first,common,f))return {};
    // Finish both owner/control-block allocations before attaching anything.
    auto owner=std::shared_ptr<NativeRetailSceneLightOwners>(new NativeRetailSceneLightOwners(std::move(state)));
    auto& prepared=*owner->state_;
    std::size_t inserted{};
    for(auto& record:prepared.owned){
        if(!prepared.world->prepend_light(prepared.light(record),f.world)){
            for(std::size_t i=0;i<inserted;++i){RetailRendererWorldFailure ignored;(void)prepared.world->remove_light(prepared.owned[i].world_light_id,ignored);}
            prepared.closed=true;prepared.world.reset();
            fail(f,f.world.kind==RetailRendererWorldError::allocation?RetailSceneLightOwnerError::allocation:RetailSceneLightOwnerError::owner,
                "scene light creation rolled back native world occurrences");return {};
        }
        const auto actual=prepared.find(record.world_light_id);
        // prepend_light guarantees a fresh native lifetime. Capture that
        // returned world owner, never the aggregate's supplied lookup key.
        record.identity=actual->identity;
        prepared.staged[inserted].identity=record.identity;
        ++inserted;
    }
    return owner;
} catch(const std::bad_alloc&){fail(f,RetailSceneLightOwnerError::allocation,"scene light owner allocation");return {};
} catch(...){fail(f,RetailSceneLightOwnerError::native_exception,"scene light owner creation exception");return {};}
bool NativeRetailSceneLightOwners::same_world(const NativeRetailWorld* world) const noexcept {return state_&&!state_->closed&&world&&state_->world.get()==world;}
bool NativeRetailSceneLightOwners::contains_light(std::uint64_t id) const noexcept {
    if(!state_||state_->closed||!id)return false;
    const auto actual=state_->find(id);
    return actual&&
        (std::any_of(state_->owned.begin(),state_->owned.end(),[&](const auto& r){return r.world_light_id==id&&r.identity.same_identity(actual->identity);})||
         std::any_of(state_->common.begin(),state_->common.end(),[&](const auto& c){return c.id==id&&c.identity.same_identity(actual->identity);}));
}
bool NativeRetailSceneLightOwners::active() const noexcept {return state_&&state_->active&&!state_->closed;}
bool NativeRetailSceneLightOwners::continued() const noexcept {return state_&&state_->continued&&!state_->closed;}
bool NativeRetailSceneLightOwners::closed() const noexcept {return !state_||state_->closed;}
bool NativeRetailSceneLightOwners::continue_after_scene_yield(RetailSceneLightOwnerFailure& f) noexcept {
    auto& s=*state_;if(!s.access(f))return false;Busy busy(s.busy);
    if(s.continued)return true;
    const bool dynamic=std::any_of(s.owned.begin(),s.owned.end(),[&](const auto& r){return s.asset.definitions[r.definition].behavior!=RetailSceneLightBehavior::fixed;});
    if(dynamic&&s.bindings.scheduling==RetailSceneLightScheduling::source_tick_provider){
        if(s.subscription){
            if(!s.subscription->close(f.binding))return fail(f,RetailSceneLightOwnerError::unbound_task,"scene light prior scheduler cleanup remains pending");
            s.subscription.reset();
        }
        auto subscription=s.bindings.ticks->attach(weak_from_this(),f.binding);
        if(!subscription)return fail(f,RetailSceneLightOwnerError::unbound_task,"scene light native scheduler refused subscription");
        s.subscription=std::move(subscription);
        // Attachment is an external native boundary. It can revoke the world
        // or Session even while returning a token. Adopt the token first so
        // failed cleanup remains owned and can be retried by explicit close.
        if(!s.stage_world(f)){
            RetailSceneLightingFailure cleanup;
            if(s.subscription->close(cleanup))s.subscription.reset();
            else f.binding=cleanup;
            return false;
        }
    }
    s.continued=true;return true;
}
bool NativeRetailSceneLightOwners::activate(std::uint64_t mask,RetailSceneLightOwnerFailure& f) noexcept {
    auto& s=*state_;if(!s.access(f))return false;Busy busy(s.busy);
    if(!s.continued)return fail(f,RetailSceneLightOwnerError::unbound_scene_yield,"scene light creation yield has not continued");
    if(mask&~s.available_masks)return fail(f,RetailSceneLightOwnerError::unbound_common,"object light mask requests a group outside its bound source owners");
    if(!s.stage_world(f))return false;
    for(std::size_t i=0;i<s.owned.size();++i)s.publication[i].enabled=(mask&s.owned[i].group_mask)!=0;
    for(std::size_t i=0;i<s.common.size();++i)s.publication[s.owned.size()+i].enabled=(mask&s.common[i].mask)!=0;
    if(!s.publish(f))return false;
    for(std::size_t i=0;i<s.owned.size();++i)s.owned[i].enabled=s.publication[i].enabled;
    s.active=mask!=0;s.touched_common=true;return true;
}
bool NativeRetailSceneLightOwners::deactivate(RetailSceneLightOwnerFailure& f) noexcept {
    auto& s=*state_;if(!s.access(f))return false;Busy busy(s.busy);return s.deactivate_impl(f);
}
bool NativeRetailSceneLightOwners::update(RetailSceneLightOwnerFailure& f) noexcept {
    auto& s=*state_;if(!s.access(f))return false;Busy busy(s.busy);
    if(!s.continued)return fail(f,RetailSceneLightOwnerError::unbound_scene_yield,"scene light update requires explicit scene-yield continuation");
    std::copy(s.owned.begin(),s.owned.end(),s.staged.begin());
    for(auto& r:s.staged){
        const auto behavior=s.asset.definitions[r.definition].behavior;
        if(behavior==RetailSceneLightBehavior::fixed)continue;
        const auto player=s.bindings.players->player_zero_euler(f.binding);
        if(!player||!finite(*player))return fail(f,RetailSceneLightOwnerError::unbound_player,"scene light player0 Euler producer refused or is nonfinite");
        auto euler=r.normalized_euler;
        const auto y=s.bindings.frames->compose_player_yaw((*player)[1],r.captured_y_offset,
            behavior==RetailSceneLightBehavior::oppose_player_zero,f.binding);
        if(!y||!std::isfinite(*y))return fail(f,RetailSceneLightOwnerError::unbound_frame,"scene source player-yaw numeric composition is unbound or nonfinite");
        euler[1]=*y;
        if(!finite(euler))return fail(f,RetailSceneLightOwnerError::unbound_frame,"scene light source task Euler arithmetic is nonfinite");
        const auto frame=s.bindings.frames->evaluate(euler,f.binding);
        if(!frame||!valid_frame(*frame))return fail(f,RetailSceneLightOwnerError::unbound_frame,"scene light updated root frame producer refused or returned invalid values");
        r.normalized_euler=frame->normalized_euler;r.world_at=frame->world_at;
    }
    if(!s.stage_world(f))return false;
    for(std::size_t i=0;i<s.staged.size();++i){
        s.staged[i].enabled=s.before[i].enabled;s.publication[i]=s.light(s.staged[i]);
    }
    if(!s.publish(f))return false;
    std::copy(s.staged.begin(),s.staged.end(),s.owned.begin());return true;
}
bool NativeRetailSceneLightOwners::set_color(std::size_t definition,const std::array<float,4>& color,
    RetailSceneLightOwnerFailure& f) noexcept {
    auto& s=*state_;if(!s.access(f))return false;Busy busy(s.busy);
    if(definition>=s.asset.definitions.size()||!valid_color(color))return fail(f,RetailSceneLightOwnerError::invalid_asset,"scene light color update requires known definition and finite nonnegative RGBA");
    if(!s.stage_world(f))return false;
    for(std::size_t i=0;i<s.owned.size();++i)if(s.owned[i].definition==definition)s.publication[i].color={color[0],color[1],color[2]};
    if(!s.publish(f))return false;
    s.asset.definitions[definition].color=color;
    for(auto& r:s.owned)if(r.definition==definition)r.color=color;
    return true;
}
bool NativeRetailSceneLightOwners::close(RetailSceneLightOwnerFailure& f) noexcept {
    f={};if(!state_||state_->closed)return true;auto& s=*state_;
    if(std::this_thread::get_id()!=s.thread)return fail(f,RetailSceneLightOwnerError::wrong_thread,"scene light close requires its original thread");
    if(s.busy)return fail(f,RetailSceneLightOwnerError::reentrant,"scene light close during callback refused");
    Busy busy(s.busy);
    if(s.subscription){if(!s.subscription->close(f.binding))return fail(f,RetailSceneLightOwnerError::unbound_task,"scene light native scheduler close refused");s.subscription.reset();}
    if(!s.world_access(f)){
        if(f.kind==RetailSceneLightOwnerError::retired){s.closed=true;s.active=false;s.world.reset();}
        return false;
    }
    if(s.touched_common&&!s.deactivate_impl(f))return false;
    // Prevalidate the complete occurrence set before removing any entry.
    if(!s.stage_world(f))return false;
    for(const auto& r:s.owned)if(!s.world->remove_light(r.world_light_id,f.world))
        return fail(f,RetailSceneLightOwnerError::owner,"scene light owned occurrence teardown refused");
    s.closed=true;s.active=false;s.world.reset();return true;
}
std::optional<std::vector<RetailSceneLightOwnedObservation>> NativeRetailSceneLightOwners::observe(
    RetailSceneLightOwnerFailure& f) const noexcept try {
    if(!state_->access(f))return {};return state_->owned;
} catch(const std::bad_alloc&){fail(f,RetailSceneLightOwnerError::allocation,"scene light owner observation allocation");return {};
} catch(...){fail(f,RetailSceneLightOwnerError::native_exception,"scene light owner observation exception");return {};}
} // namespace mka::retail
