#include "mka/retail_renderer_core.hpp"
#include "mka/retail_renderer_notifications.hpp"
#include "mka/retail_renderer_transforms.hpp"
#include "mka/retail_renderer_matrix.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "native_retail_startup.hpp"
#include "../runtime/src/native/retail_main_control.hpp"
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <stdexcept>
#include <thread>
#include <type_traits>
extern "C" int SDL_InitSubSystem(unsigned){std::abort();}
namespace {thread_local bool fail_new=false;thread_local unsigned new_attempts=0;}
void* operator new(std::size_t n){++new_attempts;if(fail_new)throw std::bad_alloc();if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void operator delete(void* p)noexcept{std::free(p);}void operator delete(void* p,std::size_t)noexcept{std::free(p);}
using namespace mka::retail;
namespace {
void check(bool ok,const char* text){if(!ok)throw std::runtime_error(text);}
void lifetime_probe(NativeRetailRendererCore&);int lifetime_action{};NativeRetailMainState* lifetime_main{};
unsigned event_count{};
NativeRetailMainState* callback_transfer_main{};bool callback_native_exception{};
int events[256]{};unsigned failed_plugin{};bool allow_plugin_fixtures{},recursive_refused{};
void event(int value)noexcept{if(event_count>=256)std::abort();events[event_count++]=value;}
bool fixture_construct(unsigned id,NativeRetailRendererCore& core,RetailRendererCoreFailure& f){
 if(!allow_plugin_fixtures)std::abort();event(static_cast<int>(id));
 if(id==0xf003){RetailRendererCoreFailure nested;auto r=core.register_factory({123,0},{construct_native_renderer_error,destroy_native_renderer_error},nested);recursive_refused=!r&&nested.kind==RetailRendererCoreError::reentrant;}
 if(id==0xf003&&callback_transfer_main)reenter_native_retail_main(*callback_transfer_main,23);
 if(id==0xf003&&callback_native_exception)throw std::runtime_error("test-only native constructor exception");
 return id!=failed_plugin;
}
void fixture_destroy(unsigned id)noexcept{if(!allow_plugin_fixtures)std::abort();event(-static_cast<int>(id));}
struct Fixture {
 NativeRetailStartupState startup; mka::input::ControllerInput samples; NativeRetailMainState main;
 RetailRendererCoreFailure f;RetailRendererAllocatorFailure af;StartupFailure sf;
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator;
 explicit Fixture(const std::filesystem::path& path):startup(open(path),{}),main(startup,samples){
  check(initialize_native_retail_game_session(startup,sf),"actual Session");check(initialize_retail_memory_owners(startup,sf),"actual memory owners");
  allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);check(bool(allocator),"actual Permanent allocator");
 }
 static mka::content::NativeContentVolume open(const std::filesystem::path& p){mka::content::ContentVolumeFailure f;auto v=mka::content::NativeContentVolume::open(p,f);check(bool(v),"actual content root");return std::move(*v);}
 std::shared_ptr<NativeRetailRendererCore> core(){auto c=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,f);check(bool(c),f.operation);return c;}
};
NativeRetailStartupState* released_startup{};
std::shared_ptr<NativeRetailRendererCore>* released_core{};
std::weak_ptr<NativeRetailGameSession> probe_session;
bool observed_session_live{},observed_registry_live{};unsigned lifetime_destroyed{};
void lifetime_probe(NativeRetailRendererCore& core){
 if(!released_startup)return;
 released_startup->game_record_reset.reset();released_startup->game_session.reset();released_core->reset();
 observed_session_live=!probe_session.expired();RetailRendererCoreFailure f;observed_registry_live=bool(core.registered(f));
 released_startup=nullptr;
}
bool lifetime_plain_construct(NativeRetailRendererCore&,RetailRendererCoreFailure&){return true;}
bool lifetime_construct(NativeRetailRendererCore& core,RetailRendererCoreFailure&){
 lifetime_probe(core);if(lifetime_action==2)throw std::runtime_error("lifetime native exception fixture");
 if(lifetime_action==3)reenter_native_retail_main(*lifetime_main,41);return lifetime_action!=1;
}
void lifetime_destroy(NativeRetailRendererCore& core)noexcept{++lifetime_destroyed;lifetime_probe(core);}
}
namespace {unsigned default_calls[4]{};unsigned custom_calls{};
NativeRetailRendererTransforms* transform_probe{};NativeRetailRendererCore* transform_core{};NativeRetailMainState* transform_main{};
std::shared_ptr<NativeRetailRendererTransforms>* release_transform_owner{};
int transform_mode{};bool nested_transform_refused{};const void* observed_in{};const void* observed_out{};const void* observed_matrix{};
void custom_one(RetailRendererPoint3& out,const RetailRendererPoint3& in,const RetailRendererAffine& matrix){
 ++custom_calls;observed_in=&in;observed_out=&out;observed_matrix=&matrix;
 if(transform_mode==1){RetailRendererCoreFailure f;const bool setter=transform_probe->set_callbacks({},f);const bool setter_reentry=!setter&&f.kind==RetailRendererCoreError::reentrant;const bool nested=transform_probe->point(out,in,matrix,f);nested_transform_refused=setter_reentry&&!nested&&f.kind==RetailRendererCoreError::reentrant;}
 if(transform_mode==2)reenter_native_retail_main(*transform_main,31);
 if(transform_mode==3)throw std::runtime_error("explicit transform fixture native failure");
 if(transform_mode==4){if(release_transform_owner)release_transform_owner->reset();RetailRendererCoreFailure f;check(transform_core->destroy_constructed(f),"actual retirement inside typed callback");}
 out=in;
}
void custom_many(std::span<RetailRendererPoint3> out,std::span<const RetailRendererPoint3> in,const RetailRendererAffine& matrix){++custom_calls;observed_in=in.data();observed_out=out.data();observed_matrix=&matrix;for(std::size_t i=0;i<in.size();++i)out[i]=in[i];}
}

namespace {
// These locally named callbacks exercise only the bare registry protocol.
// Production0403..040B, arithmetic, object registration and startup symbols
// remain linked to their actual implementations.
bool protocol_first(NativeRetailRendererCore& c,RetailRendererCoreFailure& f){return fixture_construct(0xf003,c,f);}
void protocol_first_destroy(NativeRetailRendererCore&)noexcept{fixture_destroy(0xf003);}
bool protocol_second(NativeRetailRendererCore& c,RetailRendererCoreFailure& f){return fixture_construct(0xf004,c,f);}
void protocol_second_destroy(NativeRetailRendererCore&)noexcept{fixture_destroy(0xf004);}
void register_protocol(const std::shared_ptr<NativeRetailRendererCore>& c,RetailRendererCoreFailure& f){
 check(bool(c->register_factory({0x40f,8},{construct_native_renderer_error,destroy_native_renderer_error},f)),"bare registry actual040F");
 check(bool(c->register_factory({0x401,24},{renderer_required::construct_core_plugin_0401,renderer_required::destroy_core_plugin_0401},f)),"bare registry actual0401");
 check(bool(c->register_factory({0x40d,0},{renderer_required::construct_core_plugin_040d,renderer_required::destroy_core_plugin_040d},f)),"bare registry actual040D");
 check(bool(c->register_factory({0x402,24},{renderer_required::construct_core_plugin_0402,renderer_required::destroy_core_plugin_0402},f)),"bare registry actual0402");
 check(bool(c->register_factory({0xf003,0},{protocol_first,protocol_first_destroy},f)),"test-only first protocol callback");
 check(bool(c->register_factory({0xf004,0},{protocol_second,protocol_second_destroy},f)),"test-only second protocol callback");
}
void fixture_point(RetailRendererPoint3& o,const RetailRendererPoint3& i,const RetailRendererAffine& m){++default_calls[0];custom_one(o,i,m);}
void fixture_points(std::span<RetailRendererPoint3> o,std::span<const RetailRendererPoint3> i,const RetailRendererAffine& m){++default_calls[1];custom_many(o,i,m);}
void fixture_vector(RetailRendererPoint3& o,const RetailRendererPoint3& i,const RetailRendererAffine& m){++default_calls[2];custom_one(o,i,m);}
void fixture_vectors(std::span<RetailRendererPoint3> o,std::span<const RetailRendererPoint3> i,const RetailRendererAffine& m){++default_calls[3];custom_many(o,i,m);}
}
static_assert(!std::is_copy_constructible_v<NativeRetailRendererCore>);
static_assert(!std::is_move_constructible_v<NativeRetailRendererCore>);
static_assert(!std::is_default_constructible_v<NativeRetailRendererCore>);
static_assert(!std::is_copy_constructible_v<NativeRetailRendererTransforms>);
static_assert(!std::is_move_constructible_v<NativeRetailRendererTransforms>);
static_assert(!std::is_default_constructible_v<NativeRetailRendererTransforms>);

int main(int argc,char** argv)try{
 check(argc==2,"existing root for CPU-only components");const std::filesystem::path path(argv[1]);
 for(int phase:{0,2})for(bool emergency_retained:{false,true}){
  Fixture diagnostic(path);auto original=diagnostic.core();auto emergency=original;auto* raw=original.get();
  check(bool(raw->register_factory({0xf777,0},{lifetime_construct,lifetime_destroy},diagnostic.f)),"bare lifetime callback registration");
  if(phase==2)check(raw->construct_registered(diagnostic.f),"bare prefix before destroy");
  probe_session=diagnostic.startup.game_session;released_startup=&diagnostic.startup;released_core=&original;
  observed_session_live=observed_registry_live=false;const auto destroyed_before=lifetime_destroyed;
  if(!emergency_retained)emergency.reset();
  if(phase==0)check(raw->construct_registered(diagnostic.f),"bare construct completion");
  else check(raw->destroy_constructed(diagnostic.f),"bare destroy completion");
  check(observed_session_live&&observed_registry_live,"operation-long Session/registry observation");
  check(probe_session.expired(),"Session lease ends after operation");emergency.reset();
  check(lifetime_destroyed==destroyed_before+1,"one cleanup after last owner release");
 }
 // Failure/exception/real Main transfer use local callbacks in a bare registry.
 for(int action=1;action<=3;++action){
  Fixture detached(path);auto original=detached.core();auto* raw=original.get();
  check(bool(raw->register_factory({0xf776,0},{lifetime_plain_construct,lifetime_destroy},detached.f)),"prefix lifetime registration");
  check(bool(raw->register_factory({0xf777,0},{lifetime_construct,lifetime_destroy},detached.f)),"callout lifetime registration");
  probe_session=detached.startup.game_session;released_startup=&detached.startup;released_core=&original;
  observed_session_live=observed_registry_live=false;lifetime_action=action;lifetime_main=&detached.main;const auto destroyed_before=lifetime_destroyed;
  bool moved=false;try{check(!raw->construct_registered(detached.f),"constructor failure result");}
  catch(const detail::NativeMainReentry& e){moved=e.owner==&detached.main&&e.value==41;}
  check(observed_session_live&&observed_registry_live&&probe_session.expired(),"owner retained through failing callout then released");
  check(moved==(action==3),"actual Main transfer identity preserved");
  if(action==2)check(detached.f.kind==RetailRendererCoreError::after_effect_unknown,"ordinary exception remains distinct from transfer");
  if(action==3)check(detached.f.kind==RetailRendererCoreError::none,"Main transfer never poisons failure");
  check(lifetime_destroyed==destroyed_before+1,"successful prefix cleaned once on unwind");
  lifetime_action=0;lifetime_main=nullptr;
 }
 Fixture x(path);auto core=x.core();check(core==x.core(),"Session persists same core identity");check(core->allocator_identity()==x.allocator->owner_identity(),"existing actual Permanent heap");
 Fixture transforms_fixture(path);auto tcore=transforms_fixture.core();
 check(!tcore->transforms(transforms_fixture.f)&&*tcore->module_0401_count(transforms_fixture.f)==0,"actual BSS count and no transform module before constructor");
 check(bool(tcore->register_factory({0x401,24},{renderer_required::construct_core_plugin_0401,renderer_required::destroy_core_plugin_0401},transforms_fixture.f)),"actual0401 registration");
 fail_new=true;const bool denied=renderer_required::construct_core_plugin_0401(*tcore,transforms_fixture.f);fail_new=false;
 check(!denied&&transforms_fixture.f.kind==RetailRendererCoreError::allocator&&*tcore->module_0401_count(transforms_fixture.f)==0,"native typed owner allocation failure leaves no published module/count");
 check(tcore->construct_registered(transforms_fixture.f)&&*tcore->module_0401_count(transforms_fixture.f)==1,"actual0401 constructor installs persistent module and increments count");
 auto transforms=tcore->transforms(transforms_fixture.f);check(transforms&&transforms==tcore->transforms(transforms_fixture.f),"single authoritative retained module");
 RetailRendererAffine matrix{{1,0,0},{0,1,0},{0,0,1},{0,0,0}};RetailRendererPoint3 value{2,3,4},output{};
 check(transforms->point(output,value,matrix,transforms_fixture.f)&&output==value,"actual production point default on explicit identity");
 check(transforms->vector(output,value,matrix,transforms_fixture.f)&&output==value,"actual production vector default on explicit identity");
 check(transforms->set_callbacks({fixture_point,fixture_points,fixture_vector,fixture_vectors},transforms_fixture.f),"explicit local dispatch probes through public callback API");
 check(transforms->point(output,value,matrix,transforms_fixture.f)&&output==value&&default_calls[0]==1&&observed_out==&output&&observed_in==&value&&observed_matrix==&matrix,"selected local point callback retains exact native argument identity");
 check(transforms->point(value,value,matrix,transforms_fixture.f)&&observed_in==observed_out,"single destination aliases input without a copied adapter");
 check(transforms->vector(output,value,matrix,transforms_fixture.f)&&default_calls[2]==1,"independent selected vector callback");
 RetailRendererPoint3 batch[]{{1,2,3},{4,5,6},{7,8,9}};
 check(transforms->points(batch,batch,matrix,transforms_fixture.f)&&observed_in==observed_out&&default_calls[1]==1,"bulk exact alias forwarded");
 check(transforms->points(std::span(batch).subspan(1),std::span<const RetailRendererPoint3>(batch,2),matrix,transforms_fixture.f)&&observed_in==batch&&observed_out==batch+1&&batch[2]==batch[0],"overlap is passed directly to ordered fixture kernel without array staging");
 const auto bulk_before=default_calls[1];check(transforms->points({}, {},matrix,transforms_fixture.f)&&default_calls[1]==bulk_before+1,"source zero count still dispatches once");
 check(transforms->vectors(batch,batch,matrix,transforms_fixture.f)&&default_calls[3]==1,"independent selected vectors callback");
 check(!transforms->points({},batch,matrix,transforms_fixture.f)&&transforms_fixture.f.kind==RetailRendererCoreError::construction,"native extent failure before callback");
 const auto defaults_before=default_calls[0];check(transforms->set_callbacks({custom_one,nullptr,nullptr,custom_many},transforms_fixture.f)&&transforms->point(output,value,matrix,transforms_fixture.f)&&default_calls[0]==defaults_before,"nonnull selection replaces only requested function");
 check(transforms->vector(output,value,matrix,transforms_fixture.f)&&default_calls[2]==1&&output==value,"null selection independently restores actual vector default");
 check(transforms->set_callbacks({},transforms_fixture.f)&&transforms->point(output,value,matrix,transforms_fixture.f)&&default_calls[0]==defaults_before&&output==value,"all-null setter restores actual production defaults");
 for(unsigned mask=0;mask<16;++mask){
  const unsigned before[]{default_calls[0],default_calls[1],default_calls[2],default_calls[3]};
  check(transforms->set_callbacks({mask&1?fixture_point:nullptr,mask&2?fixture_points:nullptr,mask&4?fixture_vector:nullptr,mask&8?fixture_vectors:nullptr},transforms_fixture.f),"all16 independent native callback selections");
  check(transforms->point(output,value,matrix,transforms_fixture.f)&&transforms->points({}, {},matrix,transforms_fixture.f)&&transforms->vector(output,value,matrix,transforms_fixture.f)&&transforms->vectors({}, {},matrix,transforms_fixture.f),"all selected native slots invoked");
  for(unsigned slot=0;slot<4;++slot)check(default_calls[slot]==before[slot]+((mask&(1u<<slot))?1:0),"source per-slot null selects only its own exact default");
 }
 check(transforms->set_callbacks({custom_one,custom_many,custom_one,custom_many},transforms_fixture.f),"explicit local callback selection before native lifetime cases");
 transform_probe=transforms.get();transform_mode=1;check(transforms->point(output,value,matrix,transforms_fixture.f)&&nested_transform_refused,"setter and dispatch callback reentry refused without mutation");
 transform_mode=2;transform_main=&transforms_fixture.main;bool moved=false;try{transforms->point(output,value,matrix,transforms_fixture.f);}catch(const detail::NativeMainReentry& e){moved=e.owner==transform_main&&e.value==31;}transform_mode=0;
 check(moved&&transforms_fixture.f.kind==RetailRendererCoreError::none&&transforms->point(output,value,matrix,transforms_fixture.f),"actual Main transfer releases guard and leaves persistent transform usable");
 bool wrong_transform_thread=false;std::thread wrong_transform([&]{RetailRendererCoreFailure f;wrong_transform_thread=!transforms->set_callbacks({},f)&&f.kind==RetailRendererCoreError::wrong_thread;});wrong_transform.join();check(wrong_transform_thread,"actual transform owner thread admission");
 transform_core=tcore.get();transform_mode=4;check(!transforms->point(output,value,matrix,transforms_fixture.f)&&transforms_fixture.f.kind==RetailRendererCoreError::owner&&*tcore->module_0401_count(transforms_fixture.f)==0,"retirement during callback retains invocation memory but revokes module");transform_mode=0;
 check(!transforms->point(output,value,matrix,transforms_fixture.f)&&transforms_fixture.f.kind==RetailRendererCoreError::owner,"detached retained retired module cannot dispatch");
 check(tcore->construct_registered(transforms_fixture.f),"new lifetime after actual destructor");auto replacement=tcore->transforms(transforms_fixture.f);check(replacement&&replacement!=transforms,"fresh typed owner replaces retired identity");
 check(replacement->set_callbacks({custom_one,nullptr,nullptr,nullptr},transforms_fixture.f),"select local exception callback on fresh lifetime");transform_mode=3;check(!replacement->point(output,value,matrix,transforms_fixture.f)&&transforms_fixture.f.kind==RetailRendererCoreError::after_effect_unknown,"ordinary transform exception is distinct named after-effect failure");transform_mode=0;
 check(!replacement->set_callbacks({},transforms_fixture.f)&&transforms_fixture.f.kind==RetailRendererCoreError::after_effect_unknown,"ordinary native transform exception remains blocked");check(tcore->destroy_constructed(transforms_fixture.f),"actual destructor can retire failed transform owner");
 check(tcore->construct_registered(transforms_fixture.f),"fresh invocation lifetime fixture");auto last_owner=tcore->transforms(transforms_fixture.f);std::weak_ptr<NativeRetailRendererTransforms> last_weak=last_owner;auto* borrowed_invocation=last_owner.get();release_transform_owner=&last_owner;check(last_owner->set_callbacks({custom_one,nullptr,nullptr,nullptr},transforms_fixture.f),"select local last-owner callback");transform_mode=4;
 check(!borrowed_invocation->point(output,value,matrix,transforms_fixture.f)&&transforms_fixture.f.kind==RetailRendererCoreError::owner&&last_weak.expired(),"in-flight self retention survives callback releasing every external/Core owner then retires after return");release_transform_owner=nullptr;transform_mode=0;
 Fixture expired_transform(path);auto expired_core=expired_transform.core();check(bool(expired_core->register_factory({0x401,24},{renderer_required::construct_core_plugin_0401,renderer_required::destroy_core_plugin_0401},expired_transform.f))&&expired_core->construct_registered(expired_transform.f),"actual module before Session retirement");auto detached=expired_core->transforms(expired_transform.f);std::weak_ptr<NativeRetailGameSession> expired_session=expired_transform.startup.game_session;expired_transform.startup.game_record_reset.reset();expired_transform.startup.game_session.reset();
 check(expired_session.expired()&&!detached->point(output,value,matrix,expired_transform.f)&&expired_transform.f.kind==RetailRendererCoreError::owner,"retained native module refuses dead Session independently of module retirement");
 const auto error_callbacks=RetailRendererPluginCallbacks{construct_native_renderer_error,destroy_native_renderer_error};
 check(*core->error_domain_count(x.f)==0,"source BSS modulecount before constructors");
 auto first=core->register_factory({0x40f,8},error_callbacks,x.f);check(bool(first),"actual errorfactory registration");
 auto duplicate=core->register_factory({0x40f,99},{},x.f);check(duplicate&&*duplicate==*first&&(*duplicate)->spec().source_payload_bytes==8,"duplicate keeps first real entry and factory");
 check(core->construct_registered(x.f)&&*core->error_domain_count(x.f)==1,"real errorconstructor invoked from native registry");
 auto error=core->construct_error_domain(x.f);check(error&&*core->error_domain_count(x.f)==2,"actual retained error-domain factory count");
 check(error->store({9,17},x.f)&&error->store({3,0x80000017u},x.f),"first-error stores");
 check(error->take(x.f)==RetailRendererErrorRecord{9,17},"first error retained then take resets");
 check(error->store({8,0x80000017u},x.f)&&error->take(x.f)==RetailRendererErrorRecord{0,0x80000017u},"highbit error forces pluginzero");
 check(error->store({0,0},x.f)&&error->store({4,7},x.f)&&error->take(x.f)==RetailRendererErrorRecord{0,0},"zero code is a stored error not empty sentinel");
 check(error->store({7,0x80000000u},x.f)&&error->store({4,7},x.f)&&error->take(x.f)==RetailRendererErrorRecord{4,7},"source sentinel remains empty after highbit sentinel store");
 check(!core->register_factory({0x40f,8},error_callbacks,x.f)&&x.f.kind==RetailRendererCoreError::registration_closed,"postconstruction registration refused before duplicate lookup");
 check(error->take(x.f)==RetailRendererErrorRecord{0,0x80000017u},"source registration diagnostic reaches actual error latch");
 check(core->destroy_constructed(x.f)&&*core->error_domain_count(x.f)==1,"source reverse teardown releases actual errorfactory instance");error.reset();check(*core->error_domain_count(x.f)==0,"external native error owner releases modulecount");
 auto file=core->open_resource("XBOX_WORD_JOIN.json",x.f);check(bool(file),"real existing retained content file service");char opening{};mka::content::ContentVolumeFailure read_failure;check(file->read(&opening,1,read_failure).bytes==1&&opening=='{',"native file reads actual pinned source record");check(!core->open_resource("missing-renderer-file.bin",x.f)&&x.f.kind==RetailRendererCoreError::content,"native missing file fails without fallback");
 auto public_volume=std::optional<mka::content::NativeContentVolume>(std::move(x.startup.content));public_volume.reset();check(bool(core->open_resource("XBOX_WORD_JOIN.json",x.f)),"same actual opened root retained without public volume");
 Fixture registration_failure(path);auto fc=registration_failure.core();auto original=fc->register_factory({0x40f,8},error_callbacks,registration_failure.f);check(bool(original),"original native entry before failure");
 fail_new=true;auto failed_entry=fc->register_factory({0x402,24},{renderer_required::construct_core_plugin_0402,renderer_required::destroy_core_plugin_0402},registration_failure.f);fail_new=false;check(!failed_entry&&registration_failure.f.kind==RetailRendererCoreError::allocator&&fc->registered(registration_failure.f)->size()==1,"entry allocation failure preserves prior source order");
 check(!fc->register_factory({0x402,24},{},registration_failure.f)&&registration_failure.f.kind==RetailRendererCoreError::unbound_factory,"missing native callbacks fail by name,not default success");

 // Actual CoreInit metadata/object-registration path is tested separately.
 Fixture initialization(path);auto ic=initialization.core();
 const auto start_new=new_attempts;fail_new=true;auto allocation=ic->initialize_core(initialization.f);fail_new=false;
 check(!allocation&&new_attempts-start_new>=14&&ic->registered(initialization.f)->empty(),"all14 source registration attempts even after native allocation failure;no entries leak");
 check(ic->initialize_core(initialization.f)==true,"actual CoreInit metadata and production object-extension registration");
 constexpr RetailRendererPluginSpec expected[]{{0x40f,8},{0x401,24},{0x40d,0},{0x402,24},{0x403,4},{0x404,4},{0x405,4},{0x406,544},{0x407,100},{0x408,52},{0x409,96},{0x412,4},{0x40a,124},{0x40b,40}};
 const auto specs=ic->registered(initialization.f);check(specs&&specs->size()==14,"literal return1 no extra pluginrow");
 for(unsigned i=0;i<14;++i)check((*specs)[i]==expected[i],"independent original registration order/sizeIDs");
 check(ic->initialize_core(initialization.f)==false,"actual alreadyinitialized refusal persists");
 Fixture protocol(path);auto pc=protocol.core();register_protocol(pc,protocol.f);
 allow_plugin_fixtures=true;failed_plugin=0xf004;event_count=0;
 check(!pc->construct_registered(protocol.f)&&*pc->error_domain_count(protocol.f)==0&&*pc->module_040d_count(protocol.f)==0&&*pc->module_0401_count(protocol.f)==0&&*pc->matrix_domain_count(protocol.f)==0,"bare callback refusal reverses real successful prefix");
 const int expected_failure[]{0xf003,0xf004,-0xf003};check(event_count==3,"failed callback itself is not destroyed by source unwind");
 for(unsigned i=0;i<3;++i)check(events[i]==expected_failure[i],"forward construct/reverse unwind order");check(recursive_refused,"callback registry mutation refused");
 failed_plugin=0;event_count=0;
 check(pc->construct_registered(protocol.f)&&*pc->error_domain_count(protocol.f)==1&&*pc->module_040d_count(protocol.f)==1&&*pc->module_0401_count(protocol.f)==1&&*pc->matrix_domain_count(protocol.f)==1,"bare callback protocol retains actual prefix owners");
 check(pc->destroy_constructed(protocol.f)&&*pc->error_domain_count(protocol.f)==0&&*pc->module_040d_count(protocol.f)==0&&*pc->module_0401_count(protocol.f)==0&&*pc->matrix_domain_count(protocol.f)==0,"reverse explicit teardown");
 Fixture callback_transfer(path);auto tc=callback_transfer.core();register_protocol(tc,callback_transfer.f);
 callback_transfer_main=&callback_transfer.main;bool callback_transferred=false;
 try{tc->construct_registered(callback_transfer.f);}catch(const detail::NativeMainReentry& e){callback_transferred=e.owner==&callback_transfer.main&&e.value==23;}callback_transfer_main=nullptr;
 check(callback_transferred&&callback_transfer.f.kind==RetailRendererCoreError::none,"legitimate callback Main transfer propagates without named error");
 const auto inspected=tc->registered(callback_transfer.f);const auto prefix_count=tc->error_domain_count(callback_transfer.f);
 check(inspected&&inspected->size()==6&&prefix_count&&*prefix_count==1&&*tc->module_0401_count(callback_transfer.f)==1&&*tc->matrix_domain_count(callback_transfer.f)==1,"Main transfer leaves bare registry inspectable and actual prefix retained");
 check(tc->destroy_constructed(callback_transfer.f)&&*tc->error_domain_count(callback_transfer.f)==0&&*tc->module_0401_count(callback_transfer.f)==0&&*tc->matrix_domain_count(callback_transfer.f)==0,"Busy guard releases and real prefix cleans up after Main transfer");
 check(tc->construct_registered(callback_transfer.f)&&tc->destroy_constructed(callback_transfer.f)&&*tc->error_domain_count(callback_transfer.f)==0,"bare registry reconstructs after legitimate transfer cleanup");
 Fixture native_exception(path);auto ec=native_exception.core();register_protocol(ec,native_exception.f);callback_native_exception=true;
 check(!ec->construct_registered(native_exception.f)&&native_exception.f.kind==RetailRendererCoreError::after_effect_unknown,"ordinary native exception remains an error-only partial-effect latch");callback_native_exception=false;
 check(!ec->registered(native_exception.f)&&native_exception.f.kind==RetailRendererCoreError::after_effect_unknown&&!ec->destroy_constructed(native_exception.f),"native exception remains blocked rather than being mistaken for legitimate Main transfer");
 // Keep local callback destructors enabled through actual Core destruction.
 Fixture rejected_prefix(path);auto rejected_core=rejected_prefix.core();Fixture foreign_prefix(path);auto foreign_core=foreign_prefix.core();
 RetailGameSessionFailure prefix_failure;auto* prefix_values=rejected_prefix.startup.game_session->game_records_values(prefix_failure);
 check(prefix_values&&prefix_values->renderer_notification_registration==RetailRendererNotificationRegistration::none&&prefix_values->renderer_source_flag==0,"source BSS notification state before actual prefix");
 check(scene_bootstrap_required::continue_first_scene_after_core_init(rejected_prefix.main,foreign_core,rejected_prefix.sf)==RetailStartupGate::native_failure,"foreign Core rejected before notification effects");
 check(prefix_values->renderer_notification_registration==RetailRendererNotificationRegistration::none&&prefix_values->renderer_source_flag==0,"foreign Core cannot publish actual Session notifications");
 bool wrong=false;std::thread worker([&]{RetailRendererCoreFailure f;wrong=!ic->registered(f)&&f.kind==RetailRendererCoreError::wrong_thread;});worker.join();check(wrong,"registry owner-thread admission");
 auto foreign_volume=Fixture::open(path);check(!NativeRetailRendererCore::for_session(initialization.startup.game_session,initialization.allocator,foreign_volume,initialization.f)&&initialization.f.kind==RetailRendererCoreError::owner,"same path reopened owner is not actual retained volume capability");
 auto old_session=initialization.startup.game_session;auto old_heap=initialization.allocator;
 Fixture other(path);check(!NativeRetailRendererCore::for_session(initialization.startup.game_session,other.allocator,initialization.startup.content,initialization.f),"foreign actual Permanent heap refused");
 std::weak_ptr<NativeRetailGameSession> retired=old_session;old_session.reset();initialization.startup.game_record_reset.reset();initialization.startup.game_session.reset();check(retired.expired(),"actual reset companion also released before Session destruction");check(!ic->registered(initialization.f)&&initialization.f.kind==RetailRendererCoreError::owner,"retained registry refuses after Session destruction");
 std::puts("PASS_NATIVE_RENDERER_REGISTRY_ERROR_DOMAIN_SOURCE; actual CoreInit metadata; bare locally named callback protocol; production callbacks linked; no EngineStart/game claim");return 0;
}catch(const std::exception& e){fail_new=false;std::fprintf(stderr,"renderer core: %s\n",e.what());return 1;}
