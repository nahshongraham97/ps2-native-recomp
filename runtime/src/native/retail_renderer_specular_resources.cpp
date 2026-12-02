#include "mka/retail_specular_resources.hpp"
#include "mka/retail_game_session.hpp"
#include <new>

namespace mka::retail {
namespace {
bool reject(RetailRendererCoreFailure& f,RetailRendererCoreError k,const char* op)noexcept{f.kind=k;f.operation=op;return false;}
bool propagate(RetailRendererCoreFailure& f,const RetailSpecularResourceFailure& detail)noexcept{
 f.kind=detail.kind==RetailSpecularResourceError::allocation?RetailRendererCoreError::allocation:
  detail.kind==RetailSpecularResourceError::reentrant?RetailRendererCoreError::reentrant:
  detail.kind==RetailSpecularResourceError::wrong_thread?RetailRendererCoreError::wrong_thread:
  RetailRendererCoreError::construction;
 f.operation=detail.operation;return false;
}
}
// 2DFD70 publishes the CoreFF and the Geometry/Material1FF definitions.
// Original partial-offset publication is replaced by one checked native
// transaction: no source offset or extension-sized byte arena is retained.
bool NativeRetailRendererCore::initialize_specular_plugins(RetailRendererCoreFailure& f)noexcept{
 if(!access(f))return false;
 const auto session=session_.lock();RetailGameSessionFailure sf;
 const auto self=session?session->renderer_core(sf):nullptr;
 if(!session||!self||self.get()!=this)return reject(f,RetailRendererCoreError::owner,"2DFD70 actual Session Core required");
 if(busy_||initializing_||diagnostic_factory_active_||world_factory_active_||skin_factory_active_||specular_factory_active_)
  return reject(f,RetailRendererCoreError::reentrant,"2DFD70 registration operation active");
 if(sealed_||construction_profile_==ConstructionProfile::diagnostic)
  return reject(f,RetailRendererCoreError::registration_closed,"2DFD70 registration after construction");
 if(specular_registered_)return true;
 busy_=true;struct Guard{bool& b;~Guard(){b=false;}}guard{busy_};
 try{
  constexpr RetailRendererPluginSpec spec{0xff,0};
  constexpr RetailRendererPluginCallbacks callbacks{
   renderer_required::construct_specular_plugin_00ff,nullptr,renderer_required::destroy_specular_plugin_00ff};
  const auto count=entries_.size();auto next=entries_;next.reserve(count+1);bool found{};
  for(const auto& row:next)if(row->spec_.id==spec.id){
   if(row->spec_!=spec||row->callbacks_.construct!=callbacks.construct||row->callbacks_.destroy||row->callbacks_.destroy_checked!=callbacks.destroy_checked)
    return reject(f,RetailRendererCoreError::registration_closed,"2DFD70 conflicting FF callback definition");
   found=true;break;
  }
  if(!found){
   auto allocation=allocator_->allocate(sizeof(NativeRetailRendererPluginRegistration),f.allocator);
   if(!allocation)return reject(f,RetailRendererCoreError::allocator,"2DFD70 native FF registration allocation");
   auto* raw=new(allocation->data())NativeRetailRendererPluginRegistration(spec,callbacks);
   auto row=std::shared_ptr<NativeRetailRendererPluginRegistration>(raw,
    [heap=allocator_,allocation=std::move(*allocation)](auto* p)mutable{
     p->~NativeRetailRendererPluginRegistration();allocation=memory::NativeAllocation{};
    });
   if(!access(f))return false;next.push_back(std::move(row));
  }
  if(!access(f))return false;
  if(session->renderer_core(sf)!=self||entries_.size()!=count||specular_registered_||sealed_)
   return reject(f,RetailRendererCoreError::reentrant,"2DFD70 native registration identity changed during allocation");
  // Native Material/Geometry owners snapshot this admitted definition at birth;
  // their typed lifecycle and stream methods implement the two1FF profiles.
  entries_.swap(next);specular_registered_=true;return true;
 }catch(const std::bad_alloc&){return reject(f,RetailRendererCoreError::allocation,"2DFD70 native registration journal");}
 catch(...){return reject(f,RetailRendererCoreError::native_exception,"2DFD70 native registration exception");}
}
std::optional<bool> NativeRetailRendererCore::specular_geometry_registered(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};return specular_registered_;
}
std::optional<bool> NativeRetailRendererCore::specular_material_registered(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};return specular_registered_;
}
std::shared_ptr<NativeRetailSpecularResources> NativeRetailRendererCore::specular_resources(
 RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};
 if(!specular_resources_)reject(f,RetailRendererCoreError::unbound_factory,"FF actual constructor has not produced its Specular resources");
 return specular_resources_;
}
bool NativeRetailRendererCore::construct_specular_resources(RetailRendererCoreFailure& f){
 if(!access(f))return false;
 const auto session=session_.lock();RetailGameSessionFailure sf;
 const auto self=session?session->renderer_core(sf):nullptr;
 if(!session||!self||self.get()!=this||construction_profile_!=ConstructionProfile::retail||
  !busy_||active_constructor_id_!=0xff||specular_factory_active_)
  return reject(f,RetailRendererCoreError::owner,"FF requires the actual retail Core source constructor slot");
 specular_factory_active_=true;
 struct Guard{bool& active;~Guard(){active=false;}} guard{specular_factory_active_};
 RetailSpecularResourceFailure detail;
 if(!specular_resources_){
  auto candidate=NativeRetailSpecularResources::create(session,self,detail);
  if(!candidate)return propagate(f,detail);
  if(!access(f))return false;
  if(session->renderer_core(sf)!=self||specular_resources_||active_constructor_id_!=0xff||!busy_)
   return reject(f,RetailRendererCoreError::owner,"FF source metadata identity changed during allocation");
  specular_resources_=std::move(candidate);
 }
 if(!specular_resources_->construct_engine(detail))return propagate(f,detail);
 if(!access(f)||session->renderer_core(sf)!=self||active_constructor_id_!=0xff||!busy_){
  if(f.kind==RetailRendererCoreError::none)reject(f,RetailRendererCoreError::owner,"FF source engine changed before constructor publication");
  return false; // Checked Core birth row retains the real partial/complete owner.
 }
 return true;
}
bool NativeRetailRendererCore::close_specular_resources(RetailRendererCoreFailure& f){
 if(!access(f,true))return false;
 const auto session_lease=session_.lock();
 if(constructed_.empty()||constructed_.back().definition->spec_.id!=0xff||
  constructed_.back().effective_callbacks.destroy_checked!=renderer_required::destroy_specular_plugin_00ff)
  return reject(f,RetailRendererCoreError::owner,"FF cleanup requires the actual retained checked Core row");
 // Core calls this before popping the actualFF row and before0408/7/6 close.
 // Missing metadata here means construction failed before resource birth,
 // not a guessed successful absent-game-context branch.
 if(!specular_resources_){f={};return true;}
 RetailSpecularResourceFailure detail;
 if(!specular_resources_->destroy_engine(detail)){
  f.kind=RetailRendererCoreError::pending_cleanup;f.operation=detail.operation;
  f.cleanup_plugin_id=0xff;f.cleanup_operation=detail.operation;return false;
 }
 f={};return true;
}
namespace renderer_required {
bool construct_specular_plugin_00ff(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){
 return core.construct_specular_resources(f);
}
bool destroy_specular_plugin_00ff(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){
 return core.close_specular_resources(f);
}
}
}
