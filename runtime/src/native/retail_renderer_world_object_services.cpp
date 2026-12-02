#include "mka/retail_renderer_core.hpp"
#include "mka/retail_world_plugins.hpp"
#include "mka/retail_world_object_services.hpp"
#include "mka/retail_game_session.hpp"

namespace mka::retail {
namespace {
bool reject(RetailRendererCoreFailure& f,RetailRendererCoreError k,const char* operation)noexcept{
 f.kind=k;f.operation=operation;return false;
}
}
std::optional<std::shared_ptr<NativeRetailWorldPlugins>>
NativeRetailRendererCore::world_plugins_if_registered(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};return world_plugins_;
}
std::shared_ptr<NativeRetailWorldObjectServices>
NativeRetailRendererCore::world_object_services(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};
 if(!world_object_services_)reject(f,RetailRendererCoreError::unbound_factory,"0509 actual constructor has not produced its native service");
 return world_object_services_;
}
std::optional<std::shared_ptr<NativeRetailWorldObjectServices>>
NativeRetailRendererCore::world_object_services_if_registered(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};
 bool registered=false;for(const auto& entry:entries_)if(entry->spec_.id==0x509){registered=true;break;}
 if(!registered){
  if(world_object_services_){reject(f,RetailRendererCoreError::owner,"0509 owner exists without its registration identity");return {};}
  return std::shared_ptr<NativeRetailWorldObjectServices>{};
 }
 if(!world_object_services_){reject(f,RetailRendererCoreError::unbound_factory,"0509 registered callback requires actual engine construction");return {};}
 return world_object_services_;
}
bool NativeRetailRendererCore::construct_world_object_services(RetailRendererCoreFailure& f){
 auto operation=begin_world_service(0x509,f);if(!operation)return false;
 const auto session=session_.lock();RetailGameSessionFailure sf;
 const auto self=session?session->renderer_core(sf):nullptr;
 if(!self||self.get()!=this)return reject(f,RetailRendererCoreError::owner,"0509 actual Session/Core required");
 RetailWorldObjectServiceFailure detail;
 if(!world_object_services_){
  auto value=NativeRetailWorldObjectServices::create(session,self,allocator_,detail);
  if(!value)return reject(f,detail.kind==RetailWorldObjectServiceError::allocation?
   RetailRendererCoreError::allocation:RetailRendererCoreError::construction,detail.operation);
  if(!access(f)){value->retire();return false;}
  if(session->renderer_core(sf)!=self||world_object_services_){
   value->retire();return reject(f,RetailRendererCoreError::owner,"0509 metadata owner changed during native allocation");
  }
  // Persistent native definition/BSS owner. Engine close retires its arenas,
  // while source current-World cache state survives until Core retirement.
  world_object_services_=std::move(value);
 }
 if(!world_object_services_->construct_engine(detail)){
  f.allocator=detail.allocator;
  return reject(f,detail.kind==RetailWorldObjectServiceError::allocation?RetailRendererCoreError::allocation:
   detail.kind==RetailWorldObjectServiceError::allocator?RetailRendererCoreError::allocator:
   RetailRendererCoreError::construction,detail.operation);
 }
 if(!access(f)){world_object_services_->destroy_engine();return false;}
 if(session->renderer_core(sf)!=self||active_constructor_id_!=0x509||!busy_){
  world_object_services_->destroy_engine();return reject(f,RetailRendererCoreError::owner,"0509 native engine identity changed before constructor return");
 }
 return true;
}
void NativeRetailRendererCore::retire_world_object_services()noexcept{
 if(world_object_services_)world_object_services_->retire();world_object_services_.reset();
}
namespace renderer_required {
bool construct_world_plugin_0509(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){return core.construct_world_object_services(f);}
void destroy_world_plugin_0509(NativeRetailRendererCore& core)noexcept{
 if(core.world_object_services_)core.world_object_services_->destroy_engine();
}
}
} // namespace mka::retail
