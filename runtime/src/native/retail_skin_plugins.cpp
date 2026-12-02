#include "mka/retail_skin_plugins.hpp"
#include "mka/retail_skin_resources.hpp"
#include "mka/retail_game_session.hpp"

namespace mka::retail {
namespace {
bool refuse(RetailSkinPluginFailure& f,RetailSkinPluginError kind,const char* operation)noexcept{
    f={};f.kind=kind;f.operation=operation;return false;
}
constexpr RetailSkinPluginObservation source_profiles{
    {0x116,0},{{
        {RetailSkinObjectKind::atomic,0x116,4,RetailSkinObjectLifecycle::atomic_binding,
         RetailSkinObjectCopy::shallow_atomic_binding,RetailSkinStreamSize::zero,true,false,true,true},
        {RetailSkinObjectKind::geometry,0x116,4,RetailSkinObjectLifecycle::owned_geometry_binding,
         RetailSkinObjectCopy::preserve_destination,RetailSkinStreamSize::geometry_binding_required,true,false,false,false}
    }},7};
struct Transition {bool& flag;explicit Transition(bool& f):flag(f){flag=true;}~Transition(){flag=false;}};
}
std::optional<NativeRetailSkinPlugins::Lease> NativeRetailSkinPlugins::admit(RetailSkinPluginFailure& f)const noexcept{
    f={};
    if(std::this_thread::get_id()!=thread_){refuse(f,RetailSkinPluginError::wrong_thread,"Skin owner thread");return {};}
    if(!active_.load(std::memory_order_acquire)){refuse(f,RetailSkinPluginError::retired,"Skin owner retired");return {};}
    auto session=session_.lock();auto core=core_.lock();RetailGameSessionFailure sf;
    if(!session||!core||!session->validate_current_thread(sf)||session->renderer_core(sf)!=core){
        refuse(f,RetailSkinPluginError::owner,"Skin actual Session/Core lifetime");return {};
    }
    RetailRendererCoreFailure cf;auto self=core->skin_plugins(cf);
    if(self.get()!=this){refuse(f,RetailSkinPluginError::owner,"Skin is not the actual Core owner");return {};}
    return Lease{std::move(session),std::move(core),std::move(self)};
}
std::optional<RetailSkinPluginObservation> NativeRetailSkinPlugins::observe(RetailSkinPluginFailure& f)const noexcept{
    const auto keep=admit(f);if(!keep)return {};return source_profiles;
}
std::shared_ptr<NativeRetailSkinResources> NativeRetailSkinPlugins::resources(RetailSkinPluginFailure& f)const noexcept{
    const auto keep=admit(f);if(!keep)return {};
    if(engine_transition_){refuse(f,RetailSkinPluginError::reentrant,"Skin engine lifetime transition active");return {};}
    if(!resources_){refuse(f,RetailSkinPluginError::engine_required,"Skin data service has not been constructed");return {};}
    return resources_;
}
bool NativeRetailSkinPlugins::construct_engine(RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return false;
    if(engine_transition_||resources_)return refuse(f,RetailSkinPluginError::reentrant,"Skin data service already constructed");
    Transition transition(engine_transition_);engine_cancelled_=false;
    RetailRendererCoreFailure cf;auto self=keep->core->skin_plugins(cf);
    auto next=NativeRetailSkinResources::create(self,allocator_,f);if(!next)return false;
    if(!admit(f)||engine_cancelled_){next->retire();if(f.kind==RetailSkinPluginError::none)refuse(f,RetailSkinPluginError::retired,"Skin construction was retired during allocation");return false;}
    resources_=std::move(next);return true;
}
void NativeRetailSkinPlugins::destroy_engine()noexcept{
    engine_cancelled_=true;if(resources_)resources_->retire();resources_.reset();
}
void NativeRetailSkinPlugins::retire()noexcept{
    active_.store(false,std::memory_order_release);destroy_engine();
}
namespace renderer_required {
bool construct_skin_plugin_0116(NativeRetailRendererCore& core,RetailRendererCoreFailure& failure){
    auto operation=core.begin_skin_service(0x116,failure);if(!operation)return false;
    auto owner=core.skin_plugins(failure);if(!owner)return false;
    RetailSkinPluginFailure f;if(owner->construct_engine(f))return true;
    failure.kind=f.kind==RetailSkinPluginError::allocation?RetailRendererCoreError::allocation:
        f.kind==RetailSkinPluginError::allocator?RetailRendererCoreError::allocator:
        f.kind==RetailSkinPluginError::reentrant?RetailRendererCoreError::reentrant:
        f.kind==RetailSkinPluginError::wrong_thread?RetailRendererCoreError::wrong_thread:RetailRendererCoreError::construction;
    failure.operation=f.operation;failure.allocator=f.allocator;return false;
}
void destroy_skin_plugin_0116(NativeRetailRendererCore& core)noexcept{
    if(core.skin_plugins_)core.skin_plugins_->destroy_engine();
}
}
} // namespace mka::retail
