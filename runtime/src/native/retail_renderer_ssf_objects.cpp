#include "mka/retail_renderer_core.hpp"
#include "mka/retail_ssf_object_store.hpp"
#include "mka/retail_game_session.hpp"
#include <cstdio>
#include <exception>

namespace mka::retail {
namespace {
bool reject(RetailRendererCoreFailure& f,RetailRendererCoreError kind,const char* operation)noexcept{
 f.kind=kind;f.operation=operation;return false;
}
}
std::shared_ptr<NativeRetailSsfObjects>
NativeRetailRendererCore::ssf_objects(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};
 if(!ssf_objects_)reject(f,RetailRendererCoreError::unbound_factory,"0504 actual constructor has not produced its Atomic/Clump owner");
 return ssf_objects_;
}
std::optional<std::shared_ptr<NativeRetailSsfObjects>>
NativeRetailRendererCore::ssf_objects_if_registered(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};
 bool registered=false;for(const auto& entry:entries_)if(entry->spec_.id==0x504){registered=true;break;}
 if(!registered){
  if(ssf_objects_){reject(f,RetailRendererCoreError::owner,"0504 native owner exists without its registration");return {};}
  return std::shared_ptr<NativeRetailSsfObjects>{};
 }
 if(!ssf_objects_){reject(f,RetailRendererCoreError::unbound_factory,"0504 registered callback requires actual Atomic/Clump engine construction");return {};}
 return ssf_objects_;
}
bool NativeRetailRendererCore::construct_ssf_objects(RetailRendererCoreFailure& f){
 auto operation=begin_world_service(0x504,f);if(!operation)return false;
 const auto session=session_.lock();RetailGameSessionFailure sf;
 const auto self=session?session->renderer_core(sf):nullptr;
 if(!self||self.get()!=this)return reject(f,RetailRendererCoreError::owner,"0504 actual Session/Core required");
 RetailSsfObjectStoreFailure detail;
 if(!ssf_objects_){
  auto value=NativeRetailSsfObjects::create(session,self,allocator_,detail);
  if(!value)return reject(f,detail.kind==RetailSsfObjectStoreError::allocation?
   RetailRendererCoreError::allocation:RetailRendererCoreError::construction,detail.operation);
  if(!access(f))return false;
  if(session->renderer_core(sf)!=self||ssf_objects_)
   return reject(f,RetailRendererCoreError::owner,"0504 actual metadata identity changed during allocation");
  ssf_objects_=std::move(value);
 }
 if(!ssf_objects_->construct_engine(detail)){
  f.allocator=detail.allocator;
  return reject(f,detail.kind==RetailSsfObjectStoreError::allocation?RetailRendererCoreError::allocation:
   detail.kind==RetailSsfObjectStoreError::allocator?RetailRendererCoreError::allocator:
   RetailRendererCoreError::construction,detail.operation);
 }
 if(!access(f)||session->renderer_core(sf)!=self||active_constructor_id_!=0x504||!busy_){
  if(f.kind==RetailRendererCoreError::none)reject(f,RetailRendererCoreError::owner,"0504 native engine identity changed before constructor return");
  if(!ssf_objects_->destroy_engine(detail)){
   ssf_cleanup_pending_=true;ssf_cleanup_operation_=detail.operation;
   f.kind=RetailRendererCoreError::pending_cleanup;f.cleanup_plugin_id=0x504;f.cleanup_operation=detail.operation;
  }
  return false;
 }
 return true;
}
bool NativeRetailRendererCore::finish_ssf_object_cleanup(RetailRendererCoreFailure& f)noexcept{
 if(!ssf_cleanup_pending_)return true;
 RetailSsfObjectStoreFailure detail;
 if(!ssf_objects_||!ssf_objects_->destroy_engine(detail)){
  if(ssf_objects_)ssf_cleanup_operation_=detail.operation;
  f.cleanup_plugin_id=0x504;f.cleanup_operation=ssf_cleanup_operation_;
  return reject(f,RetailRendererCoreError::pending_cleanup,"0504 Atomic/Clump cleanup remains pending after ordered Core teardown");
 }
 ssf_cleanup_pending_=false;ssf_cleanup_operation_="";return true;
}
void NativeRetailRendererCore::retire_ssf_objects()noexcept{
 if(!ssf_objects_)return;
 RetailSsfObjectStoreFailure detail;
 // All source engine destructors, including0403 Frame retirement, ran first.
 // Preserve the actual stores through this final retry. Dropping a failed
 // journal would silently lose live resources; treat that as an invariant
 // failure, never successful EngineClose or a transfer to an orphan cache.
 if(!ssf_objects_->retire(detail)){
  std::fprintf(stderr,"0504 final native Atomic/Clump cleanup failed: %s\n",detail.operation);
  std::terminate();
 }
 ssf_cleanup_pending_=false;ssf_cleanup_operation_="";ssf_objects_.reset();
}
namespace renderer_required {
bool construct_world_plugin_0504(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){return core.construct_ssf_objects(f);}
void destroy_world_plugin_0504(NativeRetailRendererCore& core)noexcept{
 if(!core.ssf_objects_)return;
 RetailSsfObjectStoreFailure detail;
 if(!core.ssf_objects_->destroy_engine(detail)){
  core.ssf_cleanup_pending_=true;core.ssf_cleanup_operation_=detail.operation;
 }
}
}
} // namespace mka::retail
