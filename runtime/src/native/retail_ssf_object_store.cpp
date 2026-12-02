#include "mka/retail_ssf_object_store.hpp"
#include "mka/retail_game_session.hpp"
#include <algorithm>
#include <cstdio>
#include <new>
#include <utility>

namespace mka::retail {
struct NativeRetailSsfObjectEngineLifetime final {};
namespace {
bool fail(RetailSsfObjectStoreFailure& f,RetailSsfObjectStoreError kind,const char* operation)noexcept{f.kind=kind;f.operation=operation;return false;}
struct AtomicArena {std::vector<std::shared_ptr<NativeRetailSsfAtomic>> rows;};
struct ClumpArena {std::vector<std::shared_ptr<NativeRetailSsfClump>> rows;};
template<class T,class Readmit>std::shared_ptr<T> arena(const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,
    RetailSsfObjectStoreFailure& f,Readmit readmit)noexcept{
    auto allocation=heap->allocate(sizeof(T),f.allocator);
    if(!allocation){fail(f,RetailSsfObjectStoreError::allocator,"0504 actual typed native arena allocation");return {};}
    if(!readmit())return {};
    try{
        auto* value=new(allocation->data())T;
        auto result=std::shared_ptr<T>(value,[heap,owned=std::move(*allocation)](T* p)mutable{p->~T();owned=memory::NativeAllocation{};});
        if(!readmit())return {};return result;
    }catch(const std::bad_alloc&){fail(f,RetailSsfObjectStoreError::allocation,"0504 typed arena native ownership");}
    catch(...){fail(f,RetailSsfObjectStoreError::native_exception,"0504 typed arena native construction");}return {};
}
}
struct NativeRetailSsfObjects::Engine {
    std::shared_ptr<AtomicArena> atomics;
    std::shared_ptr<ClumpArena> clumps;
};
NativeRetailSsfObjects::NativeRetailSsfObjects(std::weak_ptr<NativeRetailGameSession> session,std::weak_ptr<NativeRetailRendererCore> core,
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator)noexcept:session_(std::move(session)),core_(std::move(core)),allocator_(std::move(allocator)){}
NativeRetailSsfObjects::~NativeRetailSsfObjects(){RetailSsfObjectStoreFailure f;if(!retire(f))std::fprintf(stderr,"0504 native object cleanup pending at last owner: %s\n",f.operation);}
std::shared_ptr<NativeRetailSsfObjects> NativeRetailSsfObjects::create(const std::shared_ptr<NativeRetailGameSession>& session_arg,
    const std::shared_ptr<NativeRetailRendererCore>& core_arg,const std::shared_ptr<NativeRetailRendererAllocatorService>& allocator_arg,
    RetailSsfObjectStoreFailure& f)noexcept{
    f={};const auto session=session_arg;const auto core=core_arg;const auto allocator=allocator_arg;
    RetailGameSessionFailure sf;
    if(!session||!core||!allocator||session->renderer_core(sf)!=core||!core->same_session(session)||core->allocator_!=allocator){fail(f,RetailSsfObjectStoreError::owner,"0504 metadata requires actual Session/Core/Permanent identity");return {};}
    if(!core->access(f.core)){fail(f,RetailSsfObjectStoreError::owner,f.core.operation);return {};}
    try{
        auto result=std::shared_ptr<NativeRetailSsfObjects>(new NativeRetailSsfObjects(session,core,allocator));
        if(!core->access(f.core)||session->renderer_core(sf)!=core){fail(f,RetailSsfObjectStoreError::owner,"0504 metadata owner changed during allocation");return {};}
        return result;
    }catch(const std::bad_alloc&){fail(f,RetailSsfObjectStoreError::allocation,"0504 actual native metadata ownership");}
    catch(...){fail(f,RetailSsfObjectStoreError::native_exception,"0504 native metadata construction");}return {};
}
bool NativeRetailSsfObjects::admit(RetailSsfObjectStoreFailure& f,bool own_birth,bool constructor)const noexcept{
    if(thread_!=std::this_thread::get_id())return fail(f,RetailSsfObjectStoreError::wrong_thread,"0504 native object owner thread");
    if(!active_)return fail(f,RetailSsfObjectStoreError::retired,"0504 metadata owner retired");
    const auto session=session_.lock();const auto core=core_.lock();RetailGameSessionFailure sf;
    if(!session||!core||session->renderer_core(sf)!=core)return fail(f,RetailSsfObjectStoreError::owner,"0504 actual Session/Core metadata identity required");
    const auto actual=core->ssf_objects(f.core);
    if(!actual)return fail(f,f.core.kind==RetailRendererCoreError::pending_cleanup?RetailSsfObjectStoreError::pending_cleanup:RetailSsfObjectStoreError::owner,f.core.operation);
    if(actual.get()!=this)return fail(f,RetailSsfObjectStoreError::owner,"0504 Core metadata identity changed");
    if(busy_&&!own_birth)return fail(f,RetailSsfObjectStoreError::reentrant,"0504 native object owner is busy");
    if(!constructor&&(closing_||pending_cleanup_))return fail(f,RetailSsfObjectStoreError::pending_cleanup,"0504 prior native object cleanup remains pending");
    if(!constructor&&(!engine_||!lifetime_))return fail(f,RetailSsfObjectStoreError::engine_required,"0504 actual Atomic/Clump engine service required");
    return true;
}
bool NativeRetailSsfObjects::construct_engine(RetailSsfObjectStoreFailure& f)noexcept{
    f={};if(!admit(f,false,true))return false;
    const auto session=session_.lock();const auto core=core_.lock();const auto self=weak_from_this().lock();
    if(!self)return fail(f,RetailSsfObjectStoreError::owner,"0504 shared metadata lifetime required");
    if(engine_||closing_||pending_cleanup_)return fail(f,RetailSsfObjectStoreError::pending_cleanup,"0504 close the prior native object lifetime before construction");
    busy_=true;struct Reset{bool& flag;~Reset(){flag=false;}}reset{busy_};
    try{
        auto engine=std::make_unique<Engine>();
        if(!admit(f,true,true))return false;
        engine->atomics=arena<AtomicArena>(allocator_,f,[&]{return admit(f,true,true);});if(!engine->atomics)return false;
        engine->clumps=arena<ClumpArena>(allocator_,f,[&]{return admit(f,true,true);});if(!engine->clumps)return false;
        auto life=std::make_shared<NativeRetailSsfObjectEngineLifetime>();
        if(!admit(f,true,true)||closing_)return fail(f,RetailSsfObjectStoreError::pending_cleanup,"0504 engine birth revoked before publication");
        engine_=std::move(engine);lifetime_=std::move(life);pending_failure_={};pending_cleanup_=false;return true;
    }catch(const std::bad_alloc&){return fail(f,RetailSsfObjectStoreError::allocation,"0504 native engine owner/lifetime allocation");}
    catch(...){return fail(f,RetailSsfObjectStoreError::native_exception,"0504 native engine construction");}
}
NativeRetailSsfObjects::Birth::Birth(std::shared_ptr<NativeRetailGameSession> session,std::shared_ptr<NativeRetailRendererCore> core,
    std::shared_ptr<NativeRetailSsfObjects> owner,bool atomic)noexcept:session_(std::move(session)),core_(std::move(core)),owner_(std::move(owner)),atomic_(atomic){}
NativeRetailSsfObjects::Birth::Birth(Birth&& other)noexcept:session_(std::move(other.session_)),core_(std::move(other.core_)),owner_(std::move(other.owner_)),
    atomic_(other.atomic_),armed_(std::exchange(other.armed_,false)),published_(other.published_){}
NativeRetailSsfObjects::Birth::~Birth(){if(armed_)owner_->busy_=false;}
std::optional<NativeRetailSsfObjects::Birth> NativeRetailSsfObjects::begin_birth(bool atomic,RetailSsfObjectStoreFailure& f)noexcept{
    f={};if(!admit(f))return {};
    const auto session=session_.lock();const auto core=core_.lock();const auto self=weak_from_this().lock();
    if(!self||!session||!core){fail(f,RetailSsfObjectStoreError::owner,"0504 actual object birth lifetime required");return {};}
    if(core->busy_) {fail(f,RetailSsfObjectStoreError::reentrant,"0504 object birth is forbidden during active Core construction/teardown");return {};}
    if(closing_||pending_cleanup_){fail(f,RetailSsfObjectStoreError::pending_cleanup,"0504 prior object cleanup remains pending");return {};}
    busy_=true;
    try{
        if(atomic)engine_->atomics->rows.reserve(engine_->atomics->rows.size()+1);
        else engine_->clumps->rows.reserve(engine_->clumps->rows.size()+1);
        if(admit(f,true)&&!closing_)return Birth(session,core,self,atomic);
        if(f.kind==RetailSsfObjectStoreError::none)fail(f,RetailSsfObjectStoreError::pending_cleanup,"0504 object birth was revoked during allocation");
    }catch(const std::bad_alloc&){fail(f,RetailSsfObjectStoreError::allocation,"0504 native object ownership capacity");}
    catch(...){fail(f,RetailSsfObjectStoreError::native_exception,"0504 native object ownership preparation");}
    busy_=false;return {};
}
bool NativeRetailSsfObjects::Birth::publish(const std::shared_ptr<NativeRetailSsfAtomic>& value,RetailSsfObjectStoreFailure& f)noexcept{
    if(!armed_||published_||!atomic_||!value||!owner_->admit(f,true)||owner_->closing_)return fail(f,RetailSsfObjectStoreError::pending_cleanup,"0504 Atomic birth cannot publish a revoked/duplicate lifetime");
    owner_->engine_->atomics->rows.push_back(value);value->object_store_=owner_;value->engine_lifetime_=owner_->lifetime_;value->registered_=true;published_=true;return true;
}
bool NativeRetailSsfObjects::Birth::publish(const std::shared_ptr<NativeRetailSsfClump>& value,RetailSsfObjectStoreFailure& f)noexcept{
    if(!armed_||published_||atomic_||!value||!owner_->admit(f,true)||owner_->closing_)return fail(f,RetailSsfObjectStoreError::pending_cleanup,"0504 Clump birth cannot publish a revoked/duplicate lifetime");
    owner_->engine_->clumps->rows.push_back(value);value->object_store_=owner_;value->engine_lifetime_=owner_->lifetime_;value->registered_=true;published_=true;return true;
}
bool NativeRetailSsfObjects::allow_retire(RetailSsfObjectStoreFailure& f)const noexcept{
    if(thread_!=std::this_thread::get_id())return fail(f,RetailSsfObjectStoreError::wrong_thread,"0504 object retirement requires owner thread");
    if(busy_&&!closing_)return fail(f,RetailSsfObjectStoreError::reentrant,"0504 object retirement waits for active native publication");return true;
}
void NativeRetailSsfObjects::forget(NativeRetailSsfAtomic* value)noexcept{
    if(engine_)std::erase_if(engine_->atomics->rows,[&](const auto& row){return row.get()==value;});
}
void NativeRetailSsfObjects::forget(NativeRetailSsfClump* value)noexcept{
    if(engine_)std::erase_if(engine_->clumps->rows,[&](const auto& row){return row.get()==value;});
}
bool NativeRetailSsfObjects::destroy_engine(RetailSsfObjectStoreFailure& f)noexcept{
    f={};if(thread_!=std::this_thread::get_id())return fail(f,RetailSsfObjectStoreError::wrong_thread,"0504 engine cleanup requires owner thread");
    const auto session=session_.lock();const auto core=core_.lock();
    closing_=true;lifetime_.reset();
    if(busy_){pending_cleanup_=true;pending_failure_.kind=RetailSsfObjectError::reentrant;pending_failure_.operation="0504 cleanup waits for active native object birth";f.cleanup=pending_failure_;return fail(f,RetailSsfObjectStoreError::pending_cleanup,pending_failure_.operation);}
    if(!engine_){closing_=false;pending_cleanup_=false;pending_failure_={};return true;}
    busy_=true;struct Reset{bool& flag;~Reset(){flag=false;}}reset{busy_};
    while(!engine_->clumps->rows.empty()){
        const auto object=engine_->clumps->rows.back();
        if(!object->retire(pending_failure_)){pending_cleanup_=true;f.cleanup=pending_failure_;return fail(f,RetailSsfObjectStoreError::pending_cleanup,pending_failure_.operation);}
    }
    while(!engine_->atomics->rows.empty()){
        const auto object=engine_->atomics->rows.back();
        if(!object->retire(pending_failure_)){pending_cleanup_=true;f.cleanup=pending_failure_;return fail(f,RetailSsfObjectStoreError::pending_cleanup,pending_failure_.operation);}
    }
    //1C9670 frees the Atomic arena before the Clump arena, after both live
    // object enumerations have completed. Do not rely on C++ member order.
    engine_->atomics.reset();engine_->clumps.reset();engine_.reset();closing_=false;pending_cleanup_=false;pending_failure_={};return true;
}
bool NativeRetailSsfObjects::retire(RetailSsfObjectStoreFailure& f)noexcept{active_=false;return destroy_engine(f);}
std::optional<RetailSsfObjectStoreObservation> NativeRetailSsfObjects::observe(RetailSsfObjectStoreFailure& f)const noexcept{
    f={};if(thread_!=std::this_thread::get_id()){fail(f,RetailSsfObjectStoreError::wrong_thread,"0504 native object observation thread");return {};}
    if(!active_&&!pending_cleanup_){fail(f,RetailSsfObjectStoreError::retired,"0504 metadata owner retired");return {};}
    const auto session=session_.lock();const auto core=core_.lock();RetailGameSessionFailure sf;
    // Diagnostic pending-cleanup observation is not game admission. The public
    // Core getter correctly refuses pending effects; inspect only our actual
    // private identity here, after true Session/thread validation.
    if(!session||!core||session->renderer_core(sf)!=core||core->ssf_objects_.get()!=this){fail(f,RetailSsfObjectStoreError::owner,"0504 observation requires actual Session/Core metadata");return {};}
    if(busy_){fail(f,RetailSsfObjectStoreError::reentrant,"0504 observation waits for active native publication");return {};}
    return RetailSsfObjectStoreObservation{bool(engine_),closing_,pending_cleanup_,engine_?engine_->atomics->rows.size():0,engine_?engine_->clumps->rows.size():0,pending_failure_};
}
} // namespace mka::retail
