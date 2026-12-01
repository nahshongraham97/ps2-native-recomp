// Native source-derived emitter using the actual Session, task registry,
// observed Background, rock resource and fixed smoke owner.
#include "mka/retail_armory_rocks_emitter.hpp"
#include "mka/retail_armory_rocks_transform.hpp"
#include "retail_armory_rocks_emitter_state.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <new>
#include <stdexcept>
namespace mka::retail {
namespace {
bool fail(RetailArmoryRocksEmitterFailure& f,RetailArmoryRocksEmitterError k,const char* op) noexcept {
 f.kind=k;f.operation=op;return false;
}
struct Busy{bool& value;explicit Busy(bool& x):value(x){value=true;}~Busy(){value=false;}};
float value(std::uint32_t x)noexcept{return std::bit_cast<float>(x);}
RetailArmoryRockPoseIntent pose(const RetailArmoryRockParticle& p)noexcept{
 return {p.pose_stage,p.position,p.scale,p.angle_parameters_degrees};
}
bool finite(const RetailRendererAffine& a)noexcept{
 const RetailRendererPoint3 rows[]{a.right,a.up,a.at,a.translation};
 for(const auto& row:rows)if(!std::isfinite(row.x)||!std::isfinite(row.y)||!std::isfinite(row.z))return false;
 return true;
}
}
class NativeRetailArmoryRocksSceneBinding::PositionVisitor final:public NativeRetailObserverCallback {
public:
 void invoke(const std::shared_ptr<NativeRetailObservedObject>& object)override{
  auto background=std::dynamic_pointer_cast<NativeRetailArmoryRocksSceneBinding>(object);
  if(!background)throw std::runtime_error("13C540 required native resource owner type is unbound");
  RetailArmoryRocksEmitterFailure f;
  if(!background->consume_background_position_from_13b180(f))throw std::runtime_error(f.operation);
 }
};

std::shared_ptr<NativeRetailArmoryRocksSceneRegistration> NativeRetailArmoryRocksSceneBinding::create(
 std::shared_ptr<NativeRetailGameSession> session,std::shared_ptr<NativeRetailArmoryRockRenderOwner> render,
 std::shared_ptr<NativeRetailRendererFrames> frames,std::shared_ptr<NativeRetailWorld> world,
 std::shared_ptr<RetailSceneResources> resources,const NativeRetailLoadedSsfAtomicBinding& parent,
 const NativeRetailLoadedSsfAtomicBinding& child,std::shared_ptr<NativeRetailArmoryRockSmokeOwner> smoke,
 RetailArmoryRocksMotionPolicy policy,RetailArmoryBackgroundPositionPolicy position_policy,
 std::shared_ptr<NativeRetailArmoryRocksSceneRegistration>& failed_registration,
 RetailArmoryRocksEmitterFailure& f) {
 f={};
 if(failed_registration){fail(f,RetailArmoryRocksEmitterError::cleanup,"Background failed-registration journal must initially be empty");return {};}
 if(policy!=RetailArmoryRocksMotionPolicy::retained_aot_finite||
    position_policy!=RetailArmoryBackgroundPositionPolicy::source_constructor_position_only){
  fail(f,RetailArmoryRocksEmitterError::source_profile,"Background constructor/position-only source policy required");return {};
 }
 if(!session||!session->validate_current_thread(f.session)||!frames||!world||!resources||!render||!smoke){
  fail(f,RetailArmoryRocksEmitterError::owner,"Background actual Session/resource/render/smoke owners required");return {};
 }
 const auto core=session->renderer_core(f.session);RetailRendererCoreFailure cf;
 if(!core||!world->same_core(core.get())||core->frames(cf)!=frames||render->frames_!=frames||render->world_!=world||
    smoke->frames_!=frames||smoke->world_!=world||smoke->session_.lock()!=session||
    !resources->matches(nullptr,nullptr,nullptr,frames.get(),world.get())){
  fail(f,RetailArmoryRocksEmitterError::owner,"Background owners must share actual Session/Core/Frames/World");return {};
 }
 if(parent.source_atomic_index()!=103||parent.source_frame_index()!=14||
    child.source_atomic_index()!=104||child.source_frame_index()!=16||
    parent.source_atomic_words()[1]!=0x10u||child.source_atomic_words()[1]!=0x0fu||
    !parent.same_clump(child)||!parent.validate(*world,*frames,f.render.world)||!child.validate(*world,*frames,f.render.world)){
  fail(f,RetailArmoryRocksEmitterError::source_profile,"Background exact loaded selector0x10/child0x0F shared graph required");return {};
 }
 const auto parent_frame=frames->observe(parent.frame(),f.frame),child_frame=frames->observe(child.frame(),f.frame);
 if(!parent_frame||!child_frame||!child_frame->parent.same_identity(parent.frame())||
    !finite(parent_frame->modelling.affine)){
  fail(f,RetailArmoryRocksEmitterError::frame,"Background actual finite local model and child topology required");return {};
 }
 auto* domain=session->task_domain(f.session);auto* registry=domain?domain->registry(f.domain):nullptr;
 const auto lists=session->game_task_lists(f.session);
 const auto initial=session->initial_game_tasks(f.session);
 if(!registry||!lists||!initial){
  fail(f,RetailArmoryRocksEmitterError::task_domain,"Background actual source global roots/initial task owner required");return {};
 }
 const auto pool=registry->retained_pool(f.registry);
 if(!pool||!lists->same_pool(pool,f.lists)||!initial->same_pool(pool,f.initial_tasks)||
    !initial->same_lists(lists,f.initial_tasks)){
  fail(f,RetailArmoryRocksEmitterError::owner,"Background actual shared task pool/list identity required");return {};
 }
 const auto e024=lists->root(RetailGameTaskListRoot::e024,f.lists),e020=lists->root(RetailGameTaskListRoot::e020,f.lists);
 const auto first=e024?e024->observe(f.observer):std::nullopt;
 const auto second=e020?e020->observe(f.observer):std::nullopt;
 // Explicit prefix scope. Never manufacture empty roots or replace unknown
 // live source owners with a singleton callback. Later full owner sets need
 // their own concrete type dispatch/initializers.
 if(!first||!second||first->linked||first->pending||first->after_effect_unknown||
    second->linked||second->pending||second->after_effect_unknown){
  fail(f,RetailArmoryRocksEmitterError::source_profile,"Background prefix requires actual fresh e024/e020; other source owners unbound");return {};
 }
 try{
  auto result=std::shared_ptr<NativeRetailArmoryRocksSceneBinding>(new NativeRetailArmoryRocksSceneBinding);
  auto registration=std::shared_ptr<NativeRetailArmoryRocksSceneRegistration>(new NativeRetailArmoryRocksSceneRegistration);
  registration->binding_=result;registration->root_=e024;result->registration_=registration;
  auto visitor=std::make_shared<PositionVisitor>();
  registration->initial_=initial;registration->visitor_=visitor;
  result->instances_=std::make_shared<RetailArmoryRocksInstanceState>();
  result->session_=session;result->render_=std::move(render);result->frames_=std::move(frames);
  result->world_=std::move(world);result->background_resources_=std::move(resources);
  result->parent_binding_=parent;result->child_binding_=child;result->background_=parent.frame();
  result->smoke_=std::move(smoke);result->policy_=policy;
  result->cached_position_=parent_frame->modelling.affine.translation;
  result->constructor_affine_=parent_frame->modelling.affine;
  // Actual native allocation precedes source130A50 identity assignment. No
  // hardcoded or independent generation is manufactured.
  const auto cookie=domain->next_cookie_from_130a50(f.domain);
  if(!cookie||!*cookie){fail(f,RetailArmoryRocksEmitterError::task_domain,"Background live source constructor cookie required");return {};}
  result->cookie_=*cookie;
  registration->link_=e024->insert_owned_argument_from_12fee0(result,f.observer);
  if(!registration->link_){
   result->cookie_=0;fail(f,RetailArmoryRocksEmitterError::owner,"Background actual e024 source registration failed");return {};
  }
  // Every allocation/observer publication is staged before final conditional
  // callback publication. No old target is replaced. Unpublished rollback
  // retires only this registration/cookie, never the caller's resource owners.
  if(!initial->bind_callback_if_empty_from_native_source(
      RetailInitialGameTaskCallback::camera_13c540,visitor,f.initial_tasks)){
   fail(f,RetailArmoryRocksEmitterError::owner,"Background camera13C540 callback already bound or source lease admission failed");
   const auto primary_failure=f;RetailArmoryRocksEmitterFailure rollback;
   if(!registration->retire(rollback))failed_registration=registration;
   f=primary_failure;return {};
  }
  registration->callback_bound_=true;
  result->published_=true; // No remaining allocation/callout/failing step.
  return registration;
 }catch(const std::bad_alloc&){
  fail(f,RetailArmoryRocksEmitterError::allocation,"Background typed state/source observer staging allocation");return {};
 }
}

bool NativeRetailArmoryRocksSceneBinding::consume_background_position_from_13b180(
 RetailArmoryRocksEmitterFailure& f)noexcept{
 f={};
 if(std::this_thread::get_id()!=thread_)return fail(f,RetailArmoryRocksEmitterError::wrong_thread,"Background position owner thread");
 if(busy_)return fail(f,RetailArmoryRocksEmitterError::reentrant,"Background recursive position consumer");
 if(!published_||retirement_started_||retired_||!cookie_)return fail(f,RetailArmoryRocksEmitterError::retired,"Background source owner unpublished or retiring");
 const auto session=session_.lock();
 if(!session||!session->validate_current_thread(f.session)||!parent_binding_||!child_binding_||
    !parent_binding_->validate(*world_,*frames_,f.render.world)||!child_binding_->validate(*world_,*frames_,f.render.world))
  return fail(f,RetailArmoryRocksEmitterError::owner,"Background actual source frame/resource ownership expired");
 if(!initial_position_sync_&&!position_sync_requested_)return true;
 const auto observed=frames_->observe(background_,f.frame);
 if(!observed)return fail(f,RetailArmoryRocksEmitterError::frame,f.frame.operation);
 auto model=observed->modelling;
 // Only the explicit constructor/position-only source profile is implemented.
 // Preserve actual model basis, X/Z cached translation and all other fields;
 // external rotation/velocity/scale mutations require their proved producer.
 if(model.affine.right!=constructor_affine_.right||model.affine.up!=constructor_affine_.up||
    model.affine.at!=constructor_affine_.at)
  return fail(f,RetailArmoryRocksEmitterError::source_profile,"Background unbound non-position model writer");
 model.affine.translation=cached_position_;model.properties&=~0x20000u;
 if(!finite(model.affine))return fail(f,RetailArmoryRocksEmitterError::frame,"Background finite local translation required");
 // Requires the reviewed private World friendship. One validated frame write,
 // no allocations/callouts; real World borrows cannot observe partial update.
 if(world_->scene_submission_active_.load(std::memory_order_acquire)||world_->scene_object_mutation_active_)
  return fail(f,RetailArmoryRocksEmitterError::reentrant,"Background actual World submission/mutation blocks frame consumer");
 Busy local(busy_);Busy world_mutation(world_->scene_object_mutation_active_);
 if(!frames_->set_modelling(background_,model,f.frame))return fail(f,RetailArmoryRocksEmitterError::frame,f.frame.operation);
 initial_position_sync_=false; // Source bit1 remains persistent once requested.
 return true;
}
bool NativeRetailArmoryRocksSceneBinding::revoke(RetailArmoryRocksEmitterFailure& f)noexcept{
 f={};if(std::this_thread::get_id()!=thread_)return fail(f,RetailArmoryRocksEmitterError::wrong_thread,"Background revoke owner thread");
 if(busy_)return fail(f,RetailArmoryRocksEmitterError::reentrant,"Background revoke during position consumer");
 retirement_started_=true;cookie_=0;return true;
}
bool NativeRetailArmoryRocksSceneBinding::retire(RetailArmoryRocksEmitterFailure& f){
 if(!revoke(f))return false;if(retired_)return true;
 Busy guard(busy_);
 if(!published_){instances_.reset();retired_=true;return true;}
 if(auto emitter=current_emitter_.lock())if(!emitter->retire_task(f))return false;
 if(smoke_&&!smoke_->retire(f.smoke))return fail(f,RetailArmoryRocksEmitterError::cleanup,f.smoke.operation);
 if(render_&&!render_->retire(f.render))return fail(f,RetailArmoryRocksEmitterError::cleanup,f.render.operation);
 if(background_resources_&&!background_resources_->cleanup(f.render.world))
  return fail(f,RetailArmoryRocksEmitterError::cleanup,f.render.world.operation);
 instances_.reset();retired_=true;return true;
}
bool NativeRetailArmoryRocksSceneRegistration::retire(RetailArmoryRocksEmitterFailure& f){
 f={};if(std::this_thread::get_id()!=thread_)return fail(f,RetailArmoryRocksEmitterError::wrong_thread,"Background registration owner thread");
 if(retired_)return true;
 if(busy_)return fail(f,RetailArmoryRocksEmitterError::reentrant,"Background registration retirement reentry");
 Busy guard(busy_);
 if(binding_&&!binding_->retire(f))return false;
 if(root_&&link_&&!root_->retire_link_from_12fa00(link_,f.observer))
  return fail(f,RetailArmoryRocksEmitterError::cleanup,"Background actual source observer retirement");
 link_.reset();root_.reset(); // Completed progress is never retried as stale.
 if(callback_bound_){
  if(!initial_||!initial_->release_callback_if_same_from_native_source(
      RetailInitialGameTaskCallback::camera_13c540,visitor_,f.initial_tasks))
   return fail(f,RetailArmoryRocksEmitterError::cleanup,"Background exact-own camera13C540 callback release");
  callback_bound_=false;
 }
 visitor_.reset();initial_.reset();retired_=true;return true;
}
std::uint32_t NativeRetailArmoryRocksSceneBinding::source_cookie()const noexcept{
 if(std::this_thread::get_id()!=thread_)return 0;return cookie_;
}
void NativeRetailArmoryRocksSceneBinding::cleanup_from_12fa00(){
 RetailArmoryRocksEmitterFailure f;if(!retire(f))throw std::runtime_error(f.operation);
}
std::uint32_t NativeRetailArmoryRocksEmitterData::source_cookie()const noexcept{
 if(std::this_thread::get_id()!=thread_)return 0;return cookie_;
}
void NativeRetailArmoryRocksEmitterData::cleanup_from_12fa00(){
 if(std::this_thread::get_id()!=thread_)throw std::runtime_error("A010 required data cleanup owner thread");
 cookie_=0;retired_=true;scene_.reset();instances_.reset();
 // Resource particle/matrix/flags and last published draws survive elsewhere.
}

class NativeRetailArmoryRocksEmitter::Body final:public NativeRetailTaskBody{
 std::shared_ptr<NativeRetailArmoryRocksEmitter> owner_;
public:
 explicit Body(std::shared_ptr<NativeRetailArmoryRocksEmitter> owner):owner_(std::move(owner)){}
 NativeTaskStep run()override{
  auto& owner=*owner_;RetailArmoryRocksEmitterFailure f;
  if(owner.busy_||owner.after_effect_unknown_)throw std::runtime_error("A010 recursive/unresolved body");
  Busy guard(owner.busy_); // Guard before any effectful E8 data/cleanup callout.
  const auto session=owner.session_.lock();
  auto* domain=session?session->task_domain(f.session):nullptr;
  auto* registry=domain?domain->registry(f.domain):nullptr;
  if(!registry){owner.last_failure_=f;owner.after_effect_unknown_=true;throw std::runtime_error("A010 actual Session registry unavailable");}
  const auto found=registry->armory_rocks_data_from_12e930(owner.task_.lock(),owner.saved_task_cookie_,f.registry);
  if(!found){
   fail(f,RetailArmoryRocksEmitterError::task_registry,"A010 required first E8 data resolution failed");
   owner.last_failure_=f;owner.after_effect_unknown_=true;throw std::runtime_error(f.operation);
  }
  if(!*found)return NativeTaskStep::returned(-1.0f);
  const auto data=std::dynamic_pointer_cast<NativeRetailArmoryRocksEmitterData>(*found);
  if(!data){
   fail(f,RetailArmoryRocksEmitterError::observed_data,"A010 actual required data type unbound");
   owner.last_failure_=f;owner.after_effect_unknown_=true;throw std::runtime_error(f.operation);
  }
  if(!owner.update_from_292090(*data,f)){
   owner.last_failure_=f;owner.after_effect_unknown_=true;throw std::runtime_error(f.operation);
  }
  return NativeTaskStep::returned(1.0f);
 }
 void cleanup(bool release_allowed)override{
  if(!release_allowed)return;
  owner_->retired_=true;owner_->data_.reset(); // Never release/hide Scene resources.
 }
};

std::shared_ptr<NativeRetailArmoryRocksEmitter> NativeRetailArmoryRocksEmitter::start_from_291c00(
 const std::shared_ptr<NativeRetailGameSession>& session,const std::shared_ptr<NativeRetailArmoryRocksSceneBinding>& scene,
 std::int32_t level,RetailArmoryRocksEmitterFailure& f){
 f={};
 if(level!=2){fail(f,RetailArmoryRocksEmitterError::unbound_level,"A010 exact Armory source level2 required");return {};}
 if(!session||!scene||scene->session_.lock()!=session||!session->validate_current_thread(f.session)||
    scene->retirement_started_||scene->retired_||!scene->cookie_||!scene->instances_){
  fail(f,RetailArmoryRocksEmitterError::owner,"A010 actual live Background/source state required");return {};
 }
 if(scene->current_emitter_.lock()){
  fail(f,RetailArmoryRocksEmitterError::unbound_startup,"A010 repeated startup ownership remains unbound");return {};
 }
 auto* domain=session->task_domain(f.session);auto* registry=domain?domain->registry(f.domain):nullptr;
 if(!registry){fail(f,RetailArmoryRocksEmitterError::task_domain,"A010 actual born task registry required");return {};}
 const auto observed=scene->render_->observe(f.render);
 if(!observed||observed->retiring||observed->retired||observed->primary_active||observed->secondary_active||
    observed->primary_batches!=6||observed->world_objects!=127){
  fail(f,RetailArmoryRocksEmitterError::render,"A010 exact real7/85 zero-active resource birth required");return {};
 }
 try{
  auto owner=std::shared_ptr<NativeRetailArmoryRocksEmitter>(new NativeRetailArmoryRocksEmitter);
  auto data=std::shared_ptr<NativeRetailArmoryRocksEmitterData>(new NativeRetailArmoryRocksEmitterData);
  auto body=std::make_shared<Body>(owner);
  owner->session_=session;owner->scene_=scene;owner->data_=data;
  data->scene_=scene;data->instances_=scene->instances_;
  data->captured_background_local_y_=scene->cached_position_.y;
  // Source12EC50 task identity precedes130D00 data identity. Native
  // publication allocations differ from guest allocation order; failure stops
  // with consumed source cookies recorded, never invents/replays a token.
  const auto task_cookie=domain->next_cookie_from_130a50(f.domain);
  const auto data_cookie=task_cookie?domain->next_cookie_from_130a50(f.domain):std::nullopt;
  if(!task_cookie||!*task_cookie||!data_cookie||!*data_cookie){
   data->cleanup_from_12fa00();fail(f,RetailArmoryRocksEmitterError::task_domain,"A010 actual nonzero source task/data cookies required");return {};
  }
  data->cookie_=*data_cookie;
  auto task=registry->publish_armory_rocks_task_from_12de80(*task_cookie,body,data,f.registry);
  if(!task){data->cleanup_from_12fa00();fail(f,RetailArmoryRocksEmitterError::task_registry,"A010 source publication failed");return {};}
  owner->task_=task;owner->saved_task_cookie_=*task_cookie;scene->current_emitter_=owner;return owner;
 }catch(const std::bad_alloc&){fail(f,RetailArmoryRocksEmitterError::allocation,"A010 typed body/data staging allocation");return {};}
}

bool NativeRetailArmoryRocksEmitter::apply_callback31(bool argument,RetailArmoryRocksEmitterFailure& f){
 f={};
 if(std::this_thread::get_id()!=thread_)return fail(f,RetailArmoryRocksEmitterError::wrong_thread,"292030 native owner thread");
 if(busy_)return fail(f,RetailArmoryRocksEmitterError::reentrant,"292030 reentry");
 if(after_effect_unknown_)return fail(f,RetailArmoryRocksEmitterError::after_effect_unknown,"292030 prior effectful E8 failure remains unresolved");
 const auto task=task_.lock();if(!task)return true; // Source pointer guard first.
 const auto session=session_.lock();auto* domain=session?session->task_domain(f.session):nullptr;
 auto* registry=domain?domain->registry(f.domain):nullptr;
 if(!registry)return fail(f,RetailArmoryRocksEmitterError::task_domain,"292030 actual Session registry unavailable");
 Busy guard(busy_);
 const auto found=registry->armory_rocks_data_from_12e930(task,saved_task_cookie_,f.registry);
 if(!found){
  fail(f,RetailArmoryRocksEmitterError::task_registry,"292030 effectful actual E8 resolution failed");
  last_failure_=f;after_effect_unknown_=true;return false;
 }
 if(!*found)return true;
 const auto data=std::dynamic_pointer_cast<NativeRetailArmoryRocksEmitterData>(*found);
 if(!data){
  fail(f,RetailArmoryRocksEmitterError::observed_data,"292030 actual A010 data type unbound");
  last_failure_=f;after_effect_unknown_=true;return false;
 }
 data->suppressed_=!argument;return true;
}

bool NativeRetailArmoryRocksEmitter::update_from_292090(NativeRetailArmoryRocksEmitterData& data,
 RetailArmoryRocksEmitterFailure& f){
 f={};const auto session=session_.lock();const auto scene=data.scene_.lock();const auto state=data.instances_.lock();
 if(!session||!scene||scene!=scene_.lock()||scene->session_.lock()!=session||
    !state||state!=scene->instances_||data.retired_||!data.cookie_||scene->retirement_started_||scene->retired_)
  return fail(f,RetailArmoryRocksEmitterError::owner,"292090 actual required Scene/component state expired");
 auto random=session->random(f.session);auto step=session->game_step(f.session);
 game::MaterialMaintenanceFailure sf;const auto snapshot=step?step->snapshot(sf):std::nullopt;
 if(!random||!snapshot)return fail(f,RetailArmoryRocksEmitterError::owner,"292090 actual current Session step/random required");
 auto timer=advance_retail_armory_rocks_emission_timer(data.remaining_interval_,
     value(snapshot->material.value.bits),scene->policy_,f.motion);
 if(!timer)return fail(f,RetailArmoryRocksEmitterError::motion,f.motion.operation);
 data.remaining_interval_=timer->remaining; // Before suppression.
 if(!data.suppressed_&&timer->elapsed){
  if(data.next_primary_>=state->primary.size())return fail(f,RetailArmoryRocksEmitterError::observed_data,"292090 primary index outside actual source batches");
  auto& batch=state->primary[data.next_primary_];
  if(batch.active<batch.particles.size()){
   auto p=make_retail_armory_primary_rock(*random,scene->policy_,f.motion);
   if(!p)return fail(f,RetailArmoryRocksEmitterError::motion,f.motion.operation);
   auto matrix=evaluate_retail_armory_rock_pose(pose(*p),scene->policy_,f.motion);
   if(!matrix)return fail(f,RetailArmoryRocksEmitterError::motion,f.motion.operation);
   batch.particles[batch.active]=*p;batch.rendered[batch.active]={*matrix,true};++batch.active;
   data.next_primary_=(data.next_primary_+1)%state->primary.size();
   auto interval=sample_retail_armory_rocks_random(*random,RetailArmoryRocksRandomAdapter::nonnegative,
     value(0x41200000),RetailArmoryRocksRandomPolicy::pinned_aot_finite,f.random);
   if(!interval)return fail(f,RetailArmoryRocksEmitterError::random,f.random.operation);
   // Exact startup min+0/max10. +0+(-0) yields+0; nonzero positive sample
   // is unchanged, without introducing host arithmetic or extra entropy.
   data.remaining_interval_=(std::bit_cast<std::uint32_t>(*interval)&0x7fffffffu)?*interval:0.0f;
  } // FULL selected batch skips append/index/reset ENTIRELY.
 }
 std::size_t primary_precount=0;
 const auto advance=[&](RetailArmoryRocksInstanceState::Batch& batch,bool primary)->bool{
  for(std::size_t index=0;index<batch.active;++index){
   const auto p=batch.particles[index];
   std::optional<RetailArmoryRockMotionResult> next;
   if(p.mode==RetailArmoryRockMode::flight)next=advance_retail_armory_rock_flight(p,*random,scene->policy_,f.motion);
   else if(p.mode==RetailArmoryRockMode::falling)next=advance_retail_armory_rock_falling(p,scene->policy_,f.motion);
   else return fail(f,RetailArmoryRocksEmitterError::observed_data,"292090 unbound source particle mode");
   if(!next)return fail(f,RetailArmoryRocksEmitterError::motion,f.motion.operation);
   auto matrix=evaluate_retail_armory_rock_pose(next->pose,scene->policy_,f.motion);
   if(!matrix)return fail(f,RetailArmoryRocksEmitterError::motion,f.motion.operation);
   batch.particles[index]=next->particle;batch.rendered[index]={*matrix,true};
   if(next->removal_threshold_crossed){
    if(primary){
     auto y=sample_retail_armory_rocks_impact_height(data.captured_background_local_y_,*random,scene->policy_,f.motion);
     if(!y)return fail(f,RetailArmoryRocksEmitterError::motion,f.motion.operation);
     scene->cached_position_.y=*y;scene->position_sync_requested_=true;
     const auto smoke=scene->smoke_->spawn(next->particle.position,f.smoke);
     if(!smoke)return fail(f,RetailArmoryRocksEmitterError::smoke,f.smoke.operation);
     // false is genuine source pool exhaustion. Fragments still follow.
     for(unsigned fragment=0;fragment<7;++fragment){
      auto& secondary=state->secondary;
      if(secondary.active>=secondary.particles.size())break;
      auto part=make_retail_armory_rock_fragment(next->particle.position,*random,scene->policy_,f.motion);
      if(!part)return fail(f,RetailArmoryRocksEmitterError::motion,f.motion.operation);
      auto placed=evaluate_retail_armory_rock_pose(pose(*part),scene->policy_,f.motion);
      if(!placed)return fail(f,RetailArmoryRocksEmitterError::motion,f.motion.operation);
      secondary.particles[secondary.active]=*part;secondary.rendered[secondary.active]={*placed,true};++secondary.active;
     }
    }
    if(index+1<batch.active){
     batch.particles[index]=batch.particles[batch.active-1];
     batch.rendered[index]=batch.rendered[batch.active-1];
    }
    --batch.active; // Normal for increment SKIPS the swapped-in particle.
   }
  }
  return true;
 };
 for(auto& batch:state->primary){primary_precount+=batch.active;if(!advance(batch,true))return false;}
 if(primary_precount==0)scene->cached_position_.y=data.captured_background_local_y_;
 if(!advance(state->secondary,false))return false; // Includes new fragments.
 for(std::size_t i=0;i<state->primary.size();++i){
  const auto& b=state->primary[i];state->publication[i].active=std::span(b.rendered).first(b.active);
 }
 const auto& b=state->secondary;
 if(!scene->render_->publish(state->publication,{std::span(b.rendered).first(b.active)},f.render))
  return fail(f,RetailArmoryRocksEmitterError::render,f.render.operation);
 return true;
}

bool NativeRetailArmoryRocksEmitter::retire_task(RetailArmoryRocksEmitterFailure& f){
 f={};if(std::this_thread::get_id()!=thread_)return fail(f,RetailArmoryRocksEmitterError::wrong_thread,"A010 retirement owner thread");
 if(busy_)return fail(f,RetailArmoryRocksEmitterError::reentrant,"A010 retirement during current callback");
 const auto task=task_.lock();if(!task||retired_)return true;
 Busy guard(busy_); // Cleanup/E8 callouts cannot reenter this actual owner.
 const auto session=session_.lock();auto* domain=session?session->task_domain(f.session):nullptr;
 auto* registry=domain?domain->registry(f.domain):nullptr;
 if(!registry)return fail(f,RetailArmoryRocksEmitterError::task_domain,"A010 retirement actual registry unavailable");
 // Native safety divergence: original12FA00 may unlink before the virtual
 //12EE70/12EFB0 guard returns. Preserve the actual active task for the explicit
 // later12F030 source reset instead of losing cleanup reachability.
 const auto releasable=registry->task_payload_release_allowed_from_12ee70(task,f.registry);
 if(!releasable)return fail(f,RetailArmoryRocksEmitterError::task_registry,"A010 retirement exact active lifetime preflight failed");
 if(!*releasable)return fail(f,RetailArmoryRocksEmitterError::cleanup,"A010 current/retention source guard blocks retirement before unlink");
 auto found=registry->armory_rocks_data_from_12e930(task,saved_task_cookie_,f.registry);
 if(!found){
  fail(f,RetailArmoryRocksEmitterError::task_registry,"A010 retirement effectful data resolution failed");
  last_failure_=f;after_effect_unknown_=true;return false;
 }
 if(!*found)return retired_?true:fail(f,RetailArmoryRocksEmitterError::cleanup,
     "A010 stale data/cookie absence does not prove actual body cleanup");
 if(!registry->retire_link(task,f.registry))return fail(f,RetailArmoryRocksEmitterError::task_registry,"A010 actual task link retirement failed");
 // An unlink guarded by current/retention is not data destruction success.
 if(!retired_)return fail(f,RetailArmoryRocksEmitterError::cleanup,"A010 current/retention guard keeps required task payload live");
 return true;
}
std::optional<RetailArmoryRocksEmitterObservation> NativeRetailArmoryRocksEmitter::observe(RetailArmoryRocksEmitterFailure& f)const noexcept{
 f={};if(std::this_thread::get_id()!=thread_){fail(f,RetailArmoryRocksEmitterError::wrong_thread,"A010 observation owner thread");return {};}
 if(busy_){fail(f,RetailArmoryRocksEmitterError::reentrant,"A010 observation during current effects");return {};}
 if(after_effect_unknown_){f=last_failure_;return {};}
 const auto data=data_.lock();const auto scene=scene_.lock();
 if(!data||data->retired_||!data->cookie_||!scene||!scene->instances_){fail(f,RetailArmoryRocksEmitterError::retired,"A010 required data retired; Scene resources have independent lifetime");return {};}
 RetailArmoryRocksEmitterObservation result;for(std::size_t i=0;i<6;++i)result.primary_active[i]=scene->instances_->primary[i].active;
 result.secondary_active=scene->instances_->secondary.active;result.next_primary=data->next_primary_;
 result.remaining_interval=data->remaining_interval_;result.suppressed=data->suppressed_;result.retired=retired_;return result;
}
} // namespace mka::retail

