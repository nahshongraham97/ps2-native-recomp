#include "mka/retail_armory_rocks_emitter.hpp"
#include "mka/retail_armory_rocks_transform.hpp"
#include "mka/retail_armory_smoke_definition.hpp"
#include "mka/retail_ssf_bundle.hpp"
#include "mka/allocation_profile.hpp"
#include "mka/retail_game_pool.hpp"
#include "mka/retail_main.hpp"
#include "native_retail_startup.hpp"
#include "retail_armory_rocks_emitter_state.hpp" // Target PRIVATE source include.
#include <algorithm>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <stdexcept>
#include <string_view>
#include <type_traits>
#include <thread>
using namespace mka::retail;
namespace {
thread_local int fail_after=-1;
std::size_t checks{};
void check(bool yes,const char* why){++checks;if(!yes)throw std::runtime_error(why);}
std::uint32_t bits(float v){return std::bit_cast<std::uint32_t>(v);}
}
void* operator new(std::size_t n){if(fail_after==0)throw std::bad_alloc();if(fail_after>0)--fail_after;
 if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
namespace mka::retail {
// This definition exists ONLY in the immutable fixture TU. Constructed-state
// edges exercise control order using real owners/transforms; they are not a
// production asset/particle ingress or saved gameplay-equivalence evidence.
class NativeRetailArmoryRocksEmitterTestAccess final {
public:
 static auto& data(NativeRetailArmoryRocksEmitter& e){auto d=e.data_.lock();check(bool(d),"test actual required data lifetime");return *d;}
 static auto& scene(NativeRetailArmoryRocksEmitter& e){auto s=e.scene_.lock();check(bool(s),"test actual Scene lifetime");return *s;}
 static auto& state(NativeRetailArmoryRocksEmitter& e){auto s=scene(e).instances_;check(bool(s),"test real component storage");return *s;}
 static void clear(NativeRetailArmoryRocksEmitter& e){for(auto& b:state(e).primary)b.active=0;state(e).secondary.active=0;}
 static void control(NativeRetailArmoryRocksEmitter& e,std::size_t next,float timer,bool suppressed){
  auto& d=data(e);d.next_primary_=next;d.remaining_interval_=timer;d.suppressed_=suppressed;
 }
 static void append_primary(NativeRetailArmoryRocksEmitter& e,std::size_t which,RetailArmoryRockParticle p){
  auto& b=state(e).primary.at(which);check(b.active<b.particles.size(),"test constructed actual capacity");
  RetailArmoryRocksMotionFailure f;auto matrix=evaluate_retail_armory_rock_pose(
    {p.pose_stage,p.position,p.scale,p.angle_parameters_degrees},RetailArmoryRocksMotionPolicy::retained_aot_finite,f);
  check(bool(matrix),"test edge uses actual source-derived full transform");
  b.particles[b.active]=p;b.rendered[b.active]={*matrix,true};++b.active;
 }
 static auto required_data(NativeRetailArmoryRocksEmitter& e){return e.data_.lock();}
 static auto task(NativeRetailArmoryRocksEmitter& e){return e.task_.lock();}
 static float captured_y(NativeRetailArmoryRocksEmitter& e){return data(e).captured_background_local_y_;}
 static float cached_y(NativeRetailArmoryRocksEmitter& e){return scene(e).cached_position_.y;}
};
}
namespace {
struct Fixture {
 NativeRetailStartupState startup;
 mka::input::ControllerInput input;
 std::unique_ptr<NativeRetailMainState> main;
 std::shared_ptr<NativeRetailRendererCore> core;
 std::shared_ptr<NativeRetailRendererRasters> rasters;
 std::shared_ptr<NativeRetailRendererTextures> textures;
 std::shared_ptr<NativeRetailRendererMaterials> materials;
 std::shared_ptr<NativeRetailRendererFrames> frames;
 std::shared_ptr<NativeRetailRendererWorldModule> worlds;
 NativeRetailWorldHandle world_handle;
 std::shared_ptr<NativeRetailWorld> world;
 std::shared_ptr<RetailSceneResources> background;
 std::optional<RetailDecodedSsfScene> loaded;
 std::shared_ptr<NativeRetailArmoryRockRenderOwner> render;
 std::shared_ptr<NativeRetailArmoryRockSmokeOwner> smoke;
 std::shared_ptr<NativeRetailArmoryRocksSceneRegistration> registration,pending_registration;
 std::shared_ptr<NativeRetailArmoryRocksEmitter> emitter;
 NativeRetailTaskDomain* domain{};
 std::shared_ptr<NativeRetailInitialGameTasks> initial;
 std::shared_ptr<NativeRetailTaskObject> camera_task;
 static auto open(const std::filesystem::path& root){mka::content::ContentVolumeFailure f;
  auto result=mka::content::NativeContentVolume::open(root,f);check(bool(result),"emitter actual content volume");return std::move(*result);}
 explicit Fixture(const std::filesystem::path& root):startup(open(root),{}){
  StartupFailure sf;check(initialize_native_retail_game_session(startup,sf)&&initialize_retail_memory_owners(startup,sf),"emitter actual Session and memory owners");
  main=std::make_unique<NativeRetailMainState>(startup,input);
  RetailRendererAllocatorFailure af;auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);
  RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,cf);
  check(bool(core),"emitter actual Core");auto initialized=core->initialize_core(cf);
  check(initialized&&*initialized&&core->construct_diagnostic_services(cf),"emitter actual renderer modules");
  rasters=core->rasters(cf);textures=core->textures(cf);materials=core->materials(cf);frames=core->frames(cf);worlds=core->world_module(cf);
  RetailRendererWorldFailure wf;auto made=worlds->create_world(wf);check(bool(made),"emitter actual World");world_handle=*made;
  world=worlds->resolve_world(world_handle,wf);check(bool(world),"emitter resolved actual World");
  background=std::make_shared<RetailSceneResources>(rasters,textures,materials,frames,world);
  RetailSsfSceneSelection selection;selection.archive_resource_key="mkda.pak";selection.member.index=0;selection.section_index=0;
  selection.clump_resource.name="BACKGROUND";selection.atomic_index=103;selection.extra_atomic_indices={104};
  selection.texture_resource_indices={66,67,68,69,70};selection.render_policy=RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;
  selection.diagnostic_initial_visibility=false;
  selection.native_topology=RetailSsfNativeTopologyProfile::armory_background_single_dual_copy;
  RetailSceneArchiveFailure lf;loaded=load_retail_ssf_scene_from_archive(startup.content,selection,500,*rasters,*textures,*materials,*frames,*world,{},lf,*background);
  if(!loaded)std::fprintf(stderr,"emitter authentic BG decode refusal: %s\n",lf.operation);
  check(loaded&&loaded->loaded_atomic_bindings.size()==2,"emitter actual shared BG103/104 loader witnesses");
  RetailArmoryRockRenderFailure rf;std::shared_ptr<NativeRetailArmoryRockRenderOwner> render_pending;
  render=NativeRetailArmoryRockRenderOwner::create(startup.content,RetailArmoryRockRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8,{7,85},0x10000,
    rasters,textures,materials,frames,world,render_pending,rf);check(render&&!render_pending,"emitter actual six-mesh rock owner");
  mka::content::ContentVolumeFailure vf;auto file=startup.content.open_resource("mkda.pak",vf);RetailArchiveFailure ar;
  auto archive=file?NativeRetailArchive::open(std::move(*file),ar):nullptr;RetailSsfBundleFailure bf;
  auto bundle=archive?NativeRetailSsfBundle::open(*archive,0,bf):nullptr;auto script=bundle?bundle->copy_script_section(2,bf):std::nullopt;
  RetailArmorySmokeDefinitionFailure df;auto definition=script?NativeRetailArmorySmokeDefinition::decode(*script,df):std::nullopt;
  check(bool(definition),"emitter actual authenticated smoke definition");
  RetailArmoryRockSmokeFailure smf;std::shared_ptr<NativeRetailArmoryRockSmokeOwner> smoke_pending;
  smoke=NativeRetailArmoryRockSmokeOwner::create(startup.content,*definition,startup.game_session,
    RetailArmoryRockSmokePolicy::diagnostic_camera_facing_unlit_raw_rgba8,0x30000,rasters,textures,materials,frames,world,smoke_pending,smf);
  check(smoke&&!smoke_pending,"emitter actual smoke owner");
  // Explicit component reserve plan, not full GameRecord/profile initialization.
  // The ONE pool is retained by actual startup, Session list owners and registry.
  const auto reserve_plan=select_native_class_profile(0);
  check(!startup.game_pool,"emitter fixture begins without a duplicate task pool");
  RetailGamePoolFailure poolf;auto born_pool=NativeRetailGamePool::initialize(reserve_plan.object_counts.game_pool_records,poolf);
  check(bool(born_pool),"emitter actual source-profile component task pool birth");startup.game_pool=std::move(born_pool);
  RetailGameSessionFailure gf;
  check(startup.game_session->ensure_game_task_lists(startup.game_pool,gf)&&
    startup.game_session->ensure_initial_game_tasks(startup.game_pool,gf),"emitter actual same-pool list and initial-task owners");
  domain=startup.game_session->task_domain(gf);initial=startup.game_session->initial_game_tasks(gf);
  RetailInitialGameTaskFailure itf;RetailTaskDomainFailure tdf;auto pool=initial?initial->retained_pool(itf):nullptr;
  check(pool&&pool==startup.game_pool,"emitter list task and startup retain one actual pool");
  check(domain&&pool&&domain->reset_task_roots_from_12f0d0(pool,tdf),"emitter actual registry birth");
  check(startup.game_session->refresh_game_step_from_122ad0(gf),"emitter actual current-step producer");
  auto step=startup.game_session->game_step(gf);mka::game::MaterialMaintenanceFailure mf;auto snapshot=step?step->snapshot(mf):std::nullopt;
  check(snapshot&&snapshot->material.value.bits==0x3f800000u,"emitter actual selected Session unit step");
 }
 auto bind(RetailArmoryRocksEmitterFailure& f){return NativeRetailArmoryRocksSceneBinding::create(startup.game_session,render,frames,world,background,
  loaded->loaded_atomic_bindings[0],loaded->loaded_atomic_bindings[1],smoke,RetailArmoryRocksMotionPolicy::retained_aot_finite,
  RetailArmoryBackgroundPositionPolicy::source_constructor_position_only,pending_registration,f);}
 void start(){RetailArmoryRocksEmitterFailure f;registration=bind(f);check(registration&&!pending_registration,"emitter source registration and empty failed journal");
  check(!NativeRetailArmoryRocksEmitter::start_from_291c00(startup.game_session,registration->binding(),1,f)&&f.kind==RetailArmoryRocksEmitterError::unbound_level,"emitter refuses unbound level before publication");
  RetailInitialGameTaskFailure itf;camera_task=initial->publish_source_task(RetailInitialGameTaskBodyKind::camera_13c220,*domain,itf);check(bool(camera_task),"emitter actual5001 priority15 birth");
  emitter=NativeRetailArmoryRocksEmitter::start_from_291c00(startup.game_session,registration->binding(),2,f);check(bool(emitter),"emitter actualA010 source birth");}
 void tick(){RetailGameSessionFailure sf;check(startup.game_session->refresh_game_step_from_122ad0(sf),"emitter per-pass actual step refresh");
  RetailTaskDomainFailure f;check(domain->dispatch_first_root_zero_flags_from_12e4e0(f),"emitter actual ordered5001 thenA010 pass");}
 auto observe(){RetailArmoryRocksEmitterFailure f;auto o=emitter->observe(f);check(bool(o),"emitter live actual data observation");return *o;}
 void close(){RetailArmoryRocksEmitterFailure f;if(registration)check(registration->retire(f),"emitter Scene registration cleanup before modules");
  else{RetailArmoryRockSmokeFailure sf;RetailArmoryRockRenderFailure rf;RetailRendererWorldFailure wf;
   check(smoke->retire(sf)&&render->retire(rf)&&background->cleanup(wf),"emitter unbound caller-owned resources explicit cleanup");}
  if(camera_task){RetailTaskDomainFailure df;RetailTaskRegistryFailure rf;auto* r=domain->registry(df);check(r&&r->retire_link(camera_task,rf),"emitter actual5001 cleanup");}
  RetailRendererWorldFailure wf;check(worlds->destroy_world(world_handle,wf),"emitter actual World cleanup");}
};
RetailArmoryRockParticle falling(float z){RetailArmoryRockParticle p;p.mode=RetailArmoryRockMode::falling;p.scale={1,1,1};p.position={0,0,z};return p;}
struct PriorCallback final:NativeRetailObserverCallback {std::size_t invoked{};void invoke(const std::shared_ptr<NativeRetailObservedObject>&)override{++invoked;}};
struct ProbeObserved final:NativeRetailObservedObject {std::uint32_t cookie;explicit ProbeObserved(std::uint32_t c):cookie(c){}
 std::uint32_t source_cookie()const noexcept override{return cookie;}void cleanup_from_12fa00()override{cookie=0;}};
void verify_registration_refusal(Fixture& x){
 RetailInitialGameTaskFailure initialf;auto prior=std::make_shared<PriorCallback>();
 check(x.initial->bind_callback_from_native_source(RetailInitialGameTaskCallback::camera_13c540,prior,initialf),"emitter preexisting actual callback source binding");
 RetailGameSessionFailure sf;auto lists=x.startup.game_session->game_task_lists(sf);RetailGameTaskListFailure lf;
 auto root=lists->root(RetailGameTaskListRoot::e024,lf);RetailObserverListFailure of;
 const auto empty=root->observe(of);check(empty&&!empty->linked&&!empty->pending,"emitter initial actual e024 empty");
 RetailArmoryRocksEmitterFailure f;auto refused=x.bind(f);
 check(!refused&&!x.pending_registration&&f.kind==RetailArmoryRocksEmitterError::owner,"emitter occupied callback refuses final publication and rolls back its exact observer");
 bool saw_insert_failure=false;
 for(int n=0;n<64&&!saw_insert_failure;++n){
  fail_after=n;auto failed=x.bind(f);fail_after=-1;
  check(!failed&&!x.pending_registration,"emitter staged allocation failures retain no successful registration");
  saw_insert_failure=std::string_view(f.operation)=="Background actual e024 source registration failed";
  auto now=root->observe(of);check(now&&!now->linked&&!now->pending&&!now->after_effect_unknown,"emitter failed staging restores actual source root");
 }
 check(saw_insert_failure,"emitter allocation sweep reaches actual observer insertion refusal");
 RetailArmoryRockRenderFailure rf;RetailArmoryRockSmokeFailure smf;
 auto ro=x.render->observe(rf);auto so=x.smoke->observe(smf);
 check(ro&&!ro->retiring&&!ro->retired&&so&&x.loaded->loaded_atomic_bindings[0].validate(*x.world,*x.frames,rf.world),
   "emitter unpublished refusal preserves caller render smoke and Background ownership");
 RetailTaskDomainFailure df;auto cookie=x.domain->next_cookie_from_130a50(df);check(cookie&&*cookie,"emitter callback probe actual Domain cookie");
 auto probe=std::make_shared<ProbeObserved>(*cookie);auto link=root->insert_owned_argument_from_12fee0(probe,of);check(bool(link),"emitter exact callback probe registration");
 check(x.initial->run_source_body(RetailInitialGameTaskBodyKind::camera_13c220,{},initialf)&&prior->invoked==1,
   "emitter occupied and failed-insertion refusals preserve original callback target");
 check(root->retire_link_from_12fa00(link,of),"emitter callback probe exact retirement");
 check(x.initial->release_callback_if_same_from_native_source(RetailInitialGameTaskCallback::camera_13c540,prior,initialf),"emitter test relinquishes only its exact prior callback");
}
void verify_source_control(const std::filesystem::path& root){
 Fixture x(root);verify_registration_refusal(x);x.start();RetailArmoryRocksEmitterFailure f;auto born=x.observe();
 const auto binding=x.registration->binding();auto required_data=NativeRetailArmoryRocksEmitterTestAccess::required_data(*x.emitter);
 check(bool(required_data),"emitter foreign-thread probe retains actual required data");
 const auto binding_cookie=binding->source_cookie(),data_cookie=required_data->source_cookie();
 check(binding_cookie&&data_cookie,"emitter owner-thread source cookies begin live");
 std::uint32_t foreign_binding_cookie=1,foreign_data_cookie=1;
 std::thread foreign([&]{foreign_binding_cookie=binding->source_cookie();foreign_data_cookie=required_data->source_cookie();});
 foreign.join(); // No mutable owner fields are inspected while the worker runs.
 check(foreign_binding_cookie==0&&foreign_data_cookie==0,"emitter foreign thread cannot read mutable Binding or required-data cookie");
 check(binding->source_cookie()==binding_cookie&&required_data->source_cookie()==data_cookie,"emitter foreign cookie refusal preserves owner-thread identities");
 check(born.next_primary==0&&bits(born.remaining_interval)==0&&!born.suppressed&&born.secondary_active==0&&
   std::all_of(born.primary_active.begin(),born.primary_active.end(),[](auto n){return n==0;}),"emitter exact source zero-active birth");
 x.tick();auto first=x.observe();check(first.next_primary==1&&first.primary_active[0]==1,"emitter public path emits and advances round-robin");
 check(x.emitter->apply_callback31(false,f)&&x.observe().suppressed,"emitter callback31 zero suppresses only new primary emission");
 NativeRetailArmoryRocksEmitterTestAccess::control(*x.emitter,1,2,true);x.tick();auto suppressed=x.observe();
 check(suppressed.next_primary==1&&suppressed.primary_active[0]==1&&bits(suppressed.remaining_interval)==0x3f800000u,"emitter subtracts Session step before suppression");
 check(x.emitter->apply_callback31(true,f)&&!x.observe().suppressed,"emitter callback31 nonzero resumes emission");
 // Constructed-state component boundary, separately from normal source birth.
 auto& e=*x.emitter;NativeRetailArmoryRocksEmitterTestAccess::clear(e);
 for(unsigned i=0;i<7;++i)NativeRetailArmoryRocksEmitterTestAccess::append_primary(e,2,falling(0));
 NativeRetailArmoryRocksEmitterTestAccess::control(e,2,0,false);x.tick();auto full=x.observe();
 check(full.primary_active[2]==7&&full.next_primary==2&&bits(full.remaining_interval)==0xbf800000u,"emitter full selected batch skips append round-robin and interval reset");
 NativeRetailArmoryRocksEmitterTestAccess::clear(e);
 NativeRetailArmoryRocksEmitterTestAccess::append_primary(e,0,falling(-22));
 NativeRetailArmoryRocksEmitterTestAccess::append_primary(e,0,falling(-21.5f));
 NativeRetailArmoryRocksEmitterTestAccess::control(e,0,2,true);
 RetailGameSessionFailure rgf;RetailRandomFailure seedf;auto random=x.startup.game_session->random(rgf);
 check(random&&random->seed(1,seedf),"emitter constructed edge explicit native diagnostic RNG seed");
 RetailArmoryRockSmokeFailure smf;for(unsigned i=0;i<6;++i){auto spawn=x.smoke->spawn({0,0,-22},smf);check(spawn&&*spawn,"emitter constructed impact uses actual smoke pool");}
 auto exhausted=x.smoke->spawn({0,0,-22},smf);check(exhausted&&!*exhausted,"emitter actual smoke pool exhaustion distinguished from failure");
 RetailRendererFrameFailure ff;const auto background=x.loaded->loaded_atomic_bindings[0].frame();
 const auto before=x.frames->observe(background,ff);check(bool(before),"emitter actual Background local Frame before impact");
 x.tick();auto impact=x.observe();auto& state=NativeRetailArmoryRocksEmitterTestAccess::state(e);
 check(impact.primary_active[0]==1&&bits(state.primary[0].particles[0].position.z)==0xc1ac0000u,"emitter swap-last removal skips moved rock until next callback");
 check(impact.secondary_active==7&&std::all_of(state.secondary.particles.begin(),state.secondary.particles.begin()+7,
   [](const auto& p){return p.pose_stage==RetailArmoryRockPoseStage::scaled_euler;}),"emitter genuine smoke exhaustion still spawns seven fragments and updates them same callback");
 auto after=x.frames->observe(background,ff);check(after&&after->modelling.affine==before->modelling.affine&&after->modelling.properties==before->modelling.properties,"emitter A010 caches localY without prematurely flushing actual Frame");
 const auto impact_y=NativeRetailArmoryRocksEmitterTestAccess::cached_y(e);
 check(bits(impact_y)!=bits(NativeRetailArmoryRocksEmitterTestAccess::captured_y(e)),"emitter selected impact vector has measurable cached localY displacement");
 x.tick();auto next=x.frames->observe(background,ff);check(next&&bits(next->modelling.affine.translation.y)==bits(impact_y),"emitter next eligible5001 consumes precedingA010 cachedY");
 check(x.observe().primary_active[0]==0,"emitter skipped moved rock removes on following callback");
 const auto second_impact=NativeRetailArmoryRocksEmitterTestAccess::cached_y(e);x.tick();
 check(bits(NativeRetailArmoryRocksEmitterTestAccess::cached_y(e))==bits(NativeRetailArmoryRocksEmitterTestAccess::captured_y(e)),"emitter pre-update empty primary count restores captured localY only on following callback");
 auto restored_later=x.frames->observe(background,ff);check(restored_later&&bits(restored_later->modelling.affine.translation.y)==bits(second_impact),"emitter restoration remains cached until next5001 pass");
 x.tick();auto restored=x.frames->observe(background,ff);check(restored&&bits(restored->modelling.affine.translation.y)==bits(NativeRetailArmoryRocksEmitterTestAccess::captured_y(e)),"emitter actual5001 writes restored Background localY");
 // Direct close is not source-current release. Prove refusal preserves the
 // exact live link/body/resources before the genuine component reset phase.
 RetailTaskDomainFailure retirement_df;RetailTaskRegistryFailure retirement_rf;
 auto* registry=x.domain->registry(retirement_df);auto source_task=NativeRetailArmoryRocksEmitterTestAccess::task(e);
 const auto world_before_guard=x.world->scene_objects();
 const auto before_guard=registry?registry->observe(retirement_rf):std::nullopt;
 check(before_guard&&source_task&&before_guard->ordered.size()==2&&before_guard->retained_links==0&&before_guard->pending_links==0,
   "emitter preclose has only actual5001 andA010 live source links");
 check(std::all_of(before_guard->ordered.begin(),before_guard->ordered.end(),[&](const auto& row){
   return (row.object==x.camera_task&&row.kind==0x5001)||(row.object==source_task&&row.kind==0xa010);}),
   "emitter explicit12F030 component root contains no unrelated tasks");
 for(const auto flags:{std::uint8_t(1),std::uint8_t(2),std::uint8_t(0x80)}){
  check(registry->store_link_flags_from_source(source_task,flags,retirement_rf),"emitter test actual active-link flag producer");
  const auto forbidden=registry->task_payload_release_allowed_from_12ee70(source_task,retirement_rf);
  check(!forbidden&&retirement_rf.kind==RetailTaskRegistryError::unsupported_source_branch&&
    std::string_view(retirement_rf.operation)=="12EE70 native retirement nonzero active link flags unbound",
    "emitter retirement preflight refuses every selected nonzero link mode by name");
  check(registry->store_link_flags_from_source(source_task,0,retirement_rf),"emitter test restores actual zero-link policy");
 }
 auto camera_release=registry->task_payload_release_allowed_from_12ee70(x.camera_task,retirement_rf);
 check(camera_release&&*camera_release,"emitter noncurrent plain5001 source cleanup guard permits release");
 check(registry->store_object_retention_flag2_from_source(x.camera_task,true,retirement_rf),"emitter test actual retention-bit producer");
 camera_release=registry->task_payload_release_allowed_from_12ee70(x.camera_task,retirement_rf);
 check(camera_release&&!*camera_release,"emitter actual retentionbit2 blocks read-only source release predicate");
 check(registry->store_object_retention_flag2_from_source(x.camera_task,false,retirement_rf),"emitter test restores original5001 retention policy");
 check(!x.emitter->retire_task(f)&&f.kind==RetailArmoryRocksEmitterError::cleanup,
   "emitter current source guard refuses direct retirement before destructive unlink");
 const auto after_guard=registry->observe(retirement_rf);
 check(after_guard&&after_guard->ordered.size()==before_guard->ordered.size()&&after_guard->retained_links==0&&after_guard->pending_links==0&&
   !after_guard->after_effect_unknown&&std::equal(before_guard->ordered.begin(),before_guard->ordered.end(),after_guard->ordered.begin(),
    [](const auto& a,const auto& b){return a.object==b.object&&a.object_cookie==b.object_cookie&&a.cached_cookie==b.cached_cookie;}),
   "emitter guarded refusal preserves exact active task lifetimes and links");
 check(bool(x.emitter->observe(f)),"emitter guarded direct close preserves live body/data");
 check(x.world->scene_objects().size()==world_before_guard.size()&&
   std::equal(world_before_guard.begin(),world_before_guard.end(),x.world->scene_objects().begin(),
    [](const auto& a,const auto& b){return a.identity.same_identity(b.identity)&&a.visible==b.visible&&a.source_queue_key==b.source_queue_key;}),
   "emitter guarded direct close preserves exact actual World resource identities and visibility");
 // Explicit source186328/12F030 COMPONENT preclose only. This does not
 // pretend125D60 itself cancels tasks or implement full1861B0 owner order.
 check(x.domain->cancel_first_root_from_12f030(retirement_df),"emitter explicit source12F030 component preclose");
 const auto cancelled=registry->observe(retirement_rf);
 check(cancelled&&cancelled->ordered.empty()&&!cancelled->retained_links&&!cancelled->pending_links,
   "emitter actual5001 cleanup");
 x.camera_task.reset(); // Completed source cleanup is not retried as stale.
 check(!x.emitter->observe(f)&&f.kind==RetailArmoryRocksEmitterError::retired,
   "emitter source12F030 actually retiresA010 body/data before resource cleanup");
 check(x.emitter->retire_task(f),"emitter actualA010 data and body retirement");
 RetailArmoryRockRenderFailure survived_rf;auto surviving_render=x.render->observe(survived_rf);auto surviving_smoke=x.smoke->observe(smf);
 check(surviving_render&&!surviving_render->retired&&!surviving_render->retiring&&surviving_smoke&&
   x.loaded->loaded_atomic_bindings[0].validate(*x.world,*x.frames,survived_rf.world),
   "emitter task-data cleanup preserves independently Scene-owned render smoke and Background resources");
 x.close();check(x.emitter->apply_callback31(false,f),"emitter stale source task normal absence after actual cleanup");
 check(!x.emitter->observe(f)&&f.kind==RetailArmoryRocksEmitterError::retired,"emitter task-data retirement is independent and observable");
}
}
static_assert(!std::is_copy_constructible_v<NativeRetailArmoryRocksSceneBinding>);
static_assert(!std::is_copy_constructible_v<NativeRetailArmoryRocksEmitterData>);
static_assert(!std::is_copy_constructible_v<NativeRetailArmoryRocksEmitter>);
int main(int argc,char**argv){try{
 check(argc==2,"emitter requires original content volume only");
 std::puts("NATIVE_ARMORY_ROCKS_EMITTER_READY");verify_source_control(argv[1]);
 std::printf("PASS actual Armory emitter component %zu checks\n",checks);return 0;
}catch(const std::exception& e){std::fprintf(stderr,"FAIL %s\n",e.what());return 1;}}
