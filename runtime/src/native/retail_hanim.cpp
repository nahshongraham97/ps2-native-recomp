#include "mka/retail_hanim.hpp"
#include "mka/retail_animation_types.hpp"
#include "mka/retail_game_session.hpp"
#include <algorithm>
#include <bit>
#include <limits>
#include <new>
#include <stdexcept>
namespace mka::retail {
struct NativeRetailHAnimHierarchyLifetime final {};
namespace {
bool fail(RetailHAnimFailure& f,RetailHAnimError k,const char* text,std::size_t at=0)noexcept{
 f.kind=k;f.operation=text;f.offset=at;return false;
}
bool frame_failure(RetailHAnimFailure& f,RetailRendererFrameFailure d)noexcept{
 f.frame=d;return fail(f,RetailHAnimError::invalid_frame,d.operation);
}
}
struct NativeRetailHAnimFrames::Operation {
 const NativeRetailHAnimFrames& owner;
 std::optional<Lease> lease;
 bool armed{};
 Operation(const NativeRetailHAnimFrames& value,RetailHAnimFailure& f)noexcept:owner(value){
  lease=owner.admit(f);if(!lease)return;
  RetailRendererFrameFailure ff;
  if(!owner.frames_->admit(ff)){frame_failure(f,ff);lease.reset();return;}
  owner.busy_=true;owner.frames_->busy_=true;armed=true;
 }
 ~Operation(){if(armed){owner.frames_->busy_=false;owner.busy_=false;}}
 explicit operator bool()const noexcept{return armed;}
 bool current(RetailHAnimFailure& f)const noexcept{
  if(!owner.admit(f,true))return false;
  if(!owner.frames_->active_.load(std::memory_order_acquire))
   return fail(f,RetailHAnimError::retired,"011E actual Frame owner retired during allocation");
  return true;
 }
};
NativeRetailHAnimHierarchy::NativeRetailHAnimHierarchy(
 std::weak_ptr<NativeRetailHAnimFrames> owner,std::weak_ptr<NativeRetailRendererCore> core)noexcept
 :owner_(std::move(owner)),core_(std::move(core)){}
NativeRetailHAnimHierarchy::~NativeRetailHAnimHierarchy(){retire();}
struct NativeRetailHAnimHierarchy::Borrow {
 std::shared_ptr<NativeRetailHAnimHierarchy> self;
 explicit Borrow(std::shared_ptr<NativeRetailHAnimHierarchy> h)noexcept:self(std::move(h)){++self->borrows_;}
 ~Borrow(){--self->borrows_;self->finish_retirement();}
};
void NativeRetailHAnimHierarchy::retire()noexcept{
 lifetime_.reset();active_=false;owner_frame_={};
 retirement_pending_=true;finish_retirement();
}
void NativeRetailHAnimHierarchy::finish_retirement()noexcept{
 if(!retirement_pending_||borrows_)return;
 retirement_pending_=false;
 // The original custom interpolator payload has no destructor callbacks here.
 // Its concrete native owner performs its own idempotent logical retirement.
 if(interpolator_)interpolator_->retire_owned();
 interpolator_.reset();matrices_.clear();description_.nodes.clear();
}
NativeRetailSkinHierarchyHandle NativeRetailHAnimHierarchy::skin_handle()const noexcept{
 if(std::this_thread::get_id()!=thread_||!active_||!lifetime_)return {};
 auto owner=owner_.lock();RetailHAnimFailure failure;
 if(!owner||!owner->admit(failure))return {};
 return {weak_from_this(),lifetime_,core_};
}
std::optional<RetailHAnimHierarchyObservation> NativeRetailHAnimHierarchy::observe(RetailHAnimFailure& f)const noexcept{
 if(std::this_thread::get_id()!=thread_){fail(f,RetailHAnimError::wrong_thread,"011E hierarchy owner thread");return {};}
 auto owner=owner_.lock();if(!owner){fail(f,RetailHAnimError::retired,"011E hierarchy module retired");return {};}
 NativeRetailHAnimFrames::Operation op(*owner,f);if(!op)return {};
 if(!active_||!lifetime_){fail(f,RetailHAnimError::retired,"011E hierarchy logically retired");return {};}
 const auto found=std::find_if(owner->hierarchies_.begin(),owner->hierarchies_.end(),[this](const auto& h){return h.get()==this;});
 if(found==owner->hierarchies_.end()){fail(f,RetailHAnimError::retired,"011E hierarchy no longer has actual native ownership");return {};}
 Borrow borrow(*found);
 try{
  RetailHAnimHierarchyObservation result{description_,owner_frame_,(description_.flags&2u)==0,matrices_};
  if(!op.current(f)||!active_||!lifetime_)return {};
  return result;
 }catch(const std::bad_alloc&){fail(f,RetailHAnimError::allocation,"011E hierarchy observation allocation");}
 catch(const std::length_error&){fail(f,RetailHAnimError::range,"011E hierarchy observation host capacity");}
 catch(...){fail(f,RetailHAnimError::native_exception,"011E hierarchy observation");}
 return {};
}
NativeRetailHAnimFrames::NativeRetailHAnimFrames(std::weak_ptr<NativeRetailGameSession> session,
 std::weak_ptr<NativeRetailRendererCore> core,std::shared_ptr<NativeRetailRendererFrames> frames,
 std::shared_ptr<NativeAnimationTypeRegistry> animations)noexcept
 :session_(std::move(session)),core_(std::move(core)),frames_(std::move(frames)),animations_(std::move(animations)){}
NativeRetailHAnimFrames::~NativeRetailHAnimFrames(){retire();}
std::shared_ptr<NativeRetailHAnimFrames> NativeRetailHAnimFrames::create(
 const std::shared_ptr<NativeRetailGameSession>& session,const std::shared_ptr<NativeRetailRendererCore>& core,
 const std::shared_ptr<NativeRetailRendererFrames>& frames,const std::shared_ptr<NativeAnimationTypeRegistry>& animations,
 RetailHAnimFailure& f)noexcept{
 f={};RetailGameSessionFailure sf;RetailRendererCoreFailure cf;RetailRendererFrameFailure ff;
 if(!session||!session->validate_current_thread(sf)||!core||!core->same_session(session)||
    session->renderer_core(sf)!=core||core->frames(cf)!=frames||!animations||core->animation_types(cf)!=animations||!frames||
    !frames->admit(ff)){fail(f,RetailHAnimError::owner,"011E actual Session/Core/Frames/animation registry required");f.frame=ff;return {};}
 if(!frames->hanim_registered_){fail(f,RetailHAnimError::owner,"011E actual Frame registration is required before engine construction");return {};}
 if(!frames->hanim_.expired()){fail(f,RetailHAnimError::reentrant,"011E actual Frame owner already bound");return {};}
 struct Guard{bool& b;explicit Guard(bool& x):b(x){b=true;}~Guard(){b=false;}} guard(frames->busy_);
 try{
  auto result=std::shared_ptr<NativeRetailHAnimFrames>(new NativeRetailHAnimFrames(session,core,frames,animations));
  if(!session->validate_current_thread(sf)||session->renderer_core(sf)!=core||
     !frames->active_.load(std::memory_order_acquire)||core->frames(cf)!=frames||!frames->hanim_.expired()){
   fail(f,RetailHAnimError::retired,"011E actual owners changed during module allocation");return {};
  }
  NativeAnimationSchemeDefinition scheme;
  scheme.source_type_id=1;scheme.interpolation_frame_bytes=36;scheme.animation_frame_bytes=36;
  scheme.custom_data_bytes=0;scheme.stream_read=read_hanim_keyframes;scheme.stream_size=hanim_keyframe_stream_size;
  NativeAnimationFailure af;
  if(!animations->register_scheme(scheme,af)){f.animation=af;fail(f,af.kind==NativeAnimationError::allocation||af.kind==NativeAnimationError::allocator?RetailHAnimError::allocation:RetailHAnimError::interpolator,af.operation);return {};}
  if(!session->validate_current_thread(sf)||session->renderer_core(sf)!=core||
     !frames->active_.load(std::memory_order_acquire)||core->frames(cf)!=frames||
     core->animation_types(cf)!=animations){
   fail(f,RetailHAnimError::retired,"011E actual owners changed during scheme registration");return {};
  }
  frames->hanim_=result;
  frames->bind_hanim_owner(result);return result;
 }catch(const std::bad_alloc&){fail(f,RetailHAnimError::allocation,"011E native HAnim owner allocation");}
 catch(...){fail(f,RetailHAnimError::native_exception,"011E native HAnim owner construction");}
 return {};
}
std::optional<NativeRetailHAnimFrames::Lease> NativeRetailHAnimFrames::admit(RetailHAnimFailure& f,bool own)const noexcept{
 f={};
 if(std::this_thread::get_id()!=thread_){fail(f,RetailHAnimError::wrong_thread,"011E actual owner thread");return {};}
 if(!active_){fail(f,RetailHAnimError::retired,"011E native HAnim owner retired");return {};}
 auto session=session_.lock();auto core=core_.lock();RetailGameSessionFailure sf;RetailRendererCoreFailure cf;
 if(!session||!session->validate_current_thread(sf)||!core||session->renderer_core(sf)!=core||
    !core->same_session(session)||core->frames(cf)!=frames_||core->animation_types(cf)!=animations_||
    core->hanim_frames(cf).get()!=this){
  fail(f,RetailHAnimError::owner,"011E actual Session/Core/Frame lifetime");return {};
 }
 if(busy_&&!own){fail(f,RetailHAnimError::reentrant,"011E actual HAnim mutation active");return {};}
 return Lease{std::move(session),std::move(core),shared_from_this()};
}
bool NativeRetailHAnimFrames::validate_hierarchy(const std::shared_ptr<NativeRetailHAnimHierarchy>& h,RetailHAnimFailure& f)const noexcept{
 if(!h)return true;
 if(h->owner_.lock().get()!=this)return fail(f,RetailHAnimError::foreign_owner,"011E hierarchy belongs to another actual native owner");
 if(!h->active_||!h->lifetime_)return fail(f,RetailHAnimError::retired,"011E hierarchy logically retired");
 if(std::find(hierarchies_.begin(),hierarchies_.end(),h)==hierarchies_.end())
  return fail(f,RetailHAnimError::foreign_owner,"011E hierarchy ownership record missing");
 return true;
}
std::shared_ptr<NativeRetailHAnimHierarchy> NativeRetailHAnimFrames::prepare_hierarchy(
 const RetailHAnimHierarchyDescription& d,RetailHAnimFailure& f,bool constructor_indices)noexcept{
 if(d.flags&1u){fail(f,RetailHAnimError::subhierarchy_producer_required,"011E borrowed subhierarchy requires actual parent/storage producer");return {};}
 if(d.nodes.size()>static_cast<std::size_t>(std::numeric_limits<std::int32_t>::max())){
  fail(f,RetailHAnimError::range,"011E serialized signed node count overflow");return {};
 }
 if(constructor_indices&&!d.nodes.empty())for(const auto& n:d.nodes)
  if(n.id.has_value()!=d.nodes.front().id.has_value()||n.flags.has_value()!=d.nodes.front().flags.has_value()){
   fail(f,RetailHAnimError::uninitialized_node,"21B6E0 each optional constructor array is wholly present or wholly absent");return {};
  }
 try{
  auto h=std::shared_ptr<NativeRetailHAnimHierarchy>(new NativeRetailHAnimHierarchy(weak_from_this(),core_));
  h->lifetime_=std::make_shared<NativeRetailHAnimHierarchyLifetime>();
  h->description_=d;
  for(auto& node:h->description_.nodes)node.frame={};
  if(constructor_indices)for(std::size_t i=0;i<h->description_.nodes.size();++i)
   h->description_.nodes[i].index=static_cast<std::uint32_t>(i);
  if(!(d.flags&2u))h->matrices_.resize(d.nodes.size()); // Every value explicitly unproduced.
  NativeAnimationFailure af;
  h->interpolator_=animations_->create_interpolator(static_cast<std::uint32_t>(d.nodes.size()),d.maximum_interpolation_frame_size,af);
  if(!h->interpolator_){f.animation=af;fail(f,af.kind==NativeAnimationError::allocation||af.kind==NativeAnimationError::allocator?RetailHAnimError::allocation:RetailHAnimError::interpolator,af.operation);return {};}
  if(hierarchies_.size()==hierarchies_.max_size()){fail(f,RetailHAnimError::range,"011E native hierarchy owner capacity");return {};}
  hierarchies_.reserve(hierarchies_.size()+1);
  return h;
 }catch(const std::bad_alloc&){fail(f,RetailHAnimError::allocation,"011E actual hierarchy allocation");}
 catch(const std::length_error&){fail(f,RetailHAnimError::range,"011E native hierarchy host capacity");}
 catch(...){fail(f,RetailHAnimError::native_exception,"011E actual hierarchy construction");}
 return {};
}
std::optional<std::shared_ptr<NativeRetailHAnimHierarchy>> NativeRetailHAnimFrames::create_hierarchy(
 const RetailHAnimHierarchyDescription& d,RetailHAnimFailure& f)noexcept{
 Operation op(*this,f);if(!op)return {};
 auto h=prepare_hierarchy(d,f,true);if(!h)return {};
 if(!op.current(f))return {};
 hierarchies_.push_back(h);return h;
}
void NativeRetailHAnimFrames::retire_hierarchy(const std::shared_ptr<NativeRetailHAnimHierarchy>& h)noexcept{
 if(!h)return;
 const auto owner_frame=h->owner_frame_;
 h->retire(); // Revokes borrowed Skin identity BEFORE frame/store retirement.
 if(!owner_frame.empty()){
  RetailRendererFrameFailure ignored;
  auto state=frames_->hanim_state(owner_frame,this,ignored);
  if(state&&state->hierarchy==h){state->hierarchy.reset();frames_->write_hanim_state(owner_frame,this,std::move(*state),ignored);}
 }
 const auto i=std::find(hierarchies_.begin(),hierarchies_.end(),h);
 if(i!=hierarchies_.end())hierarchies_.erase(i);
}
bool NativeRetailHAnimFrames::destroy_hierarchy(const std::shared_ptr<NativeRetailHAnimHierarchy>& h,RetailHAnimFailure& f)noexcept{
 Operation op(*this,f);if(!op)return false;
 if(!h)return fail(f,RetailHAnimError::invalid_frame,"011E destroy requires actual hierarchy");
 if(!validate_hierarchy(h,f))return false;
 retire_hierarchy(h);return true;
}
void NativeRetailHAnimFrames::frame_destroyed(NativeRetailRendererFrameHandle frame,std::uint32_t& id,
 std::shared_ptr<NativeRetailHAnimHierarchy>& field)noexcept{
 auto h=field;
 if(h&&h->owner_.lock().get()==this&&h->active_){
  for(auto& node:h->description_.nodes)node.frame={};
  if(h->owner_frame_.same_identity(frame))retire_hierarchy(h);
 }
 field.reset();id=0xffffffffu;
}
std::optional<RetailHAnimFrameObservation> NativeRetailHAnimFrames::observe_frame(NativeRetailRendererFrameHandle frame,RetailHAnimFailure& f)const noexcept{
 Operation op(*this,f);if(!op)return {};
 auto state=frames_->hanim_state(frame,this,f.frame);if(!state){frame_failure(f,f.frame);return {};}
 if(!validate_hierarchy(state->hierarchy,f))return {};
 return RetailHAnimFrameObservation{state->id,state->hierarchy};
}
std::optional<std::shared_ptr<NativeRetailHAnimHierarchy>> NativeRetailHAnimFrames::hierarchy(
 NativeRetailRendererFrameHandle frame,RetailHAnimFailure& f)const noexcept{
 Operation op(*this,f);if(!op)return {};
 auto state=frames_->hanim_state(frame,this,f.frame);if(!state){frame_failure(f,f.frame);return {};}
 if(!validate_hierarchy(state->hierarchy,f))return {};
 return state->hierarchy;
}
bool NativeRetailHAnimFrames::set_hierarchy(NativeRetailRendererFrameHandle frame,
 const std::shared_ptr<NativeRetailHAnimHierarchy>& h,RetailHAnimFailure& f)noexcept{
 Operation op(*this,f);if(!op)return false;
 auto state=frames_->hanim_state(frame,this,f.frame);if(!state)return frame_failure(f,f.frame);
 if(!validate_hierarchy(h,f)||!validate_hierarchy(state->hierarchy,f))return false;
 if(state->hierarchy)state->hierarchy->owner_frame_={};
 state->hierarchy=h;
 if(h)h->owner_frame_=frame;
 return frames_->write_hanim_state(frame,this,std::move(*state),f.frame)||frame_failure(f,f.frame);
}
bool NativeRetailHAnimFrames::copy_frame(NativeRetailRendererFrameHandle dst,NativeRetailRendererFrameHandle src,RetailHAnimFailure& f)noexcept{
 Operation op(*this,f);if(!op)return false;
 auto source=frames_->hanim_state(src,this,f.frame);if(!source)return frame_failure(f,f.frame);
 auto target=frames_->hanim_state(dst,this,f.frame);if(!target)return frame_failure(f,f.frame);
 if(!validate_hierarchy(source->hierarchy,f)||!validate_hierarchy(target->hierarchy,f))return false;
 std::shared_ptr<NativeRetailHAnimHierarchy> clone;
 if(source->hierarchy&&!(source->hierarchy->description_.flags&1u)){
  NativeRetailHAnimHierarchy::Borrow borrow(source->hierarchy);
  for(const auto& node:source->hierarchy->description_.nodes)if(!node.id||!node.flags)
   return fail(f,RetailHAnimError::uninitialized_node,"21B280 cannot read unproduced source node ID/flags");
  clone=prepare_hierarchy(source->hierarchy->description_,f);if(!clone)return false;
 }
 if(!op.current(f))return false;
 // Allocation is complete. Re-admit actual Frame identities before publication.
 if(!frames_->hanim_state(src,this,f.frame)||!frames_->hanim_state(dst,this,f.frame))return frame_failure(f,f.frame);
 target->id=source->id;
 if(clone){hierarchies_.push_back(clone);target->hierarchy=clone;clone->owner_frame_=dst;}
 return frames_->write_hanim_state(dst,this,std::move(*target),f.frame)||frame_failure(f,f.frame);
}
std::optional<std::size_t> NativeRetailHAnimFrames::read_frame(NativeRetailRendererFrameHandle frame,
 std::span<const std::byte> bytes,RetailHAnimFailure& f)noexcept{
 Operation op(*this,f);if(!op)return {};
 auto state=frames_->hanim_state(frame,this,f.frame);if(!state){frame_failure(f,f.frame);return {};}
 if(!validate_hierarchy(state->hierarchy,f))return {};
 const auto word=[&](std::size_t at){return std::uint32_t(std::to_integer<unsigned char>(bytes[at]))|
  (std::uint32_t(std::to_integer<unsigned char>(bytes[at+1]))<<8)|
  (std::uint32_t(std::to_integer<unsigned char>(bytes[at+2]))<<16)|
  (std::uint32_t(std::to_integer<unsigned char>(bytes[at+3]))<<24);};
 if(bytes.size()<12){fail(f,RetailHAnimError::range,"21B380 complete version/ID/count required",bytes.size());return {};}
 if(word(0)!=0x100u){fail(f,RetailHAnimError::version,"21B380 HAnim version must be0100");return {};}
 const auto id=word(4),count=word(8);
 std::shared_ptr<NativeRetailHAnimHierarchy> h;std::size_t consumed=12;
 if(std::bit_cast<std::int32_t>(count)>0){
  if(bytes.size()<20||count>(bytes.size()-20)/12){fail(f,RetailHAnimError::range,"21B380 complete typed node table required",12);return {};}
  try{
   RetailHAnimHierarchyDescription d;d.flags=word(12);d.maximum_interpolation_frame_size=word(16);d.nodes.reserve(count);
   for(std::uint32_t i=0;i<count;++i){const auto at=20+std::size_t(i)*12;d.nodes.push_back({word(at),word(at+4),word(at+8),{}});}
   h=prepare_hierarchy(d,f);if(!h)return {};
  }catch(const std::bad_alloc&){fail(f,RetailHAnimError::allocation,"21B380 parsed typed hierarchy allocation");return {};}
  catch(const std::length_error&){fail(f,RetailHAnimError::range,"21B380 typed node host capacity");return {};}
  catch(...){fail(f,RetailHAnimError::native_exception,"21B380 typed node decoding");return {};}
  consumed=20+std::size_t(count)*12;
 }
 if(!op.current(f)||!frames_->hanim_state(frame,this,f.frame))return {};
 state->id=id;
 if(h){hierarchies_.push_back(h);h->owner_frame_=frame;state->hierarchy=h;}
 if(!frames_->write_hanim_state(frame,this,std::move(*state),f.frame)){frame_failure(f,f.frame);return {};}
 return consumed;
}
std::optional<std::size_t> NativeRetailHAnimFrames::stream_size(NativeRetailRendererFrameHandle frame,RetailHAnimFailure& f)const noexcept{
 Operation op(*this,f);if(!op)return {};
 auto state=frames_->hanim_state(frame,this,f.frame);if(!state){frame_failure(f,f.frame);return {};}
 if(!validate_hierarchy(state->hierarchy,f))return {};
 if(state->id==0xffffffffu&&!state->hierarchy)return 0;
 if(!state->hierarchy||(state->hierarchy->description_.flags&1u))return 12;
 const auto count=state->hierarchy->description_.nodes.size();
 if(count>(std::numeric_limits<std::uint32_t>::max()-20u)/12u){
  fail(f,RetailHAnimError::range,"21B5C0 serialized stream size overflow");return {};
 }
 return 20+count*12;
}
std::optional<std::shared_ptr<NativeRetailHAnimHierarchy>> NativeRetailHAnimFrames::select_child_hierarchy(
 NativeRetailRendererFrameHandle root,RetailHAnimFailure& f)const noexcept{
 Operation op(*this,f);if(!op)return {};
 if(!frames_->hanim_state(root,this,f.frame)){frame_failure(f,f.frame);return {};}
 std::shared_ptr<NativeRetailHAnimHierarchy> result;
 auto current=frames_->hanim_child(root,f.frame);
 while(!current.empty()){
  const auto state=frames_->hanim_state(current,this,f.frame);if(!state){frame_failure(f,f.frame);return {};}
  if(!validate_hierarchy(state->hierarchy,f))return {};
  if(state->hierarchy){
   result=state->hierarchy;
   // CallbackNULL stops this immediate sibling walk only. Its parent callback
   // then returns its original inputFrame, so OUTER siblings still execute.
   current=frames_->hanim_parent(current,f.frame);
   if(current.empty()||current.same_identity(root))return result;
  }else{
   auto child=frames_->hanim_child(current,f.frame);
   if(!child.empty()){current=child;continue;}
  }
  for(;;){
   auto next=frames_->hanim_sibling(current,f.frame);
   if(!next.empty()){current=next;break;}
   current=frames_->hanim_parent(current,f.frame);
   if(current.empty()||current.same_identity(root))return result;
  }
 }
 return result;
}
void NativeRetailHAnimFrames::retire()noexcept{
 if(!active_)return;
 active_=false;
 for(auto& h:hierarchies_)h->retire();
 hierarchies_.clear();
 if(frames_->hanim_.lock().get()==this)frames_->hanim_.reset();
}
} // namespace mka::retail

