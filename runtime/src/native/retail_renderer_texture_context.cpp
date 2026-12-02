#include "mka/retail_renderer_core.hpp"
#include <cstdio>
#include <exception>
#include "mka/retail_renderer_texture_dictionaries.hpp"
#include "mka/retail_game_session.hpp"

namespace mka::retail {
namespace {
bool texture_failure(RetailRendererCoreFailure& f,const RetailRendererTextureFailure& d){
 f.kind=(d.kind==RetailRendererTextureError::allocation||d.allocator.heap.kind==memory::NativeHeapError::allocation_failed)?RetailRendererCoreError::allocation:
  d.kind==RetailRendererTextureError::allocator?RetailRendererCoreError::allocator:
  d.kind==RetailRendererTextureError::reentrant?RetailRendererCoreError::reentrant:
  d.kind==RetailRendererTextureError::wrong_thread?RetailRendererCoreError::wrong_thread:
  RetailRendererCoreError::construction;f.operation=d.operation;f.allocator=d.allocator;return false;
}
}
bool NativeRetailRendererCore::construct_texture_context_0408(RetailRendererCoreFailure& f){
 if(!access(f))return false;
 const auto session=session_.lock();RetailGameSessionFailure sf;
 const auto self=session?session->renderer_core(sf):nullptr;
 if(!session||!self||self.get()!=this||initializing_||diagnostic_factory_active_){
  f.kind=RetailRendererCoreError::owner;f.operation="0408 actual same-Session Core owner required";return false;
 }
 if(textures_||module_0408_count_.load(std::memory_order_relaxed)!=0||texture_factory_active_){
  f.kind=RetailRendererCoreError::reentrant;f.operation="0408 live texture resource already published";return false;
 }
 if(busy_&&active_constructor_id_!=0x408){
  f.kind=RetailRendererCoreError::owner;f.operation="0408 actual same-Session Core constructor slot required";return false;
 }
 const bool expected_busy=busy_;
 const std::uint32_t expected_slot=active_constructor_id_;
 texture_factory_active_=true;
 struct Guard{bool& active;~Guard(){active=false;}} guard{texture_factory_active_};
 RetailRendererTextureFailure detail;
 if(!textures_){
  auto candidate=NativeRetailRendererTextures::create(*this,detail);
  if(!candidate)return texture_failure(f,detail);
  if(!access(f))return false;
  if(session->renderer_core(sf)!=self||textures_||busy_!=expected_busy||active_constructor_id_!=expected_slot){
   f.kind=RetailRendererCoreError::owner;f.operation="0408 Core identity changed during metadata allocation";return false;
  }
  textures_=std::move(candidate); // Retain actual metadata BEFORE child birth.
 }
 if(!textures_->construct_source_context(*this,detail))return texture_failure(f,detail);
 if(!access(f))return false;
 if(session->renderer_core(sf)!=self||busy_!=expected_busy||active_constructor_id_!=expected_slot){
  f.kind=RetailRendererCoreError::owner;f.operation="0408 source publication Core admission";return false;
 }
 texture_dictionaries_=textures_->dictionaries(detail);
 if(!texture_dictionaries_)return texture_failure(f,detail);
 // One real owner. Actual0409 is the distinct pipeline service, not this alias.
 module_0408_count_.store(textures_->source_context_count(),std::memory_order_relaxed);
 return true;
}
bool NativeRetailRendererCore::close_texture_context_0408(RetailRendererCoreFailure& f){
 if(!access(f,true))return false;
 if(busy_&&!in_destructor_){
  if(constructed_.empty()||constructed_.back().definition->spec_.id!=0x408||
   constructed_.back().effective_callbacks.destroy_checked!=renderer_required::destroy_core_plugin_0408_checked){
   f.kind=RetailRendererCoreError::owner;f.operation="0408 cleanup requires retained actual checked row";return false;
  }
 }
 if(!textures_){f={};return true;} // Proven metadata allocation had no birth.
 RetailRendererTextureFailure detail;
 if(!textures_->close_source_context_internal(detail,in_destructor_)){
  f.kind=RetailRendererCoreError::pending_cleanup;f.operation=detail.operation;
  f.cleanup_plugin_id=0x408;f.cleanup_operation=detail.operation;return false;
 }
 // Only completed source cleanup can remove the real owner and dependencies.
 texture_dictionaries_.reset();textures_.reset();module_0408_count_.store(0,std::memory_order_relaxed);
 f={};return true;
}
std::shared_ptr<NativeRetailRendererTextures> NativeRetailRendererCore::textures(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};if(!textures_){f.kind=RetailRendererCoreError::unbound_factory;f.operation="0408 actual Texture resource required";}return textures_;
}
std::optional<std::uint32_t> NativeRetailRendererCore::module_0408_count(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};return textures_?textures_->source_context_count():0u;
}
std::shared_ptr<NativeRetailRendererTextureDictionaries> NativeRetailRendererCore::texture_dictionaries(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};if(!texture_dictionaries_){f.kind=RetailRendererCoreError::unbound_factory;f.operation="0408 actual Dictionary context required";}return texture_dictionaries_;
}
std::optional<std::uint32_t> NativeRetailRendererCore::module_0409_count(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};return module_0409_count_.load(std::memory_order_relaxed);
}
namespace renderer_diagnostic {
bool construct_texture_dictionaries(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){
 auto operation=core.begin_diagnostic_service(0x409,f);if(!operation)return false;
 if(!core.texture_dictionaries_){f.kind=RetailRendererCoreError::owner;f.operation="diagnostic dictionary alias requires actual0408 context";return false;}
 if(core.module_0409_count_.load()){f.kind=RetailRendererCoreError::reentrant;f.operation="diagnostic dictionary alias already constructed";return false;}
 core.module_0409_count_.store(1);return true;
}
void destroy_texture_dictionaries(NativeRetailRendererCore& core)noexcept{
 // A diagnostic alias never owns or retires the actual0408 dictionary.
 core.module_0409_count_.store(0);
}
}
namespace renderer_required {
bool construct_core_plugin_0408(NativeRetailRendererCore& c,RetailRendererCoreFailure& f){return c.construct_texture_context_0408(f);}
bool destroy_core_plugin_0408_checked(NativeRetailRendererCore& c,RetailRendererCoreFailure& f){return c.close_texture_context_0408(f);}
void destroy_core_plugin_0408(NativeRetailRendererCore& core)noexcept{
 // Explicit legacy component close only. Real production registration uses
 // the checked callback so Main transfer or refusal retains the actual row.
 RetailRendererCoreFailure failure;
 if(!core.close_texture_context_0408(failure)){
  std::fprintf(stderr,"0408 unchecked final cleanup invariant: %s\n",failure.operation);std::terminate();
 }
}

// Legacy void signature remains declared for source compatibility but actual
// source registration MUST use the checked callback. Root may retain an explicit
// invariant wrapper; do not silently invoke retire()/reset or swallow transfer.
}
// Diagnostic0409 must lease/validate the already produced0408 dictionary alias,
// not create another dictionary service, and must not close that source owner.
// Actual0409 source callback/count/getters belong to the real pipeline service.
} // namespace mka::retail
