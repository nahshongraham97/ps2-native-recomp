#include "mka/retail_armory_rocks_smoke.hpp"
#include "mka/retail_ssf_bundle.hpp"
#include "mka/retail_ssf_texture.hpp"
#include "mka/retail_task_domain.hpp"
#include "mka/retail_renderer_matrix.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <new>
#include <stdexcept>

namespace mka::retail {
namespace {
constexpr auto numeric=RetailArmorySmokeNumericPolicy::retained_aot_finite;
constexpr RetailRendererAffine identity{{1,0,0},{0,1,0},{0,0,1},{0,0,0}};
struct BusyScope {bool& busy;explicit BusyScope(bool& b):busy(b){busy=true;}~BusyScope(){busy=false;}};
bool reject(RetailArmoryRockSmokeFailure& f,RetailArmoryRockSmokeError kind,const char* operation) noexcept {
 f.kind=kind;f.operation=operation;return false;
}
bool ready(const RetailArmorySmokeEmitterProgress& p) noexcept {
 // Exact fixed-definition reductions of2E2A90 OR2E2A30, not a fake pool gate.
 return p.elapsed>=p.chosen_duration ||
  (p.elapsed==0 && p.completed_repeats==0 && p.inactive && p.emitted_particles==0);
}
bool same_services(const std::shared_ptr<NativeRetailGameSession>& session,
 NativeRetailRendererRasters* rasters,NativeRetailRendererTextures* textures,
 NativeRetailRendererMaterials* materials,NativeRetailRendererFrames* frames,
 NativeRetailWorld* world,RetailArmoryRockSmokeFailure& failure) noexcept {
 const auto core=session?session->renderer_core(failure.session):nullptr;
 if(!core)return reject(failure,RetailArmoryRockSmokeError::owner,"smoke actual live Session Core required");
 RetailRendererCoreFailure cf;
 if(!rasters||!textures||!materials||!frames||!world||
    core->rasters(cf).get()!=rasters||core->textures(cf).get()!=textures||
    core->materials(cf).get()!=materials||core->frames(cf).get()!=frames||!world->same_core(core.get()))
  return reject(failure,RetailArmoryRockSmokeError::owner,"smoke services must belong to the actual Session Core");
 return true;
}
bool object_identities(const NativeRetailWorld& world,const RetailSceneResources& resources,
 const std::array<NativeRetailWorldSceneObjectHandle,12>& identities,RetailArmoryRockSmokeFailure& failure) noexcept {
 for(const auto& entry:resources.scene_objects){
  const auto it=std::find_if(world.scene_objects().begin(),world.scene_objects().end(),[&](const auto& object){return object.id==entry.id;});
  if(it==world.scene_objects().end()||!entry.identity.same_identity(it->identity)||std::none_of(identities.begin(),identities.end(),[&](const auto& h){return h.same_identity(it->identity);}))
   return reject(failure,RetailArmoryRockSmokeError::world,"smoke journal object lifetime missing or replaced");
 }
 return true;
}
bool finite_point(RetailRendererPoint3 p) noexcept{return std::isfinite(p.x)&&std::isfinite(p.y)&&std::isfinite(p.z);}
bool source_scalar(float x) noexcept {const auto a=std::bit_cast<std::uint32_t>(x)&0x7fffffffu;return !a||(a>=0x00800000u&&a<0x7f800000u);}
bool source_point(RetailRendererPoint3 p) noexcept {return source_scalar(p.x)&&source_scalar(p.y)&&source_scalar(p.z);}
}

bool NativeRetailArmoryRockSmokeOwner::admit(RetailArmoryRockSmokeFailure& failure,
 std::shared_ptr<NativeRetailGameSession>& session) const noexcept {
 failure={};
 if(std::this_thread::get_id()!=thread_)return reject(failure,RetailArmoryRockSmokeError::wrong_thread,"smoke owner thread required");
 if(busy_)return reject(failure,RetailArmoryRockSmokeError::reentrant,"smoke owner callout or update active");
 if(retirement_started_||retired_||!cookie_)return reject(failure,RetailArmoryRockSmokeError::retired,"smoke resource retiring or retired");
 if(after_effect_unknown_)return reject(failure,RetailArmoryRockSmokeError::after_effect_unknown,"smoke resource requires retirement after an incomplete effect");
 session=session_.lock();if(!session)return reject(failure,RetailArmoryRockSmokeError::owner,"smoke Session lifetime expired");
 if(!same_services(session,rasters_.get(),textures_.get(),materials_.get(),frames_.get(),world_.get(),failure))return false;
 // A live World borrow is a real mutation boundary, not a guessed draw flag.
 auto scope=world_->begin_scene_submission(world_,failure.world);
 if(!scope||!scope->validate(failure.world))return reject(failure,RetailArmoryRockSmokeError::world,failure.world.operation);
 if(!resources_||!object_identities(*world_,*resources_,objects_,failure))return false;
 return true;
}

std::shared_ptr<NativeRetailArmoryRockSmokeOwner> NativeRetailArmoryRockSmokeOwner::create(
 const content::NativeContentVolume& volume,const NativeRetailArmorySmokeDefinition& definition,
 const std::shared_ptr<NativeRetailGameSession>& session,RetailArmoryRockSmokePolicy policy,
 std::uint64_t first_id,std::shared_ptr<NativeRetailRendererRasters> rasters,
 std::shared_ptr<NativeRetailRendererTextures> textures,std::shared_ptr<NativeRetailRendererMaterials> materials,
 std::shared_ptr<NativeRetailRendererFrames> frames,std::shared_ptr<NativeRetailWorld> world,
 std::shared_ptr<NativeRetailArmoryRockSmokeOwner>& failed_cleanup_owner,RetailArmoryRockSmokeFailure& failure) noexcept {
 failure={};
 // Keep the actual Session alive through allocation/backend callouts in this
 // single invocation; the published resource retains only a weak capability.
 const auto current_session=session;
 if(failed_cleanup_owner){reject(failure,RetailArmoryRockSmokeError::cleanup,"prior failed smoke cleanup owner must be retired first");return {};}
 if(policy!=RetailArmoryRockSmokePolicy::diagnostic_camera_facing_unlit_raw_rgba8){reject(failure,RetailArmoryRockSmokeError::unbound_policy,"smoke explicit diagnostic draw policy required");return {};}
 const auto& values=definition.values();
 if(values.emitter_count!=6||values.particle_capacity!=12||values.source_queue_key!=52||values.duration_word!=0x40000000u||values.rate_word!=0x3f800000u){reject(failure,RetailArmoryRockSmokeError::invalid_definition,"authenticated fixed Armory smoke definition required");return {};}
 if(!first_id||first_id>std::numeric_limits<std::uint64_t>::max()-11u){reject(failure,RetailArmoryRockSmokeError::world,"smoke twelve-object identity range");return {};}
 if(!same_services(current_session,rasters.get(),textures.get(),materials.get(),frames.get(),world.get(),failure))return {};
 {auto scope=world->begin_scene_submission(world,failure.world);if(!scope){reject(failure,RetailArmoryRockSmokeError::world,failure.world.operation);return {};}}
 for(const auto& object:world->scene_objects())if(object.id>=first_id&&object.id<=first_id+11u){reject(failure,RetailArmoryRockSmokeError::world,"smoke object identity range already occupied");return {};}
 std::shared_ptr<NativeRetailArmoryRockSmokeOwner> owner;
 const auto rollback=[&]() -> std::shared_ptr<NativeRetailArmoryRockSmokeOwner> {
  if(owner){const auto original=failure;RetailArmoryRockSmokeFailure cleanup;
   if(!owner->retire(cleanup)){failure=cleanup;failure.kind=RetailArmoryRockSmokeError::cleanup;failed_cleanup_owner=owner;}
   else failure=original;
  }return {};
 };
 try {
  // Real archive/member/art directory selection; embedded texture name stays empty.
  content::ContentVolumeFailure vf;auto file=volume.open_resource("mkda.pak",vf);
  if(!file){reject(failure,RetailArmoryRockSmokeError::content,"smoke mkda.pak native content open");return {};}
  RetailArchiveFailure af;auto archive=NativeRetailArchive::open(std::move(*file),af);
  if(!archive){reject(failure,RetailArmoryRockSmokeError::content,af.operation);return {};}
  RetailSsfBundleFailure sf;auto bundle=NativeRetailSsfBundle::open(*archive,0,sf);
  if(!bundle){reject(failure,RetailArmoryRockSmokeError::content,sf.operation);return {};}
  auto art=bundle->open_art_section(0,sf);auto resource=art?art->resource(definition.texture_directory_name(),sf):std::nullopt;
  if(!resource||resource->index()!=9||resource->record().raw_type!=2||resource->record().payload_offset!=1069696||resource->bytes().size()!=5888){reject(failure,RetailArmoryRockSmokeError::content,"actual Armory art texture9 ARMORY_SMOKEPUFF required");return {};}
  RetailSsfTextureFailure tf;auto pixels=decode_retail_ssf_texture(resource->bytes(),resource->record().payload_offset,tf);
  if(!pixels){reject(failure,RetailArmoryRockSmokeError::texture,tf.operation);return {};}
  if(!pixels->name.empty()||pixels->width!=64||pixels->height!=64||pixels->sampler_metadata!=0x1102u||pixels->source_alpha_class!=RetailSsfTextureAlphaClass::rgba||pixels->rgba_raw_alpha.size()!=16384){reject(failure,RetailArmoryRockSmokeError::texture,"actual empty-name64x64 raw-RGBA8 smoke texture profile");return {};}
  unsigned maximum_alpha=0;for(std::size_t i=3;i<pixels->rgba_raw_alpha.size();i+=4)maximum_alpha=std::max(maximum_alpha,unsigned(pixels->rgba_raw_alpha[i]));
  if(maximum_alpha!=74){reject(failure,RetailArmoryRockSmokeError::texture,"actual smoke raw alpha range required");return {};}
  owner=std::shared_ptr<NativeRetailArmoryRockSmokeOwner>(new NativeRetailArmoryRockSmokeOwner);
  owner->session_=current_session;owner->rasters_=std::move(rasters);owner->textures_=std::move(textures);owner->materials_=std::move(materials);owner->frames_=std::move(frames);owner->world_=std::move(world);
  owner->resources_=std::make_unique<RetailSceneResources>(owner->rasters_,owner->textures_,owner->materials_,owner->frames_,owner->world_);
  auto& journal=*owner->resources_;
  if(!journal.matches(owner->rasters_.get(),owner->textures_.get(),owner->materials_.get(),owner->frames_.get(),owner->world_.get())){
   reject(failure,RetailArmoryRockSmokeError::owner,"smoke diagnostic retirement with game callouts requires its unbound explicit continuation");return rollback();
  }
  journal.rasters.reserve(1);journal.textures.reserve(1);journal.materials.reserve(1);journal.frames.reserve(1);journal.scene_objects.reserve(12);
  auto domain=current_session->task_domain(failure.session);RetailTaskDomainFailure df;const auto cookie=domain?domain->next_cookie_from_130a50(df):std::nullopt;
  if(!cookie||!*cookie){reject(failure,RetailArmoryRockSmokeError::owner,"smoke actual Domain live cookie required");return rollback();}
  owner->cookie_=*cookie;
  RetailRendererRasterFailure rf;auto raster=owner->rasters_->create_raster({64,64,32,4,4,0x500},rf);
  if(!raster){reject(failure,RetailArmoryRockSmokeError::raster,rf.operation);return rollback();}journal.rasters.push_back(*raster);
  auto storage=owner->rasters_->lock_pixels(*raster,rf);
  if(!storage){reject(failure,RetailArmoryRockSmokeError::raster,rf.operation);return rollback();}
  if(storage->size()!=pixels->rgba_raw_alpha.size()){
   (void)owner->rasters_->unlock_pixels(*raster,rf);reject(failure,RetailArmoryRockSmokeError::raster,"smoke actual raster extent mismatch");return rollback();
  }
  std::memcpy(storage->data(),pixels->rgba_raw_alpha.data(),storage->size());
  if(!owner->rasters_->unlock_pixels(*raster,rf)){reject(failure,RetailArmoryRockSmokeError::raster,rf.operation);return rollback();}
  RetailRendererTextureFailure txf;
  auto texture=owner->textures_->create_texture({pixels->name,"",RetailRendererTextureFilter::linear,RetailRendererTextureAddress::wrap,RetailRendererTextureAddress::wrap},*raster,txf);
  if(!texture){reject(failure,RetailArmoryRockSmokeError::texture,txf.operation);return rollback();}
  journal.textures.push_back(*texture);journal.rasters.pop_back(); // Current raster now belongs to texture.
  RetailRendererMaterialFailure mf;auto material=owner->materials_->create_material({{255,255,255,255},{1,1,1},*texture},mf);
  if(!material){reject(failure,RetailArmoryRockSmokeError::material,mf.operation);return rollback();}journal.materials.push_back(*material);
  auto frame=owner->frames_->create_base_frame(failure.frame);
  if(!frame){reject(failure,RetailArmoryRockSmokeError::frame,failure.frame.operation);return rollback();}journal.frames.push_back(*frame);owner->geometry_frame_=*frame;
  if(!owner->frames_->set_modelling(*frame,{identity,NativeRetailRendererMatrixDomain::identity_shortcut_mask|3u},failure.frame)||!owner->frames_->synchronize_dirty(failure.frame)){reject(failure,RetailArmoryRockSmokeError::frame,failure.frame.operation);return rollback();}
  for(std::size_t i=0;i<12;++i){RetailWorldSceneObject object;object.id=first_id+i;object.frame=*frame;object.bounding_radius=0;object.material=*material;object.alpha_blended=true;object.visible=false;object.diagnostic_unlit_raw_rgba8=true;object.source_queue_key=52;object.triangles.resize(6);
   if(!owner->world_->add_scene_object(std::move(object),failure.world)){reject(failure,RetailArmoryRockSmokeError::world,failure.world.operation);return rollback();}
   const auto it=std::find_if(owner->world_->scene_objects().begin(),owner->world_->scene_objects().end(),[&](const auto& o){return o.id==first_id+i;});
   if(it==owner->world_->scene_objects().end()){owner->after_effect_unknown_=true;reject(failure,RetailArmoryRockSmokeError::after_effect_unknown,"smoke inserted object identity missing");return rollback();}
   owner->objects_[i]=it->identity; journal.scene_objects.emplace_back(first_id+i,it->identity);
  }
  auto random=current_session->fx_random(failure.session);if(!random){reject(failure,RetailArmoryRockSmokeError::owner,"smoke Session FX stream required");return rollback();}
  for(auto& emitter:owner->emitters_){auto reset=reset_retail_armory_smoke_emitter({},*random,numeric,failure.program);if(!reset){owner->after_effect_unknown_=true;reject(failure,RetailArmoryRockSmokeError::program,failure.program.operation);return rollback();}emitter.progress=*reset;}
  std::shared_ptr<NativeRetailGameSession> held;
  if(!owner->admit(failure,held))return rollback();
  return owner;
 }catch(const std::bad_alloc&){reject(failure,RetailArmoryRockSmokeError::allocation,"smoke native owner allocation");return rollback();}
 catch(...){reject(failure,RetailArmoryRockSmokeError::after_effect_unknown,"smoke creation native exception");if(owner)owner->after_effect_unknown_=true;return rollback();}
}

std::optional<bool> NativeRetailArmoryRockSmokeOwner::spawn(RetailRendererPoint3 position,RetailArmoryRockSmokeFailure& failure) noexcept {
 std::shared_ptr<NativeRetailGameSession> session;if(!admit(failure,session))return {};
 if(!source_point(position)){reject(failure,RetailArmoryRockSmokeError::program,"smoke normal-or-zero finite spawn position required");return {};}
 BusyScope guard(busy_);
 const auto slot=std::find_if(emitters_.begin(),emitters_.end(),[](const auto& e){return ready(e.progress);});
 if(slot==emitters_.end())return false;
 auto random=session->fx_random(failure.session);if(!random){reject(failure,RetailArmoryRockSmokeError::owner,"smoke Session FX stream required");return {};}
 auto reset=reset_retail_armory_smoke_emitter(slot->progress,*random,numeric,failure.program);
 if(!reset){after_effect_unknown_=true;reject(failure,RetailArmoryRockSmokeError::program,failure.program.operation);return {};}
 slot->progress=*reset;slot->position=position;slot->progress.inactive=false;active_=true;
 return true;
}

bool NativeRetailArmoryRockSmokeOwner::update_owned_resource_from_2ff210(RetailArmoryRockSmokeFailure& failure) noexcept {
 std::shared_ptr<NativeRetailGameSession> session;if(!admit(failure,session))return false;
 if(!active_)return true;
 BusyScope guard(busy_);
 auto step_owner=session->game_step(failure.session);game::MaterialMaintenanceFailure sf;
 auto snapshot=step_owner?step_owner->snapshot(sf):std::nullopt;
 if(!snapshot)return reject(failure,RetailArmoryRockSmokeError::owner,"smoke same Session game-step snapshot required");
 const auto step=std::bit_cast<float>(snapshot->material.value.bits);
 if(!source_scalar(step)||step<0)return reject(failure,RetailArmoryRockSmokeError::program,"smoke nonnegative finite Session step required");
 auto random=session->fx_random(failure.session);if(!random)return reject(failure,RetailArmoryRockSmokeError::owner,"smoke Session FX stream required");
 auto staged_emitters=emitters_;std::array<Particle,12> combined{};std::size_t born=0;bool entropy_effect=false;
 const auto fail_program=[&](){after_effect_unknown_=entropy_effect;return reject(failure,entropy_effect?RetailArmoryRockSmokeError::after_effect_unknown:RetailArmoryRockSmokeError::program,failure.program.operation);};
 for(auto& emitter:staged_emitters){
  const auto available=std::uint32_t(12-live_particles_-born);
  auto progress=advance_retail_armory_smoke_emission(emitter.progress,step,available,numeric,failure.program);
  if(!progress)return fail_program();emitter.progress=progress->emitter;
  for(std::uint32_t n=0;n<progress->requested_particles;++n){
   entropy_effect=true;auto value=make_retail_armory_smoke_particle(emitter.position,*random,numeric,failure.program);
   if(!value)return fail_program();auto rotation=evaluate_retail_armory_smoke_rotation(value->rotation,numeric,failure.program);
   if(!rotation)return fail_program();combined[born++]={*value,*rotation};
  }
  emitter.progress.emitted_particles+=progress->requested_particles;
  if(progress->requested_particles)emitter.progress.emission_started=true;
 }
 // Source physical ordering is NEW prefix then UPDATED OLD suffix. No old
 // death reclaims birth capacity in this pass, and newborns skip behavior.
 for(std::size_t i=0;i<live_particles_;++i){
  auto update=advance_retail_armory_smoke_particle(particles_[i].value,step,numeric,failure.program);
  if(!update)return fail_program();combined[born+i]={update->particle,particles_[i].rotation};
 }
 std::size_t count=born+live_particles_;
 for(std::size_t i=0;i<count;){
  if(combined[i].value.age>24){--count;if(i!=count)combined[i]=combined[count];}
  else ++i;
 }
 emitters_=staged_emitters;particles_=combined;live_particles_=count;
 if(!count&&std::all_of(emitters_.begin(),emitters_.end(),[](const auto& e){return ready(e.progress);}))active_=false;
 return true;
}

bool NativeRetailArmoryRockSmokeOwner::prepare_diagnostic_billboards(NativeRetailRendererCameraModule& cameras,
 const NativeRetailRendererCameraHandle& camera,RetailArmoryRockSmokeFailure& failure) noexcept {
 std::shared_ptr<NativeRetailGameSession> session;if(!admit(failure,session))return false;
 BusyScope guard(busy_);const auto core=session->renderer_core(failure.session);RetailRendererCoreFailure cf;
 if(!core||core->camera_module(cf).get()!=&cameras)return reject(failure,RetailArmoryRockSmokeError::owner,"smoke camera must belong to the actual Session Core");
 if(!frames_->synchronize_dirty(failure.frame)||!cameras.synchronize(camera,*frames_,failure.camera))return reject(failure,RetailArmoryRockSmokeError::frame,"smoke actual camera/Frame synchronization refused");
 const auto camera_frame=cameras.frame(camera,failure.camera);
 if(!camera_frame||!frames_->require_fully_synchronized(*camera_frame,failure.frame))return reject(failure,RetailArmoryRockSmokeError::frame,"smoke actual synchronized camera Frame required");
 const auto camera_state=frames_->observe(*camera_frame,failure.frame);const auto geometry_state=frames_->observe(geometry_frame_,failure.frame);
 if(!camera_state||!geometry_state||!geometry_state->parent.empty()||geometry_state->world.affine!=identity||geometry_state->modelling.affine!=identity)return reject(failure,RetailArmoryRockSmokeError::frame,"smoke owned geometry identity Frame required");
 const auto right=camera_state->world.affine.right,up=camera_state->world.affine.up;
 if(!finite_point(right)||!finite_point(up))return reject(failure,RetailArmoryRockSmokeError::frame,"smoke diagnostic camera basis must be finite");
 // Graphics-only arithmetic. Game motion/rotation above uses the independently
 // pinned retained policy. Source packet R=-.5right,U=.5up, no normalization.
 const double a[]{-.5*right.x-.5*up.x,-.5*right.y-.5*up.y,-.5*right.z-.5*up.z};
 const double b[]{-.5*right.x+.5*up.x,-.5*right.y+.5*up.y,-.5*right.z+.5*up.z};
 constexpr unsigned corner_for_vertex[]{0,1,2,2,1,3};
 constexpr unsigned origins[6][2]{{0,0},{21,0},{42,0},{0,32},{21,32},{42,32}};
 for(std::size_t i=0;i<12;++i){auto& update=updates_[i];update={};update.object=objects_[i];update.submission={i<live_particles_,52};
  if(i>=live_particles_)continue;
  const auto& p=particles_[i];const auto& v=p.value;
  if(v.uv_frame>=6)return reject(failure,RetailArmoryRockSmokeError::program,"smoke live UVframe outside fixed atlas");
  const double center[]{v.position.x,v.position.y,v.position.z};double first[3],second[3];
  for(unsigned k=0;k<3;++k){first[k]=(a[k]*p.rotation.cosine-b[k]*p.rotation.sine)*v.size;second[k]=(a[k]*p.rotation.sine+b[k]*p.rotation.cosine)*v.size;}
  RetailRendererPoint3 corners[4];
  for(unsigned corner=0;corner<4;++corner){const double* d=(corner==0||corner==3)?first:second;const double sign=(corner==0||corner==2)?-1:1;corners[corner]={float(center[0]+sign*d[0]),float(center[1]+sign*d[1]),float(center[2]+sign*d[2])};if(!finite_point(corners[corner]))return reject(failure,RetailArmoryRockSmokeError::world,"smoke finite diagnostic sprite corners required");}
  const float u0=float(origins[v.uv_frame][0])/64,u1=float(origins[v.uv_frame][0]+21)/64,v0=float(origins[v.uv_frame][1])/64,v1=float(origins[v.uv_frame][1]+32)/64;
  const float uv[4][2]{{u0,v0},{u1,v0},{u0,v1},{u1,v1}};
  update.local_center=v.position;double extent=0;
  for(unsigned vertex=0;vertex<6;++vertex){const auto c=corner_for_vertex[vertex];auto& output=update.vertices[vertex];output.position=corners[c];output.u=uv[c][0];output.v=uv[c][1];for(unsigned channel=0;channel<4;++channel)output.color[channel]=float(v.rgba[channel])/255;
   extent=std::max(extent,std::abs(double(output.position.x)-center[0])+std::abs(double(output.position.y)-center[1])+std::abs(double(output.position.z)-center[2]));
  }
  float radius=float(extent);if(double(radius)<extent)radius=std::nextafter(radius,std::numeric_limits<float>::infinity());
  if(!std::isfinite(radius))return reject(failure,RetailArmoryRockSmokeError::world,"smoke finite conservative L1 culling sphere required");update.bounding_radius=radius;
 }
 // Revalidate after camera synchronization callouts, before the batch commit.
 if(!same_services(session,rasters_.get(),textures_.get(),materials_.get(),frames_.get(),world_.get(),failure)||!object_identities(*world_,*resources_,objects_,failure))return false;
 for(const auto& object:world_->scene_objects())if(std::any_of(objects_.begin(),objects_.end(),[&](const auto& h){return h.same_identity(object.identity);})&&!object.frame.same_identity(geometry_frame_))return reject(failure,RetailArmoryRockSmokeError::frame,"smoke object Frame binding changed");
 if(!world_->set_diagnostic_billboard_vertices(updates_,failure.world))return reject(failure,RetailArmoryRockSmokeError::world,failure.world.operation);
 return true;
}

bool NativeRetailArmoryRockSmokeOwner::retire(RetailArmoryRockSmokeFailure& failure) noexcept {
 failure={};if(std::this_thread::get_id()!=thread_)return reject(failure,RetailArmoryRockSmokeError::wrong_thread,"smoke retirement owner thread required");
 if(busy_)return reject(failure,RetailArmoryRockSmokeError::reentrant,"smoke owner callout/update still active");
 if(retired_)return true;
 retirement_started_=true;cookie_=0;active_=false;BusyScope guard(busy_);
 if(resources_){
  // Exact journal handles make an already-removed original idempotent and
  // never grant authority over a replacement sharing its diagnostic ID.
  if(!resources_->cleanup(failure.world))return reject(failure,RetailArmoryRockSmokeError::cleanup,failure.world.operation);
  resources_.reset();
 }
 live_particles_=0;objects_={};geometry_frame_={};updates_={};
 world_.reset();frames_.reset();materials_.reset();textures_.reset();rasters_.reset();retired_=true;
 return true;
}
NativeRetailArmoryRockSmokeOwner::~NativeRetailArmoryRockSmokeOwner(){RetailArmoryRockSmokeFailure failure;if(!retire(failure))std::fprintf(stderr,"native smoke explicit retirement still required: %s\n",failure.operation);}
std::uint32_t NativeRetailArmoryRockSmokeOwner::source_cookie() const noexcept {
 if(std::this_thread::get_id()!=thread_||retirement_started_||retired_||session_.expired())return 0;return cookie_;
}
void NativeRetailArmoryRockSmokeOwner::cleanup_from_12fa00(){
 RetailArmoryRockSmokeFailure failure;
 if(!retire(failure))throw std::logic_error(failure.operation);
}
std::optional<RetailArmoryRockSmokeObservation> NativeRetailArmoryRockSmokeOwner::observe(RetailArmoryRockSmokeFailure& failure) const noexcept {
 failure={};if(std::this_thread::get_id()!=thread_){reject(failure,RetailArmoryRockSmokeError::wrong_thread,"smoke observation owner thread required");return {};}
 if(busy_){reject(failure,RetailArmoryRockSmokeError::reentrant,"smoke owner callout/update active");return {};}
 if(!retired_&&session_.expired()){reject(failure,RetailArmoryRockSmokeError::owner,"smoke Session lifetime expired");return {};}
 RetailArmoryRockSmokeObservation result{};result.active=active_;result.live_particles=live_particles_;result.retiring=retirement_started_;result.retired=retired_;result.after_effect_unknown=after_effect_unknown_;
 for(std::size_t i=0;i<6;++i){result.emitters[i]=emitters_[i].progress;if(!retirement_started_&&!emitters_[i].progress.inactive&&!ready(emitters_[i].progress))++result.active_emitters;}
 return result;
}
}
