#include "mka/retail_world_object_services.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_memory_owners.hpp"
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <stdexcept>
#include <thread>
#include <type_traits>
#include <utility>
using namespace mka::retail;
namespace {
unsigned checks{},allocation_failures{};
thread_local int fail_after=-1;
thread_local void(*allocation_probe)(){};
void check(bool value,const char* why){++checks;if(!value)throw std::runtime_error(why);}
}
void* operator new(std::size_t n){
 if(fail_after==0){fail_after=-1;throw std::bad_alloc();}if(fail_after>0)--fail_after;
 auto* p=std::malloc(n?n:1);if(!p)throw std::bad_alloc();
 if(auto probe=std::exchange(allocation_probe,nullptr))probe();
 return p;
}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
template<class T>concept PubliclyMintsWorldBirth=requires(T& owner,RetailWorldObjectServiceFailure& failure){
 owner.birth_context(failure);
};
static_assert(!PubliclyMintsWorldBirth<NativeRetailWorldObjectServices>);
static_assert(!std::is_default_constructible_v<NativeRetailWorldObjectBirthContext>);
namespace {
constexpr RetailRendererPluginCallbacks actual509{
 renderer_required::construct_world_plugin_0509,renderer_required::destroy_world_plugin_0509};
struct Fixture {
 std::shared_ptr<NativeRetailGameSession> session;
 std::unique_ptr<NativeRetailMemoryOwners> memory;
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator;
 std::shared_ptr<NativeRetailRendererCore> core;
 std::size_t permanent_before_core{};
 explicit Fixture(const std::filesystem::path& root,bool registered=true){
  RetailGameSessionFailure sf;session=NativeRetailGameSession::create(sf);check(bool(session),"0509 actual Session birth");
  RetailMemoryOwnerFailure mf;memory=NativeRetailMemoryOwners::create(mf);check(bool(memory),"0509 actual native memory owners");
  RetailRendererAllocatorFailure af;allocator=NativeRetailRendererAllocatorService::create(*memory,af);check(bool(allocator),"0509 actual Permanent allocation service");
  permanent_before_core=live();
  mka::content::ContentVolumeFailure vf;auto volume=mka::content::NativeContentVolume::open(root,vf);check(bool(volume),"0509 actual read-only original volume");
  RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(session,allocator,*volume,cf);check(bool(core),"0509 actual canonical Session Core");
  // Actual source callback in a bare component registry. No successfulother
  // factory stubs, completeWorld initialization or EngineStart claim.
  if(registered)check(bool(core->register_factory({0x509,12},actual509,cf)),"0509 actual source registration");
 }
 std::size_t live(){
  RetailMemoryOwnerFailure f;auto state=memory->observe(RetailMemoryRole::permanent,f);
  check(bool(state),"0509 actual native heap observation");return state->heap.actual_live_allocations;
 }
 std::shared_ptr<NativeRetailWorldObjectServices> start(){
  RetailRendererCoreFailure f;check(core->construct_registered(f),"0509 actual Core callback constructs both arenas");
  auto owner=core->world_object_services(f);check(bool(owner),"0509 actual Core owns published service");return owner;
 }
};
void check_live(const std::shared_ptr<NativeRetailWorldObjectServices>& owner,const char* why){
 RetailWorldObjectServiceFailure f;auto s=owner->observe(f);
 check(s&&s->engine_constructed&&s->source_live_count==1&&s->camera_sync_serial==1&&
  !s->has_current_world&&s->clump_context==RetailWorldClumpCapturedContext::source_null&&
  s->atomic_sector_ties==0&&s->light_sector_ties==0,why);
}
void metadata_and_lifetime(const std::filesystem::path& root){
 {
  Fixture x(root,false);RetailRendererCoreFailure f;
  std::puts("NATIVE_WORLD_OBJECT_SERVICES_READY");
  auto optional=x.core->world_object_services_if_registered(f);
  check(optional&&!*optional,"actual absent0509 registration yields engaged-null service capability");
  check(!x.core->world_object_services(f)&&f.kind!=RetailRendererCoreError::none,"ordinary0509 getter refuses actual missing service by name");
 }
 {
  Fixture x(root);RetailRendererCoreFailure f;
  auto optional=x.core->world_object_services_if_registered(f);
  check(!optional&&f.kind!=RetailRendererCoreError::none,"registered but unconstructed0509 must not masquerade as native absence");
  check(!x.core->world_object_services(f)&&f.kind!=RetailRendererCoreError::none,"0509 metadata alone does not manufacture constructor-born service");
  const auto baseline=x.live();auto owner=x.start();
  check_live(owner,"1CDD50 source serial1/count1/nullcontext/emptyties after real arenas");
  check(x.live()==baseline+2,"0509 constructor physically owns two actual native heap arena objects");
  RetailRendererCoreFailure cf;
  auto repeated=x.core->construct_registered(cf);
  check(!repeated&&cf.kind==RetailRendererCoreError::reentrant,"0509 duplicate engine construction refuses rather than leaking or incrementing");
  check_live(owner,"refused duplicate preserves real0509 state");
  check(x.core->destroy_constructed(cf),"1CDE40 actual Core callback closes engine");
  check(x.live()==baseline,"0509 close physically releases both actual native arenas");
  auto same=x.core->world_object_services(cf);check(same==owner,"0509 metadata owner persists across engineclose");
  RetailWorldObjectServiceFailure wf;auto closed=owner->observe(wf);
  check(closed&&!closed->engine_constructed&&closed->source_live_count==0&&closed->camera_sync_serial==1&&
   !closed->has_current_world&&!closed->clump_context&&closed->atomic_sector_ties==0&&closed->light_sector_ties==0,
   "1CDE40 count0 preserves source serial/cache and marks engine context unborn");
  auto known=x.core->world_object_services_if_registered(cf);
  check(known&&*known==owner,"closed but registered0509 service remains actual metadata owner");
  check(x.core->destroy_constructed(cf)&&x.live()==baseline,"native repeated close does not decrement source count twice");
  check(x.core->construct_registered(cf),"0509 actual engine reopen");
  check(x.core->world_object_services(cf)==owner,"0509 reopen reuses same actual Core metadata owner");
  check_live(owner,"0509 actual reopen resets serial1 and establishes one engine lifetime");
  check(x.live()==baseline+2,"0509 reopen owns exactly two fresh typed arena allocations");
  bool refused{};RetailWorldObjectServiceFailure foreign;
  std::thread worker([&]{refused=!owner->observe(foreign)&&foreign.kind==RetailWorldObjectServiceError::wrong_thread;});
  worker.join();
  check(refused,"0509 foreign thread refuses before mutable engine fields");
  check_live(owner,"0509 owner-thread state survives foreign thread refusal unchanged");
  check(x.core->destroy_constructed(cf)&&x.live()==baseline,"0509 reopened engine cleanup");
 }
}
void allocation_prefixes(const std::filesystem::path& root){
 bool success{};
 for(int cut=0;cut<96;++cut){
  Fixture x(root);const auto before=x.live();RetailRendererCoreFailure f;
  fail_after=cut;const bool built=x.core->construct_registered(f);fail_after=-1;
  if(built){
   success=true;auto owner=x.core->world_object_services(f);check(bool(owner),"successful prefix retains actual0509 owner");
   check_live(owner,"allocation prefix reaches actual0509 success");
   check(x.core->destroy_constructed(f)&&x.live()==before,"successful prefix cleanup releases exact arenas");
   break;
  }
  ++allocation_failures;
  check(f.kind!=RetailRendererCoreError::none&&f.operation&&*f.operation,"0509 failed allocation reports named native failure");
  check(x.live()==before,"0509 failed allocation releases any staged first/second arena");
  RetailRendererCoreFailure get_failure;auto owner=x.core->world_object_services(get_failure);
  if(owner){
   RetailWorldObjectServiceFailure wf;const auto s=owner->observe(wf);
   check(s&&!s->engine_constructed&&s->source_live_count==0&&s->camera_sync_serial==0&&
    !s->has_current_world&&!s->clump_context&&s->atomic_sector_ties==0&&s->light_sector_ties==0,
    "failed0509 construction preserves lazy metadata birth without publishing engine fields");
  }else check(get_failure.kind!=RetailRendererCoreError::none,"failed lazy metadata publication remains named absent/unconstructed");
  check(x.core->destroy_constructed(get_failure)&&x.live()==before,"failed0509 cleanup is physical/idempotent");
 }
 check(success&&allocation_failures>0,"all0509 allocation failure prefixes reach real successful construction");
}
std::shared_ptr<NativeRetailRendererCore> probe_core;
bool nested_registration_refused{},nested_construction_refused{},nested_destruction_refused{};
bool source_constructor_probe_seen{},nested_source_constructor_refused{},partial_service_observation_refused{};
bool forbidden_constructor(NativeRetailRendererCore&,RetailRendererCoreFailure&){throw std::logic_error("test-only forbidden nested constructor must never run");}
void forbidden_destructor(NativeRetailRendererCore&)noexcept{std::abort();}
void try_nested_core_mutations(){
 RetailRendererCoreFailure f;
 nested_registration_refused=!probe_core->register_factory({0xf00d,0},{forbidden_constructor,forbidden_destructor},f)&&f.kind==RetailRendererCoreError::reentrant;
 nested_construction_refused=!probe_core->construct_registered(f)&&f.kind==RetailRendererCoreError::reentrant;
 nested_destruction_refused=!probe_core->destroy_constructed(f)&&f.kind==RetailRendererCoreError::reentrant;
 auto owner=probe_core->world_object_services(f);
 if(!owner){allocation_probe=try_nested_core_mutations;return;}
 source_constructor_probe_seen=true;
 nested_source_constructor_refused=!renderer_required::construct_world_plugin_0509(*probe_core,f)&&f.kind==RetailRendererCoreError::reentrant;
 RetailWorldObjectServiceFailure wf;
 partial_service_observation_refused=!owner->observe(wf)&&wf.kind==RetailWorldObjectServiceError::reentrant;
}
void allocation_reentry(const std::filesystem::path& root){
 Fixture x(root);probe_core=x.core;
 nested_registration_refused=nested_construction_refused=nested_destruction_refused=false;
 source_constructor_probe_seen=nested_source_constructor_refused=partial_service_observation_refused=false;
 allocation_probe=try_nested_core_mutations;
 auto owner=x.start();allocation_probe=nullptr;probe_core.reset();
 check(nested_registration_refused&&nested_construction_refused&&nested_destruction_refused,
  "0509 allocation cannot reenter Core registration/construction/destruction or publish duplicate resources");
 check(source_constructor_probe_seen&&nested_source_constructor_refused&&partial_service_observation_refused,
  "actual0509 constructor callout rejects nested source constructor and partial metadata observation");
 check_live(owner,"0509 actual source state remains valid after rejected reentry");
 RetailRendererCoreFailure f;const auto live=x.live();
 check(x.core->destroy_constructed(f)&&x.live()+2==live,"0509 rejected reentry leaves two owned arenas for real cleanup");
}
Fixture* release_fixture{};
std::weak_ptr<NativeRetailGameSession> releasing_session;
bool actual_session_retained_during_callout{};
void release_external_session_and_core(){
 release_fixture->session.reset();release_fixture->core.reset();
 actual_session_retained_during_callout=!releasing_session.expired();
}
void session_retention(const std::filesystem::path& root){
 Fixture x(root);const auto baseline=x.live();auto owner=x.start();RetailRendererCoreFailure f;
 check(x.permanent_before_core==0&&baseline==x.permanent_before_core+3,
  "exclusive0509 fixture distinguishes pre-Core heap from Core/error-state/registration allocations");
 check(x.core->destroy_constructed(f)&&x.live()==baseline,"0509 retention fixture starts from real closed engine");
 auto core=x.core;release_fixture=&x;releasing_session=x.session;actual_session_retained_during_callout=false;
 allocation_probe=release_external_session_and_core;
 const bool opened=core->construct_registered(f);allocation_probe=nullptr;release_fixture=nullptr;
 check(opened&&actual_session_retained_during_callout,"0509 actual Session and canonical Core retained through fallible source construction");
 check(releasing_session.expired(),"0509 scoped construction lease releases the final Session afterward");
 RetailWorldObjectServiceFailure wf;
 check(!owner->observe(wf)&&(wf.kind==RetailWorldObjectServiceError::owner||wf.kind==RetailWorldObjectServiceError::retired),
  "retained0509 metadata cannot make expired Session resources usable");
 core.reset();
 check(x.live()==x.permanent_before_core,
  "0509 Core destruction releases arenas and metadata to pre-Core heap while weak service observer remains");
 check(!owner->observe(wf)&&wf.kind==RetailWorldObjectServiceError::retired,"actual Core destruction retires external0509 service observers");
}
}
int main(int argc,char** argv)try{
 if(argc!=2)throw std::runtime_error("usage: test_native_retail_world_object_services <original-content-root>");
 const std::filesystem::path root=argv[1];
 metadata_and_lifetime(root);allocation_prefixes(root);allocation_reentry(root);session_retention(root);
 std::printf("PASS_NATIVE_WORLD_OBJECT_SERVICES checks=%u allocation_prefixes=%u; actual0509 constructor/arenas/lifetime; SSF private birth, Camera base/BSP/wholeWorld remain separate\n",checks,allocation_failures);
 return 0;
}catch(const std::exception& e){
 fail_after=-1;allocation_probe=nullptr;probe_core.reset();release_fixture=nullptr;
 std::fprintf(stderr,"FAIL native0509 service: %s\n",e.what());return 1;
}

