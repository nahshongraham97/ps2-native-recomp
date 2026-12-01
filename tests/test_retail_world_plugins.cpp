// D-only draft. Expectations refer to the sealed original registration tables.
#include "mka/retail_world_plugins.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_memory_owners.hpp"
#include "mka/retail_render_definitions.hpp"
#include <algorithm>
#include <array>
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <stdexcept>
#include <thread>
#include <utility>
using namespace mka::retail;
namespace {
thread_local int cut=-1;thread_local void(*observer)(){};
unsigned allocations{},checks{},failure_paths{};
std::atomic<std::ptrdiff_t> host_live{};
void check(bool good,const char* why){++checks;if(!good)throw std::runtime_error(why);}
}
void* operator new(std::size_t n){
 ++allocations;if(cut==0){cut=-1;throw std::bad_alloc();}if(cut>0)--cut;
 auto* p=std::malloc(n?n:1);if(!p)throw std::bad_alloc();++host_live;
 if(const auto call=std::exchange(observer,nullptr))call();return p;
}
void operator delete(void* p)noexcept{if(p){--host_live;std::free(p);}}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
namespace {
struct Fixture{
 std::shared_ptr<NativeRetailGameSession> session;
 std::unique_ptr<NativeRetailMemoryOwners> memory;
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator;
 std::shared_ptr<NativeRetailRendererCore> core;
 explicit Fixture(const std::filesystem::path& path){
  RetailGameSessionFailure sf;session=NativeRetailGameSession::create(sf);check(bool(session),"Session birth");
  RetailMemoryOwnerFailure mf;memory=NativeRetailMemoryOwners::create(mf);check(bool(memory),"actual memory owners");
  RetailRendererAllocatorFailure af;allocator=NativeRetailRendererAllocatorService::create(*memory,af);check(bool(allocator),"actual Permanent allocator");
  mka::content::ContentVolumeFailure vf;auto volume=mka::content::NativeContentVolume::open(path,vf);check(bool(volume),"retained read-only volume");
  RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(session,allocator,*volume,cf);check(bool(core),"Session-owned Core");
  const auto init=core->initialize_core(cf);check(init&&*init,"actual Core registration prefix");
 }
 std::size_t live(){RetailMemoryOwnerFailure mf;auto s=memory->observe(RetailMemoryRole::permanent,mf);check(bool(s),"Permanent observation");return s->heap.actual_live_allocations;}
 std::size_t rows(){RetailRendererCoreFailure f;auto r=core->registered(f);check(bool(r),"Core metadata observation");return r->size();}
};
// Independent expectations from original1CDBE0 and1CF020/1C9810/1D6560.
constexpr std::array<RetailRendererPluginSpec,9> expected_core{{
 {0x501,4},{0x502,48},{0x503,4},{0x504,8},{0x505,4},{0x50a,0},{0x507,12},{0x50b,0},{0x509,12}}};
void verify(Fixture& f){
 RetailRendererCoreFailure cf;auto owner=f.core->world_plugins(cf);check(bool(owner),"actual Core owns World definitions");
 RetailWorldPluginFailure wf;auto s=owner->observe(wf);check(bool(s),"World definition snapshot");
 check(s->core_profiles.size()==9&&s->object_profiles.size()==17,"nine Core and seventeen object profiles");
 check(std::equal(expected_core.begin(),expected_core.end(),s->core_profiles.begin()),"source Core registration order and payload metadata");
 check(s->source_registration_operations==35&&s->source_no_effect_stream_setters==4,"full source operation denominator includes proved no-effect setters");
 using K=RetailWorldObjectKind;using L=RetailWorldObjectLifecycle;using S=RetailWorldObjectStream;
// Insert inside verify(), after its K/L/S aliases. Derived from EXPECTED_SOURCE_PROFILES03.json.
constexpr std::array<RetailWorldObjectPluginSpec,17> expected_objects{{
 {K::camera,0x509,28,L::camera_world,S::none,false},
 {K::atomic,0x509,8,L::atomic_world,S::none,false},
 {K::clump,0x509,8,L::clump_world,S::none,false},
 {K::light,0x509,8,L::light_world,S::none,false},
 {K::geometry,0x50e,0,L::none,S::geometry_mesh,false},
 {K::world_leaf_sector,0x50e,0,L::none,S::none,false},
 {K::geometry,0x510,0,L::none,S::geometry_native,false},
 {K::world_leaf_sector,0x510,0,L::none,S::none,false},
 {K::atomic,0x1f,0,L::none,S::atomic_pipeline,false},
 {K::world,0x1f,0,L::none,S::none,false},
 {K::world_leaf_sector,0x1f,0,L::none,S::none,false},
 {K::material,0x1f,0,L::none,S::material_pipeline,false},
 {K::camera,0x10,12,L::clump_membership,S::none,false},
 {K::light,0x10,12,L::clump_membership,S::none,false},
 {K::geometry,0x50f,4,L::geometry_cache,S::none,false},
 {K::atomic,0x50f,4,L::atomic_cache,S::none,true},
 {K::world_leaf_sector,0x50f,4,L::sector_cache,S::none,false},
}};
check(s->object_profiles.size()==expected_objects.size()&&std::equal(expected_objects.begin(),expected_objects.end(),s->object_profiles.begin()),
      "all seventeen source object rows preserve class/order/ID/size/lifecycle/stream/always");
// Drop frame509==0: the old variable was never modified and was vacuous.
// Keep existing role-specific assertions as additional diagnostics.

 unsigned camera509{},streams{},post{},membership{},cache{};
 for(const auto& row:s->object_profiles){
  if(row.object==K::camera&&row.id==0x509){++camera509;check(row.source_payload_bytes==28&&row.lifecycle==L::camera_world,"509 belongs to Camera and carries world hooks");}
  if(row.stream!=S::none)++streams;
  if(row.post_stream_always){++post;check(row.object==K::atomic&&row.id==0x50f,"always-post-stream Atomic50F identity");}
  if(row.lifecycle==L::clump_membership){++membership;check(row.id==0x10&&row.source_payload_bytes==12&&(row.object==K::camera||row.object==K::light),"ID10 is Clump membership");}
  if(row.id==0x50f){++cache;check(row.source_payload_bytes==4,"50F typed cache metadata");}
 }
 check(camera509==1&&streams==4&&post==1&&membership==2&&cache==3,"independent source object-role totals");
 check(!owner->require_birth(K::camera,wf)&&wf.kind==RetailWorldPluginError::unbound_effect,"Camera birth cannot skip source509 hooks");
 check(!owner->require_birth(K::geometry,wf)&&wf.kind==RetailWorldPluginError::unbound_effect,"Geometry birth cannot skip source50F cache");
 check(!owner->require_stream(K::geometry,0x50e,wf)&&wf.kind==RetailWorldPluginError::unbound_effect,"real Geometry stream reader remains required");
 check(!owner->require_stream(K::world_leaf_sector,0x50e,wf)&&wf.kind==RetailWorldPluginError::unbound_effect,"no-effect setter is not a payload consumer");
 check(!owner->require_birth(static_cast<K>(999),wf)&&wf.kind==RetailWorldPluginError::unknown_object,"unknown object fails by name");
// Exercise this AFTER no per-chunk50F call: the sourceALWAYScallback still runs.
check(!owner->require_post_stream(K::atomic,wf)&&wf.kind==RetailWorldPluginError::unbound_effect,
      "Atomic stream completion requires50F even when no50Fchunk was present");
check(owner->require_post_stream(K::geometry,wf),"no registered World-catalog ALWAYS callback for Geometry");
check(!owner->require_post_stream(static_cast<K>(999),wf)&&wf.kind==RetailWorldPluginError::unknown_object,
      "unknown post-stream class fails by name");

 check(!f.core->native_plugins_constructed()&&!f.core->diagnostic_services_constructed(),"registration cannot claim EngineStart");
 check(f.rows()==23,"fourteen base plus nine World Core registrations");
 auto same=f.core->world_plugins(cf);check(f.core->initialize_world_plugins(cf)&&f.core->world_plugins(cf)==same,"repeat setup retains immutable actual owner");
}
Fixture* active{};bool nested_refused{},session_kept{};std::weak_ptr<NativeRetailGameSession> weak;
void nested(){RetailRendererCoreFailure f;nested_refused=!active->core->initialize_world_plugins(f)&&f.kind==RetailRendererCoreError::reentrant;}
void release(){active->session.reset();session_kept=!weak.expired();}
}
int main(int argc,char** argv)try{
 check(argc==2,"native content root required");std::puts("NATIVE_WORLD_PLUGIN_REGISTRATION_READY");const std::filesystem::path root=argv[1];
 unsigned attempts{};
// Add #include "mka/retail_render_definitions.hpp". Actual131 owner + source5 inputs;
// field/order assertions for the5 definitions stay in existing definitionsclient.
{
 Fixture f(root);RetailRendererCoreFailure cf;
 auto definitions=f.core->initialize_game_render_definitions(cf);
 check(bool(definitions),"actual131 owner precedes World-catalog setup");
 using DK=RetailRenderDefinitionKind;using DT=RetailRenderDefinitionTemplate;
 constexpr RetailPendingRenderDefinition source_inputs[]{
  {2,0,DK::source_kind_two,DT::startup_a},
  {0x10026,0,DK::source_kind_one,DT::startup_b},
  {0x10006,0,DK::source_kind_one,DT::startup_c},
  {0x1001,0,DK::source_kind_one,DT::startup_d},
  {1,0,DK::source_kind_one,DT::startup_d}};
 RetailRenderDefinitionsFailure df;bool input_ready=true;
 for(const auto& value:source_inputs)input_ready=definitions->append(value,df)&&input_ready;
 check(input_ready,"actual pending-definition owner accepts sourcecaller inputs");
 check(f.core->initialize_world_plugins(cf)&&f.rows()==24,
       "actual131 context composes14base plus131 plus9WorldCore rows");
 check(f.core->game_render_definitions(cf)==definitions,
       "World-catalog setup preserves actual pending-definition owner identity");
 check(!f.core->native_plugins_constructed(),"24metadata rows do not claimEngineStart");
}

 {Fixture f(root);check(f.rows()==14,"base metadata denominator");const auto before=allocations;RetailRendererCoreFailure cf;check(f.core->initialize_world_plugins(cf),"World registration success");attempts=allocations-before;verify(f);}
 check(attempts>0&&attempts<128,"measured bounded registration allocation denominator");
 for(unsigned i=0;i<attempts;++i){
  Fixture f(root);const auto heap=f.live();const auto host=host_live.load();RetailRendererCoreFailure cf;
  cut=static_cast<int>(i);const auto ok=f.core->initialize_world_plugins(cf);cut=-1;
  check(!ok,"each allocation refusal prevents World publication");++failure_paths;
  check(host_live.load()==host&&f.live()==heap,"allocation failure retires all staged native owners");
  check(f.rows()==14&&!f.core->world_plugins(cf),"allocation refusal preserves exact prior registry");
  check(f.core->initialize_world_plugins(cf),"allocation failure permits ordinary retry");verify(f);
 }
 {Fixture f(root);active=&f;observer=nested;RetailRendererCoreFailure cf;check(f.core->initialize_world_plugins(cf)&&nested_refused,"allocation reentry cannot duplicate World registration");active=nullptr;verify(f);}
 {Fixture f(root);active=&f;weak=f.session;observer=release;RetailRendererCoreFailure cf;check(f.core->initialize_world_plugins(cf)&&session_kept,"World registration retains actual Session through publication");active=nullptr;check(weak.expired(),"World registration releases Session lease");check(!f.core->world_plugins(cf)&&cf.kind==RetailRendererCoreError::owner,"later access refuses expired Session");}
 {Fixture f(root);bool refused{};std::thread other([&]{RetailRendererCoreFailure cf;refused=!f.core->initialize_world_plugins(cf)&&cf.kind==RetailRendererCoreError::wrong_thread;});other.join();check(refused,"foreign-thread World registration refusal");}
 {Fixture f(root);RetailRendererCoreFailure cf;check(f.core->construct_diagnostic_services(cf),"actual standalone diagnostic profile control");check(!f.core->initialize_world_plugins(cf)&&cf.kind==RetailRendererCoreError::registration_closed,"diagnostic profile cannot adopt source World definitions");}
 {Fixture f(root);RetailRendererCoreFailure cf;check(f.core->initialize_world_plugins(cf),"actual source World profile control");check(!f.core->construct_diagnostic_services(cf)&&cf.kind==RetailRendererCoreError::registration_closed,"source World definitions cannot enter diagnostic construction");}
 std::printf("PASS_NATIVE_WORLD_PLUGIN_REGISTRATION checks=%u allocation_positions=%u rollback_paths=%u\n",checks,attempts,failure_paths);return 0;
}catch(const std::exception& e){observer=nullptr;cut=-1;std::fprintf(stderr,"FAIL native World plugins: %s\n",e.what());return 1;}
