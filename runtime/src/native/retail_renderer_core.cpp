#include "mka/retail_renderer_core.hpp"
#include "mka/retail_specular_resources.hpp"
#include <cstdio>
#include <exception>
#include "mka/retail_skin_plugins.hpp"
#include "mka/retail_renderer_transforms.hpp"
#include "mka/retail_game_session.hpp"
#include "retail_main_control.hpp"
#include <new>
#include <utility>
namespace mka::retail {
namespace {
bool fail(RetailRendererCoreFailure& f,RetailRendererCoreError k,const char* op)noexcept{f.kind=k;f.operation=op;return false;}
template<class T,class Create>std::shared_ptr<T> heap_object(
 const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,RetailRendererCoreFailure& f,Create create)noexcept{
 static_assert(alignof(T)<=16);
 auto allocation=heap->allocate(sizeof(T),f.allocator);
 if(!allocation){fail(f,RetailRendererCoreError::allocator,"native renderer typed object allocation");return {};}
 try {
  auto* object=create(allocation->data());
  return std::shared_ptr<T>(object,[heap,allocation=std::move(*allocation)](T* p)mutable{
   p->~T();
   // Weak metadata observers may outlive the object. Its native heap storage
   // belongs to the object lifetime, not to that shared control block.
   allocation=memory::NativeAllocation{};
  });
 }catch(const std::bad_alloc&){fail(f,RetailRendererCoreError::allocation,"native renderer owner allocation");}
 catch(...){fail(f,RetailRendererCoreError::native_exception,"native renderer owner construction");}
 return {};
}
struct Busy {bool& flag;explicit Busy(bool& b):flag(b){flag=true;}~Busy(){flag=false;}};
struct ConstructorSlot {
 std::uint32_t& value;
 ConstructorSlot(std::uint32_t& slot,std::uint32_t id)noexcept:value(slot){value=id;}
 ~ConstructorSlot(){value=0;}
};
}
struct NativeRetailRendererErrorDomain::State {
 std::weak_ptr<NativeRetailGameSession> session;
 RetailRendererErrorRecord record{}; // source BSS before19F410,not ready latch.
 std::atomic<std::uint32_t> count{};
 const std::thread::id thread{std::this_thread::get_id()};
 bool access(RetailRendererCoreFailure& f)const noexcept{
  f={};if(std::this_thread::get_id()!=thread)return fail(f,RetailRendererCoreError::wrong_thread,"native renderer error owner thread");
  const auto owner=session.lock();RetailGameSessionFailure sf;
  return (owner&&owner->validate_current_thread(sf))||fail(f,RetailRendererCoreError::owner,"native renderer error Session lifetime");
 }
 void store(RetailRendererErrorRecord input)noexcept{
  if(record.plugin==0&&record.code==0x80000000u)record={(input.code&0x80000000u)?0u:input.plugin,input.code};
 }
};
NativeRetailRendererErrorDomain::~NativeRetailRendererErrorDomain(){if(counted_)state_->count.fetch_sub(1,std::memory_order_relaxed);}
bool NativeRetailRendererErrorDomain::store(RetailRendererErrorRecord input,RetailRendererCoreFailure& f)noexcept{
 if(!state_->access(f))return false;state_->store(input);return true;
}
std::optional<RetailRendererErrorRecord> NativeRetailRendererErrorDomain::take(RetailRendererCoreFailure& f)noexcept{
 if(!state_->access(f))return {};const auto result=state_->record;state_->record={0,0x80000000u};return result;
}
NativeRetailRendererCore::NativeRetailRendererCore(std::weak_ptr<NativeRetailGameSession> session,
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator,content::NativeContentVolume&& content)
 :session_(std::move(session)),allocator_(std::move(allocator)),content_(std::move(content)){}
std::shared_ptr<NativeRetailRendererCore> NativeRetailRendererCore::for_session(
 std::shared_ptr<NativeRetailGameSession> session,std::shared_ptr<NativeRetailRendererAllocatorService> allocator,
 const content::NativeContentVolume& content,RetailRendererCoreFailure& f)noexcept{
 f={};RetailGameSessionFailure sf;
 if(!session||!session->validate_current_thread(sf)||!allocator){fail(f,RetailRendererCoreError::owner,"1A6DD0 actual Session/allocator");return {};}
 if(session->renderer_core_){
  auto core=session->renderer_core_;
  if(core->allocator_identity()!=allocator->owner_identity()||!core->content_.same_volume(content)){fail(f,RetailRendererCoreError::owner,"1A6DD0 foreign actual native heap");return {};}
  return core;
 }
 auto retained=content.retain(f.content);if(!retained){fail(f,RetailRendererCoreError::content,"1A6DD0 retained native content root");return {};}
 auto core=heap_object<NativeRetailRendererCore>(allocator,f,[&](void* p){return new(p)NativeRetailRendererCore(session,allocator,std::move(*retained));});
 if(!core)return {};
 core->errors_=heap_object<NativeRetailRendererErrorDomain::State>(allocator,f,[](void* p){return new(p)NativeRetailRendererErrorDomain::State;});
 if(!core->errors_)return {};
 core->errors_->session=session;session->renderer_core_=core;return core;
}
std::shared_ptr<NativeRetailRendererCore> NativeRetailGameSession::renderer_core(
 RetailGameSessionFailure& f) const noexcept {
 if (!validate_current_thread(f)) return {};
 return renderer_core_;
}
bool NativeRetailRendererCore::access(RetailRendererCoreFailure& f,bool allow_pending_cleanup)const noexcept{
 f={};if(std::this_thread::get_id()!=thread_)return fail(f,RetailRendererCoreError::wrong_thread,"native renderer registry thread");
 const auto owner=session_.lock();RetailGameSessionFailure sf;
 if(!(in_destructor_&&allow_pending_cleanup)){
  if(!owner||!owner->validate_current_thread(sf))return fail(f,RetailRendererCoreError::owner,"native renderer registry Session lifetime");
 }else if(owner&&!owner->validate_current_thread(sf)){
  return fail(f,RetailRendererCoreError::owner,"native renderer registry Session lifetime");
 }
 if(checked_cleanup_pending_&&!allow_pending_cleanup){
  f.cleanup_plugin_id=checked_cleanup_plugin_;f.cleanup_operation=checked_cleanup_operation_;
  return fail(f,RetailRendererCoreError::pending_cleanup,checked_cleanup_operation_);
 }
 if(ssf_cleanup_pending_&&!allow_pending_cleanup){
  f.cleanup_plugin_id=0x504;f.cleanup_operation=ssf_cleanup_operation_;
  return fail(f,RetailRendererCoreError::pending_cleanup,"0504 prior Atomic/Clump cleanup requires EngineClose completion");
 }
 if(after_effect_unknown_){
  f.cleanup_content=cleanup_content_failure_;
  return fail(f,RetailRendererCoreError::after_effect_unknown,cleanup_content_failure_.kind==content::ContentVolumeError::none?
   "native renderer constructor partial effect":"0404 prior checked stream cleanup failed; effects cannot replay");
 }
 return true;
}
void NativeRetailRendererCore::store_error(RetailRendererErrorRecord r)noexcept{errors_->store(r);}
std::optional<std::shared_ptr<const NativeRetailRendererPluginRegistration>> NativeRetailRendererCore::register_factory(
 RetailRendererPluginSpec spec,RetailRendererPluginCallbacks callbacks,RetailRendererCoreFailure& f)noexcept{
 if(!access(f))return {};
 if(busy_||diagnostic_factory_active_){fail(f,RetailRendererCoreError::reentrant,"1A3190 callback registration");return {};}
 if(sealed_){store_error({1,0x80000017u});fail(f,RetailRendererCoreError::registration_closed,"1A3190 native registration closed");return {};}
 for(const auto& entry:entries_)if(entry->spec_.id==spec.id){store_error({1,0x80000017u});return entry;}
 if(!callbacks.construct||((callbacks.destroy==nullptr)==(callbacks.destroy_checked==nullptr))){fail(f,RetailRendererCoreError::unbound_factory,"1A3190 required typed native factory");return {};}
 // Registration has fallible host preparation before publication. Keep the
 // actual Session (and its Core) alive and close mutation before allocation
 // observers can recurse, seal construction or release the external owners.
 const auto session_lease=session_.lock();
 if(!session_lease||session_lease->renderer_core_.get()!=this){fail(f,RetailRendererCoreError::owner,"1A3190 actual Session Core required");return {};}
 Busy guard(busy_);
 auto entry=heap_object<NativeRetailRendererPluginRegistration>(allocator_,f,[&](void* p){return new(p)NativeRetailRendererPluginRegistration(spec,callbacks);});
 if(!entry)return {};
 if(!access(f))return {};
 try{
  entries_.push_back(entry);
  if(!access(f)){entries_.pop_back();return {};}
  return entry;
 }catch(const std::bad_alloc&){fail(f,RetailRendererCoreError::allocation,"1A3190 native ordered registry growth");}
 catch(...){fail(f,RetailRendererCoreError::native_exception,"1A3190 native ordered registry growth");}
 return {};
}
std::optional<std::vector<RetailRendererPluginSpec>> NativeRetailRendererCore::registered(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};try{std::vector<RetailRendererPluginSpec> result;for(const auto& e:entries_)result.push_back(e->spec_);return result;}
 catch(const std::bad_alloc&){fail(f,RetailRendererCoreError::allocation,"native renderer registry observation");}
 catch(...){fail(f,RetailRendererCoreError::native_exception,"native renderer registry observation");}return {};
}
std::shared_ptr<NativeRetailRendererErrorDomain> NativeRetailRendererCore::construct_error_domain(RetailRendererCoreFailure& f)noexcept{
 if(!access(f))return {};
 auto result=heap_object<NativeRetailRendererErrorDomain>(allocator_,f,[&](void* p){return new(p)NativeRetailRendererErrorDomain(errors_);});
 if(result){result->counted_=true;errors_->record={0,0x80000000u};errors_->count.fetch_add(1,std::memory_order_relaxed);}return result;
}
std::optional<std::uint32_t> NativeRetailRendererCore::error_domain_count(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};return errors_->count.load(std::memory_order_relaxed);
}
std::optional<std::uint32_t> NativeRetailRendererCore::module_040d_count(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};return module_040d_count_.load(std::memory_order_relaxed);
}
namespace renderer_required {
bool construct_core_plugin_0401(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){return core.construct_transforms(f);}
void destroy_core_plugin_0401(NativeRetailRendererCore& core)noexcept{core.destroy_transforms();}
bool construct_core_plugin_040d(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){
 if(!core.access(f))return false;core.module_040d_count_.fetch_add(1,std::memory_order_relaxed);return true;
}
void destroy_core_plugin_040d(NativeRetailRendererCore& core)noexcept{core.module_040d_count_.fetch_sub(1,std::memory_order_relaxed);}
}
bool NativeRetailRendererCore::construct_transforms(RetailRendererCoreFailure& f)noexcept{
 if(!access(f))return false;
 if(transforms_)return fail(f,RetailRendererCoreError::reentrant,"0401 native transform already constructed");
 auto module=heap_object<NativeRetailRendererTransforms>(allocator_,f,[&](void* p){return new(p)NativeRetailRendererTransforms(session_);});
 if(!module)return false;
 transforms_=std::move(module);module_0401_count_.fetch_add(1,std::memory_order_relaxed);return true;
}
void NativeRetailRendererCore::destroy_transforms()noexcept{
 if(transforms_){transforms_->retire();transforms_.reset();module_0401_count_.fetch_sub(1,std::memory_order_relaxed);}
}
std::shared_ptr<NativeRetailRendererTransforms> NativeRetailRendererCore::transforms(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};if(!transforms_)fail(f,RetailRendererCoreError::owner,"0401 transform module not constructed");return transforms_;
}
std::optional<std::uint32_t> NativeRetailRendererCore::module_0401_count(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};return module_0401_count_.load(std::memory_order_relaxed);
}
std::optional<RetailRendererRasterExtensionSpec> NativeRetailRendererRasterExtensionRegistration::observe(
 RetailRendererCoreFailure& f)const noexcept{
 f={};
 if(std::this_thread::get_id()!=thread_){fail(f,RetailRendererCoreError::wrong_thread,"native raster-extension registration thread");return {};}
 const auto session=session_.lock();RetailGameSessionFailure sf;
 if(!active_.load(std::memory_order_acquire)||!session||!session->validate_current_thread(sf)){
  fail(f,RetailRendererCoreError::owner,"native raster-extension registration retired");return {};
 }
 return RetailRendererRasterExtensionSpec{0x040c,false,false,false};
}
std::optional<bool> NativeRetailRendererCore::register_native_raster_extension(RetailRendererCoreFailure& f)noexcept{
 if(!access(f))return {};
 if(busy_||sealed_){store_error({1,0x80000017u});fail(f,RetailRendererCoreError::registration_closed,"native raster-extension registry sealed");return {};}
 if(raster_extension_){store_error({1,0x80000017u});return true;} // Existing identity; never replace its definition.
 auto registration=heap_object<NativeRetailRendererRasterExtensionRegistration>(allocator_,f,[&](void* p){
  return new(p)NativeRetailRendererRasterExtensionRegistration(session_);
 });
 if(!registration)return {};
 raster_extension_=std::move(registration);
 return true;
}
void NativeRetailRendererCore::discard_native_raster_extension()noexcept{
 if(raster_extension_)raster_extension_->active_.store(false,std::memory_order_release);
 raster_extension_.reset();
}
std::shared_ptr<const NativeRetailRendererRasterExtensionRegistration> NativeRetailRendererCore::raster_extension(
 RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};
 if(!raster_extension_){fail(f,RetailRendererCoreError::owner,"native raster-extension definition not registered");return {};}
 return raster_extension_;
}
bool construct_native_renderer_error(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){core.error_domain_=core.construct_error_domain(f);return bool(core.error_domain_);}
void destroy_native_renderer_error(NativeRetailRendererCore& core)noexcept{core.error_domain_.reset();}
bool NativeRetailRendererCore::register_core_plugins(RetailRendererCoreFailure& f)noexcept{
 using namespace renderer_required;
 struct Row{RetailRendererPluginSpec spec;RetailRendererPluginCallbacks callbacks;};
 const Row rows[]{
  {{0x40f,8},{construct_native_renderer_error,destroy_native_renderer_error}},
  {{0x0401,24},{construct_core_plugin_0401,destroy_core_plugin_0401}},
  {{0x040d,0},{construct_core_plugin_040d,destroy_core_plugin_040d}},
  {{0x0402,24},{construct_core_plugin_0402,destroy_core_plugin_0402}},
  {{0x0403,4},{construct_core_plugin_0403,destroy_core_plugin_0403}},
  {{0x0404,4},{construct_core_plugin_0404,destroy_core_plugin_0404}},
  {{0x0405,4},{construct_core_plugin_0405,destroy_core_plugin_0405}},
  {{0x0406,544},{construct_core_plugin_0406,destroy_core_plugin_0406}},
  {{0x0407,100},{construct_core_plugin_0407,nullptr,destroy_core_plugin_0407_checked}},
  {{0x0408,52},{construct_core_plugin_0408,nullptr,destroy_core_plugin_0408_checked}},
  {{0x0409,96},{construct_core_plugin_0409,destroy_core_plugin_0409}},
  {{0x0412,4},{construct_core_plugin_0412,destroy_core_plugin_0412}},
  {{0x040a,124},{construct_core_plugin_040a,destroy_core_plugin_040a}},
  {{0x040b,40},{construct_core_plugin_040b,destroy_core_plugin_040b}},
 };
 bool ok=true;RetailRendererCoreFailure first;
 //1A66A0 evaluates EVERY registration before OR/testing signed results.
 for(const auto& row:rows){RetailRendererCoreFailure detail;if(!register_factory(row.spec,row.callbacks,detail)){if(ok)first=detail;ok=false;}}
 if(!ok)f=first;return ok;
}
std::optional<bool> NativeRetailRendererCore::initialize_core(RetailRendererCoreFailure& f){
 if(!access(f))return {};
 // Keep the actual Session-owned Core alive through every callback and guard unwind.
 const auto session_lease=session_.lock();
 if(busy_||initializing_||diagnostic_factory_active_){fail(f,RetailRendererCoreError::reentrant,"1A6DD0 native initialization active");return {};}
 if(initialized_)return false; //1A6E64..6C returns source s1=0.
 Busy initialization(initializing_);
 if(!register_core_plugins(f)){entries_.clear();return {};}
 // Selected Xbox2C84D0 owns a real typed raster-extension definition.
 // Registration is not object construction or native GPU open/start.
 std::optional<bool> tail;
 object_extensions_prepared_=true;
 try{tail=renderer_required::register_object_extensions_1b72b0(*this,f);}
 catch(const detail::NativeMainReentry&){discard_object_extensions();entries_.clear();throw;}
 catch(const std::bad_alloc&){discard_object_extensions();entries_.clear();fail(f,RetailRendererCoreError::allocation,"1B72B0 required native extension registration");return {};}
 catch(...){discard_object_extensions();entries_.clear();fail(f,RetailRendererCoreError::native_exception,"1B72B0 required native extension registration");return {};}
 if(!tail||!*tail){discard_object_extensions();entries_.clear();return tail;}
 initialized_=true;return true;
}
bool NativeRetailRendererCore::construct_registered(RetailRendererCoreFailure& f){
 return construct_with_profile(ConstructionProfile::retail,{},f);
}
bool NativeRetailRendererCore::construct_with_profile(ConstructionProfile profile,
 std::span<const ConstructionOverride> overrides,RetailRendererCoreFailure& f){
 if(!access(f))return false;
 const auto session_lease=session_.lock();
 if(busy_||diagnostic_factory_active_||!constructed_.empty())return fail(f,RetailRendererCoreError::reentrant,"1A3480 native construction active");
 if(construction_profile_!=ConstructionProfile::unselected&&construction_profile_!=profile)
  return fail(f,RetailRendererCoreError::registration_closed,"retail and diagnostic Core construction profiles cannot mix");
 sealed_=true;construction_profile_=profile;Busy guard(busy_);
 const auto entry_count=entries_.size();
 try{constructed_.reserve(entry_count);}catch(const std::bad_alloc&){return fail(f,RetailRendererCoreError::allocation,"1A3480 native construction retention");}
 if(!access(f))return false;
 if(construction_profile_!=profile||entries_.size()!=entry_count||!constructed_.empty())
  return fail(f,RetailRendererCoreError::reentrant,"native construction preparation changed under allocation");
 for(const auto& entry:entries_){
  auto effective=entry->callbacks_;
  for(const auto& replacement:overrides)if(replacement.id==entry->spec_.id){effective=replacement.callbacks;break;}
  const bool checked=effective.destroy_checked!=nullptr;
  // Checked ownership is published before the first constructor callout. The
  // earlier reserve makes this commit allocation-free. On partial birth or
  // transfer this exact row retains its real source owner and dependencies.
  if(checked)constructed_.push_back({entry,effective});
  bool ok=false;
  try{ConstructorSlot slot(active_constructor_id_,entry->spec_.id);ok=effective.construct(*this,f);}
  catch(const detail::NativeMainReentry&){
   if(checked){checked_cleanup_pending_=true;checked_cleanup_plugin_=entry->spec_.id;
    checked_cleanup_operation_="actual checked Core constructor transferred Main; close required";}
   throw;
  }
  catch(...){after_effect_unknown_=true;return fail(f,RetailRendererCoreError::after_effect_unknown,"1A3480 native constructor exception");}
  if(!ok){
   const auto birth_failure=f;
   while(!constructed_.empty()){
    RetailRendererCoreFailure cleanup;
    if(!close_constructed_back(cleanup)){
     // Preserve both the original constructor failure and the actual cleanup
     // refusal. The owner retains its more detailed typed resource failure.
     f=birth_failure;f.kind=cleanup.kind;f.cleanup_plugin_id=cleanup.cleanup_plugin_id;
     f.cleanup_operation=cleanup.cleanup_operation;
     if(!f.operation||!*f.operation)f.operation=cleanup.operation;
     return false;
    }
   }
   f=birth_failure;
   if(!finish_ssf_object_cleanup(f))return false;
   if(cleanup_content_failure_.kind!=content::ContentVolumeError::none){
    f.kind=RetailRendererCoreError::after_effect_unknown;f.cleanup_content=cleanup_content_failure_;
    if(!f.operation||!*f.operation)f.operation="0404 checked stream cleanup failed during constructor unwind";
    return false;
   }
   if(f.kind==RetailRendererCoreError::none)f.operation="1A3480 source constructor refusal";
   return false;
  }
  if(!checked)constructed_.push_back({entry,effective});
 }
 return true;
}

bool NativeRetailRendererCore::close_constructed_back(RetailRendererCoreFailure& f){
 f={};if(constructed_.empty())return true;
 const auto entry=constructed_.back();const auto id=entry.definition->spec_.id;
 if(entry.effective_callbacks.destroy_checked){
  bool done=false;
  try{done=entry.effective_callbacks.destroy_checked(*this,f);}
  catch(const detail::NativeMainReentry&){
   checked_cleanup_pending_=true;checked_cleanup_plugin_=id;
   checked_cleanup_operation_="actual checked Core teardown transferred Main; retry required";
   throw; // Same row, owner, completed-effect cursor and dependency suffix.
  }
  catch(...){
   checked_cleanup_pending_=true;checked_cleanup_plugin_=id;
   checked_cleanup_operation_="actual checked Core teardown exception; effects unresolved";
   after_effect_unknown_=true;f.cleanup_plugin_id=id;f.cleanup_operation=checked_cleanup_operation_;
   return fail(f,RetailRendererCoreError::after_effect_unknown,checked_cleanup_operation_);
  }
  if(!done){
   checked_cleanup_pending_=true;checked_cleanup_plugin_=id;
   checked_cleanup_operation_=f.operation&&*f.operation?f.operation:"actual checked Core teardown refused";
   f.cleanup_plugin_id=id;f.cleanup_operation=checked_cleanup_operation_;
   return fail(f,RetailRendererCoreError::pending_cleanup,checked_cleanup_operation_);
  }
  constructed_.pop_back();
  if(checked_cleanup_pending_&&checked_cleanup_plugin_==id){
   checked_cleanup_pending_=false;checked_cleanup_plugin_=0;checked_cleanup_operation_="";
  }
 }else{
  // Preserve the established legacy no-throw callback protocol, including
  // its separate0504 post-Frame retry. No checked callback is coerced to it.
  constructed_.pop_back();entry.effective_callbacks.destroy(*this);
 }
 return true;
}
bool NativeRetailRendererCore::destroy_constructed(RetailRendererCoreFailure& f){
 if(!access(f,true))return false;
 const auto session_lease=session_.lock();
 if(busy_||diagnostic_factory_active_)return fail(f,RetailRendererCoreError::reentrant,"native renderer destruction active");
 Busy guard(busy_);
 while(!constructed_.empty())if(!close_constructed_back(f))return false;
 if(!finish_ssf_object_cleanup(f))return false;
 if(cleanup_content_failure_.kind!=content::ContentVolumeError::none){
  f.cleanup_content=cleanup_content_failure_;
  return fail(f,RetailRendererCoreError::after_effect_unknown,"0404 checked stream cleanup failed; successful prefix already retired");
 }
 return true;
}

void NativeRetailRendererCore::discard_object_extensions()noexcept{
 if(object_extensions_prepared_){renderer_required::discard_object_extensions_after_core_init(*this);object_extensions_prepared_=false;}
}
NativeRetailRendererCore::~NativeRetailRendererCore(){
 // A destructor cannot resume Main or fabricate a live Session. The supported
 // source EngineClose path must have completed checked resource cleanup.
 in_destructor_=true;
 try{
  RetailRendererCoreFailure failure;
  while(!constructed_.empty())if(!close_constructed_back(failure)){
   std::fprintf(stderr,"Core final checked cleanup invariant: %s\n",failure.operation);std::terminate();
  }
 }catch(const detail::NativeMainReentry&){
  std::fputs("Core final cleanup transferred Main; explicit live-Session close was required\n",stderr);std::terminate();
 }catch(...){
  std::fputs("Core final checked cleanup has unresolved effects\n",stderr);std::terminate();
 }
 if(specular_resources_){
  if(!specular_resources_->retire_closed_metadata()){
   std::fputs("Core final FF resource journal is not empty\n",stderr);std::terminate();
  }
  specular_resources_.reset();
 }
 retire_ssf_objects();
 retire_hanim_frames();retire_animation_types();retire_world_object_services();
 if(skin_plugins_)skin_plugins_->retire();
 skin_plugins_.reset();
 retire_game_render_definitions();
 discard_object_extensions();
}
std::optional<content::NativeContentFile> NativeRetailRendererCore::open_resource(std::string_view key,RetailRendererCoreFailure& f)const{
 if(!access(f))return {};
 auto file=content_.open_resource(key,f.content);if(!file)fail(f,RetailRendererCoreError::content,"native renderer retained content file");return file;
}
}
