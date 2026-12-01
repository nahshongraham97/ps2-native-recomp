#include "mka/retail_armory_rocks_emitter.hpp"
#include "mka/retail_armory_smoke_definition.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_scene_owners.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_display_service.hpp"
#include "mka/retail_renderer_allocator.hpp"
#include "mka/allocation_profile.hpp"
#include "mka/retail_ssf_bundle.hpp"
#include "native_retail_startup.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <new>
#include <stdexcept>
#include <vector>
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <GL/gl.h>
using namespace mka::retail;
namespace {
thread_local int fail_after=-1;
std::size_t checks{};
void check(bool ok,const char* why){++checks;if(!ok)throw std::runtime_error(why);}
}
void* operator new(std::size_t n){if(fail_after==0)throw std::bad_alloc();if(fail_after>0)--fail_after;
 if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
namespace {
constexpr int width=1024,height=768;
struct Pixels {std::vector<unsigned char> color;std::vector<float> depth;};
struct EffectsResult {std::size_t primary{},secondary{},smoke{},displaced{},rock_depth{},smoke_color{};};
struct Fixture {
 NativeRetailStartupState startup;
 mka::input::ControllerInput input;
 std::unique_ptr<NativeRetailMainState> main;
 std::shared_ptr<NativeRetailRendererCore> core;
 RetailRendererCoreFailure cf;
 Fixture(const std::filesystem::path& root):startup([&]{
  mka::content::ContentVolumeFailure f;auto v=mka::content::NativeContentVolume::open(root,f);
  check(bool(v),"effects authentic native content volume");return std::move(*v);}(),{}){
  StartupFailure f;check(initialize_native_retail_game_session(startup,f)&&initialize_retail_memory_owners(startup,f),"effects actual Session and memory owners");
  main=std::make_unique<NativeRetailMainState>(startup,input);
  RetailRendererAllocatorFailure af;auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);
  core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,cf);
  check(bool(core),"effects actual native renderer Core");auto initialized=core->initialize_core(cf);
  check(initialized&&*initialized&&core->construct_registered(cf),"effects actual renderer modules");
  RetailGameSessionFailure gf;RetailCameraWorldFailure wf;auto camera=startup.game_session->render_cameras(gf);
  check(camera&&camera->store_initial_count_from_127260(wf),"effects actual persistent camera count");
 }
 auto counts(){
  auto frames=core->frames(cf);auto cameras=core->camera_module(cf);auto rasters=core->rasters(cf);
  RetailRendererFrameFailure ff;RetailRendererCameraFailure cf2;RetailRendererRasterFailure rf;
  auto fo=frames->observe_module(ff);auto co=cameras->live_base_cameras(cf2);auto ro=rasters->live_rasters(rf);
  check(fo&&co&&ro,"effects actual resource counts");
  return std::array<std::size_t,7>{fo->live_base_frames,fo->dirty_roots,*co,*ro,
   core->textures(cf)->active_count(),core->materials(cf)->active_count(),core->world_module(cf)->active_count()};
 }
};
std::size_t changed(const Pixels&a,const Pixels&b){
 check(a.color.size()==b.color.size(),"effects readback extents");std::size_t n=0;
 for(std::size_t i=0;i<a.depth.size();++i)if(!std::equal(a.color.begin()+i*4,a.color.begin()+i*4+3,b.color.begin()+i*4))++n;return n;
}
Pixels capture(Fixture& x,const std::shared_ptr<NativeOffscreenDisplayService>& display,bool prepare=true){
 auto& scene=*x.main->scene;RetailArmoryRockSmokeFailure smoke;
 check(display->is_context_current()&&wglGetCurrentContext()&&wglGetCurrentDC()&&glGetError()==GL_NO_ERROR,"effects capture uses actual current display context without incoming GL errors");
 if(prepare)check(scene.armory_rocks_smoke->prepare_diagnostic_billboards(*scene.cameras,scene.camera_init->primary.camera,smoke),"effects actual camera-facing smoke preparation");
 glEnable(GL_CULL_FACE);glCullFace(GL_FRONT);glFrontFace(GL_CW);glEnable(GL_ALPHA_TEST);glAlphaFunc(GL_NEVER,.375f);
 glDisable(GL_BLEND);glBlendFunc(GL_ONE,GL_ZERO);glEnable(GL_DEPTH_TEST);glDepthMask(GL_TRUE);glDepthFunc(GL_GREATER);
 StartupFailure sf;const auto rendered=main_binding::render_retail_frame(*x.main,sf);
 if(!rendered)std::fprintf(stderr,"effects render refusal: %s\n",sf.operation);
 check(rendered,"effects actual Main scene submission");
 GLint cull{},front{},alpha{},src{},dst{},depth_func{};GLfloat ref{};GLboolean depth_write{};
 glGetIntegerv(GL_CULL_FACE_MODE,&cull);glGetIntegerv(GL_FRONT_FACE,&front);glGetIntegerv(GL_ALPHA_TEST_FUNC,&alpha);
 glGetFloatv(GL_ALPHA_TEST_REF,&ref);glGetIntegerv(GL_BLEND_SRC,&src);glGetIntegerv(GL_BLEND_DST,&dst);glGetBooleanv(GL_DEPTH_WRITEMASK,&depth_write);glGetIntegerv(GL_DEPTH_FUNC,&depth_func);
 check(glIsEnabled(GL_CULL_FACE)&&cull==GL_FRONT&&front==GL_CW&&glIsEnabled(GL_ALPHA_TEST)&&alpha==GL_NEVER&&ref==.375f&&
  !glIsEnabled(GL_BLEND)&&src==GL_ONE&&dst==GL_ZERO&&glIsEnabled(GL_DEPTH_TEST)&&depth_write&&depth_func==GL_GREATER,"effects selected caller GL state restoration");
 check(display->is_context_current(),"effects Main retains actual display context");
 RetailRendererCameraFailure cf;check(scene.cameras->begin_update(scene.camera_init->primary.camera,cf),"effects actual camera readback target");
 Pixels p;p.color.resize(width*height*4);p.depth.resize(width*height);
 glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,p.color.data());glReadPixels(0,0,width,height,GL_DEPTH_COMPONENT,GL_FLOAT,p.depth.data());
 display->record_diagnostic_readback(1);
 check(scene.cameras->end_update(scene.camera_init->primary.camera,cf)&&glGetError()==GL_NO_ERROR,"effects readback has no GL errors");
 check(!scene.cameras->is_updating(scene.camera_init->primary.camera,cf)&&display->is_context_current(),"effects actual camera readback pass is explicitly ended");return p;
}
EffectsResult run(const std::filesystem::path& root,const std::shared_ptr<NativeOffscreenDisplayService>& display){
 Fixture x(root);const auto baseline=x.counts();x.main->scene=std::make_shared<NativeRetailSceneOwners>();auto& config=x.main->scene->config;
 config.viewport_width=width;config.viewport_height=height;config.near_clip=.01f;config.far_clip=2000;config.display=display;config.call_show_raster=false;
 config.clear_color={.1f,.2f,.3f,1};
 RetailSsfSceneSelection selection;selection.archive_resource_key="mkda.pak";selection.member.index=0;selection.section_index=0;
 selection.clump_resource.name="BACKGROUND";selection.atomic_index=103;selection.extra_atomic_indices={104};
 selection.texture_resource_indices={66,67,68,69,70};selection.render_policy=RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;
 selection.native_topology=RetailSsfNativeTopologyProfile::armory_background_single_dual_copy;
 config.ssf_scene=selection;StartupFailure sf;
 const auto loaded=scene_bootstrap_required::continue_first_scene_at_225d40(*x.main,x.core,sf);
 if(loaded!=RetailStartupGate::ready)std::fprintf(stderr,"effects Background load refusal: %s\n",sf.operation);
 check(loaded==RetailStartupGate::ready,"effects225D40 authentic Background103/104 native shared graph");
 auto& scene=*x.main->scene;
 check(scene.ssf_data&&scene.ssf_data->loaded_atomic_bindings.size()==2&&scene.stream_resources,"effects actual loader-owned Background witnesses");
 RetailRendererFrameFailure ff;
 check(scene.frames->set_modelling(scene.camera_init->primary.frame,{{{1,0,0},{0,1,0},{0,0,1},{0,3,-40}},0},ff),"effects explicitly diagnostic fixed camera");
 mka::content::ContentVolumeFailure vf;auto file=x.startup.content.open_resource("mkda.pak",vf);
 RetailArchiveFailure ar;auto archive=file?NativeRetailArchive::open(std::move(*file),ar):nullptr;check(bool(archive),"effects authentic PAK smoke definition");
 RetailSsfBundleFailure bf;auto bundle=NativeRetailSsfBundle::open(*archive,0,bf);auto script=bundle?bundle->copy_script_section(2,bf):std::nullopt;
 RetailArmorySmokeDefinitionFailure df;auto definition=script?NativeRetailArmorySmokeDefinition::decode(*script,df):std::nullopt;
 check(bool(definition),"effects bounded authenticated real Armory smoke program");
 RetailArmoryRockRenderFailure rf;std::shared_ptr<NativeRetailArmoryRockRenderOwner> render_pending;
 scene.armory_rocks_render=NativeRetailArmoryRockRenderOwner::create(x.startup.content,RetailArmoryRockRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8,
  {7,85},0x10000,scene.rasters,scene.textures,scene.materials,scene.frames,scene.world,render_pending,rf);
 check(scene.armory_rocks_render&&!render_pending,"effects actual Armory six rock meshes and instance roots");
 RetailArmoryRockSmokeFailure smf;std::shared_ptr<NativeRetailArmoryRockSmokeOwner> smoke_pending;
 const auto before_failed_smoke=x.counts();fail_after=0;auto failed=NativeRetailArmoryRockSmokeOwner::create(x.startup.content,*definition,x.startup.game_session,
  RetailArmoryRockSmokePolicy::diagnostic_camera_facing_unlit_raw_rgba8,0x30000,scene.rasters,scene.textures,scene.materials,scene.frames,scene.world,smoke_pending,smf);
 fail_after=-1;check(!failed&&!smoke_pending&&smf.kind==RetailArmoryRockSmokeError::content&&smf.operation&&*smf.operation&&x.counts()==before_failed_smoke,"effects content-open allocation refusal retains no partial smoke ownership");
 scene.armory_rocks_smoke=NativeRetailArmoryRockSmokeOwner::create(x.startup.content,*definition,x.startup.game_session,
  RetailArmoryRockSmokePolicy::diagnostic_camera_facing_unlit_raw_rgba8,0x30000,scene.rasters,scene.textures,scene.materials,scene.frames,scene.world,smoke_pending,smf);
 check(scene.armory_rocks_smoke&&!smoke_pending,"effects actual smoke owner");
 // Explicit component initialization only: the getters below do not birth
 // persistent task owners. Reuse the verified profile0 reserve without calling
 // full130350 startup, whose other required owners are outside this fixture.
 RetailGamePoolFailure poolf;const auto profile=select_native_class_profile(0);
 check(!x.startup.game_pool,"effects component actual shared game pool initially unborn");
 x.startup.game_pool=NativeRetailGamePool::initialize(profile.object_counts.game_pool_records,poolf);
 check(x.startup.game_pool&&x.startup.game_pool->observe(poolf)->configured_initial_records==profile.object_counts.game_pool_records,"effects component creates one actual profile0 game pool reserve");
 RetailGameSessionFailure gf;
 check(x.startup.game_session->ensure_game_task_lists(x.startup.game_pool,gf)&&x.startup.game_session->ensure_initial_game_tasks(x.startup.game_pool,gf),"effects component births actual persistent task lists and initial-task owner");
 auto* domain=x.startup.game_session->task_domain(gf);auto lists=x.startup.game_session->game_task_lists(gf);
 auto initial=x.startup.game_session->initial_game_tasks(gf);RetailInitialGameTaskFailure initialf;RetailTaskDomainFailure domainf;
 auto pool=initial?initial->retained_pool(initialf):nullptr;
 check(lists&&initial&&pool==x.startup.game_pool&&initial->same_lists(lists,initialf)&&initial->same_pool(pool,initialf),"effects component task owners share the one actual startup game pool");
 check(domain&&pool&&domain->reset_task_roots_from_12f0d0(pool,domainf),"effects actual single source task registry birth");
 check(x.startup.game_session->refresh_game_step_from_122ad0(gf),"effects same Session current step producer");
 mka::game::MaterialMaintenanceFailure stepf;auto step_owner=x.startup.game_session->game_step(gf);auto step=step_owner?step_owner->snapshot(stepf):std::nullopt;
 check(step&&step->material.value.bits==0x3f800000u,"effects actual source current-step producer yields unit step for this Session policy");
 RetailArmoryRocksEmitterFailure ef;
 check(!scene.armory_rocks_registration,"effects new Scene registration owner initially empty");
 std::shared_ptr<NativeRetailArmoryRocksSceneRegistration> registration_pending;
 const auto registration=NativeRetailArmoryRocksSceneBinding::create(x.startup.game_session,scene.armory_rocks_render,scene.frames,scene.world,scene.stream_resources,
  scene.ssf_data->loaded_atomic_bindings[0],scene.ssf_data->loaded_atomic_bindings[1],scene.armory_rocks_smoke,
  RetailArmoryRocksMotionPolicy::retained_aot_finite,RetailArmoryBackgroundPositionPolicy::source_constructor_position_only,registration_pending,ef);
 // Keep a failed publication's actual journal in the Scene BEFORE reporting
 // failure. Do not assign a null return over the failed_registration outarg.
 scene.armory_rocks_registration=registration?registration:registration_pending;
 if(!registration)std::fprintf(stderr,"effects Background binding refusal: %s\n",ef.operation);
 check(registration&&!registration_pending,"effects actual Background/e024 source registration without pending failed cleanup");
 auto camera_task=initial->publish_source_task(RetailInitialGameTaskBodyKind::camera_13c220,*domain,initialf);
 check(bool(camera_task),"effects actual5001 priority15 producer");
 scene.armory_rocks_emitter=NativeRetailArmoryRocksEmitter::start_from_291c00(x.startup.game_session,scene.armory_rocks_registration->binding(),2,ef);
 check(bool(scene.armory_rocks_emitter),"effects actualA010 emitter startup");
 const auto empty=capture(x,display);
 check(std::count_if(empty.depth.begin(),empty.depth.end(),[](float d){return d<.9999f;})>0,"effects authentic Background depth-written pixels");
 std::puts("NATIVE_ARMORY_ROCK_EFFECTS_GPU_READY");std::fflush(stdout);
 std::size_t max_primary=0,max_secondary=0,max_smoke=0,displaced=0,rock_depth_pixels=0,smoke_color_pixels=0;Pixels early;bool got_early=false;
 for(unsigned tick=0;tick<500;++tick){
  check(x.startup.game_session->refresh_game_step_from_122ad0(gf),"effects actual per-pass current-step refresh");
  const auto current_step=step_owner->snapshot(stepf);check(current_step&&current_step->material.value.bits==step->material.value.bits,"effects callbacks share the actual selected Session step");
  if(tick==100)check(scene.armory_rocks_emitter->apply_callback31(false,ef),"effects actual callback31 suppresses only new primary birth");
  if(tick==300)check(scene.armory_rocks_emitter->apply_callback31(true,ef),"effects actual callback31 resumes new primary birth");
  const auto ok=domain->dispatch_first_root_zero_flags_from_12e4e0(domainf);
  if(!ok)std::fprintf(stderr,"effects task refusal tick%u: %s\n",tick,domainf.operation);
  check(ok,"effects actual ordered5001 thenA010 task dispatch");
  // Per-resource source2FF210 cadence, explicitly component-only. Full2FF060
  // global group admission is still unbound; this never pretends to dispatch it.
  check(scene.armory_rocks_smoke->update_owned_resource_from_2ff210(smf),"effects fixed smoke resource step");
  auto ro=scene.armory_rocks_render->observe(rf);auto so=scene.armory_rocks_smoke->observe(smf);
  check(ro&&so,"effects current owner observations");max_primary=std::max(max_primary,ro->primary_active);
  max_secondary=std::max(max_secondary,ro->secondary_active);max_smoke=std::max(max_smoke,so->live_particles);
  if((ro->primary_active&&rock_depth_pixels<4)||(so->live_particles&&smoke_color_pixels<16)){
   check(scene.armory_rocks_smoke->prepare_diagnostic_billboards(*scene.cameras,scene.camera_init->primary.camera,smf),"effects real particle geometry before isolated readback");
   // Diagnostic visibility masks isolate real object contributions without
   // changing any produced particle, matrix, vertex, texture or game state.
   const auto saved=scene.world->scene_objects();RetailRendererWorldFailure maskf;
   const auto mask=[&](unsigned family){for(const auto& object:saved){
    const bool member=family==1?(object.id>=0x10000&&object.id<0x10000+127):family==2?(object.id>=0x30000&&object.id<0x30000+12):false;
    const std::array one{object.identity};check(scene.world->set_scene_object_submission(one,{object.visible&&member,object.source_queue_key},maskf),"effects diagnostic mask uses exact live object identity");}};
   mask(0);const auto blank=capture(x,display,false);
   if(ro->primary_active&&rock_depth_pixels<4){mask(1);const auto rocks=capture(x,display,false);rock_depth_pixels=std::count_if(rocks.depth.begin(),rocks.depth.end(),[](float d){return d<.9999f;});}
   if(so->live_particles&&smoke_color_pixels<16){mask(2);const auto smoke_pixels=capture(x,display,false);smoke_color_pixels=changed(blank,smoke_pixels);}
   for(const auto& object:saved){const std::array one{object.identity};check(scene.world->set_scene_object_submission(one,{object.visible,object.source_queue_key},maskf),"effects diagnostic contribution masks restore exact produced visibility");}
  }
  if(tick==1||tick==35||tick==100||tick==180||tick==300||tick==499){
   auto pixels=capture(x,display);displaced+=changed(empty,pixels);
   if(!got_early&&ro->primary_active){early=std::move(pixels);got_early=true;}
   else if(got_early)displaced+=changed(early,pixels);
  }
 }
 check(max_primary>0&&max_secondary>0&&max_smoke>0,"effects authentic emitter reaches primary fragments and smoke");
 check(rock_depth_pixels>=4,"effects actual rock mesh GPU depth contribution");
 check(smoke_color_pixels>=16,"effects actual smoke GPU color contribution");
 check(got_early&&displaced>10,"effects several source game steps cause measurable GPU pixel displacement");
 // Explicit component task preclose at the source186328->12F030 service.
 // Original125D60 only clears five words; this fixture does not claim full
 //1861B0 ordering or install a universal cancel-all in that scalar helper.
 RetailTaskRegistryFailure preclosef;auto* registry=domain->registry(domainf);
 const auto before_tasks=registry?registry->observe(preclosef):std::nullopt;
 check(before_tasks&&before_tasks->ordered.size()==2&&before_tasks->ordered[0].kind==0x5001&&
  before_tasks->ordered[1].kind==0xa010&&!before_tasks->retained_links&&!before_tasks->pending_links&&!before_tasks->after_effect_unknown,
  "effects task preclose root contains only this fixture's actual5001 andA010");
 check(domain->cancel_first_root_from_12f030(domainf),"effects explicit source12F030 component task preclose");
 const auto after_tasks=registry->observe(preclosef);
 check(after_tasks&&after_tasks->ordered.empty()&&!after_tasks->retained_links&&!after_tasks->pending_links&&!after_tasks->after_effect_unknown,
  "effects actual12F030 releases both task payloads and links before resource reset");
 camera_task.reset(); // Actual source service completed, never retire a stale link again.
 check(scene.armory_rocks_emitter->retire_task(ef),"effects task preclose makes actualA010 retirement idempotent");
 const auto held_world=scene.world;auto held_frames=scene.frames;const auto old_frames=scene.stream_resources->frames;
 const auto held_smoke=scene.armory_rocks_smoke;const auto held_render=scene.armory_rocks_render;
 const auto held_registration=scene.armory_rocks_registration;
 std::vector<GLuint> textures;for(const auto& entry:scene.world->gpu_texture_cache())textures.push_back(GLuint(entry.gl_texture_id));
 check(!textures.empty(),"effects actual World owns uploaded native GL textures before teardown");
 for(auto t:textures)check(t!=0&&glIsTexture(t)==GL_TRUE,"effects actual live GL texture witness before cleanup");
 RetailRendererWorldFailure displayf;check(held_world->gpu_display(displayf).get()==display.get(),"effects GPU journal belongs to the actual fixture display");
 RetailRendererWorldFailure wf;auto borrow=held_world->begin_scene_submission(held_world,wf);check(bool(borrow),"effects actual submission borrow at125D60");
 check(!scene_bootstrap_required::continue_scene_reset_at_125d60(*x.main,sf)&&x.main->scene,"effects125D60 refusal retains actual Scene journal");
 borrow.reset();
 // A genuine missing-current-context refusal is separate from a World borrow.
 // Earlier source/resource retirement may already have taken effect; the
 // strong Scene and remaining GPU journal must stay available for retry.
 DisplayServiceFailure contextf;
 check(display->release_context(contextf)&&!display->is_context_current()&&!wglGetCurrentContext(),"effects release actual context before teardown refusal control");
 check(!scene_bootstrap_required::continue_scene_reset_at_125d60(*x.main,sf)&&x.main->scene&&sf.operation&&*sf.operation,"effects125D60 missing-context refusal retains remaining Scene cleanup journal");
 check(display->acquire_context(contextf)&&display->is_context_current(),"effects reacquire original actual display context for cleanup retry");
 for(auto t:textures)check(glIsTexture(t)==GL_TRUE,"effects refused GPU cleanup retains actual GL texture ownership");
 check(scene_bootstrap_required::continue_scene_reset_at_125d60(*x.main,sf)&&!x.main->scene,"effects125D60 explicit cleanup retry retires all resources");
 RetailGamePoolFailure final_pool_failure;const auto final_pool=x.startup.game_pool->observe(final_pool_failure);
 check(final_pool&&final_pool->active_records==0,"effects source task and observer link leases return to the actual shared pool");
 for(auto t:textures)check(glIsTexture(t)==GL_FALSE,"effects125D60 actual GL texture deletion");
 for(auto h:old_frames)check(!held_frames->observe(h,ff),"effects125D60 invalidates actual source frame handles");
 check(held_smoke->observe(smf)&&held_smoke->observe(smf)->retired&&held_render->observe(rf)&&held_render->observe(rf)->retired&&held_registration->binding()->source_cookie()==0,"effects observer-retained resource owners are actually retired after Scene cleanup");
 const auto telemetry=display->telemetry();check(telemetry.gl_draw_calls>0&&telemetry.diagnostic_readbacks>0&&telemetry.cpu_composited_pixels==0&&telemetry.fallback_pixels==0,"effects actual GPU draws and diagnostic readbacks without CPU compositing or fallback");
 check(held_world->scene_objects().empty()&&held_world->gpu_texture_cache().empty()&&x.counts()==baseline&&glGetError()==GL_NO_ERROR,"effects125D60 restores Scene resource counts and empties cached GL ownership");
 return {max_primary,max_secondary,max_smoke,displaced,rock_depth_pixels,smoke_color_pixels};
}
}
int main(int argc,char**argv){
 if(argc!=3){std::fprintf(stderr,"usage: test_native_retail_armory_rocks_gpu ORIGINAL_CONTENT_VOLUME D_OUTPUT\n");return 2;}
 try{std::filesystem::create_directories(argv[2]);DisplayServiceFailure f;auto display=NativeOffscreenDisplayService::create(width,height,f);
  check(display&&display->acquire_context(f)&&display->is_context_current()&&wglGetCurrentContext()&&wglGetCurrentDC(),"effects hidden-window actual OpenGL context");
  struct ContextRelease {std::shared_ptr<NativeOffscreenDisplayService> display;~ContextRelease(){if(display&&display->is_context_current()){DisplayServiceFailure failure;if(!display->release_context(failure))std::fprintf(stderr,"effects context cleanup refused: %s\n",failure.message);}}} context{display};
  const auto vendor=reinterpret_cast<const char*>(glGetString(GL_VENDOR));const auto renderer=reinterpret_cast<const char*>(glGetString(GL_RENDERER));const auto version=reinterpret_cast<const char*>(glGetString(GL_VERSION));
  check(vendor&&*vendor&&renderer&&*renderer&&version&&*version&&glGetError()==GL_NO_ERROR,"effects actual GL device strings");
  {std::ofstream device(std::filesystem::path(argv[2])/"GL_DEVICE.txt");device<<"GL_VENDOR="<<vendor<<"\nGL_RENDERER="<<renderer<<"\nGL_VERSION="<<version<<'\n';check(bool(device),"effects device evidence output");}
  std::printf("GL_VENDOR=%s\nGL_RENDERER=%s\nGL_VERSION=%s\n",vendor,renderer,version);
  const auto result=run(argv[1],display);
  check(display->release_context(f)&&!display->is_context_current()&&!wglGetCurrentContext(),"effects final actual native GL context released");context.display.reset();
  std::printf("PASS_NATIVE_ARMORY_ROCK_EFFECTS_GPU checks=%zu max_primary=%zu max_secondary=%zu max_smoke=%zu changed_pixels=%zu rock_depth_pixels=%zu smoke_color_pixels=%zu policy=diagnostic_unlit_raw_rgba8 task_preclose=explicit_12F030_component global_fx_task=OPEN\n",checks,result.primary,result.secondary,result.smoke,result.displaced,result.rock_depth,result.smoke_color);return 0;
 }catch(const std::exception&e){fail_after=-1;std::fprintf(stderr,"FAIL Armory rock GPU: %s\n",e.what());return 1;}
}

