#include "mka/retail_animation_types.hpp"
#include <algorithm>
#include <bit>
#include <new>
#include <utility>

namespace mka::retail {
namespace {
bool fail(NativeAnimationFailure& f,NativeAnimationError kind,const char* operation)noexcept {
 f.kind=kind;f.operation=operation;return false;
}
template<class T,class Create>std::shared_ptr<T> heap_object(
 const std::shared_ptr<NativeRetailRendererAllocatorService>& allocator,
 NativeAnimationFailure& f,Create create)noexcept {
 static_assert(alignof(T)<=16);
 auto allocation=allocator->allocate(sizeof(T),f.allocator);
 if(!allocation){fail(f,NativeAnimationError::allocator,"native animation typed object allocation");return {};}
 try {
  auto* object=create(allocation->data());
  return std::shared_ptr<T>(object,
   [allocator,allocation=std::move(*allocation)](T* p)mutable{p->~T();});
 }catch(const std::bad_alloc&){fail(f,NativeAnimationError::allocation,"native animation object control allocation");}
 catch(...){fail(f,NativeAnimationError::native_exception,"native animation object construction");}
 return {};
}
}
struct NativeAnimationTypeEntry {
 explicit NativeAnimationTypeEntry(const NativeAnimationSchemeDefinition& source):definition(source){}
 const NativeAnimationSchemeDefinition definition;
};
struct NativeAnimationTypeRegistry::Operation {
 NativeAnimationTypeRegistry& registry;
 std::shared_ptr<NativeAnimationTypeRegistry> self;
 std::shared_ptr<NativeRetailGameSession> session;
 std::shared_ptr<NativeRetailRendererCore> core;
 Operation(NativeAnimationTypeRegistry& value,std::shared_ptr<NativeRetailGameSession> actual)noexcept
  :registry(value),self(value.weak_from_this().lock()),session(std::move(actual)),core(value.core_.lock()) {
  registry.busy_=true;
 }
 ~Operation(){registry.busy_=false;registry.finish_retirement();}
};
NativeAnimationTypeRegistry::NativeAnimationTypeRegistry(
 std::weak_ptr<NativeRetailGameSession> session,std::weak_ptr<NativeRetailRendererCore> core,
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator,
 std::shared_ptr<NativeRetailRendererErrorDomain> errors)noexcept
 :session_(std::move(session)),core_(std::move(core)),allocator_(std::move(allocator)),errors_(std::move(errors)){}
NativeAnimationTypeRegistry::~NativeAnimationTypeRegistry(){retire_owned();finish_retirement();}

std::shared_ptr<NativeRetailGameSession> NativeAnimationTypeRegistry::admit(
 NativeAnimationFailure& f,bool allow_busy)const noexcept {
 f={};
 if(std::this_thread::get_id()!=thread_){fail(f,NativeAnimationError::wrong_thread,"native animation owner thread");return {};}
 if(!active_.load()){fail(f,NativeAnimationError::retired,"native animation owner retired");return {};}
 if(busy_&&!allow_busy){fail(f,NativeAnimationError::reentrant,"native animation operation already active");return {};}
 auto session=session_.lock();auto core=core_.lock();
 if(!session||!core||!session->validate_current_thread(f.session)) {
  fail(f,NativeAnimationError::owner,"native animation actual Session lifetime");return {};
 }
 auto actual=session->renderer_core(f.session);
 if(actual!=core||!core->same_session(session)||allocator_->owner_identity()!=core->allocator_identity()) {
  fail(f,NativeAnimationError::owner,"native animation actual Core and allocator required");return {};
 }
 return session;
}
std::shared_ptr<NativeAnimationTypeRegistry> NativeAnimationTypeRegistry::create(
 std::shared_ptr<NativeRetailGameSession> session,
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator,
 std::shared_ptr<NativeRetailRendererErrorDomain> errors,NativeAnimationFailure& f)noexcept {
 f={};
 if(!session||!allocator||!errors||!session->validate_current_thread(f.session)) {
  fail(f,NativeAnimationError::owner,"310250 actual Session, allocator and existing error domain required");return {};
 }
 auto core=session->renderer_core(f.session);
 if(!core||!core->same_session(session)||allocator->owner_identity()!=core->allocator_identity()) {
  fail(f,NativeAnimationError::owner,"310250 actual Core allocator required");return {};
 }
 auto value=heap_object<NativeAnimationTypeRegistry>(allocator,f,[&](void* storage){
  return ::new(storage)NativeAnimationTypeRegistry(session,core,allocator,errors);
 });
 if(!value)return {};
 auto lease=value->admit(f);if(!lease)return {};
 Operation operation(*value,std::move(lease));
 try {
  // Source birth: one block of128 records. These are native typed optional
  // record slots, not24-byte guest records or an untyped source arena.
  value->record_reserve_.resize(128);
  if(!value->admit(f,true))return {};
  return value;
 }catch(const std::bad_alloc&){fail(f,NativeAnimationError::allocation,"310250 typed initial record reserve");}
 catch(...){fail(f,NativeAnimationError::native_exception,"310250 typed initial record reserve");}
 return {};
}
bool NativeAnimationTypeRegistry::register_scheme(
 const NativeAnimationSchemeDefinition& input,NativeAnimationFailure& f)noexcept {
 auto lease=admit(f);if(!lease)return false;
 Operation operation(*this,std::move(lease));
 if(input.interpolation_frame_bytes!=36||input.animation_frame_bytes!=36||input.custom_data_bytes!=0)
  return fail(f,NativeAnimationError::unsupported_type,"310330 typed HAnim36 profile required; other frame policies unbound");
 if(!input.stream_read||!input.stream_size)
  return fail(f,NativeAnimationError::invalid_definition,"310330 required typed stream codec missing");
 for(const auto& value:entries_)if(value->definition.source_type_id==input.source_type_id) {
  if(!errors_->store({0x1b7,0},f.core))return fail(f,NativeAnimationError::owner,"310330 actual error domain refused duplicate report");
  return fail(f,NativeAnimationError::duplicate_type,"310330 duplicate native animation type");
 }
 try {
  auto value=heap_object<NativeAnimationTypeEntry>(allocator_,f,[&](void* storage){
   return ::new(storage)NativeAnimationTypeEntry(input);
  });
  if(!value||!admit(f,true))return false;
  entries_.reserve(entries_.size()+1);
  if(!admit(f,true))return false;
  entries_.push_back(std::move(value)); // capacity reserved; shared ownership move is no-throw.
  return true;
 }catch(const std::bad_alloc&){return fail(f,NativeAnimationError::allocation,"310330 native growing registry");}
 catch(...){return fail(f,NativeAnimationError::native_exception,"310330 native callback preparation");}
}
std::optional<NativeAnimationTypeHandle> NativeAnimationTypeRegistry::find(
 std::int32_t id,NativeAnimationFailure& f)const noexcept {
 auto lease=admit(f);if(!lease)return {};
 for(const auto& value:entries_)if(value->definition.source_type_id==id)
  return NativeAnimationTypeHandle(const_cast<NativeAnimationTypeRegistry*>(this)->weak_from_this(),value);
 fail(f,NativeAnimationError::unsupported_type,"native animation type is not registered");return {};
}
std::shared_ptr<const NativeAnimationTypeEntry> NativeAnimationTypeRegistry::entry(
 const NativeAnimationTypeHandle& handle,NativeAnimationFailure& f)const noexcept {
 if(!handle.assigned_||handle.owner_.lock().get()!=this) {
  fail(f,NativeAnimationError::owner,"native animation foreign or never-issued type handle");return {};
 }
 auto value=handle.entry_.lock();
 if(!value||std::find(entries_.begin(),entries_.end(),value)==entries_.end()) {
  fail(f,NativeAnimationError::owner,"native animation type lifetime expired");return {};
 }
 return value;
}
std::optional<NativeAnimationSchemeObservation> NativeAnimationTypeRegistry::observe(
 const NativeAnimationTypeHandle& handle,NativeAnimationFailure& f)const noexcept {
 auto lease=admit(f);if(!lease)return {};auto value=entry(handle,f);if(!value)return {};
 const auto& d=value->definition;
 return NativeAnimationSchemeObservation{d.source_type_id,d.interpolation_frame_bytes,
  d.animation_frame_bytes,d.custom_data_bytes,bool(d.stream_read),bool(d.stream_size)};
}
std::optional<std::vector<NativeAnimationHAnimKeyframe>> NativeAnimationTypeRegistry::read(
 const NativeAnimationTypeHandle& handle,std::span<const std::uint8_t> bytes,
 std::uint32_t count,NativeAnimationFailure& f)noexcept {
 auto lease=admit(f);if(!lease)return {};auto value=entry(handle,f);if(!value)return {};
 Operation operation(*this,std::move(lease));
 try {
  auto frames=value->definition.stream_read(bytes,count,f);
  NativeAnimationFailure after;
  if(!admit(after,true)){f=std::move(after);fail(f,NativeAnimationError::after_effect_refusal,"animation owner revoked during stream codec");return {};}
  if(f.kind!=NativeAnimationError::none)return {};
  if(!frames){if(f.kind==NativeAnimationError::none)fail(f,NativeAnimationError::malformed_stream,"typed animation codec refused without a reason");return {};}
  const auto expected=std::bit_cast<std::int32_t>(count)>0?count:0u;
  if(frames->size()!=expected){fail(f,NativeAnimationError::malformed_stream,"typed animation codec returned wrong signed-count result");return {};}
  return frames;
 }catch(const std::bad_alloc&){fail(f,NativeAnimationError::allocation,"typed animation stream codec allocation");}
 catch(...){fail(f,NativeAnimationError::native_exception,"typed animation stream codec exception");}
 return {};
}
std::optional<std::uint32_t> NativeAnimationTypeRegistry::stream_size(
 const NativeAnimationTypeHandle& handle,std::uint32_t count,NativeAnimationFailure& f)noexcept {
 auto lease=admit(f);if(!lease)return {};auto value=entry(handle,f);if(!value)return {};
 Operation operation(*this,std::move(lease));
 try {
  auto size=value->definition.stream_size(count);
  if(!admit(f,true)){fail(f,NativeAnimationError::after_effect_refusal,"animation owner revoked during stream-size callback");return {};}
  return size;
 }catch(...){fail(f,NativeAnimationError::native_exception,"typed animation stream-size callback exception");return {};}
}
std::shared_ptr<NativeAnimationInterpolator> NativeAnimationTypeRegistry::create_interpolator(
 std::uint32_t count,std::uint32_t max_frame_size,NativeAnimationFailure& f)noexcept {
 auto lease=admit(f);if(!lease)return {};
 Operation operation(*this,std::move(lease));
 if(max_frame_size!=36){fail(f,NativeAnimationError::unsupported_type,"310450 only typed HAnim36 unproduced frames are bound");return {};}
 try {
  std::vector<NativeAnimationUnproducedInterpolationFrameState> frames(count);
  if(!admit(f,true))return {};
  auto value=heap_object<NativeAnimationInterpolator>(allocator_,f,[&](void* storage){
   return ::new(storage)NativeAnimationInterpolator(weak_from_this(),count,max_frame_size,std::move(frames));
  });
  if(!value||!admit(f,true))return {};
  interpolators_.erase(std::remove_if(interpolators_.begin(),interpolators_.end(),
   [](const auto& item){return item.expired();}),interpolators_.end());
  if(!admit(f,true))return {};
  interpolators_.reserve(interpolators_.size()+1);
  if(!admit(f,true))return {};
  interpolators_.push_back(value);
  return value;
 }catch(const std::bad_alloc&){fail(f,NativeAnimationError::allocation,"310450 typed unproduced interpolation states");}
 catch(...){fail(f,NativeAnimationError::native_exception,"310450 typed interpolator preparation");}
 return {};
}
std::optional<NativeAnimationRegistryObservation> NativeAnimationTypeRegistry::observe(
 NativeAnimationFailure& f)const noexcept {
 auto lease=admit(f);if(!lease)return {};std::size_t live=0;
 for(const auto& weak:interpolators_)if(auto value=weak.lock();value&&value->active_.load())++live;
 return NativeAnimationRegistryObservation{entries_.size(),live,record_reserve_.size()};
}
std::optional<RetailRendererErrorRecord> NativeAnimationTypeRegistry::take_source_error(
 NativeAnimationFailure& f)noexcept {
 auto lease=admit(f);if(!lease)return {};auto value=errors_->take(f.core);
 if(!value)fail(f,NativeAnimationError::owner,"native animation actual error domain unavailable");return value;
}
bool NativeAnimationTypeRegistry::retire_interpolator(
 NativeAnimationInterpolator* child,NativeAnimationFailure& f)noexcept {
 auto lease=admit(f);if(!lease)return false;
 if(!child||child->owner_.lock().get()!=this)return fail(f,NativeAnimationError::owner,"3104F0 foreign interpolator");
 Operation operation(*this,std::move(lease));
 child->retire_owned();child->finish_retirement();return true;
}
bool NativeAnimationTypeRegistry::retire(NativeAnimationFailure& f)noexcept {
 auto lease=admit(f);if(!lease)return false;
 Operation operation(*this,std::move(lease));retire_owned();return true;
}
void NativeAnimationTypeRegistry::retire_owned()noexcept {
 if(!active_.exchange(false))return;
 // A reserve/callback may be active. Parent admission revocation immediately
 // invalidates every child API; do not inspect borrowed vectors until release.
 if(!busy_)finish_retirement();
}
void NativeAnimationTypeRegistry::finish_retirement()noexcept {
 if(active_.load()||busy_)return;
 busy_=true;
 for(const auto& weak:interpolators_)if(auto value=weak.lock()) {
  value->retire_owned();value->finish_retirement();
 }
 std::vector<std::shared_ptr<const NativeAnimationTypeEntry>> entries;entries_.swap(entries);
 std::vector<std::weak_ptr<NativeAnimationInterpolator>> children;interpolators_.swap(children);
 std::vector<RecordSlot> records;record_reserve_.swap(records);
 // Release this module's shared reference; do not reset or replace the actual
 // Core error state, which is still owned by040F until its own close callback.
 [[maybe_unused]]auto errors=std::move(errors_);
 busy_=false;
}
NativeAnimationInterpolator::NativeAnimationInterpolator(
 std::weak_ptr<NativeAnimationTypeRegistry> owner,std::uint32_t count,std::uint32_t size,
 std::vector<NativeAnimationUnproducedInterpolationFrameState>&& frames)noexcept
 :owner_(std::move(owner)),count_(count),max_frame_size_(size),frames_(std::move(frames)){}
NativeAnimationInterpolator::~NativeAnimationInterpolator(){retire_owned();finish_retirement();}
std::optional<NativeAnimationInterpolatorObservation> NativeAnimationInterpolator::observe(
 NativeAnimationFailure& f)const noexcept {
 f={};auto self=weak_from_this().lock();auto owner=owner_.lock();
 if(std::this_thread::get_id()!=thread_){fail(f,NativeAnimationError::wrong_thread,"310450 interpolator thread");return {};}
 if(!self||!owner){fail(f,NativeAnimationError::owner,"310450 interpolator owner expired");return {};}
 auto lease=owner->admit(f);if(!lease)return {};
 if(!active_.load()){fail(f,NativeAnimationError::retired,"310450 interpolator retired");return {};}
 return NativeAnimationInterpolatorObservation{count_,max_frame_size_};
}
bool NativeAnimationInterpolator::retire(NativeAnimationFailure& f)noexcept {
 f={};auto self=weak_from_this().lock();auto owner=owner_.lock();
 if(std::this_thread::get_id()!=thread_)return fail(f,NativeAnimationError::wrong_thread,"3104F0 interpolator thread");
 if(!self||!owner)return fail(f,NativeAnimationError::owner,"3104F0 interpolator owner expired");
 return owner->retire_interpolator(this,f);
}
void NativeAnimationInterpolator::retire_owned()noexcept {
 // Exact-child cleanup may run after Session revocation or inside a parent
 // callback. Logical revocation performs no allocations or user callbacks.
 active_.store(false);
}
void NativeAnimationInterpolator::finish_retirement()noexcept {
 if(active_.load()||operation_active_)return;
 std::vector<NativeAnimationUnproducedInterpolationFrameState> empty;frames_.swap(empty);
}
}
