#include "mka/retail_renderer_frames.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_hanim.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <new>
#include <stdexcept>

namespace mka::retail {
namespace {
bool fail(RetailRendererFrameFailure& f,RetailRendererFrameError kind,const char* op)noexcept{
 f.kind=kind;f.operation=op;return false;
}
RetailRendererMatrixValue identity_matrix()noexcept{
 const auto one=std::bit_cast<float>(std::uint32_t{0x3f800000});
 return {{{one,0,0},{0,one,0},{0,0,one},{0,0,0}},0x20003u};
}
RetailRendererMatrixValue multiply_row_affine(const RetailRendererMatrixValue& local,const RetailRendererMatrixValue& parent)noexcept{
 const auto& a=local.affine;
 const auto& b=parent.affine;
 const auto dot=[](const RetailRendererPoint3& v,float bx,float ux,float ax)noexcept{
  return v.x*bx+v.y*ux+v.z*ax;
 };
 RetailRendererAffine out;
 out.right={dot(a.right,b.right.x,b.up.x,b.at.x),dot(a.right,b.right.y,b.up.y,b.at.y),dot(a.right,b.right.z,b.up.z,b.at.z)};
 out.up={dot(a.up,b.right.x,b.up.x,b.at.x),dot(a.up,b.right.y,b.up.y,b.at.y),dot(a.up,b.right.z,b.up.z,b.at.z)};
 out.at={dot(a.at,b.right.x,b.up.x,b.at.x),dot(a.at,b.right.y,b.up.y,b.at.y),dot(a.at,b.right.z,b.up.z,b.at.z)};
 out.translation={
  dot(a.translation,b.right.x,b.up.x,b.at.x)+b.translation.x,
  dot(a.translation,b.right.y,b.up.y,b.at.y)+b.translation.y,
  dot(a.translation,b.right.z,b.up.z,b.at.z)+b.translation.z
 };
 const std::uint32_t props=(local.properties&parent.properties)&0x20003u;
 return {out,props};
}
template<class T,class Create>std::shared_ptr<T> heap_object(
 const std::shared_ptr<NativeRetailRendererAllocatorService>& allocator,
 RetailRendererFrameFailure& f,Create create)noexcept{
 static_assert(alignof(T)<=16);
 auto storage=allocator->allocate(sizeof(T),f.allocator);
 if(!storage){fail(f,RetailRendererFrameError::allocator,"0403 native typed allocation");return {};}
 try{
  auto* object=create(storage->data());
  return std::shared_ptr<T>(object,[heap=std::shared_ptr<NativeRetailRendererAllocatorService>(allocator),storage=std::move(*storage)](T* p)mutable{
   p->~T();storage=memory::NativeAllocation{};heap.reset();
  });
 }catch(const std::bad_alloc&){fail(f,RetailRendererFrameError::allocation,"0403 native allocation control ownership");}
 catch(...){fail(f,RetailRendererFrameError::native_exception,"0403 native typed construction");}
 return {};
}
struct Busy {bool& flag;explicit Busy(bool& value):flag(value){flag=true;}~Busy(){flag=false;}};
}
struct NativeRetailRendererFrameRecord {
 RetailRendererMatrixValue modelling{identity_matrix()},world{identity_matrix()};
 std::uint8_t flags{};
 bool alive{true},queued{};
 NativeRetailRendererFrameRecord* parent{};
 NativeRetailRendererFrameRecord* first_child{};
 NativeRetailRendererFrameRecord* next_sibling{};
 NativeRetailRendererFrameRecord* root{this};
 NativeRetailRendererFrameRecord* dirty_previous{};
 NativeRetailRendererFrameRecord* dirty_next{};
 NativeRetailRendererFrameObjectLink* objects_first{};
 NativeRetailRendererFrameObjectLink* objects_last{};
 std::weak_ptr<NativeRetailRendererFrameRecord> self;
 std::weak_ptr<NativeRetailRendererFrames> owner;
 std::weak_ptr<NativeRetailHAnimFrames> hanim_owner;
 bool hanim_constructed{};
 std::uint32_t hanim_id{0xffffffffu};
 std::shared_ptr<NativeRetailHAnimHierarchy> hanim_hierarchy;
};
NativeRetailRendererFrameObjectLink::~NativeRetailRendererFrameObjectLink(){
 if(auto owner=owner_.lock())owner->release_object_link(*this);
}
NativeRetailRendererFrames::NativeRetailRendererFrames(std::weak_ptr<NativeRetailGameSession> session,
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator)noexcept
 :session_(std::move(session)),allocator_(std::move(allocator)){}
NativeRetailRendererFrames::~NativeRetailRendererFrames(){retire();}
std::shared_ptr<NativeRetailRendererFrames> NativeRetailRendererFrames::create(
 std::weak_ptr<NativeRetailGameSession> session,std::shared_ptr<NativeRetailRendererAllocatorService> allocator,
 RetailRendererFrameFailure& f)noexcept{
 f={};const auto lease=session.lock();RetailGameSessionFailure sf;
 if(!lease||!lease->validate_current_thread(sf)||!allocator){fail(f,RetailRendererFrameError::owner,"0403 actual Session/heap required");return {};}
 // A real growing host resource, not the source176-byte/50-entry free list.
 return heap_object<NativeRetailRendererFrames>(allocator,f,[&](void* p){
  return new(p)NativeRetailRendererFrames(session,allocator);
 });
}
std::shared_ptr<NativeRetailGameSession> NativeRetailRendererFrames::admit(RetailRendererFrameFailure& f)const noexcept{
 f={};
 if(std::this_thread::get_id()!=thread_){fail(f,RetailRendererFrameError::wrong_thread,"0403 owner thread");return {};}
 if(!active_.load(std::memory_order_acquire)){fail(f,RetailRendererFrameError::retired,"0403 native resource retired");return {};}
 auto lease=session_.lock();RetailGameSessionFailure sf;
 if(!lease||!lease->validate_current_thread(sf)){fail(f,RetailRendererFrameError::owner,"0403 actual Session lifetime");return {};}
 if(busy_){fail(f,RetailRendererFrameError::reentrant,"0403 native resource mutation active");return {};}
 return lease;
}
std::shared_ptr<NativeRetailRendererFrameRecord> NativeRetailRendererFrames::record(
 const NativeRetailRendererFrameHandle& frame,RetailRendererFrameFailure& f)const noexcept{
 if(frame.empty()){fail(f,RetailRendererFrameError::invalid_handle,"0403 empty base-frame handle");return {};}
 if(frame.owner_.lock().get()!=this){fail(f,RetailRendererFrameError::foreign_owner,"0403 foreign native frame resource");return {};}
 auto result=frame.record_.lock();
 if(!result||!result->alive){fail(f,RetailRendererFrameError::retired_frame,"0403 base frame retired");return {};}
 return result;
}
NativeRetailRendererFrameHandle NativeRetailRendererFrames::handle(NativeRetailRendererFrameRecord* node)const noexcept{
 return node?NativeRetailRendererFrameHandle(node->owner,node->self):NativeRetailRendererFrameHandle{};
}
std::optional<NativeRetailRendererFrameHandle> NativeRetailRendererFrames::create_base_frame(
 RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return {};
 Busy guard(busy_);
 auto node=heap_object<NativeRetailRendererFrameRecord>(allocator_,f,[](void* p){
  return new(p)NativeRetailRendererFrameRecord;
 });
 if(!node)return {};
 try{
  node->self=node;node->owner=weak_from_this();
  if(records_.size()==records_.max_size()){
   fail(f,RetailRendererFrameError::allocation,"0403 native host frame ownership capacity");return {};
  }
  if(records_.size()==records_.capacity()){
   const auto maximum=records_.max_size();
   records_.reserve(records_.empty()?1:records_.size()<=maximum/2?records_.size()*2:maximum);
  } // Complete geometrically growing host ownership before publication.
  if(!active_.load(std::memory_order_acquire)){fail(f,RetailRendererFrameError::retired,"0403 retired during native allocation");return {};}
  node->hanim_constructed=hanim_registered_;
  node->hanim_owner=hanim_; // Actual21B1D0 default fields are already initialized.
  records_.push_back(node);
  return handle(node.get());
 }catch(const std::bad_alloc&){fail(f,RetailRendererFrameError::allocation,"0403 native frame ownership growth");}
 catch(const std::length_error&){fail(f,RetailRendererFrameError::allocation,"0403 native host frame ownership capacity");}
 catch(...){fail(f,RetailRendererFrameError::native_exception,"0403 native base-frame admission");}
 return {};
}
std::optional<RetailRendererFrameObservation> NativeRetailRendererFrames::observe(
 const NativeRetailRendererFrameHandle& frame,RetailRendererFrameFailure& f)const noexcept{
 const auto lease=admit(f);if(!lease)return {};const auto node=record(frame,f);if(!node)return {};
 return RetailRendererFrameObservation{node->modelling,node->world,node->flags,
  handle(node->parent),handle(node->first_child),handle(node->next_sibling),handle(node->root)};
}
std::optional<RetailRendererFrameModuleObservation> NativeRetailRendererFrames::observe_module(
 RetailRendererFrameFailure& f)const noexcept{
 const auto lease=admit(f);if(!lease)return {};
 std::size_t dirty{};for(auto* node=dirty_first_;node;node=node->dirty_next)++dirty;
 return RetailRendererFrameModuleObservation{records_.size(),dirty};
}
std::optional<std::vector<NativeRetailRendererFrameHandle>> NativeRetailRendererFrames::dirty_roots(
 RetailRendererFrameFailure& f)const noexcept{
 const auto lease=admit(f);if(!lease)return {};
 try{
  std::vector<NativeRetailRendererFrameHandle> result;
  for(auto* node=dirty_first_;node;node=node->dirty_next)result.push_back(handle(node));
  return result;
 }catch(const std::bad_alloc&){fail(f,RetailRendererFrameError::allocation,"0403 native dirty-root observation");}
 catch(...){fail(f,RetailRendererFrameError::native_exception,"0403 dirty-root snapshot");}
 return {};
}
std::optional<std::vector<NativeRetailRendererFrameObjectHandle>> NativeRetailRendererFrames::objects(
 const NativeRetailRendererFrameHandle& frame,RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return {};const auto node=record(frame,f);if(!node)return {};
 Busy guard(busy_);
 try{
  std::size_t count{};for(auto* object=node->objects_first;object;object=object->next_)++count;
  std::vector<NativeRetailRendererFrameObjectHandle> result;result.reserve(count);
  // An allocation hook may retire another owner. Do not retain list iterators
  // across reserve; admit publication again and then perform no allocations.
  RetailGameSessionFailure sf;
  if(!active_.load(std::memory_order_acquire)||!node->alive||!lease->validate_current_thread(sf)){
   fail(f,RetailRendererFrameError::retired,"0403 object snapshot retired during allocation");return {};
  }
  for(auto* object=node->objects_first;object;object=object->next_){
   if(object->self_.expired()){fail(f,RetailRendererFrameError::invalid_handle,"0403 object membership lost its native owner");return {};}
   result.push_back(NativeRetailRendererFrameObjectHandle(object->self_));
  }
  return result;
 }catch(const std::bad_alloc&){fail(f,RetailRendererFrameError::allocation,"0403 native object snapshot allocation");}
 catch(...){fail(f,RetailRendererFrameError::native_exception,"0403 native object snapshot");}
 return {};
}
void NativeRetailRendererFrames::release_object_link(NativeRetailRendererFrameObjectLink& object)noexcept{
 auto* node=object.node_;if(!node)return;
 if(object.previous_)object.previous_->next_=object.next_;else node->objects_first=object.next_;
 if(object.next_)object.next_->previous_=object.previous_;else node->objects_last=object.previous_;
 object.node_=nullptr;object.previous_=object.next_=nullptr;
 // 1AA120 does not clear the object's parent. Release and module retirement
 // preserve that distinction; a retained retired handle must not look detached.
}
bool NativeRetailRendererFrames::set_object_frame(NativeRetailRendererFrameObjectLink& object,
 const NativeRetailRendererFrameHandle& frame,RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return false;
 if(object.session_.lock().get()!=lease.get())
  return fail(f,RetailRendererFrameError::foreign_owner,"1AA0B0 camera and frame require the same native Session");
 if(object.self_.expired())return fail(f,RetailRendererFrameError::invalid_handle,"1AA0B0 live native object owner required");
 std::shared_ptr<NativeRetailRendererFrameRecord> next;
 if(!frame.empty()){next=record(frame,f);if(!next)return false;}
 std::shared_ptr<NativeRetailRendererFrames> old_owner;
 std::shared_ptr<NativeRetailRendererFrameRecord> previous;
 if(!object.frame_.empty()){
  old_owner=object.owner_.lock();
  if(!old_owner||!object.node_)return fail(f,RetailRendererFrameError::retired_frame,"1AA0B0 prior frame owner retired");
  const auto old_lease=old_owner->admit(f);if(!old_lease)return false;
  if(old_lease.get()!=lease.get())return fail(f,RetailRendererFrameError::foreign_owner,"1AA0B0 prior frame belongs to another Session");
  previous=old_owner->record(object.frame_,f);if(!previous)return false;
  if(previous.get()!=object.node_)return fail(f,RetailRendererFrameError::invalid_handle,"1AA0B0 prior object membership differs from parent");
 }
 Busy guard(busy_);std::optional<Busy> old_guard;
 if(old_owner&&old_owner.get()!=this)old_guard.emplace(old_owner->busy_);
 if(old_owner)old_owner->release_object_link(object);
 object.frame_=frame; // Original parent store precedes insertion and dirtying.
 object.owner_=next?weak_from_this():std::weak_ptr<NativeRetailRendererFrames>{};
 if(next){
  object.node_=next.get();object.previous_=nullptr;object.next_=next->objects_first;
  if(next->objects_first)next->objects_first->previous_=&object;else next->objects_last=&object;
  next->objects_first=&object; // Original JAL delay publishes the head first.
  mark_record(next.get());
 }
 return true;
}
std::optional<NativeRetailRendererFrameHandle> NativeRetailRendererFrames::object_frame(
 const NativeRetailRendererFrameObjectLink& object,RetailRendererFrameFailure& f)const noexcept{
 const auto lease=admit(f);if(!lease)return {};
 if(object.session_.lock().get()!=lease.get()||object.owner_.lock().get()!=this){
  fail(f,RetailRendererFrameError::foreign_owner,"native object/frame owner mismatch");return {};
 }
 const auto node=record(object.frame_,f);if(!node)return {};
 if(node.get()!=object.node_){fail(f,RetailRendererFrameError::retired_frame,"native object frame membership retired");return {};}
 return object.frame_;
}
bool NativeRetailRendererFrames::update_object_frame(NativeRetailRendererFrameObjectLink& object,
 RetailRendererFrameFailure& f)noexcept{
 const auto frame=object_frame(object,f);if(!frame)return false;
 return mark_dirty(*frame,f);
}
void NativeRetailRendererFrames::mark_record(NativeRetailRendererFrameRecord* node)noexcept{
 auto* root=node->root;
 if(!(root->flags&3u)){
  root->dirty_next=dirty_first_;root->dirty_previous=nullptr;root->queued=true;
  if(dirty_first_)dirty_first_->dirty_previous=root;else dirty_last_=root;
  dirty_first_=root;
 }
 root->flags=static_cast<std::uint8_t>(root->flags|3u);
 node->flags=static_cast<std::uint8_t>(node->flags|0x0cu);
}
void NativeRetailRendererFrames::unlink_dirty(NativeRetailRendererFrameRecord* node)noexcept{
 if(!node->queued)return;
 if(node->dirty_previous)node->dirty_previous->dirty_next=node->dirty_next;else dirty_first_=node->dirty_next;
 if(node->dirty_next)node->dirty_next->dirty_previous=node->dirty_previous;else dirty_last_=node->dirty_previous;
 node->dirty_previous=node->dirty_next=nullptr;node->queued=false;
}
std::optional<NativeRetailRendererFrameHandle> NativeRetailRendererFrames::mark_dirty_with_identity(const NativeRetailRendererFrameHandle& frame,RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return {};const auto node=record(frame,f);if(!node)return {};
 mark_record(node.get());return frame;
}
bool NativeRetailRendererFrames::mark_dirty(const NativeRetailRendererFrameHandle& frame,RetailRendererFrameFailure& f)noexcept{
 return mark_dirty_with_identity(frame,f).has_value();
}
bool NativeRetailRendererFrames::set_modelling(const NativeRetailRendererFrameHandle& frame,
 const RetailRendererMatrixValue& matrix,RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return false;const auto node=record(frame,f);if(!node)return false;
 Busy guard(busy_);
 node->modelling=matrix;
 mark_record(node.get());
 return true;
}
bool NativeRetailRendererFrames::set_root_modelling_batch(
 std::span<const RetailRendererFrameUpdate> updates,RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return false;
 const auto identity=identity_matrix();
 for(std::size_t i=0;i<updates.size();++i){
  const auto& update=updates[i];const auto node=record(update.frame,f);if(!node)return false;
  if(node->parent||node->root!=node.get()||node->first_child||node->objects_first)
   return fail(f,RetailRendererFrameError::attached_hierarchy_required,"0403 instance batch requires owned unattached root frames");
  const auto& a=update.modelling.affine;
  const RetailRendererPoint3 values[]{a.right,a.up,a.at,a.translation};
  for(const auto& v:values)if(!std::isfinite(v.x)||!std::isfinite(v.y)||!std::isfinite(v.z))
   return fail(f,RetailRendererFrameError::invalid_handle,"0403 instance batch finite affine required");
  const bool identity_basis=a.right==identity.affine.right&&a.up==identity.affine.up&&a.at==identity.affine.at;
  // Source158050 mode0 placement produces identity basis/properties3;
  // source157F40 scaled output uses0.20003 additionally promises identity translation.
  const bool properties_admitted=update.modelling.properties==0u||
   (update.modelling.properties==3u&&identity_basis)||
   (update.modelling.properties==identity.properties&&a==identity.affine);
  if(!properties_admitted)
   return fail(f,RetailRendererFrameError::invalid_handle,"0403 instance batch unproved matrix property flags");
  for(std::size_t j=0;j<i;++j)if(update.frame.same_identity(updates[j].frame))
   return fail(f,RetailRendererFrameError::invalid_handle,"0403 instance batch duplicate root frame");
 }
 // records_ owns every validated record. The owner thread, retained Session
 // and no-allocation/no-callout interval prevent retirement between passes.
 Busy guard(busy_);
 for(const auto& update:updates){
  const auto node=update.frame.record_.lock();
  node->modelling=update.modelling;mark_record(node.get());
 }
 return true;
}
bool NativeRetailRendererFrames::synchronize_dirty(RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return false;
 Busy guard(busy_);
 //1A8E70/1A8CF0: parent matrix first, this node's object list in
 // head order next, then child subtrees. Object-only dirty roots retain the
 // matrices already produced by the separate source matrix synchronization.
 auto sync_node=[&](auto& self,NativeRetailRendererFrameRecord* node,bool parent_matrix_dirty)noexcept->bool{
  const auto node_keep=node->self.lock();
  if(!node_keep||!node_keep->alive||!active_.load(std::memory_order_acquire))return fail(f,RetailRendererFrameError::retired,"Frame synchronization owner retired");
  const auto before=node->flags;
  const bool matrix_dirty=parent_matrix_dirty||((before&4u)!=0);
  if(matrix_dirty)node->world=node->parent?multiply_row_affine(node->modelling,node->parent->world):node->modelling;
  for(auto* object=node->objects_first;object;object=object->next_){
   const auto object_keep=object->self_.lock();
   if(!object_keep){mark_record(node);return fail(f,RetailRendererFrameError::invalid_handle,"Frame object membership lost its actual owner");}
   if(object->synchronizer_assigned_){
    const auto keep=object->synchronizer_.lock();
    const bool completed=keep&&keep->synchronize_frame_object(f);
    // Retain actual records across the typed callback, then readmit before
    // touching intrusive next/child pointers. Core retirement can drain them.
    if(!active_.load(std::memory_order_acquire)||!node_keep->alive)return fail(f,RetailRendererFrameError::retired,"Frame owner retired during object synchronization");
    if(!completed||object->node_!=node){
     if(!keep)fail(f,RetailRendererFrameError::invalid_handle,"native frame-object synchronization owner retired");
     else if(completed)fail(f,RetailRendererFrameError::invalid_handle,"Frame object membership changed during synchronization");
     mark_record(node);return false;
    }
   }
  }
  node->flags=static_cast<std::uint8_t>(node->flags&0xf3u);
  for(auto* child=node->first_child;child;child=child->next_sibling)if(!self(self,child,matrix_dirty))return false;
  return true;
 };
 while(dirty_first_){
  auto* root=dirty_first_;
  const auto root_keep=root->self.lock();
  if(!root_keep||!root_keep->alive)return fail(f,RetailRendererFrameError::retired,"dirty Frame root retired before synchronization");
  unlink_dirty(root);
  if(!sync_node(sync_node,root,false))return false;
  root->flags=static_cast<std::uint8_t>(root->flags&0xf0u);
 }
 return true;
}
void NativeRetailRendererFrames::rewrite_roots(NativeRetailRendererFrameRecord* first,NativeRetailRendererFrameRecord* root)noexcept{
 auto* node=first;
 for(;;){
  node->root=root;
  if(node->first_child){node=node->first_child;continue;}
  while(node!=first&&!node->next_sibling)node=node->parent;
  if(node==first)break;
  node=node->next_sibling;
 }
}
void NativeRetailRendererFrames::detach_record(NativeRetailRendererFrameRecord* node)noexcept{
 auto** link=&node->parent->first_child;
 while(*link!=node)link=&(*link)->next_sibling;
 *link=node->next_sibling;node->parent=nullptr;node->next_sibling=nullptr;
 rewrite_roots(node,node);mark_record(node);
}
bool NativeRetailRendererFrames::add_child(const NativeRetailRendererFrameHandle& parent,
 const NativeRetailRendererFrameHandle& child,RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return false;
 const auto p=record(parent,f);if(!p)return false;const auto c=record(child,f);if(!c)return false;
 for(auto* ancestor=p.get();ancestor;ancestor=ancestor->parent)
  if(ancestor==c.get())return fail(f,RetailRendererFrameError::cycle,"0403 native hierarchy cycle refused");
 if(c->parent)detach_record(c.get());
 c->next_sibling=p->first_child;p->first_child=c.get();c->parent=p.get();
 rewrite_roots(c.get(),p->root);
 if(c->flags&3u){unlink_dirty(c.get());c->flags=static_cast<std::uint8_t>(c->flags&0xfcu);}
 mark_record(c.get());return true;
}
bool NativeRetailRendererFrames::detach(const NativeRetailRendererFrameHandle& frame,RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return false;const auto node=record(frame,f);if(!node)return false;
 if(!node->parent)return fail(f,RetailRendererFrameError::parent_required,"0403 detach requires an actual parent");
 detach_record(node.get());return true;
}
void NativeRetailRendererFrames::release_record(NativeRetailRendererFrameRecord* node)noexcept{
 if(auto owner=node->hanim_owner.lock())owner->frame_destroyed(handle(node),node->hanim_id,node->hanim_hierarchy);
 node->hanim_hierarchy.reset();node->hanim_owner.reset();
 unlink_dirty(node);node->alive=false;
 const auto found=std::find_if(records_.begin(),records_.end(),[node](const auto& owned){return owned.get()==node;});
 records_.erase(found);
}
bool NativeRetailRendererFrames::destroy_leaf(const NativeRetailRendererFrameHandle& frame,RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return false;const auto node=record(frame,f);if(!node)return false;
 if(node->first_child)return fail(f,RetailRendererFrameError::nonleaf_single_delete_required,"0403 single-delete with children requires its remaining native child-root contract");
 if(node->objects_first)return fail(f,RetailRendererFrameError::attached_objects_required,"0403 detach native objects before frame destruction");
 if(node->parent)detach_record(node.get());
 release_record(node.get());return true;
}
bool NativeRetailRendererFrames::destroy_root_hierarchy(const NativeRetailRendererFrameHandle& frame,RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return false;
 if(frame.empty())return true; // Original2BF230 NULL input is an actual empty case.
 const auto retained=record(frame,f);if(!retained)return false;auto* node=retained.get();
 if(node->parent)return fail(f,RetailRendererFrameError::attached_hierarchy_required,"0403 attached hierarchy deletion requires verified caller detach");
 // Preflight the complete hierarchy before any deletion. The retail camera
 // callers detach objects first; do not invent dangling-parent cleanup.
 for(const auto& member:records_)if(member->root==node&&member->objects_first)
  return fail(f,RetailRendererFrameError::attached_objects_required,"0403 detach hierarchy objects before frame destruction");
 for(;;){
  if(node->first_child){node=node->first_child;continue;}
  auto* parent=node->parent;auto* next=node->next_sibling;
  if(parent)parent->first_child=next;
  release_record(node);
  if(!parent)break;
  node=next?next:parent;
 }
 return true;
}
bool NativeRetailRendererFrames::require_fully_synchronized(const NativeRetailRendererFrameHandle& frame,
 RetailRendererFrameFailure& f)const noexcept{
 const auto lease=admit(f);if(!lease)return false;const auto node=record(frame,f);if(!node)return false;
 if((node->flags&0x0fu)||(node->root->flags&3u))
  return fail(f,RetailRendererFrameError::synchronization_required,"0403 actual game frame/object synchronization required; dirty work not skipped");
 return true;
}
void NativeRetailRendererFrames::retire()noexcept{
 active_.store(false,std::memory_order_release);dirty_first_=dirty_last_=nullptr;
 for(const auto& node:records_){
  while(node->objects_first){
   auto* object=node->objects_first;release_object_link(*object);object->owner_.reset();
  }
  if(auto owner=node->hanim_owner.lock())owner->frame_destroyed(handle(node.get()),node->hanim_id,node->hanim_hierarchy);
  node->hanim_hierarchy.reset();node->hanim_owner.reset();
  node->alive=false;
 }
 records_.clear();
}
bool NativeRetailRendererFrames::configure_hanim_registration(RetailRendererFrameFailure& f)noexcept{
 const auto lease=admit(f);if(!lease)return false;
 if(hanim_registered_||!hanim_.expired()||!records_.empty())
  return fail(f,RetailRendererFrameError::reentrant,"011E Frame registration must precede actual Frame birth");
 hanim_registered_=true;return true;
}
void NativeRetailRendererFrames::bind_hanim_owner(const std::shared_ptr<NativeRetailHAnimFrames>& owner)noexcept{
 for(auto& n:records_)if(n->hanim_constructed)n->hanim_owner=owner;
}
std::optional<NativeRetailRendererFrames::HAnimState> NativeRetailRendererFrames::hanim_state(
 NativeRetailRendererFrameHandle h,const NativeRetailHAnimFrames* owner,RetailRendererFrameFailure& f)const noexcept{
 const auto n=record(h,f);if(!n)return {};
 if(!n->hanim_constructed||n->hanim_owner.lock().get()!=owner){fail(f,RetailRendererFrameError::foreign_owner,"011E Frame was not constructed by this actual HAnim owner");return {};}
 return HAnimState{n->hanim_id,n->hanim_hierarchy};
}
bool NativeRetailRendererFrames::write_hanim_state(NativeRetailRendererFrameHandle h,
 const NativeRetailHAnimFrames* owner,HAnimState value,RetailRendererFrameFailure& f)noexcept{
 const auto n=record(h,f);if(!n)return false;
 if(!n->hanim_constructed||n->hanim_owner.lock().get()!=owner)return fail(f,RetailRendererFrameError::foreign_owner,"011E actual HAnim Frame extension required");
 n->hanim_id=value.id;n->hanim_hierarchy=std::move(value.hierarchy);return true;
}
NativeRetailRendererFrameHandle NativeRetailRendererFrames::hanim_child(NativeRetailRendererFrameHandle h,RetailRendererFrameFailure& f)const noexcept{
 const auto n=record(h,f);return n?handle(n->first_child):NativeRetailRendererFrameHandle{};
}
NativeRetailRendererFrameHandle NativeRetailRendererFrames::hanim_sibling(NativeRetailRendererFrameHandle h,RetailRendererFrameFailure& f)const noexcept{
 const auto n=record(h,f);return n?handle(n->next_sibling):NativeRetailRendererFrameHandle{};
}
NativeRetailRendererFrameHandle NativeRetailRendererFrames::hanim_parent(NativeRetailRendererFrameHandle h,RetailRendererFrameFailure& f)const noexcept{
 const auto n=record(h,f);return n?handle(n->parent):NativeRetailRendererFrameHandle{};
}
std::shared_ptr<NativeRetailRendererFrames> NativeRetailRendererCore::frames(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};
 if(!frames_){f.kind=RetailRendererCoreError::unbound_factory;f.operation="0403 native frame resource not constructed";return {};}
 return frames_;
}
std::optional<std::uint32_t> NativeRetailRendererCore::module_0403_count(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};return module_0403_count_.load(std::memory_order_relaxed);
}
namespace renderer_required {
bool construct_core_plugin_0403(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){
 if(!core.access(f))return false;
 if(core.frames_){f.kind=RetailRendererCoreError::reentrant;f.operation="0403 actual native resource already constructed";return false;}
 RetailRendererFrameFailure detail;auto resource=NativeRetailRendererFrames::create(core.session_,core.allocator_,detail);
 if(!resource){
  f.kind=detail.kind==RetailRendererFrameError::allocation||detail.allocator.heap.kind==memory::NativeHeapError::allocation_failed?
   RetailRendererCoreError::allocation:detail.kind==RetailRendererFrameError::native_exception?
   RetailRendererCoreError::native_exception:RetailRendererCoreError::allocator;
  f.operation=detail.operation;f.allocator=detail.allocator;return false;
 }
 if(core.hanim_registered_&&!resource->configure_hanim_registration(detail)){f.kind=RetailRendererCoreError::construction;f.operation=detail.operation;return false;}
 core.frames_=std::move(resource);core.module_0403_count_.fetch_add(1,std::memory_order_relaxed);return true;
}
void destroy_core_plugin_0403(NativeRetailRendererCore& core)noexcept{
 if(core.frames_){core.frames_->retire();core.frames_.reset();core.module_0403_count_.fetch_sub(1,std::memory_order_relaxed);}
}
}
}
