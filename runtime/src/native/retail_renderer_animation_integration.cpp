#include "mka/retail_renderer_core.hpp"
#include "mka/retail_animation_types.hpp"
#include "mka/retail_hanim.hpp"
#include "mka/retail_game_session.hpp"
#include <new>
#include <utility>

namespace mka::retail {
namespace {
bool reject(RetailRendererCoreFailure& f,RetailRendererCoreError kind,const char* operation)noexcept{
 f.kind=kind;f.operation=operation;return false;
}
struct Busy {bool& value;explicit Busy(bool& v):value(v){value=true;}~Busy(){value=false;}};
}

bool NativeRetailRendererCore::register_animation_service(std::uint32_t id,
 RetailRendererPluginCallbacks callbacks,bool& registered,RetailRendererCoreFailure& f)noexcept{
 if(!access(f))return false;
 auto session=session_.lock();RetailGameSessionFailure sf;
 auto self=session?session->renderer_core(sf):nullptr;
 if(!self||self.get()!=this)return reject(f,RetailRendererCoreError::owner,"animation registration actual Session/Core");
 if(busy_||initializing_||diagnostic_factory_active_||world_factory_active_||skin_factory_active_||animation_factory_active_)
  return reject(f,RetailRendererCoreError::reentrant,"animation registration already active");
 if(sealed_||construction_profile_==ConstructionProfile::diagnostic||registered)
  return reject(f,RetailRendererCoreError::registration_closed,"animation registration phase closed or already registered");
 for(const auto& entry:entries_)if(entry->spec_.id==id)
  return reject(f,RetailRendererCoreError::registration_closed,"animation source plugin identity already registered");
 Busy guard(busy_);
 try{
  const auto count=entries_.size();auto next=entries_;next.reserve(count+1);
  auto allocation=allocator_->allocate(sizeof(NativeRetailRendererPluginRegistration),f.allocator);
  if(!allocation)return reject(f,RetailRendererCoreError::allocator,"native animation registration allocation");
  auto* raw=new(allocation->data())NativeRetailRendererPluginRegistration({id,0},callbacks);
  auto entry=std::shared_ptr<NativeRetailRendererPluginRegistration>(raw,
   [heap=allocator_,storage=std::move(*allocation)](auto* p)mutable{p->~NativeRetailRendererPluginRegistration();});
  if(!access(f))return false;
  if(session->renderer_core(sf)!=self)return reject(f,RetailRendererCoreError::owner,"animation registration Core changed during allocation");
  if(entries_.size()!=count||registered||sealed_)
   return reject(f,RetailRendererCoreError::reentrant,"animation registration changed during allocation");
  next.push_back(std::move(entry));entries_.swap(next);registered=true;return true;
 }catch(const std::bad_alloc&){return reject(f,RetailRendererCoreError::allocation,"native animation registration ownership");}
 catch(...){return reject(f,RetailRendererCoreError::native_exception,"native animation registration preparation");}
}

bool NativeRetailRendererCore::initialize_animation_types(RetailRendererCoreFailure& f)noexcept{
 return register_animation_service(0x1b7,{renderer_required::construct_animation_plugin_01b7,
  renderer_required::destroy_animation_plugin_01b7},animation_types_registered_,f);
}
bool NativeRetailRendererCore::initialize_hanim_plugins(RetailRendererCoreFailure& f)noexcept{
 //21B640 registers Core011E, Frame011E(size8) and its stream callbacks.
 // The typed Frame registration is committed with the Core callback; no raw
 // extension offset or source-sized byte allocation exists in native Frames.
 return register_animation_service(0x11e,{renderer_required::construct_hanim_plugin_011e,
  renderer_required::destroy_hanim_plugin_011e},hanim_registered_,f);
}
std::shared_ptr<NativeAnimationTypeRegistry> NativeRetailRendererCore::animation_types(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};
 if(!animation_types_)reject(f,RetailRendererCoreError::owner,"1B7 animation service not constructed");
 return animation_types_;
}
std::shared_ptr<NativeRetailHAnimFrames> NativeRetailRendererCore::hanim_frames(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};
 if(!hanim_frames_)reject(f,RetailRendererCoreError::owner,"011E HAnim Frame service not constructed");
 return hanim_frames_;
}
NativeRetailRendererCore::SourceAnimationServiceLease::SourceAnimationServiceLease(SourceAnimationServiceLease&& x)noexcept
 :core_(std::exchange(x.core_,nullptr)),session_(std::move(x.session_)),retained_(std::move(x.retained_)){}
NativeRetailRendererCore::SourceAnimationServiceLease::~SourceAnimationServiceLease(){if(core_)core_->animation_factory_active_=false;}
std::optional<NativeRetailRendererCore::SourceAnimationServiceLease>
NativeRetailRendererCore::begin_animation_service(std::uint32_t id,RetailRendererCoreFailure& f)noexcept{
 if(!access(f))return {};
 auto session=session_.lock();RetailGameSessionFailure sf;auto self=session?session->renderer_core(sf):nullptr;
 if(!self||self.get()!=this){reject(f,RetailRendererCoreError::owner,"animation service actual Session/Core");return {};}
 if((id!=0x1b7&&id!=0x11e)||construction_profile_!=ConstructionProfile::retail||!busy_||
    active_constructor_id_!=id||animation_factory_active_){
  reject(f,RetailRendererCoreError::reentrant,"animation service matching retail constructor required");return {};
 }
 animation_factory_active_=true;return SourceAnimationServiceLease(this,std::move(session),std::move(self));
}
bool NativeRetailRendererCore::construct_animation_types(RetailRendererCoreFailure& f){
 auto operation=begin_animation_service(0x1b7,f);if(!operation)return false;
 if(animation_types_)return reject(f,RetailRendererCoreError::reentrant,"1B7 animation service already constructed");
 if(!error_domain_)return reject(f,RetailRendererCoreError::unbound_factory,"1B7 requires actual040F source error domain");
 const auto session=session_.lock();NativeAnimationFailure detail;
 auto value=NativeAnimationTypeRegistry::create(session,allocator_,error_domain_,detail);
 if(!value){f.allocator=detail.allocator;return reject(f,
  detail.kind==NativeAnimationError::allocation?RetailRendererCoreError::allocation:
  detail.kind==NativeAnimationError::allocator?RetailRendererCoreError::allocator:RetailRendererCoreError::construction,detail.operation);}
 if(!access(f)){value->retire_owned();return false;}
 RetailGameSessionFailure sf;
 if(session->renderer_core(sf).get()!=this||active_constructor_id_!=0x1b7||!busy_||animation_types_){
  value->retire_owned();return reject(f,RetailRendererCoreError::owner,"1B7 service owner changed before publication");
 }
 animation_types_=std::move(value);return true;
}
bool NativeRetailRendererCore::construct_hanim_frames(RetailRendererCoreFailure& f){
 auto operation=begin_animation_service(0x11e,f);if(!operation)return false;
 if(!hanim_registered_||!frames_||!animation_types_||hanim_frames_)
  return reject(f,RetailRendererCoreError::unbound_factory,"011E requires registered Frames and actual1B7 service");
 const auto session=session_.lock();RetailHAnimFailure detail;RetailGameSessionFailure sf;
 const auto self=session?session->renderer_core(sf):nullptr;
 auto value=NativeRetailHAnimFrames::create(session,self,frames_,animation_types_,detail);
 if(!value){f.allocator=detail.animation.allocator;return reject(f,
  detail.kind==RetailHAnimError::allocation?RetailRendererCoreError::allocation:RetailRendererCoreError::construction,detail.operation);}
 if(!access(f)){value->retire();return false;}
 if(session->renderer_core(sf).get()!=this||active_constructor_id_!=0x11e||!busy_||hanim_frames_){
  value->retire();return reject(f,RetailRendererCoreError::owner,"011E service owner changed before publication");
 }
 hanim_frames_=std::move(value);return true;
}
void NativeRetailRendererCore::retire_animation_types()noexcept{
 if(animation_types_)animation_types_->retire_owned();animation_types_.reset();
}
void NativeRetailRendererCore::retire_hanim_frames()noexcept{
 if(hanim_frames_)hanim_frames_->retire();hanim_frames_.reset();
}
namespace renderer_required {
bool construct_animation_plugin_01b7(NativeRetailRendererCore& c,RetailRendererCoreFailure& f){return c.construct_animation_types(f);}
void destroy_animation_plugin_01b7(NativeRetailRendererCore& c)noexcept{c.retire_animation_types();}
bool construct_hanim_plugin_011e(NativeRetailRendererCore& c,RetailRendererCoreFailure& f){return c.construct_hanim_frames(f);}
void destroy_hanim_plugin_011e(NativeRetailRendererCore& c)noexcept{c.retire_hanim_frames();}
}
} // namespace mka::retail
