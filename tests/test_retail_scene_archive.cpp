#include "mka/retail_scene_archive.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_renderer_transforms.hpp"
#include "mka/retail_renderer_matrix.hpp"
#include "native_retail_startup.hpp"
#include "retail_scene_archive_fixtures.hpp"
#include <cstdio>
#include <algorithm>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <new>
#include <stdexcept>
#include <thread>
#include <type_traits>

namespace { thread_local int fail_after=-1;std::size_t checks{};
 thread_local const mka::retail::NativeRetailWorld* fail_when_scene_populated=nullptr;
 thread_local bool failed_after_publication=false; thread_local void (*publication_hook)()=nullptr; thread_local void* publication_context=nullptr;
}
void* operator new(std::size_t n){
 if(fail_when_scene_populated&&!fail_when_scene_populated->scene_objects().empty()){
  fail_when_scene_populated=nullptr;failed_after_publication=true;if(publication_hook){auto hook=publication_hook;publication_hook=nullptr;hook();}throw std::bad_alloc();
 }
 if(fail_after==0)throw std::bad_alloc();if(fail_after>0)--fail_after;
 if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();
}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
extern "C" int SDL_InitSubSystem(unsigned){std::abort();}
using namespace mka::retail;
static_assert(!std::is_default_constructible_v<NativeRetailLoadedSsfAtomicBinding>);
static_assert(!std::is_constructible_v<NativeRetailLoadedSsfAtomicBinding,
    NativeRetailRendererFrameHandle,std::size_t,std::size_t>);
namespace fs=mka::test::scene_archive;
namespace {
void check(bool b,const char* why){++checks;if(!b)throw std::runtime_error(why);}
void verify_scene_object_journal_lifetimes(const std::filesystem::path&); void save(const std::filesystem::path& p,const fs::Bytes& b){
 check(!std::filesystem::exists(p),"never overwrite preserved fixture");
 std::ofstream f(p,std::ios::binary);f.write(reinterpret_cast<const char*>(b.data()),static_cast<std::streamsize>(b.size()));check(bool(f),"serialized fixture write");
}
struct Fixture {
 NativeRetailStartupState startup;
 std::shared_ptr<NativeRetailRendererCore> core;
 std::shared_ptr<NativeRetailRendererRasters> rasters;
 std::shared_ptr<NativeRetailRendererTextures> textures;
 std::shared_ptr<NativeRetailRendererMaterials> materials;
 std::shared_ptr<NativeRetailRendererFrames> frames;
 std::shared_ptr<NativeRetailRendererWorldModule> worlds;
 std::shared_ptr<NativeRetailWorld> world;
 static mka::content::NativeContentVolume volume(const std::filesystem::path& p){
  mka::content::ContentVolumeFailure f;auto v=mka::content::NativeContentVolume::open(p,f);check(bool(v),"actual native content volume");return std::move(*v);
 }
 explicit Fixture(const std::filesystem::path& p):startup(volume(p),{}){
  StartupFailure sf;RetailRendererAllocatorFailure af;RetailRendererCoreFailure f;RetailRendererWorldFailure wf;
  check(initialize_native_retail_game_session(startup,sf)&&initialize_retail_memory_owners(startup,sf),"actual Session and host heaps");
  auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);check(bool(allocator),"actual renderer allocator");
  core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,f);check(bool(core),"actual persistent Core");
  auto initialized=core->initialize_core(f);check(initialized&&*initialized,"actual Core registry initialization");
  check(renderer_required::construct_core_plugin_0403(*core,f)&&renderer_required::construct_core_plugin_0407(*core,f)&&
   renderer_required::construct_core_plugin_0408(*core,f)&&renderer_required::construct_core_plugin_040a(*core,f)&&
   renderer_required::construct_core_plugin_0412(*core,f),"actual frame raster texture material world constructors");
  rasters=core->rasters(f);textures=core->textures(f);materials=core->materials(f);frames=core->frames(f);worlds=core->world_module(f);
  check(rasters&&textures&&materials&&frames&&worlds,"actual typed module owners");
  auto h=worlds->create_world(wf);world=h?worlds->resolve_world(*h,wf):nullptr;check(bool(world),"actual scene world");
 }
 auto collector(){return std::make_unique<RetailSceneResources>(rasters,textures,materials,frames,world);}
 std::array<std::size_t,4> counts(){
  RetailRendererRasterFailure rf;RetailRendererFrameFailure ff;
  auto r=rasters->live_rasters(rf);auto f=frames->observe_module(ff);check(r&&f,"actual live module observations");
  return {*r,textures->active_count(),materials->active_count(),f->live_base_frames};
 }
 auto load(const RetailArchiveSceneStreams& c,RetailSceneResources& owner,RetailSceneArchiveFailure& f){
  return load_retail_scene_streams_from_archive(startup.content,c,1000,2000,*rasters,*textures,*materials,*frames,*world,{},f,owner);
 }
};
RetailArchiveSceneStreams config(std::string key="scene.pak"){
 RetailArchiveSceneStreams c;c.archive_resource_key=std::move(key);
 c.txd=RetailArchiveMemberSelector{std::string("scene.txd"),{}};
 c.world=RetailArchiveMemberSelector{{},1};
 c.geometry=RetailArchiveMemberSelector{std::string("fighter.dff"),{}};return c;
}
}

// Explicit, uncalled test boundaries: these kernels/suffix constructors must
// never be used to make the parser/owner component pass.
namespace mka::retail::renderer_required {
bool construct_core_plugin_0409(NativeRetailRendererCore&,RetailRendererCoreFailure&){std::abort();}
void destroy_core_plugin_0409(NativeRetailRendererCore&)noexcept{std::abort();}
bool construct_core_plugin_040b(NativeRetailRendererCore&,RetailRendererCoreFailure&){std::abort();}
void destroy_core_plugin_040b(NativeRetailRendererCore&)noexcept{std::abort();}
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
bool continue_scene_reset_at_125d60(NativeRetailMainState&,StartupFailure&){std::abort();}
}

int main(int argc,char** argv)try{
 check(argc==2||argc==3,"fresh fixture directory and optional actual original volume");
 const std::filesystem::path root(argv[1]);check(std::filesystem::create_directory(root),"fresh fixture directory preserves prior evidence");
 const auto t=fs::txd(),w=fs::world(),g=fs::geometry();
 save(root/"scene.pak",fs::pak({{"scene.txd",t},{"arena.bsp",w},{"fighter.dff",g}}));
 save(root/"late-failure.pak",fs::pak({{"scene.txd",t},{"arena.bsp",w},{"fighter.dff",fs::geometry(true)}}));
 auto sec=fs::Bytes(28,std::byte{});sec[0]=std::byte{' '};sec[1]=std::byte{'C'};sec[2]=std::byte{'E'};sec[3]=std::byte{'S'};
 save(root/"sec.pak",fs::pak({{"scene.txd",t},{"arena.bsp",sec},{"fighter.dff",g}}));
 auto wrong=w;wrong[0]=std::byte{0xf};
 save(root/"wrong-root.pak",fs::pak({{"scene.txd",t},{"arena.bsp",wrong},{"fighter.dff",g}}));
 auto trailing=w;trailing.push_back(std::byte{});
 save(root/"trailing.pak",fs::pak({{"scene.txd",t},{"arena.bsp",trailing},{"fighter.dff",g}}));
 save(root/"scene.txd",t);save(root/"arena.bsp",w);
 Fixture x(root);const auto baseline=x.counts();RetailSceneArchiveFailure f;RetailRendererWorldFailure wf;
 {
  auto owner=x.collector();const auto c=config();auto result=x.load(c,*owner,f);
  check(result&&result->txd_ingested&&result->world_ingested&&result->geometry_ingested&&result->bytes_read==t.size()+w.size()+g.size(),"all explicitly selected PAK streams reach actual typed modules");
  check(owner->textures.size()==1&&owner->rasters.empty()&&owner->materials.size()==2&&owner->frames.size()==1&&
   owner->scene_objects.size()==1&&owner->owns_bsp,"successful ingestion retains actual created handles in Scene owner");
  RetailRendererTextureFailure texture_failure;RetailRendererRasterFailure raster_failure;
  const auto adopted=x.textures->raster(owner->textures.front(),texture_failure);
  check(adopted&&x.rasters->observe(*adopted,raster_failure)&&!x.rasters->destroy_raster(*adopted,raster_failure)&&
   raster_failure.kind==RetailRendererRasterError::texture_owned,"scene texture owns current raster; orphan journal cannot delete it");
  const auto live=x.counts();check(live==std::array<std::size_t,4>{baseline[0]+1,baseline[1]+1,baseline[2]+2,baseline[3]+1},"actual module records account for all created resources");
  check(x.world->scene_objects().size()==1&&x.world->bsp_sectors().size()==1,"actual selected geometry and BSP published");
  check(!x.load(c,*owner,f)&&f.kind==RetailSceneArchiveError::resource_owner,"populated collector cannot be stolen or silently replaced");
  check(owner->cleanup(wf)&&owner->empty()&&owner->cleanup(wf),"reverse dependency cleanup is explicit and idempotent");
  check(x.counts()==baseline&&x.world->scene_objects().empty()&&x.world->bsp_sectors().empty(),"scene teardown restores all actual module and world counts");
  check(!x.rasters->observe(*adopted,raster_failure)&&raster_failure.kind==RetailRendererRasterError::retired_raster,
   "scene texture final release retires actual adopted raster");
 }
 for(const auto& [key,expected]:std::array<std::pair<const char*,RetailSceneArchiveError>,4>{{
  {"late-failure.pak",RetailSceneArchiveError::ingestion},{"sec.pak",RetailSceneArchiveError::unsupported_sec},
  {"wrong-root.pak",RetailSceneArchiveError::invalid_rw_root},{"trailing.pak",RetailSceneArchiveError::invalid_rw_root}}}){
  auto owner=x.collector();check(!x.load(config(key),*owner,f)&&f.kind==expected,"failed selected stream refuses by exact stage");
  check(owner->empty()&&x.counts()==baseline&&x.world->scene_objects().empty()&&x.world->bsp_sectors().empty(),"prevalidation or late ingestion failure publishes no resources");
 }
 for(unsigned variant=0;variant<4;++variant){
  auto owner=x.collector();auto c=config();
  if(variant==0)c.geometry->name="missing.dff";
  if(variant==1)c.geometry->index=2;
  if(variant==2){c.world->index.reset();}
  if(variant==3)c.world->index=999;
  check(!x.load(c,*owner,f)&&owner->empty()&&x.counts()==baseline,"missing ambiguous absent or out-of-range selection cannot mutate modules");
 }
 {
  auto owner=x.collector();bool refused{};auto c=config();
  std::thread other([&]{RetailSceneArchiveFailure q;refused=!x.load(c,*owner,q)&&q.kind==RetailSceneArchiveError::resource_owner;});other.join();
  check(refused&&owner->empty()&&x.counts()==baseline,"foreign thread refused before archive extraction or renderer mutation");
 }
 {
  auto owner=x.collector();auto loaded=load_retail_scene_streams_from_volume(x.startup.content,"scene.txd","arena.bsp",3000,
   *x.rasters,*x.textures,*x.materials,*x.world,wf,owner.get());
  check(loaded&&owner->textures.size()==1&&owner->materials.size()==1&&owner->owns_bsp,"existing loose stream loader also retains created handles");
 }
 check(x.counts()==baseline&&x.world->bsp_sectors().empty(),"RAII destructor cleans successful loose stream ownership");
 std::size_t allocation_failures{};bool reached_success=false;const auto c=config();
 for(int n=0;n<512;++n){
  auto owner=x.collector();fail_after=n;auto result=x.load(c,*owner,f);fail_after=-1;
  if(result){check(owner->cleanup(wf),"allocation sweep successful scene cleanup");reached_success=true;}
  else {++allocation_failures;check(owner->empty(),"allocation failure cannot lose actual created handles");}
  check(x.counts()==baseline&&x.world->scene_objects().empty()&&x.world->bsp_sectors().empty(),"each allocation prefix failure restores module/world baselines");
  if(reached_success)break;
 }
 check(reached_success&&allocation_failures>10,"bounded allocation prefix sweep reaches whole successful composition");
 if(argc==3){
  auto volume=Fixture::volume(argv[2]);auto owner=x.collector();RetailArchiveSceneStreams actual;
  actual.archive_resource_key="mkda.pak";actual.txd=RetailArchiveMemberSelector{{},0};
  check(!load_retail_scene_streams_from_archive(volume,actual,1000,2000,*x.rasters,*x.textures,*x.materials,*x.frames,*x.world,{},f,*owner)&&
   f.kind==RetailSceneArchiveError::unsupported_sec&&owner->empty()&&x.counts()==baseline,"actual retail SSF member is refused as SEC instead of invented named RW data");
  RetailSsfSceneSelection shared;shared.archive_resource_key="mkda.pak";shared.member.index=0;
  shared.section_index=0;shared.clump_resource.name="BACKGROUND";shared.atomic_index=103;
  shared.extra_atomic_indices={104};shared.texture_resource_indices={66,67,68,69,70};
  shared.render_policy=RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;
  shared.diagnostic_initial_visibility=false;
  shared.native_topology=RetailSsfNativeTopologyProfile::armory_background_single_dual_copy;
  auto cpu=decode_retail_ssf_scene_from_archive(volume,shared,f);
  if(!cpu)std::fprintf(stderr,"Background103/104 decode failure kind=%u op=%s geometry=%s offset=%zu texture=%s\n",
   static_cast<unsigned>(f.kind),f.operation,f.geometry.operation,f.geometry.offset,f.texture.operation);
  check(cpu&&cpu->loaded_atomic_bindings.empty(),"CPU-only decode cannot manufacture loaded ownership witnesses");
  auto loaded=load_retail_ssf_scene_from_archive(volume,shared,8000,*x.rasters,*x.textures,*x.materials,*x.frames,*x.world,{},f,*owner);
  check(loaded&&loaded->loaded_atomic_bindings.size()==2&&owner->frames.size()==123,
   "authentic Background selected atomics share exactly one full source frame graph");
  auto parent_binding=loaded->loaded_atomic_bindings[0],child_binding=loaded->loaded_atomic_bindings[1];
  check(parent_binding.source_atomic_index()==103&&parent_binding.source_frame_index()==14&&
   child_binding.source_atomic_index()==104&&child_binding.source_frame_index()==16&&
   parent_binding.source_atomic_words()[1]==0x10&&child_binding.source_atomic_words()[1]==0x0f&&
   parent_binding.same_clump(child_binding),"authentic selector0x10 and its source child have one loader-created clump identity");
  RetailRendererFrameFailure ff;
  auto parent_before=x.frames->observe(parent_binding.frame(),ff),child_before=x.frames->observe(child_binding.frame(),ff);
  check(parent_before&&child_before&&child_before->parent.same_identity(parent_binding.frame())&&
   parent_binding.source_frame(16)->same_identity(child_binding.frame())&&
   parent_binding.objects().size()==4&&child_binding.objects().size()==1&&
   parent_binding.validate(*x.world,*x.frames,wf)&&child_binding.validate(*x.world,*x.frames,wf),
   "all actual material objects use the shared Frame14 to Frame16 source relationship");
  check(x.frames->synchronize_dirty(ff),"shared source graph initial synchronization");
  const auto child_world=x.frames->observe(child_binding.frame(),ff)->world.affine;
  auto moved=parent_before->modelling;moved.affine.translation.y+=1.0f;moved.properties&=~0x20000u;
  check(x.frames->set_modelling(parent_binding.frame(),moved,ff)&&x.frames->synchronize_dirty(ff)&&
   x.frames->observe(child_binding.frame(),ff)->modelling.affine==child_before->modelling.affine&&
   x.frames->observe(child_binding.frame(),ff)->world.affine!=child_world&&
   parent_binding.validate(*x.world,*x.frames,wf)&&child_binding.validate(*x.world,*x.frames,wf),
   "actual parent local translation affects child World frame without cloning or changing child model");
  check(x.frames->detach(child_binding.frame(),ff)&&!parent_binding.validate(*x.world,*x.frames,wf),
   "loaded witness rejects topology drift instead of blessing an arbitrary journal frame");
  check(x.frames->add_child(parent_binding.frame(),child_binding.frame(),ff),"restore actual shared parent before cleanup");
  check(owner->cleanup(wf)&&x.counts()==baseline&&x.world->scene_objects().empty()&&
   !parent_binding.validate(*x.world,*x.frames,wf),"cleanup revokes loaded witness and releases one shared graph");
  fail_when_scene_populated=x.world.get();failed_after_publication=false;
  auto failed=load_retail_ssf_scene_from_archive(volume,shared,8000,*x.rasters,*x.textures,*x.materials,*x.frames,*x.world,{},f,*owner);
  fail_when_scene_populated=nullptr;
  check(!failed&&failed_after_publication&&owner->empty()&&x.counts()==baseline&&x.world->scene_objects().empty(),
   "allocation failure after real World publication rolls back shared frames and exposes no witness");
  auto reloaded=load_retail_ssf_scene_from_archive(volume,shared,8000,*x.rasters,*x.textures,*x.materials,*x.frames,*x.world,{},f,*owner);
  check(reloaded&&!parent_binding.same_clump(reloaded->loaded_atomic_bindings[0])&&
   !parent_binding.validate(*x.world,*x.frames,wf)&&reloaded->loaded_atomic_bindings[0].validate(*x.world,*x.frames,wf),
   "same source and numeric IDs cannot revive old clump, Frame or World identities");
  check(owner->cleanup(wf)&&x.counts()==baseline,"reloaded shared clump complete reverse dependency cleanup");
 }
 verify_scene_object_journal_lifetimes(root); std::printf("PASS archive scene checks=%zu allocation_prefix_failures=%zu actual_SEC=%s; constructed composition only, no gameplay/native credit\n",checks,allocation_failures,argc==3?"refused":"not-run");
 return 0;
}catch(const std::exception& e){fail_after=-1;fail_when_scene_populated=nullptr;std::fprintf(stderr,"FAIL archive scene after%zu checks: %s\n",checks,e.what());return 1;}

namespace {
void verify_scene_object_journal_lifetimes(const std::filesystem::path& root) {
 Fixture x(root);const auto baseline=x.counts();RetailRendererWorldFailure wf;RetailRendererFrameFailure ff;
 const auto geometry=fs::geometry(false,"");
 fail_after=0;const bool unowned=ingest_rw_geometry_stream(geometry,3000,*x.frames,*x.materials,*x.textures,*x.world,{},wf);
 fail_after=-1;
 check(!unowned&&wf.kind==RetailRendererWorldError::owner&&std::string_view(wf.operation).find("persistent")!=std::string_view::npos&&
  x.world->scene_objects().empty()&&x.counts()==baseline,"null geometry collector refuses by name before allocation or publication");
 RetailSceneResources mismatch(x.rasters,x.textures,x.materials,{},x.world);
 check(!ingest_rw_geometry_stream(geometry,3000,*x.frames,*x.materials,*x.textures,*x.world,{},wf,&mismatch)&&
  wf.kind==RetailRendererWorldError::owner&&mismatch.empty()&&x.counts()==baseline,"geometry ingestion requires actual matching frame material texture World owners");
 auto invalid=x.collector();invalid->scene_objects.emplace_back(123,NativeRetailWorldSceneObjectHandle{});
 check(!invalid->cleanup(wf)&&wf.kind==RetailRendererWorldError::invalid_handle&&invalid->scene_objects.size()==1,
  "invalid journal capability refuses and remains available for caller diagnosis");
 invalid->scene_objects.pop_back(); // Constructed invalid fixture owns no object.
 auto owner=x.collector();
 check(ingest_rw_geometry_stream(geometry,3000,*x.frames,*x.materials,*x.textures,*x.world,{},wf,owner.get())&&owner->scene_objects.size()==1,
  "persistent geometry owner journals fresh opaque object identity");
 const auto original=owner->scene_objects[0].identity;
 auto replacement=x.world->scene_objects()[0];auto external_frame=x.frames->create_base_frame(ff);check(bool(external_frame),"journal ABA replacement owns separate frame");
 replacement.frame=*external_frame;replacement.material={};
 check(x.world->remove_scene_object(3000,wf)&&x.world->add_scene_object(std::move(replacement),wf),"journal original removed and numeric ID reused");
 const auto fresh=x.world->scene_objects()[0].identity;
 auto borrow=x.world->begin_scene_submission(x.world,wf);check(bool(borrow),"journal cleanup actual submission borrow");
 check(!owner->cleanup(wf)&&wf.kind==RetailRendererWorldError::reentrant&&owner->scene_objects.size()==1&&
  owner->scene_objects[0].identity.same_identity(original)&&!owner->frames.empty()&&!owner->materials.empty(),
  "borrow refusal retains original row and every dependency for retry");
 borrow.reset();
 check(owner->cleanup(wf)&&owner->empty()&&x.world->scene_objects().size()==1&&
  x.world->scene_objects()[0].identity.same_identity(fresh),"expired journal original cleanup preserves same-ID foreign replacement");
 check(x.world->remove_scene_object(fresh,wf)&&x.frames->destroy_leaf(*external_frame,ff)&&x.counts()==baseline,
  "ABA fixture releases only its own replacement and restores exact counts");
 fs::Bytes count;fs::u32(count,2);auto list=fs::chunk(1,count);fs::append(list,geometry);fs::append(list,geometry);
 const auto clump=fs::chunk(0x10,fs::chunk(0x1a,list));
 struct BorrowContext{std::shared_ptr<NativeRetailWorld> world;std::optional<NativeRetailWorldSceneSubmissionScope> scope;bool acquired{};};
 BorrowContext held{x.world,{},false};publication_context=&held;
 publication_hook=+[]{auto& c=*static_cast<BorrowContext*>(publication_context);RetailRendererWorldFailure f;
  auto scope=c.world->begin_scene_submission(c.world,f);c.acquired=bool(scope);if(scope)c.scope.emplace(std::move(*scope));};
 fail_when_scene_populated=x.world.get();failed_after_publication=false;
 const bool loaded=ingest_rw_geometry_stream(clump,4000,*x.frames,*x.materials,*x.textures,*x.world,{},wf,owner.get());
 fail_when_scene_populated=nullptr;publication_hook=nullptr;publication_context=nullptr;
 check(!loaded&&failed_after_publication&&held.acquired&&wf.kind==RetailRendererWorldError::reentrant&&
  owner->scene_objects.size()==1&&!owner->frames.empty()&&!owner->materials.empty()&&x.world->scene_objects().size()==1,
  "late geometry allocation failure plus borrow retains published partial journal for explicit retry");
 held.scope.reset();check(owner->cleanup(wf)&&owner->empty()&&x.world->scene_objects().empty()&&x.counts()==baseline,
  "failed partial-loader journal fully cleans after borrow release");
 external_frame=x.frames->create_base_frame(ff);check(bool(external_frame),"partial ABA external replacement frame");
 RetailWorldSceneObject candidate;candidate.id=5000;candidate.frame=*external_frame;candidate.triangles.resize(3);
 struct ReplaceContext{std::shared_ptr<NativeRetailWorld> world;RetailWorldSceneObject candidate;NativeRetailWorldSceneObjectHandle identity;bool replaced{};};
 ReplaceContext reused{x.world,std::move(candidate),{},false};publication_context=&reused;
 publication_hook=+[]{auto& c=*static_cast<ReplaceContext*>(publication_context);RetailRendererWorldFailure f;
  c.replaced=c.world->remove_scene_object(5000,f)&&c.world->add_scene_object(std::move(c.candidate),f);
  if(c.replaced)c.identity=c.world->scene_objects().back().identity;};
 fail_when_scene_populated=x.world.get();failed_after_publication=false;
 const bool partial=ingest_rw_geometry_stream(clump,5000,*x.frames,*x.materials,*x.textures,*x.world,{},wf,owner.get());
 fail_when_scene_populated=nullptr;publication_hook=nullptr;publication_context=nullptr;
 check(!partial&&failed_after_publication&&reused.replaced&&owner->empty()&&x.world->scene_objects().size()==1&&
  x.world->scene_objects()[0].identity.same_identity(reused.identity),"partial rollback never deletes same-ID replacement created during allocation callout");
 check(x.world->remove_scene_object(reused.identity,wf)&&x.frames->destroy_leaf(*external_frame,ff)&&x.counts()==baseline,
  "partial ABA external owner cleanup restores actual module baselines");
}
} // namespace
