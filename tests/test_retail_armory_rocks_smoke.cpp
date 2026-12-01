#include "mka/retail_armory_rocks_smoke.hpp"
#include "mka/retail_ssf_bundle.hpp"
#include "mka/retail_main.hpp"
#include "native_retail_startup.hpp"
#include <algorithm>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <limits>
#include <new>
#include <stdexcept>
#include <thread>
using namespace mka::retail;
namespace {
thread_local int fail_after=-1;
thread_local void(*allocation_hook)()=nullptr;
thread_local void* allocation_context=nullptr;
std::size_t checks{};
void check(bool v,const char* why){++checks;if(!v)throw std::runtime_error(why);}
std::uint32_t bits(float f){return std::bit_cast<std::uint32_t>(f);}
std::uint32_t raw_next(std::uint32_t& state){state=state*0x41c64e6du+0x3039u;return (state>>6)&0x7fffffu;}
}
void* operator new(std::size_t n){
 if(allocation_hook){auto hook=allocation_hook;allocation_hook=nullptr;hook();}
 if(fail_after==0)throw std::bad_alloc();if(fail_after>0)--fail_after;
 if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();
}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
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
 std::shared_ptr<NativeRetailRendererCameraModule> cameras;
 std::shared_ptr<NativeRetailRendererWorldModule> worlds;
 NativeRetailWorldHandle world_handle;
 std::shared_ptr<NativeRetailWorld> world;
 std::optional<NativeRetailArmorySmokeDefinition> definition;
 static mka::content::NativeContentVolume open(const std::filesystem::path& root){
  mka::content::ContentVolumeFailure f;auto v=mka::content::NativeContentVolume::open(root,f);
  check(bool(v),"smoke actual content volume");return std::move(*v);
 }
 explicit Fixture(const std::filesystem::path& root):startup(open(root),{}){
  StartupFailure sf;check(initialize_native_retail_game_session(startup,sf)&&initialize_retail_memory_owners(startup,sf),"smoke actual Session and memory owners");
  main=std::make_unique<NativeRetailMainState>(startup,input);
  RetailRendererAllocatorFailure af;auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);
  RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,cf);
  check(bool(core),"smoke actual Core");auto initialized=core->initialize_core(cf);
  check(initialized&&*initialized&&core->construct_diagnostic_services(cf),"smoke actual native resource modules");
  rasters=core->rasters(cf);textures=core->textures(cf);materials=core->materials(cf);frames=core->frames(cf);cameras=core->camera_module(cf);worlds=core->world_module(cf);
  RetailRendererWorldFailure wf;auto made=worlds->create_world(wf);check(bool(made),"smoke actual World");world_handle=*made;
  world=worlds->resolve_world(world_handle,wf);check(bool(world),"smoke resolved World");
  mka::content::ContentVolumeFailure vf;auto file=startup.content.open_resource("mkda.pak",vf);check(bool(file),"smoke real PAK");
  RetailArchiveFailure ar;auto archive=NativeRetailArchive::open(std::move(*file),ar);check(bool(archive),"smoke real archive");
  RetailSsfBundleFailure bf;auto bundle=NativeRetailSsfBundle::open(*archive,0,bf);check(bool(bundle),"smoke actual Armory member");
  auto script=bundle->copy_script_section(2,bf);check(bool(script),"smoke actual fixed MKO module");
  RetailArmorySmokeDefinitionFailure df;definition=NativeRetailArmorySmokeDefinition::decode(*script,df);
  check(bool(definition),"smoke authenticated immutable definition");
 }
 auto create(std::shared_ptr<NativeRetailArmoryRockSmokeOwner>& pending,RetailArmoryRockSmokeFailure& f,
  RetailArmoryRockSmokePolicy p=RetailArmoryRockSmokePolicy::diagnostic_camera_facing_unlit_raw_rgba8){
  return NativeRetailArmoryRockSmokeOwner::create(startup.content,*definition,startup.game_session,p,0x30000,rasters,textures,materials,frames,world,pending,f);
 }
 void unit_step(){RetailGameSessionFailure f;check(startup.game_session->refresh_game_step_from_122ad0(f),"initialize same Session step");
  auto step=startup.game_session->game_step(f);mka::game::MaterialMaintenanceFailure mf;
  check(step&&step->refresh({false,false,60},mf),"explicit source game-rate60 policy");
  check(step->snapshot(mf)->material.value.bits==0x3f800000u,"actual unit Session step");}
};
struct Camera {
 NativeRetailRendererFrameHandle frame;
 NativeRetailRendererCameraHandle camera;
 explicit Camera(Fixture& x){RetailRendererFrameFailure ff;auto f=x.frames->create_base_frame(ff);check(bool(f),"smoke actual camera Frame");frame=*f;
  RetailRendererCameraFailure cf;auto c=x.cameras->create_base_camera(RetailRendererCameraDepthInputs{0,1},cf);check(bool(c),"smoke actual camera");camera=*c;
  check(x.cameras->set_frame(camera,frame,cf),"smoke actual camera association");}
 void close(Fixture& x){RetailRendererCameraFailure cf;RetailRendererFrameFailure ff;
  check(x.cameras->destroy_base_camera(camera,cf)&&x.frames->destroy_leaf(frame,ff),"smoke camera explicit cleanup");}
};
void source_birth_center(const RetailWorldSceneObject& o,std::array<std::uint32_t,3> xyz){
 check(bits(o.local_center.x)==xyz[0]&&bits(o.local_center.y)==xyz[1]&&bits(o.local_center.z)==xyz[2],"smoke source-reference draw order and prefix birth position");
}
void verify_program_and_resources(const std::filesystem::path& root){
 Fixture x(root);RetailArmoryRockSmokeFailure f;std::shared_ptr<NativeRetailArmoryRockSmokeOwner> pending;
 const auto textures_before=x.textures->active_count(),materials_before=x.materials->active_count();
 RetailRendererRasterFailure rf;const auto rasters_before=*x.rasters->live_rasters(rf);
 check(!x.create(pending,f,static_cast<RetailArmoryRockSmokePolicy>(99))&&!pending&&f.kind==RetailArmoryRockSmokeError::unbound_policy,"smoke unknown draw policy refuses before resources");
 auto owner=x.create(pending,f);check(owner&&!pending&&owner->source_cookie()!=0,"smoke actual resource and Domain lifetime cookie");
 auto born=owner->observe(f);check(born&&!born->active&&!born->live_particles&&!born->active_emitters,"smoke source six inactive ready slots");
 for(const auto& e:born->emitters)check(e.inactive&&bits(e.chosen_duration)==0x40000000u&&e.elapsed==0&&e.emitted_time==0,"smoke each actual reset consumes fixed-duration draw");
 check(x.world->scene_objects().size()==12&&x.textures->active_count()==textures_before+1&&x.materials->active_count()==materials_before+1&&*x.rasters->live_rasters(rf)==rasters_before+1,"smoke actual twelve hidden objects and one texture/material/raster");
 RetailRendererFrameFailure ff;const auto frame=x.world->scene_objects()[0].frame;
 for(const auto& o:x.world->scene_objects()){
  check(!o.visible&&o.diagnostic_unlit_raw_rgba8&&o.alpha_blended&&o.triangles.size()==6&&o.source_queue_key==52&&o.frame.same_identity(frame),"smoke actual hidden quad identity and queue52");
 }
 const auto frame_state=x.frames->observe(frame,ff);check(frame_state&&frame_state->parent.empty()&&frame_state->world.affine.translation==RetailRendererPoint3{},"smoke isolated identity native Frame");
 RetailRendererMaterialFailure mf;RetailRendererTextureFailure tf;
 const auto material=x.world->scene_objects()[0].material;auto texture=x.materials->get_texture(material,mf);check(texture&&!texture->empty(),"smoke actual material owns texture");
 auto texture_state=x.textures->observe(*texture,tf);auto raster=x.textures->raster(*texture,tf);
 check(texture_state&&texture_state->name.empty()&&texture_state->filter==RetailRendererTextureFilter::linear&&raster,"smoke actual embedded name remains empty");
 auto pixels=x.rasters->lock_pixels(*raster,rf);check(pixels&&pixels->size()==16384,"smoke actual64x64 RGBA8 backing");
 unsigned max_alpha=0;for(std::size_t i=3;i<pixels->size();i+=4)max_alpha=std::max(max_alpha,std::to_integer<unsigned>((*pixels)[i]));
 check(max_alpha==74&&x.rasters->unlock_pixels(*raster,rf),"smoke original alpha bytes are not opacity-rescaled");
 bool wrong_thread=false;std::thread other([&]{RetailArmoryRockSmokeFailure wrong;wrong_thread=!owner->observe(wrong)&&wrong.kind==RetailArmoryRockSmokeError::wrong_thread&&owner->source_cookie()==0;});other.join();check(wrong_thread,"smoke thread boundary");
 check(!owner->spawn({std::bit_cast<float>(1u),0,0},f)&&f.kind==RetailArmoryRockSmokeError::program,"smoke subnormal origin refuses before reset entropy");
 for(unsigned i=0;i<6;++i){auto s=owner->spawn({},f);check(s&&*s,"smoke actual source ready slot acquisition");}
 auto exhausted=owner->spawn({},f);check(exhausted&&!*exhausted&&f.kind==RetailArmoryRockSmokeError::none,"smoke only six actual busy source slots produce engagedfalse");
 check(!owner->update_owned_resource_from_2ff210(f)&&f.kind==RetailArmoryRockSmokeError::owner,"smoke missing current Session step refuses without fabricated clock");
 x.unit_step();RetailGameSessionFailure sf;check(x.startup.game_session->clear_game_step_from_17a9a0(sf),"smoke actual zero-step write");
 check(owner->update_owned_resource_from_2ff210(f)&&owner->observe(f)->live_particles==0,"smoke zero current step produces no birth or defaultstep substitute");
 x.unit_step();
 RetailRendererWorldFailure wf;auto borrow=x.world->begin_scene_submission(x.world,wf);check(bool(borrow),"smoke actual World submission borrow");
 check(!owner->update_owned_resource_from_2ff210(f)&&f.kind==RetailArmoryRockSmokeError::world,"smoke borrow refuses before random consumption");borrow.reset();
 fail_after=0;const bool first=owner->update_owned_resource_from_2ff210(f);fail_after=-1;
 check(first&&owner->observe(f)->live_particles==6,"smoke six births are allocation-free at first unit step");
 Camera camera(x);check(owner->prepare_diagnostic_billboards(*x.cameras,camera.camera,f),"smoke actual camera synchronized diagnostic preparation");
 check(std::count_if(x.world->scene_objects().begin(),x.world->scene_objects().end(),[](const auto&o){return o.visible;})==6,"smoke actual first birth prefix publication");
 // These literal positions come ONLY from the independently frozen original
 // reference05 range file (SHA0c869a06...), draws13..15 after6birth resets and
 //6spawn resets. The second cohort starts at draw61. No candidate-generated
 // expected vectors, AOT/private headers, or original runtime are required.
 source_birth_center(x.world->scene_objects()[0],{0xbc44a528u,0xbc84025cu,0xbd0daacbu});
 const auto original_vertex=x.world->scene_objects()[0].triangles[0].position;
 check(owner->update_owned_resource_from_2ff210(f)&&owner->observe(f)->live_particles==12,"smoke second unit step fills actual particle capacity");
 check(owner->prepare_diagnostic_billboards(*x.cameras,camera.camera,f),"smoke second diagnostic publication");
 source_birth_center(x.world->scene_objects()[0],{0x396b8800u,0xbc5ac6bau,0xbcf08ec2u});
 check(x.world->scene_objects()[6].local_center!=x.world->scene_objects()[0].local_center&&x.world->scene_objects()[6].triangles[0].position!=original_vertex,"smoke updated OLD suffix follows NEW prefix");
 // Verify one actual Session stream, with count6+6+6*8+6*8=108 before this
 // observer draw. Refused/poolfull/zero-step/borrow calls consume no entropy.
 std::uint32_t state=0xababababu;for(unsigned i=0;i<108;++i)raw_next(state);const auto expected=raw_next(state);
 RetailFxRandomFailure rnf;auto actual=x.startup.game_session->fx_random(sf)->next_unit_mantissa(rnf);check(actual&&*actual==expected,"smoke exact shared Session FX draw count and order");
 for(unsigned callback=3;callback<=25;++callback)check(owner->update_owned_resource_from_2ff210(f),"smoke old-particle age advancement");
 check(owner->observe(f)->live_particles==12,"smoke strict age24 remains live");
 auto reusable=owner->spawn({},f);check(reusable&&*reusable,"smoke ready emitter may restart while particle buffer is full");
 check(owner->update_owned_resource_from_2ff210(f)&&owner->observe(f)->live_particles==6,"smoke same-pass old deaths do not reclaim birth capacity");
 check(owner->update_owned_resource_from_2ff210(f)&&owner->observe(f)->live_particles==1,"smoke next pass births precede merged strict-kill old particles");
 for(unsigned callback=0;callback<30;++callback)check(owner->update_owned_resource_from_2ff210(f),"smoke final source updates");
 auto empty=owner->observe(f);check(empty&&!empty->active&&!empty->live_particles,"smoke natural active clear requires no live particles and all6ready");
 check(owner->prepare_diagnostic_billboards(*x.cameras,camera.camera,f)&&std::none_of(x.world->scene_objects().begin(),x.world->scene_objects().end(),[](const auto&o){return o.visible;}),"smoke empty publication hides every real quad");
 borrow=x.world->begin_scene_submission(x.world,wf);check(bool(borrow),"smoke retirement real borrow");
 check(!owner->retire(f)&&f.kind==RetailArmoryRockSmokeError::cleanup&&owner->source_cookie()==0&&owner->observe(f)->retiring&&x.world->scene_objects().size()==12,"smoke revokes cookie before refused cleanup and retains journal");
 check(!owner->spawn({},f)&&f.kind==RetailArmoryRockSmokeError::retired,"smoke retirement is one way");borrow.reset();
 check(owner->retire(f)&&owner->retire(f)&&owner->observe(f)->retired&&x.world->scene_objects().empty(),"smoke retained caller retries complete idempotent retirement");
 check(x.textures->active_count()==textures_before&&x.materials->active_count()==materials_before&&*x.rasters->live_rasters(rf)==rasters_before,"smoke cleanup releases exact owned texture/material/raster");
 camera.close(x);check(x.frames->observe_module(ff)->live_base_frames==0,"smoke geometry and camera native Frames released");
}
struct BorrowDuringAllocation {std::shared_ptr<NativeRetailWorld> world;std::optional<NativeRetailWorldSceneSubmissionScope> borrow;bool acquired{};};
void take_real_borrow(){auto& c=*static_cast<BorrowDuringAllocation*>(allocation_context);
 if(!c.world->scene_objects().empty()){RetailRendererWorldFailure f;auto b=c.world->begin_scene_submission(c.world,f);if(b){c.borrow=std::move(b);c.acquired=true;return;}}
 allocation_hook=take_real_borrow;
}
void verify_creation_rollback(const std::filesystem::path& root){
 Fixture x(root);RetailArmoryRockSmokeFailure f;std::shared_ptr<NativeRetailArmoryRockSmokeOwner> pending;
 fail_after=0;auto failed=x.create(pending,f);fail_after=-1;
 check(!failed&&!pending&&x.world->scene_objects().empty(),"smoke first allocation failure publishes no partial owner");
 BorrowDuringAllocation context{x.world};allocation_context=&context;allocation_hook=take_real_borrow;
 auto owner=x.create(pending,f);allocation_hook=nullptr;allocation_context=nullptr;
 check(context.acquired&&!owner&&pending&&f.kind==RetailArmoryRockSmokeError::cleanup,"smoke failed creation returns mandatory real retained cleanup owner");
 check(!x.world->scene_objects().empty()&&pending->source_cookie()==0&&pending->observe(f)->retiring,"smoke failed-create journal retains actual native resources");
 auto retained=pending;check(!x.create(pending,f)&&pending==retained&&f.kind==RetailArmoryRockSmokeError::cleanup,"smoke caller cleanup obligation cannot be overwritten");
 check(!pending->retire(f),"smoke pending cleanup still refuses actual borrow");context.borrow.reset();
 check(pending->retire(f)&&x.world->scene_objects().empty(),"smoke explicit retained cleanup retry releases resources");
 RetailRendererFrameFailure ff;check(x.frames->observe_module(ff)->live_base_frames==0,"smoke rollback releases actual Frame");
}
void verify_same_core_and_lifetime(const std::filesystem::path& root){
 Fixture x(root),other(root);RetailArmoryRockSmokeFailure f;std::shared_ptr<NativeRetailArmoryRockSmokeOwner> pending;
 check(!NativeRetailArmoryRockSmokeOwner::create(x.startup.content,*x.definition,x.startup.game_session,RetailArmoryRockSmokePolicy::diagnostic_camera_facing_unlit_raw_rgba8,0x40000,x.rasters,x.textures,x.materials,x.frames,other.world,pending,f)&&f.kind==RetailArmoryRockSmokeError::owner&&!pending,"smoke foreign Core World refuses before resource effects");
 auto owner=x.create(pending,f);check(bool(owner),"smoke lifetime actual owner");Camera foreign_camera(other);
 check(!owner->prepare_diagnostic_billboards(*other.cameras,foreign_camera.camera,f)&&f.kind==RetailArmoryRockSmokeError::owner,"smoke camera from another actual Core refuses");foreign_camera.close(other);
 check(owner->retire(f),"smoke explicit lifecycle retires before Session");
 std::weak_ptr<NativeRetailGameSession> weak=x.startup.game_session;x.main.reset();x.startup.game_record_reset.reset();x.startup.game_session.reset();
 check(weak.expired()&&owner->source_cookie()==0,"smoke owner retains no Session cycle");
 check(!x.create(pending,f)&&!pending&&f.kind==RetailArmoryRockSmokeError::owner,"smoke actual expired Session cannot create another resource");
}
void verify_object_identity_cleanup(const std::filesystem::path& root){
 Fixture x(root);RetailArmoryRockSmokeFailure f;std::shared_ptr<NativeRetailArmoryRockSmokeOwner> pending;
 auto owner=x.create(pending,f);check(bool(owner),"smoke identity-test owner");
 auto replacement=x.world->scene_objects()[0];const auto old_identity=replacement.identity;
 RetailRendererFrameFailure ff;auto foreign_frame=x.frames->create_base_frame(ff);check(bool(foreign_frame),"smoke independent replacement Frame");
 RetailRendererMaterialFailure mf;auto foreign_material=x.materials->create_material(mf);check(bool(foreign_material),"smoke independent replacement material");
 replacement.frame=*foreign_frame;replacement.material=*foreign_material;replacement.local_center={91,92,93};
 RetailRendererWorldFailure wf;check(x.world->remove_scene_object(replacement.id,wf)&&x.world->add_scene_object(replacement,wf),"smoke same-ID foreign replacement insertion");
 const auto& current=x.world->scene_objects().back();const auto replacement_identity=current.identity;
 check(!replacement_identity.same_identity(old_identity),"smoke remove/readd creates genuinely distinct native identity");
 check(!owner->spawn({},f)&&f.kind==RetailArmoryRockSmokeError::world,"smoke replaced identity refuses before reset entropy");
 check(!owner->update_owned_resource_from_2ff210(f)&&f.kind==RetailArmoryRockSmokeError::world,"smoke replaced identity refuses resource update");
 Camera camera(x);check(!owner->prepare_diagnostic_billboards(*x.cameras,camera.camera,f)&&f.kind==RetailArmoryRockSmokeError::world,"smoke replaced identity refuses billboard mutation");
 check(owner->retire(f)&&x.world->scene_objects().size()==1,"smoke exact journal cleanup ignores removed original and preserves replacement");
 const auto& preserved=x.world->scene_objects()[0];check(preserved.identity.same_identity(replacement_identity)&&preserved.local_center==RetailRendererPoint3{91,92,93}&&preserved.frame.same_identity(*foreign_frame)&&preserved.material.same_identity(*foreign_material),"smoke foreign replacement and its independent dependencies remain intact");
 check(x.frames->observe(*foreign_frame,ff).has_value()&&x.materials->observe(*foreign_material,mf).has_value(),"smoke replacement dependencies stay live");
 check(x.world->remove_scene_object(replacement_identity,wf)&&x.frames->destroy_leaf(*foreign_frame,ff)&&x.materials->destroy_material(*foreign_material,mf),"smoke independent replacement explicit cleanup");camera.close(x);
}
struct Reentry {std::shared_ptr<NativeRetailArmoryRockSmokeOwner> owner;bool spawn_refused{},retire_refused{};};
bool reenter_during_sync(const NativeRetailRendererCameraHandle&,const RetailRendererBaseCameraObservation&,void* data)noexcept{
 auto& c=*static_cast<Reentry*>(data);RetailArmoryRockSmokeFailure f;
 c.spawn_refused=!c.owner->spawn({},f)&&f.kind==RetailArmoryRockSmokeError::reentrant;
 c.retire_refused=!c.owner->retire(f)&&f.kind==RetailArmoryRockSmokeError::reentrant;return true;
}
void verify_callout_and_partial_cleanup(const std::filesystem::path& root){
 Fixture x(root);RetailArmoryRockSmokeFailure f;std::shared_ptr<NativeRetailArmoryRockSmokeOwner> pending;
 auto owner=x.create(pending,f);check(bool(owner),"smoke callback-test owner");Camera camera(x);
 Reentry context{owner};RetailRendererCameraFailure cf;auto token=x.cameras->register_sync_callback(reenter_during_sync,&context,cf);check(bool(token),"smoke actual camera synchronization callout");
 const auto cookie=owner->source_cookie();check(owner->prepare_diagnostic_billboards(*x.cameras,camera.camera,f)&&context.spawn_refused&&context.retire_refused&&owner->source_cookie()==cookie,"smoke actual callback cannot reenter mutation or revoke live owner");
 check(x.cameras->unregister_sync_callback(*token,cf),"smoke actual camera callout cleanup");
 const auto geometry=x.world->scene_objects()[0].frame;
 check(x.cameras->set_frame(camera.camera,geometry,cf),"smoke actual external camera attachment to owned Frame");
 check(!owner->retire(f)&&f.kind==RetailArmoryRockSmokeError::cleanup&&owner->source_cookie()==0&&x.world->scene_objects().empty(),"smoke partial cleanup retains attached Frame and remaining journal");
 check(x.cameras->destroy_base_camera(camera.camera,cf),"smoke detach actual external camera before cleanup retry");
 check(owner->retire(f),"smoke retained partial journal resumes after real attachment release");
 RetailRendererFrameFailure ff;check(x.frames->destroy_leaf(camera.frame,ff)&&x.frames->observe_module(ff)->live_base_frames==0,"smoke attachment retry leaves no native Frames");
}
void verify_actual_observer_cleanup(const std::filesystem::path& root){
 Fixture x(root);RetailArmoryRockSmokeFailure f;std::shared_ptr<NativeRetailArmoryRockSmokeOwner> pending;
 // Exercise the actual 12FEE0/12FA00 owner path, not merely direct retire().
 // The observer's conservative after-effect state is retained; explicit
 // resource cleanup can retry, but this does not silently clear that journal.
 for(bool attached:{false,true}){
  RetailGamePoolFailure pf;std::shared_ptr<NativeRetailGamePool> pool(NativeRetailGamePool::initialize(2,pf));check(bool(pool),"smoke actual observer shared pool");
  std::weak_ptr<NativeRetailArmoryRockSmokeOwner> weak;
  {
   NativeRetailObserverList list(pool);RetailObserverListFailure of;
   auto owner=x.create(pending,f);check(bool(owner),"smoke actual observer-owned resource");weak=owner;
   auto link=list.insert_owned_argument_from_12fee0(owner,of);check(bool(link),"smoke actual observer cleanup ownership link");
   std::optional<NativeRetailWorldSceneSubmissionScope> borrow;
   std::optional<Camera> camera;
   if(attached){camera.emplace(x);RetailRendererCameraFailure cf;
    check(x.cameras->set_frame(camera->camera,x.world->scene_objects()[0].frame,cf),"smoke observer cleanup actual Frame attachment");
   }else{RetailRendererWorldFailure wf;borrow=x.world->begin_scene_submission(x.world,wf);check(bool(borrow),"smoke observer cleanup actual World borrow");}
   check(!list.retire_link_from_12fa00(link,of)&&of.kind==RetailObserverListError::native_exception&&of.operation&&*of.operation,
    "smoke observer cleanup refusal must propagate named failure instead of reporting success");
   check(owner->source_cookie()==0&&owner->observe(f)->retiring&&x.world->scene_objects().size()==(attached?0u:12u),"smoke observer refusal preserves precise unfinished resource journal");
   owner.reset();check(!weak.expired(),"smoke observer pending journal retains actual strong resource owner");
   auto retained=weak.lock();check(bool(retained),"smoke caller can explicitly recover retained cleanup owner");
   if(attached){RetailRendererCameraFailure cf;RetailRendererFrameFailure ff;
    check(x.cameras->destroy_base_camera(camera->camera,cf)&&x.frames->destroy_leaf(camera->frame,ff),"smoke observer retry releases actual external attachment");camera.reset();
   }else borrow.reset();
   check(retained->retire(f)&&retained->observe(f)->retired&&x.world->scene_objects().empty(),"smoke explicitly retained owner retries actual cleanup after refusal");
   retained.reset();check(!weak.expired(),"smoke after-effect observer does not falsely discard retained pending ownership");
   check(!list.retire_link_from_12fa00(link,of)&&of.kind==RetailObserverListError::after_effect_unknown,"smoke explicit resource retry does not invent observer-journal recovery");
  }
  check(weak.expired()&&pool->observe(pf)->active_records==0,"smoke retiring completed resource and real observer lease release without cycles");
 }
}
}
int main(int argc,char** argv){
 if(argc!=2){std::fprintf(stderr,"usage: test_native_retail_armory_rocks_smoke ORIGINAL_CONTENT_VOLUME\n");return 2;}
 if(std::puts("NATIVE_ARMORY_ROCK_SMOKE_OWNER_READY")<0||std::fflush(stdout))return 1;
 try{const std::filesystem::path root(argv[1]);verify_program_and_resources(root);verify_creation_rollback(root);verify_same_core_and_lifetime(root);verify_object_identity_cleanup(root);verify_callout_and_partial_cleanup(root);verify_actual_observer_cleanup(root);
  std::printf("PASS actual fixed Armory smoke resource %zu checks (source numeric policy; diagnostic camera-facing draw only)\n",checks);return 0;
 }catch(const std::exception& e){fail_after=-1;allocation_hook=nullptr;std::fprintf(stderr,"FAIL smoke owner: %s\n",e.what());return 1;}
}
