#include "mka/retail_auxiliary_texture.hpp"
#include "mka/retail_renderer_textures.hpp"
#include "mka/retail_renderer_rasters.hpp"
#include "mka/retail_renderer_transforms.hpp"
#include "mka/retail_renderer_matrix.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_game_records_values.hpp"
#include "mka/retail_game_record_reset.hpp"
#include "mka/retail_scene_resources.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "native_retail_startup.hpp"
#include "../runtime/src/native/retail_main_control.hpp"
#include "native_test_sha256.hpp"
#include <array>
#include <charconv>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
#include <new>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <thread>
#include <type_traits>
#include <utility>
#include <vector>

extern "C" int SDL_InitSubSystem(unsigned) { std::abort(); }
namespace {
thread_local int fail_after=-1;
thread_local mka::retail::NativeRetailRendererTextures* retire_on_allocation{};
thread_local unsigned retirement_allocation_calls{};
thread_local mka::retail::NativeRetailRendererRasters* destroy_root_on_allocation{};
thread_local mka::retail::NativeRetailRasterHandle allocation_root;
thread_local unsigned root_destruction_allocation_calls{};
thread_local bool allocation_root_destroyed{};
}
void* operator new(std::size_t n){
 if(fail_after==0)throw std::bad_alloc();if(fail_after>0)--fail_after;
 if(auto*p=std::malloc(n?n:1)){
  if(auto* target=retire_on_allocation){retire_on_allocation=nullptr;++retirement_allocation_calls;target->retire();}
  if(auto* target=destroy_root_on_allocation){
   destroy_root_on_allocation=nullptr;++root_destruction_allocation_calls;
   mka::retail::RetailRendererRasterFailure failure;
   allocation_root_destroyed=target->destroy_raster(allocation_root,failure);
  }
  return p;
 }
 throw std::bad_alloc();
}
void operator delete(void*p)noexcept{std::free(p);}
void operator delete(void*p,std::size_t)noexcept{std::free(p);}
using namespace mka::retail;
static_assert(std::is_same_v<decltype(RetailRendererTextureObservation{}.ref_count),std::size_t>);
static_assert(sizeof(std::size_t)>=8,"native ownership count is host sized");
namespace {
unsigned checks{},legacy_scene_cleanup_calls{},allocation_failures{};
bool backend_teardown_ok=true;
void check(bool value,const char* why){++checks;if(!value)throw std::runtime_error(why);}
struct AllocationCut {explicit AllocationCut(int n){fail_after=n;}~AllocationCut(){fail_after=-1;}};
enum class AuxAtCall {ignore,active,empty};
struct Backend {
 unsigned attempts{},completed{};
 bool okay{true},transfer_next{},check_prefix{};
 bool drop_session_next{},session_kept_during_callback{};
 std::weak_ptr<NativeRetailGameSession> session_witness;
 AuxAtCall auxiliary{AuxAtCall::ignore};
 NativeRetailRasterHandle raster;
 NativeRetailTextureHandle texture;
};
struct Fixture {
 NativeRetailStartupState startup;
 mka::input::ControllerInput input;
 NativeRetailMainState main;
 std::shared_ptr<NativeRetailRendererCore> core;
 std::shared_ptr<NativeRetailRendererTextures> textures;
 std::shared_ptr<NativeRetailRendererRasters> rasters;
 NativeRetailAuxiliaryTexture* aux{};
 Backend backend;
 explicit Fixture(const std::filesystem::path& root,
     std::shared_ptr<const RetailRendererRasterExtension> extension={}):startup(open(root),{}),main(startup,input){
  StartupFailure f;RetailRendererAllocatorFailure af;RetailRendererCoreFailure cf;RetailGameSessionFailure sf;
  check(initialize_native_retail_game_session(startup,f)&&initialize_retail_memory_owners(startup,f),"actual Session and native memory owners");
  auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);
  check(bool(allocator),"actual Permanent allocation service");
  core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,cf);
  check(core&&core->initialize_core(cf).value_or(false),"actual Core initialization");
  if(extension)check(core->register_raster_extension(std::move(extension),cf),"actual test Raster extension registration before module birth");
  check(core->construct_diagnostic_services(cf),"actual texture/raster modules");
  textures=core->textures(cf);rasters=core->rasters(cf);aux=startup.game_session->auxiliary_texture(sf);
  check(textures&&rasters&&aux&&core->same_session(startup.game_session),"one actual Session resource graph");
  RetailRendererRasterBackendCallbacks callbacks;
  callbacks.destroy=[this](NativeRetailRendererRasters&,NativeRetailRasterHandle raster){
   ++backend.attempts;
   // Raster callbacks swallow ordinary exceptions. Record failed checks here
   // and assert them OUTSIDE the callback so the fixture cannot hide failures.
   backend.okay&=backend.raster.empty()||backend.raster.same_identity(raster);
   RetailRendererTextureFailure tf;
   if(!backend.texture.empty()){
    const auto value=textures->observe(backend.texture,tf);
    backend.okay&=value&&value->ref_count==1&&value->destroying&&value->has_raster;
   }
   RetailAuxiliaryTextureFailure af;const auto value=aux?aux->observe(af):std::nullopt;
   if(backend.auxiliary==AuxAtCall::active)
    backend.okay&=value&&value->has_texture&&value->has_cached_raster&&!value->residency_retained&&value->clearing;
   if(backend.auxiliary==AuxAtCall::empty)
    backend.okay&=value&&!value->has_texture&&!value->has_cached_raster&&!value->residency_retained;
   if(backend.check_prefix){
    RetailGameSessionFailure sf;const auto* words=startup.game_session->game_records_values(sf);
    backend.okay&=words&&words->word_64e290==0&&value&&value->gate_word==0;
   }
   if(backend.transfer_next){backend.transfer_next=false;reenter_native_retail_main(main,17);}
   if(backend.drop_session_next){
    backend.drop_session_next=false;startup.game_session.reset();
    backend.session_kept_during_callback=!backend.session_witness.expired();
   }
   ++backend.completed; // The test backend commits its one free only here.
  };
  RetailRendererRasterFailure backend_failure;
  check(rasters->set_backend_callbacks(std::move(callbacks),backend_failure),"unsealed component installs actual Raster backend callbacks");
 }
 ~Fixture(){if(rasters){RetailRendererRasterFailure f;backend_teardown_ok&=rasters->set_backend_callbacks({},f);}}
 static mka::content::NativeContentVolume open(const std::filesystem::path& root){
  mka::content::ContentVolumeFailure f;auto v=mka::content::NativeContentVolume::open(root,f);check(bool(v),"read-only native content volume");return std::move(*v);
 }
 std::size_t raster_count(){RetailRendererRasterFailure f;const auto n=rasters->live_rasters(f);check(bool(n),"actual live raster count");return *n;}
};
struct Resource {NativeRetailRasterHandle raster;NativeRetailTextureHandle texture;NativeRetailRasterResidencyLease residency;};
Resource resource(Fixture& f){
 RetailRendererRasterFailure rf;RetailRendererTextureFailure tf;
 // Literal21FEA0 dimensions/depth/type flags; native storage is a platform
 // service. This unit makes no original raster pixels/GPU image claim.
 auto r=f.rasters->create_raster({256,256,16,5,0x85,0},rf);check(bool(r),"actual auxiliary raster resource");
 auto lease=f.rasters->retain_native_residency(*r,rf);check(bool(lease),"actual raster residency lease");
 // Actual1A9720 defaultfilter1 plus21FEA0 U/Vclamp gives3301, not3300/3302.
 auto t=f.textures->create_texture({"","",RetailRendererTextureFilter::nearest,RetailRendererTextureAddress::clamp,RetailRendererTextureAddress::clamp},*r,tf);
 check(bool(t),"actual Texture owns current raster");return {*r,*t,std::move(*lease)};
}
void publish(Fixture& f,Resource& r){RetailAuxiliaryTextureFailure af;check(f.aux->publish_native_texture_after_21ff14(f.textures,r.texture,f.rasters,r.residency,af),"publish actual new auxiliary texture first reference");check(r.residency.empty(),"publication adopts matching caller residency");}
void release_unpublished(Fixture& f,Resource& r){r.residency.reset();RetailRendererTextureFailure tf;check(f.textures->destroy_texture(r.texture,tf),"release unpublished actual texture and raster");}
void empty(Fixture& f){RetailAuxiliaryTextureFailure af;const auto s=f.aux->observe(af);check(s&&!s->has_texture&&!s->has_cached_raster&&!s->residency_retained&&!s->clearing,"auxiliary slots and residency empty");}
RetailAuxiliaryTextureObservation observe_aux(Fixture& f){RetailAuxiliaryTextureFailure af;const auto value=f.aux->observe(af);check(bool(value),"actual auxiliary owner observation");return *value;}
using Row=std::array<std::uint32_t,48>;
std::vector<Row> reference_rows(const std::filesystem::path& file){
 std::ifstream stream(file,std::ios::binary);check(bool(stream),"required independent reference TSV");
 const std::string bytes((std::istreambuf_iterator<char>(stream)),{});NativeTestSha256 hash;hash.add(bytes.data(),bytes.size());
 check(hash.finish()=="6695098df09ba683f40f999348eb8194dac0b5047d17bfbfdb9033c6e79357f6","immutable original-AOT auxiliary reference SHA256");
 constexpr const char* header="id\tslot_texture\ttexture_address\ttexture_current_raster\tcached_raster\treference_count\tdictionary_member\tresidency_stub_return\tregister_seed\tclobber_caller_saved\tslot_texture_after\tcache_after\ttexture_raster_bytes_after\ttexture_ref_bytes_after\tprev_next_after\tnext_prev_after\tresidency_calls\tplugin_calls\traster_calls\tfree_calls\tcall_order\tresidency_raster_arg\tresidency_bool_arg\tplugin_ref_observed\tplugin_raster_observed\tplugin_slot_observed\tplugin_cache_observed\traster_arg\traster_ref_observed\traster_slot_observed\tfree_texture_arg\tfree_pool_arg\tfree_ref_observed\tfree_raster_observed\tfree_slot_observed\tfree_cache_observed\tglobal_store_count\tstores_after_free\tsaved_ABI_checks\treturn_pc\tbudget_used\tevent_count\tevent_digest_low\tevent_digest_high\tplugin_table_arg\tslot_read_count\tmemory_reads\tmemory_writes";
 std::vector<Row> rows;rows.reserve(576);std::size_t start=0,line_number=0;
 while(start<bytes.size()){
  auto end=bytes.find('\n',start);check(end!=std::string::npos,"reference requires complete newline-terminated rows");auto line=std::string_view(bytes).substr(start,end-start);if(!line.empty()&&line.back()=='\r')line.remove_suffix(1);start=end+1;
  if(!line_number++){check(line==header,"exact 48-column independent reference schema");continue;}
  Row row{};std::size_t cursor=0;
  for(unsigned i=0;i<row.size();++i){auto finish=line.find('\t',cursor);if(i+1==row.size())finish=line.size();check(finish!=std::string_view::npos&&finish-cursor==8,"hex8 reference field");auto parsed=std::from_chars(line.data()+cursor,line.data()+finish,row[i],16);check(parsed.ec==std::errc{}&&parsed.ptr==line.data()+finish,"strict reference hex");cursor=finish+1;}
  check(cursor==line.size()+1&&row[0]==rows.size(),"strict reference row width and order");rows.push_back(row);
 }
 check(rows.size()==576,"all 576 independent reference rows required");return rows;
}
void compare_reference(Fixture& f,const std::vector<Row>& rows){
 unsigned common=0,null_zero=0,null_nonzero_unbound=0,other_live_unbound=0;
 for(const auto& r:rows){
  if(r[1]==0){
   if(r[4]!=0){++null_nonzero_unbound;continue;}
   ++null_zero;RetailAuxiliaryTextureFailure af;check(f.aux->clear_from_21f9c0(af),"native BSS null auxiliary branch");const auto value=f.aux->observe(af);
   check(value&&!value->has_texture&&!value->has_cached_raster&&r[10]==0&&r[11]==0&&r[16]==0&&r[19]==0,"reference null/cache0 supported projection");continue;
  }
  if(!r[3]||r[3]!=r[4]||r[6]){++other_live_unbound;continue;}
  ++common;empty(f);const auto texture_base=f.textures->active_count(),raster_base=f.raster_count();auto owned=resource(f);
  publish(f,owned);RetailRendererTextureFailure tf;RetailAuxiliaryTextureFailure af;RetailRendererRasterFailure rf;
  // Publication adopts the NEW first reference. Additional counted aliases are
  // obtained afterwards; copying weak identity handles is not an add_ref.
  for(unsigned n=1;n<r[5];++n)check(f.textures->add_ref(owned.texture,tf).value_or(0)==n+1,"actual counted alias after publication");
  f.backend={};f.backend.raster=owned.raster;f.backend.texture=owned.texture;f.backend.auxiliary=AuxAtCall::active;
  check(f.aux->clear_from_21f9c0(af),"actual native auxiliary clear vs frozen AOT row");empty(f);
  const auto texture=f.textures->observe(owned.texture,tf);const auto raster=f.rasters->observe(owned.raster,rf);
  check(f.backend.okay&&f.backend.completed==r[18],"reference Raster destructor projection and residency-before-callout");
  check(texture_base+1-f.textures->active_count()==r[19],"reference Texture final-release projection");
  check(!r[10]&&!r[11],"reference completed auxiliary slot stores");
  if(r[19])check(!texture&&!raster&&f.raster_count()==raster_base,"last reference retires actual Texture and current Raster");
  else{
   check(texture&&raster&&texture->ref_count==r[13]&&texture->has_raster,"reference external alias survives slot clear with exact remaining count");
   f.backend.auxiliary=AuxAtCall::empty;
   for(std::size_t n=0;n<r[13];++n)check(f.textures->destroy_texture(owned.texture,tf),"explicit remaining alias release");
   check(f.backend.okay&&f.backend.completed==1&&!f.rasters->observe(owned.raster,rf),"true final alias owns one Raster cleanup");
  }
  check(f.textures->active_count()==texture_base&&f.raster_count()==raster_base,"reference projection leaves no native resource leak");
 }
 check(common==24&&null_zero==72&&null_nonzero_unbound==216&&other_live_unbound==264,"declared supported/reference-only domain counts");
 // No fake native setter creates NULLTexture+nonzeroCache. Those216 original
 // caller controls remain explicitly unbound by this native owner API. Logger
 // ABI, dictionary/plugin effects and freed bytes are not compared here.
}
void refusal_and_lifetime(Fixture& f,const std::filesystem::path& volume){
 RetailAuxiliaryTextureFailure af;RetailRendererTextureFailure tf;RetailRendererRasterFailure rf;empty(f);
 auto first=resource(f);check(f.textures->add_ref(first.texture,tf).value_or(0)==2,"counted pre-publication alias control");
 check(!f.aux->publish_native_texture_after_21ff14(f.textures,first.texture,f.rasters,first.residency,af)&&af.kind==RetailAuxiliaryTextureError::texture&&!first.residency.empty(),"publication refuses non-new reference without taking residency");empty(f);
 check(f.textures->destroy_texture(first.texture,tf),"release test pre-publication alias");
 publish(f,first);auto second=resource(f);
 check(!f.aux->publish_native_texture_after_21ff14(f.textures,second.texture,f.rasters,second.residency,af)&&af.kind==RetailAuxiliaryTextureError::already_published&&!second.residency.empty(),"occupied auxiliary slot preserves both actual owners");
 f.backend={};check(f.aux->clear_from_21f9c0(af),"clear prior published owner");release_unpublished(f,second);
 {Fixture foreign(volume);auto other=resource(foreign);
  check(!f.aux->publish_native_texture_after_21ff14(foreign.textures,other.texture,foreign.rasters,other.residency,af)&&af.kind==RetailAuxiliaryTextureError::owner&&!other.residency.empty(),"foreign Session modules refused before adoption");
  empty(f);release_unpublished(foreign,other);
 }
 auto a=resource(f),b=resource(f);
 check(!f.aux->publish_native_texture_after_21ff14(f.textures,a.texture,f.rasters,b.residency,af)&&af.kind==RetailAuxiliaryTextureError::raster&&!b.residency.empty(),"mismatched actual Raster lease refused");
 release_unpublished(f,b);publish(f,a);
 auto displaced=f.rasters->create_raster({16,16,32,4,4,0x500},rf);check(bool(displaced),"actual replacement Raster");
 check(f.textures->set_raster(a.texture,*displaced,tf),"actual retarget preserves displaced Raster");
 check(!f.aux->clear_from_21f9c0(af)&&af.kind==RetailAuxiliaryTextureError::source_profile,"retargeted auxiliary profile refused by name");
 auto state=f.aux->observe(af);check(state&&state->has_texture&&state->has_cached_raster&&state->residency_retained,"retarget refusal preserves original auxiliary slots and residency");
 check(f.textures->set_raster(a.texture,{},tf),"actual nullable Raster exchange");
 check(!f.aux->clear_from_21f9c0(af)&&af.kind==RetailAuxiliaryTextureError::source_profile,"empty attached Raster auxiliary profile refused");
 check(f.textures->set_raster(a.texture,a.raster,tf),"restore source-proved current Raster identity");
 check(f.aux->clear_from_21f9c0(af)&&f.rasters->observe(*displaced,rf),"only current Raster dies; displaced Raster remains for actual owner");
 check(f.rasters->destroy_raster(*displaced,rf),"explicit displaced orphan cleanup");empty(f);
 auto shared=resource(f);
 const auto duplicate=f.textures->create_texture({},shared.raster,tf);
 check(!duplicate&&tf.kind==RetailRendererTextureError::raster_owner&&f.rasters->observe(shared.raster,rf),"unproved shared Raster ownership refused without deleting live Raster");
 check(!f.textures->destroy_texture(shared.texture,tf)&&tf.raster.kind==RetailRendererRasterError::resident_resource,"last reference cannot destroy a retained Raster");
 const auto retryable=f.textures->observe(shared.texture,tf);
 check(retryable&&retryable->ref_count==1,"failed final release retains logical first reference");
 shared.residency.reset();check(f.textures->destroy_texture(shared.texture,tf),"retry final release after actual residency owner releases");
 check(f.aux->store_gate_from_source(0x55,af),"source gate word producer");
 bool wrong_thread=false;std::thread other([&]{RetailAuxiliaryTextureFailure local;wrong_thread=!f.aux->clear_from_21f9c0(local)&&local.kind==RetailAuxiliaryTextureError::wrong_thread;});other.join();
 check(wrong_thread&&observe_aux(f).gate_word==0x55,"foreign-thread Session auxiliary mutation refused without changes");
}
void allocation_rollback(Fixture& f){
 RetailRendererRasterFailure rf;RetailRendererTextureFailure tf;
 auto orphan=f.rasters->create_raster({16,16,32,4,4,0x500},rf);check(bool(orphan),"orphan for residency allocation control");
 std::optional<NativeRetailRasterResidencyLease> lease;
 {AllocationCut cut(0);lease=f.rasters->retain_native_residency(*orphan,rf);}
 check(!lease&&rf.kind==RetailRendererRasterError::allocation&&f.rasters->observe(*orphan,rf),"failed residency allocation leaves actual orphan intact");
 check(f.rasters->destroy_raster(*orphan,rf),"failed residency has no hidden retained lease");
 bool succeeded=false;
 for(int cut=0;cut<64&&!succeeded;++cut){
  const auto base=f.textures->active_count();auto r=f.rasters->create_raster({16,16,32,4,4,0x500},rf);check(bool(r),"actual Raster before Texture allocation cut");
  RetailRendererTextureDescription desc;desc.name="allocation_owned_texture";
  std::optional<NativeRetailTextureHandle> t;
  {AllocationCut injection(cut);t=f.textures->create_texture(std::move(desc),*r,tf);}
  if(!t){++allocation_failures;check(f.textures->active_count()==base&&f.rasters->observe(*r,rf),"Texture allocation rollback preserves unadopted orphan Raster");
   t=f.textures->create_texture({},*r,tf);check(bool(t),"failed Texture birth leaves no ownership claim");
  }else succeeded=true;
  check(f.textures->destroy_texture(*t,tf)&&!f.rasters->observe(*r,rf),"actual successful Texture owns orphan cleanup after retry");
 }
 check(succeeded&&allocation_failures>0,"bounded Texture allocation prefixes include failures and success");
 auto ready=resource(f);RetailAuxiliaryTextureFailure af;bool published;
 {AllocationCut cut(0);published=f.aux->publish_native_texture_after_21ff14(f.textures,ready.texture,f.rasters,ready.residency,af);}
 check(published&&ready.residency.empty(),"prepared publication commits without host allocation");
 check(f.aux->clear_from_21f9c0(af),"clear allocation-free publication");empty(f);
}
void root_residency(Fixture& f){
 f.backend={};RetailRendererRasterFailure rf;
 auto root=f.rasters->create_raster({16,16,32,4,4,0x500},rf);check(bool(root),"actual standalone root Raster");
 auto root_lease=f.rasters->retain_native_residency(*root,rf);check(root_lease&&root_lease->same_raster(*root),"actual root residency identity");
 check(!f.rasters->destroy_raster(*root,rf)&&rf.kind==RetailRendererRasterError::resident_resource,"root residency prevents direct root destruction");
 root_lease->reset();check(f.rasters->destroy_raster(*root,rf),"released root residency permits root destruction");
 root=f.rasters->create_raster({16,16,32,4,4,0x500},rf);check(bool(root),"actual root for untextured subview");
 auto view=f.rasters->create_subview(*root,0,0,8,8,rf);check(bool(view),"actual untextured subview");
 auto view_lease=f.rasters->retain_native_residency(*view,rf);
 check(view_lease&&view_lease->same_raster(*root)&&view_lease->same_raster(*view),"subview residency names actual canonical root");
 check(!f.rasters->destroy_raster(*root,rf)&&rf.kind==RetailRendererRasterError::resident_resource,"untextured subview residency prevents root destruction");
 check(f.rasters->destroy_raster(*view,rf),"subview metadata may retire while its root residency remains");
 check(!f.rasters->destroy_raster(*root,rf)&&rf.kind==RetailRendererRasterError::resident_resource,"canonical root lease survives original subview retirement");
 view_lease->reset();check(f.rasters->destroy_raster(*root,rf),"released canonical residency permits actual root cleanup");
}
void allocation_retirement(const std::filesystem::path& volume){
 Fixture isolated(volume);RetailRendererRasterFailure rf;RetailRendererTextureFailure tf;
 auto orphan=isolated.rasters->create_raster({16,16,32,4,4,0x500},rf);check(bool(orphan),"orphan before allocation-time Texture retirement");
 // Native allocation is a real external callout. Trigger retire only AFTER
 // malloc obtained the storage and while create_texture's mutation is active.
 // The isolated Session is intentionally one-way retired after this probe.
 retirement_allocation_calls=0;retire_on_allocation=isolated.textures.get();
 const auto result=isolated.textures->create_texture({},*orphan,tf);retire_on_allocation=nullptr;
 check(retirement_allocation_calls==1&&!result&&tf.kind==RetailRendererTextureError::retired,"post-allocation retirement refuses Texture publication");
 check(isolated.textures->active_count()==0&&isolated.rasters->observe(*orphan,rf),"deferred Texture retirement leaves unclaimed orphan alive");
 check(isolated.rasters->destroy_raster(*orphan,rf),"allocation-time retirement did not retain a hidden Raster claim");
 empty(isolated);
}
void residency_allocation_callout(Fixture& f){
 f.backend={};RetailRendererRasterFailure rf;const auto base=f.raster_count();
 auto root=f.rasters->create_raster({16,16,32,4,4,0x500},rf);check(bool(root),"actual root before residency allocation callout");
 allocation_root=*root;allocation_root_destroyed=false;root_destruction_allocation_calls=0;
 destroy_root_on_allocation=f.rasters.get();
 auto lease=f.rasters->retain_native_residency(*root,rf);destroy_root_on_allocation=nullptr;
 check(root_destruction_allocation_calls==1&&allocation_root_destroyed&&!lease&&rf.kind==RetailRendererRasterError::retired_raster,"post-allocation dead root cannot publish residency lease");
 check(f.raster_count()==base&&!f.rasters->observe(*root,rf),"residency callout leaves zero outstanding root records");
 allocation_root={};
}
void callback_identity_retirement(const std::filesystem::path& volume){
 struct Probe {std::weak_ptr<NativeRetailRendererTextures> manager;NativeRetailRasterHandle expected;unsigned calls{};bool okay{true};};
 auto probe=std::make_shared<Probe>();auto extension=std::make_shared<RetailRendererRasterExtension>();extension->id=0x5350;
 extension->construct=[](NativeRetailRendererRasters&,NativeRetailRasterHandle,std::shared_ptr<NativeRetailRasterExtensionState>&,RetailRendererRasterFailure&){return true;};
 extension->destroy=[probe](NativeRetailRendererRasters&,NativeRetailRasterHandle raster,std::shared_ptr<NativeRetailRasterExtensionState>&){
  ++probe->calls;probe->okay&=probe->expected.same_identity(raster);
  if(const auto manager=probe->manager.lock())manager->retire();else probe->okay=false;
 };
 Fixture f(volume,extension);probe->manager=f.textures;
 RetailRendererRasterFailure rf;check(!f.rasters->seal_diagnostic_no_game_callouts(rf)&&rf.kind==RetailRendererRasterError::callback_required&&std::string(rf.operation).find("custom-extension")!=std::string::npos,"diagnostic profile refuses actual custom Raster extension");
 auto owned=resource(f);owned.residency.reset();probe->expected=owned.raster;
 f.backend={};f.backend.raster=owned.raster;
 RetailRendererTextureFailure tf;
 check(!f.textures->destroy_texture(owned.texture,tf)&&tf.kind==RetailRendererTextureError::after_effect_unknown,"Texture manager retirement during Raster cleanup is named after-effect");
 check(probe->calls==1&&probe->okay&&f.backend.okay&&f.backend.attempts==1&&f.backend.completed==1,"Raster backend receives original identity after extension retires Texture manager");
 check(f.textures->active_count()==0&&!f.rasters->observe(owned.raster,rf),"callback retirement completes original Raster once without published Texture records");
 empty(f);
}
void direct_aux_session_drop(const std::filesystem::path& volume){
 Fixture f(volume);auto owned=resource(f);publish(f,owned);
 std::weak_ptr<NativeRetailGameSession> witness=f.startup.game_session;
 // Actual startup also creates a reset companion that strongly owns Session.
 // Release that external owner, preserving memory_owners and the module heap.
 check(f.startup.game_record_reset&&witness.use_count()==2,"startup and actual reset companion are the two external Session owners");
 f.startup.game_record_reset.reset();
 check(witness.use_count()==1,"startup is the only external Session owner before direct Aux clear");
 f.backend={};f.backend.raster=owned.raster;f.backend.texture=owned.texture;f.backend.auxiliary=AuxAtCall::active;
 f.backend.drop_session_next=true;f.backend.session_witness=witness;
 RetailAuxiliaryTextureFailure af;const bool cleared=f.aux->clear_from_21f9c0(af);
 // This raw member pointer is now invalid if the expected Session expired;
 // never inspect Aux fields after the call. Drop retained modules while the
 // fixture/backend state is still alive, without public calls on dead Session.
 f.aux=nullptr;
 check(cleared&&f.backend.okay&&f.backend.session_kept_during_callback&&f.backend.completed==1&&witness.expired(),"direct Aux clear retains enclosing Session until complete return");
 f.backend={};f.core.reset();f.textures.reset();f.rasters.reset();
}
void ordinary_journal_failure(const std::filesystem::path& volume){
 Fixture f(volume);RetailRendererRasterFailure rf;RetailRendererTextureFailure tf;RetailRendererWorldFailure wf;
 check(f.rasters->set_backend_callbacks({},rf),"remove actual backend before diagnostic journal seal");
 RetailSceneResources journal(f.rasters,f.textures,nullptr,nullptr,nullptr);
 check(journal.matches(f.rasters.get(),f.textures.get(),nullptr,nullptr,nullptr),"actual diagnostic journal admits fixed no-game-callout profile");
 const auto texture_base=f.textures->active_count(),raster_base=f.raster_count();
 auto owned=resource(f);journal.textures.push_back(owned.texture);
 check(!journal.cleanup(wf)&&wf.kind==RetailRendererWorldError::owner,"actual journal reports ordinary retained-residency cleanup failure");
 const auto pending=f.textures->observe(owned.texture,tf);
 check(journal.textures.size()==1&&journal.textures.back().same_identity(owned.texture)&&journal.rasters.empty()&&pending&&pending->ref_count==1&&pending->has_raster&&pending->destroying&&f.rasters->observe(owned.raster,rf),"failed journal retains exact Texture row, final reference and live Raster");
 empty(f);owned.residency.reset();
 check(journal.cleanup(wf)&&journal.empty()&&!f.textures->observe(owned.texture,tf)&&!f.rasters->observe(owned.raster,rf),"journal retry releases real Texture and owned Raster after residency ends");
 check(f.textures->active_count()==texture_base&&f.raster_count()==raster_base,"journal failure and retry leave no resource records");
 // This exercises ordinary journal retention, not a nonzero TXD rollback guard.
}
void diagnostic_profile_seal(const std::filesystem::path& volume){
 Fixture f(volume);RetailRendererRasterFailure rf;
 check(!f.rasters->seal_diagnostic_no_game_callouts(rf)&&rf.kind==RetailRendererRasterError::callback_required,"diagnostic profile refuses live game backend callouts");
 check(f.rasters->set_backend_callbacks({},rf),"unsealed profile can remove its actual backend callbacks");
 check(f.rasters->seal_diagnostic_no_game_callouts(rf)&&f.rasters->seal_diagnostic_no_game_callouts(rf),"diagnostic no-game-callout profile seals once and is idempotent");
 RetailRendererRasterBackendCallbacks callbacks;callbacks.destroy=[](NativeRetailRendererRasters&,NativeRetailRasterHandle){};
 check(!f.rasters->set_backend_callbacks(callbacks,rf)&&rf.kind==RetailRendererRasterError::callback_required,"sealed diagnostic profile rejects later game destructor callback");
 check(f.rasters->set_backend_callbacks({},rf),"sealed profile accepts empty backend cleanup");
 check(!f.rasters->set_backend_callbacks(callbacks,rf)&&rf.kind==RetailRendererRasterError::callback_required,"empty reset cannot unseal diagnostic callback profile");
}
void actual_main_prefix(Fixture& f){
 RetailGameSessionFailure sf;RetailAuxiliaryTextureFailure af;RetailRendererTextureFailure tf;RetailRendererRasterFailure rf;StartupFailure failure;
 auto* words=f.startup.game_session->game_records_values(sf);check(bool(words),"actual Main resource scalar owner");
 words->word_64e290=0xdeadbeef;check(f.aux->store_gate_from_source(0xa5,af),"gate before public resource reset prefix");
 auto active=resource(f);publish(f,active);f.backend={};f.backend.raster=active.raster;f.backend.texture=active.texture;f.backend.auxiliary=AuxAtCall::active;f.backend.check_prefix=true;f.backend.transfer_next=true;
 bool transferred=false;
 try{scene_bootstrap_required::continue_scene_reset_after_125d60(f.main,failure);}
 catch(const detail::NativeMainReentry& t){transferred=t.owner==&f.main&&t.value==17;}
 check(transferred&&f.backend.okay&&f.backend.attempts==1&&f.backend.completed==0,"actual Raster backend Main reentry propagates before one free");
 const auto pending=f.aux->observe(af);const auto pending_texture=f.textures->observe(active.texture,tf);
 check(pending&&pending->has_texture&&pending->has_cached_raster&&!pending->residency_retained&&!pending->clearing&&words->word_64e290==0&&pending->gate_word==0,"Main transfer preserves old slots and completed source clears/residency release");
 check(pending_texture&&pending_texture->ref_count==1&&pending_texture->destroying,"Main transfer preserves pending last-reference cleanup");
 check(!f.textures->add_ref(active.texture,tf)&&tf.kind==RetailRendererTextureError::reentrant,"pending final release refuses new aliases");
 check(!scene_bootstrap_required::continue_scene_reset_after_125d60(f.main,failure)&&failure.kind==StartupError::memory_owners&&std::string(failure.operation)=="1861B0: native renderer queue completion 126F90 is unbound","actual public Main prefix stops at named source queue dependency");
 check(f.backend.okay&&f.backend.attempts==2&&f.backend.completed==1&&!f.textures->observe(active.texture,tf)&&!f.rasters->observe(active.raster,rf),"Main retry completes exactly one backend free and true resource retirement");empty(f);
 check(legacy_scene_cleanup_calls==0&&!f.main.scene,"resource prefix never invokes diagnostic Scene cleanup");
 const auto session=f.startup.game_session;f.startup.game_session.reset();words->word_64e290=77;check(f.aux->store_gate_from_source(88,af),"retained actual Session before missing-Main-Session control");
 check(!scene_bootstrap_required::continue_scene_reset_after_125d60(f.main,failure)&&words->word_64e290==77&&observe_aux(f).gate_word==88,"missing Main Session refuses before source stores");f.startup.game_session=session;
 bool thread_refused=false;std::thread other([&]{StartupFailure local;thread_refused=!scene_bootstrap_required::continue_scene_reset_after_125d60(f.main,local);});other.join();
 check(thread_refused&&words->word_64e290==77&&observe_aux(f).gate_word==88,"wrong-thread public Main resource prefix has no effects");
}
}

namespace mka::retail::renderer_required {
// Same narrow unused suffix boundaries as the renderer Texture component.
#define UNUSED(ID) bool construct_core_plugin_##ID(NativeRetailRendererCore&,RetailRendererCoreFailure&){return true;} void destroy_core_plugin_##ID(NativeRetailRendererCore&)noexcept{}
UNUSED(0409)
UNUSED(040b)
#undef UNUSED
void transform_point_exact(RetailRendererPoint3&,const RetailRendererPoint3&,const RetailRendererAffine&){std::abort();}
void transform_points_exact(std::span<RetailRendererPoint3>,std::span<const RetailRendererPoint3>,const RetailRendererAffine&){std::abort();}
void transform_vector_exact(RetailRendererPoint3&,const RetailRendererPoint3&,const RetailRendererAffine&){std::abort();}
void transform_vectors_exact(std::span<RetailRendererPoint3>,std::span<const RetailRendererPoint3>,const RetailRendererAffine&){std::abort();}
bool multiply_affines_19f680(RetailRendererAffine&,const RetailRendererAffine&,const RetailRendererAffine&,RetailRendererMatrixFailure&){std::abort();}
bool classify_matrix_1a0240(RetailRendererMatrixValue&,const RetailRendererMatrixTolerances&,RetailRendererMatrixFailure&){std::abort();}
bool invert_nonidentity_matrix_1a07a0(RetailRendererMatrixValue&,const RetailRendererMatrixValue&,RetailRendererMatrixFailure&){std::abort();}
}
namespace mka::retail::scene_bootstrap_required {
RetailStartupGate continue_first_scene_at_126420(NativeRetailMainState&,std::shared_ptr<NativeRetailRendererCore>,StartupFailure&){std::abort();}
bool continue_scene_reset_at_125d60(NativeRetailMainState&,StartupFailure& f){++legacy_scene_cleanup_calls;f={StartupError::memory_owners,"test forbids diagnostic Scene cleanup"};return false;}
}
int main(int argc,char**argv)try{
 std::puts("NATIVE_AUXILIARY_TEXTURE_READY");std::fflush(stdout);
 check(argc==3,"requires native content volume and exact independent reference TSV");const auto rows=reference_rows(argv[2]);
 {Fixture fixture(argv[1]);
  RetailAuxiliaryTextureFailure af;const auto birth=fixture.aux->observe(af);check(birth&&birth->gate_word==0&&!birth->has_texture&&!birth->has_cached_raster&&!birth->residency_retained,"actual Session auxiliary zero-fill birth");
  compare_reference(fixture,rows);refusal_and_lifetime(fixture,argv[1]);allocation_rollback(fixture);root_residency(fixture);residency_allocation_callout(fixture);actual_main_prefix(fixture);
 }
 allocation_retirement(argv[1]);
 callback_identity_retirement(argv[1]);direct_aux_session_drop(argv[1]);ordinary_journal_failure(argv[1]);diagnostic_profile_seal(argv[1]);
 check(backend_teardown_ok,"all unsealed component backend teardown calls admitted");
 std::printf("PASS_NATIVE_AUXILIARY_TEXTURE %u checks; 24 live/72 null-cache0 original-AOT projected rows; %u allocation cuts; actual resource prefix stops126F90; no GPU/fullcallee/physicalEE claim\n",checks,allocation_failures);return 0;
}catch(const std::exception&e){fail_after=-1;retire_on_allocation=nullptr;destroy_root_on_allocation=nullptr;std::fprintf(stderr,"FAIL native auxiliary texture: %s\n",e.what());return 1;}
