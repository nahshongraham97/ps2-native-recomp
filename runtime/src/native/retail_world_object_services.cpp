#include "mka/retail_world_object_services.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_camera_world.hpp"
#include <new>
#include <vector>
namespace mka::retail {
// These are the original consumers' concrete object roles, not substitute
// instances. The real WorldLeaf/Light producers remain required; this owner
// cannot mint a sector, light, Atomic or World from an arbitrary identifier.
class NativeRetailWorldLeafSector;
class NativeRetailSourceLight;
struct NativeRetailWorldObjectEngineLifetime final {};
namespace {
bool fail(RetailWorldObjectServiceFailure& f,RetailWorldObjectServiceError k,const char* s)noexcept{
 f.kind=k;f.operation=s;return false;
}
struct AtomicSectorTie {
 std::weak_ptr<NativeRetailSsfAtomic> atomic;
 std::weak_ptr<NativeRetailWorldLeafSector> sector;
};
struct LightSectorTie {
 std::weak_ptr<NativeRetailSourceLight> light;
 std::weak_ptr<NativeRetailWorldLeafSector> sector;
};
// No source intrusive-link addresses or24-byte records survive. No tie is
// created while the actual source object has WorldNULL; BSP insertion/removal
// requires its separately implemented real sector/object producers.
struct AtomicSectorArena {std::vector<std::shared_ptr<AtomicSectorTie>> ties;};
struct LightSectorArena {std::vector<std::shared_ptr<LightSectorTie>> ties;};
template<class T>std::shared_ptr<T> arena(const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,
 RetailWorldObjectServiceFailure& f)noexcept{
 auto storage=heap->allocate(sizeof(T),f.allocator);
 if(!storage){fail(f,RetailWorldObjectServiceError::allocator,"0509 actual typed tie arena allocation");return {};}
 try{
  auto* p=::new(storage->data())T;
  return std::shared_ptr<T>(p,[heap,storage=std::move(*storage)](T* value)mutable{
   value->~T();storage=memory::NativeAllocation{};
  });
 }catch(const std::bad_alloc&){fail(f,RetailWorldObjectServiceError::allocation,"0509 native arena control ownership");}
 catch(...){fail(f,RetailWorldObjectServiceError::native_exception,"0509 native typed arena construction");}
 return {};
}
struct Busy {bool& flag;explicit Busy(bool& b):flag(b){flag=true;}~Busy(){flag=false;}};
}
struct NativeRetailWorldObjectServices::Engine {
 std::shared_ptr<AtomicSectorArena> atomics;
 std::shared_ptr<LightSectorArena> lights;
 RetailWorldClumpCapturedContext clump_context{RetailWorldClumpCapturedContext::source_null};
};
NativeRetailWorldObjectBirthContext::NativeRetailWorldObjectBirthContext(
 std::weak_ptr<const NativeRetailWorldObjectServices> owner,
 std::weak_ptr<NativeRetailWorldObjectEngineLifetime> lifetime,
 std::weak_ptr<NativeRetailRendererCore> core,std::uint16_t serial,RetailWorldClumpCapturedContext context)noexcept
 :owner_(std::move(owner)),lifetime_(std::move(lifetime)),core_(std::move(core)),
  atomic_stale_serial_(serial),clump_context_(context){}
bool NativeRetailWorldObjectBirthContext::validate(RetailWorldObjectServiceFailure& f)const noexcept{
 f={};auto owner=owner_.lock();
 if(!owner)return fail(f,RetailWorldObjectServiceError::retired,"0509 object engine owner retired");
 const auto keep=owner->admit(f);if(!keep)return false;
 if(core_.lock()!=keep->core)return fail(f,RetailWorldObjectServiceError::foreign_owner,"0509 captured Core is not actual owner");
 if(!owner->engine_||lifetime_.expired()||
    lifetime_.owner_before(owner->engine_lifetime_)||owner->engine_lifetime_.owner_before(lifetime_))
  return fail(f,RetailWorldObjectServiceError::retired,"0509 captured engine lifetime retired");
 return true;
}
NativeRetailWorldObjectServices::NativeRetailWorldObjectServices(
 std::weak_ptr<NativeRetailGameSession> session,std::weak_ptr<NativeRetailRendererCore> core,
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator)noexcept
 :session_(std::move(session)),core_(std::move(core)),allocator_(std::move(allocator)){}
NativeRetailWorldObjectServices::~NativeRetailWorldObjectServices(){retire();}
std::shared_ptr<NativeRetailWorldObjectServices> NativeRetailWorldObjectServices::create(
 const std::shared_ptr<NativeRetailGameSession>& session,const std::shared_ptr<NativeRetailRendererCore>& core,
 const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,RetailWorldObjectServiceFailure& f)noexcept{
 f={};RetailGameSessionFailure sf;
 if(!session||!session->validate_current_thread(sf)||!core||!core->same_session(session)||
    session->renderer_core(sf)!=core||!heap){fail(f,RetailWorldObjectServiceError::owner,"0509 actual Session/Core/Permanent ownership required");return {};}
 try{
  auto result=std::shared_ptr<NativeRetailWorldObjectServices>(new NativeRetailWorldObjectServices(session,core,heap));
  if(!session->validate_current_thread(sf)||session->renderer_core(sf)!=core){
   fail(f,RetailWorldObjectServiceError::owner,"0509 actual Core changed during metadata owner allocation");return {};
  }
  return result;
 }catch(const std::bad_alloc&){fail(f,RetailWorldObjectServiceError::allocation,"0509 native metadata owner allocation");}
 catch(...){fail(f,RetailWorldObjectServiceError::native_exception,"0509 native metadata owner construction");}
 return {};
}
std::optional<NativeRetailWorldObjectServices::Lease> NativeRetailWorldObjectServices::admit(
 RetailWorldObjectServiceFailure& f,bool own)const noexcept{
 f={};
 if(std::this_thread::get_id()!=thread_){fail(f,RetailWorldObjectServiceError::wrong_thread,"0509 actual owner thread");return {};}
 if(!active_){fail(f,RetailWorldObjectServiceError::retired,"0509 actual native service retired");return {};}
 auto session=session_.lock();auto core=core_.lock();RetailGameSessionFailure sf;RetailRendererCoreFailure cf;
 if(!session||!session->validate_current_thread(sf)||!core||session->renderer_core(sf)!=core||
    !core->same_session(session)||core->world_object_services(cf).get()!=this){
  fail(f,RetailWorldObjectServiceError::owner,"0509 actual Session/Core service lifetime");return {};
 }
 if(busy_&&!own){fail(f,RetailWorldObjectServiceError::reentrant,"0509 native lifetime transition active");return {};}
 return Lease{std::move(session),std::move(core),shared_from_this()};
}
bool NativeRetailWorldObjectServices::construct_engine(RetailWorldObjectServiceFailure& f)noexcept{
 const auto keep=admit(f);if(!keep)return false;
 if(engine_)return fail(f,RetailWorldObjectServiceError::reentrant,"0509 engine service already constructed");
 Busy guard(busy_);engine_cancelled_=false;
 const auto current=[&]()noexcept{
  if(!admit(f,true))return false;
  return !engine_cancelled_||fail(f,RetailWorldObjectServiceError::retired,"0509 construction cancelled during allocation");
 };
 try{
  auto stage=std::make_unique<Engine>();
  stage->atomics=arena<AtomicSectorArena>(allocator_,f);if(!stage->atomics)return false;
  if(!current())return false;
  stage->lights=arena<LightSectorArena>(allocator_,f);if(!stage->lights)return false;
  if(!current())return false;
  auto lifetime=std::make_shared<NativeRetailWorldObjectEngineLifetime>();
  if(!current())return false;
  engine_=std::move(stage);engine_lifetime_=std::move(lifetime);
  serial_=1;source_live_count_+=std::uint32_t{1};
  // Source1CDD50 does not write69F294 currentWorld. Its once-born cache is
  // preserved across engine close/reopen instead of silently cleared here.
  return true;
 }catch(const std::bad_alloc&){return fail(f,RetailWorldObjectServiceError::allocation,"0509 actual native engine ownership");}
 catch(...){return fail(f,RetailWorldObjectServiceError::native_exception,"0509 actual native engine construction");}
}
void NativeRetailWorldObjectServices::destroy_engine()noexcept{
 engine_cancelled_=true;engine_lifetime_.reset(); // Revoke before arena release.
 if(!engine_)return;
 // Actual1CDE40 order: Light/sector pool then Atomic/sector pool.
 engine_->lights.reset();engine_->atomics.reset();engine_.reset();
 source_live_count_-=std::uint32_t{1};
}
void NativeRetailWorldObjectServices::retire()noexcept{
 active_=false;destroy_engine();
}
std::optional<RetailWorldObjectServiceObservation> NativeRetailWorldObjectServices::observe(
 RetailWorldObjectServiceFailure& f)const noexcept{
 const auto keep=admit(f);if(!keep)return {};
 if(current_world_assigned_&&current_world_.expired()){
  fail(f,RetailWorldObjectServiceError::owner,"0509 current World retired without source detach/end");return {};
 }
 return RetailWorldObjectServiceObservation{bool(engine_),source_live_count_,serial_,current_world_assigned_,
  engine_?std::optional{engine_->clump_context}:std::nullopt,
  engine_?engine_->atomics->ties.size():0,engine_?engine_->lights->ties.size():0};
}
std::optional<NativeRetailWorldObjectBirthContext> NativeRetailWorldObjectServices::birth_context(
 RetailWorldObjectServiceFailure& f)const noexcept{
 const auto keep=admit(f);if(!keep)return {};
 if(!engine_||!engine_lifetime_){fail(f,RetailWorldObjectServiceError::engine_required,"0509 actual engine constructor required for object birth");return {};}
 return NativeRetailWorldObjectBirthContext{
  weak_from_this(),engine_lifetime_,core_,
  static_cast<std::uint16_t>(static_cast<std::uint32_t>(serial_)-1u),engine_->clump_context};
}
bool NativeRetailWorldObjectServices::before_camera_begin_from_1cdee0(
 const NativeRetailCameraWorldLink& link,RetailWorldObjectServiceFailure& f)noexcept{
 const auto keep=admit(f);if(!keep)return false;
 if(!engine_)return fail(f,RetailWorldObjectServiceError::engine_required,"0509 actual engine constructor required before Camera hook");
 if(link.identity_!=keep->session.get())return fail(f,RetailWorldObjectServiceError::foreign_owner,"0509 actual Camera link belongs to another Session");
 RetailCameraWorldFailure wf;const auto world=link.world_from_1cf380(wf);
 if(!world)return fail(f,RetailWorldObjectServiceError::owner,wf.operation);
 if(*world)return fail(f,RetailWorldObjectServiceError::bsp_world_required,"0509 Camera nonnullWorld/cache/BSP source route required");
 current_world_.reset();current_world_assigned_=false;
 serial_=static_cast<std::uint16_t>(static_cast<std::uint32_t>(serial_)+1u);
 return true;
}
bool NativeRetailWorldObjectServices::before_camera_end_from_1cdf20(RetailWorldObjectServiceFailure& f)noexcept{
 const auto keep=admit(f);if(!keep)return false;
 if(!engine_)return fail(f,RetailWorldObjectServiceError::engine_required,"0509 actual engine constructor required before Camera hook");
 current_world_.reset();current_world_assigned_=false;return true;
}
bool NativeRetailWorldObjectServices::after_camera_sync_from_1cdf40(
 const NativeRetailCameraWorldLink& link,RetailWorldObjectServiceFailure& f)const noexcept{
 const auto keep=admit(f);if(!keep)return false;
 if(!engine_)return fail(f,RetailWorldObjectServiceError::engine_required,"0509 actual engine constructor required before Camera hook");
 if(link.identity_!=keep->session.get())return fail(f,RetailWorldObjectServiceError::foreign_owner,"0509 actual Camera link belongs to another Session");
 RetailCameraWorldFailure wf;const auto world=link.world_from_1cf380(wf);
 if(!world)return fail(f,RetailWorldObjectServiceError::owner,wf.operation);
 if(*world)return fail(f,RetailWorldObjectServiceError::bsp_world_required,"0509 Camera World sectors1CEA70 and source callback69F330 required");
 return true; // Only AFTER the actual inherited base sync succeeded.
}
} // namespace mka::retail

