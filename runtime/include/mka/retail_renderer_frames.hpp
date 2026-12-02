#pragma once
#include "mka/retail_renderer_matrix.hpp"
#include <atomic>
#include <memory>
#include <optional>
#include <span>
#include <thread>
#include <utility>
#include <vector>

namespace mka::retail {
class NativeRetailRendererFrames;
class NativeRetailRendererCameraModule;
class NativeRetailSsfAtomic;
struct NativeRetailRendererFrameRecord;
class NativeRetailHAnimFrames;
class NativeRetailHAnimHierarchy;
class NativeRetailSsfAtomic;
struct NativeRetailRendererBaseCameraRecord;
class NativeRetailRendererFrameObjectLink;
enum class RetailRendererFrameError {
 none,owner,wrong_thread,retired,invalid_handle,foreign_owner,retired_frame,
 allocator,allocation,native_exception,reentrant,cycle,parent_required,
 attached_hierarchy_required,nonleaf_single_delete_required,synchronization_required,attached_objects_required
};
struct RetailRendererFrameFailure {
 RetailRendererFrameError kind{RetailRendererFrameError::none};
 const char* operation{""};
 RetailRendererAllocatorFailure allocator;
};
class NativeRetailRendererFrameHandle final {
public:
 bool empty()const noexcept{return !assigned_;}
 bool same_identity(const NativeRetailRendererFrameHandle& other)const noexcept{
  return assigned_&&other.assigned_&&!record_.owner_before(other.record_)&&!other.record_.owner_before(record_);
 }
private:
 friend class NativeRetailRendererFrames;
 friend class NativeRetailRendererCameraModule;
 friend class NativeRetailSsfAtomic;
 NativeRetailRendererFrameHandle(std::weak_ptr<NativeRetailRendererFrames> owner,
     std::weak_ptr<NativeRetailRendererFrameRecord> record):owner_(std::move(owner)),record_(std::move(record)),assigned_(true){}
 std::weak_ptr<NativeRetailRendererFrames> owner_;
 std::weak_ptr<NativeRetailRendererFrameRecord> record_;
 bool assigned_{};
public:
 NativeRetailRendererFrameHandle()noexcept=default;
};
class NativeRetailRendererFrameObjectHandle final {
public:
 NativeRetailRendererFrameObjectHandle()noexcept=default;
 bool empty()const noexcept{return !assigned_;}
 bool same_identity(const NativeRetailRendererFrameObjectHandle& other)const noexcept{
  return assigned_&&other.assigned_&&!object_.owner_before(other.object_)&&!other.object_.owner_before(object_);
 }
private:
 friend class NativeRetailRendererFrames;
 friend class NativeRetailRendererCameraModule;
 friend class NativeRetailSsfAtomic;
 explicit NativeRetailRendererFrameObjectHandle(std::weak_ptr<NativeRetailRendererFrameObjectLink> object)noexcept
  :object_(std::move(object)),assigned_(true){}
 std::weak_ptr<NativeRetailRendererFrameObjectLink> object_;
 bool assigned_{};
};
// Native object owners install their own proved synchronization behavior.
// Only private producer friends can attach it; no source callback address or
// arbitrary user callback is accepted. Implementations must not allocate or
// call game code while Frames holds its native synchronization guard.
class NativeRetailFrameObjectSynchronizer {
public:
 virtual ~NativeRetailFrameObjectSynchronizer()=default;
 virtual bool synchronize_frame_object(RetailRendererFrameFailure&)noexcept=0;
};
// One stable host subobject per renderer object. The containing owner supplies
// the weak self identity; frames borrow membership, never retain the object.
// Historical +4/+8/+12/+90 addresses establish roles, not native layout.
class NativeRetailRendererFrameObjectLink final {
public:
 ~NativeRetailRendererFrameObjectLink();
 NativeRetailRendererFrameObjectLink(const NativeRetailRendererFrameObjectLink&)=delete;
 NativeRetailRendererFrameObjectLink& operator=(const NativeRetailRendererFrameObjectLink&)=delete;
private:
 friend class NativeRetailRendererFrames;
 friend class NativeRetailRendererCameraModule;
 friend class NativeRetailSsfAtomic;
 friend struct NativeRetailRendererBaseCameraRecord;
 friend class NativeRetailSsfAtomic;
 explicit NativeRetailRendererFrameObjectLink(std::weak_ptr<NativeRetailGameSession> session)noexcept
  :session_(std::move(session)){}
 std::weak_ptr<NativeRetailGameSession> session_;
 std::weak_ptr<NativeRetailRendererFrames> owner_;
 std::weak_ptr<NativeRetailRendererFrameObjectLink> self_;
 std::weak_ptr<NativeRetailFrameObjectSynchronizer> synchronizer_;
 bool synchronizer_assigned_{};
 NativeRetailRendererFrameHandle frame_;
 NativeRetailRendererFrameRecord* node_{};
 NativeRetailRendererFrameObjectLink* previous_{};
 NativeRetailRendererFrameObjectLink* next_{};
};
// Diagnostic snapshot of the real native base record, NOT a synchronized
// world-matrix getter, full game object, source offset or extension byte block.
struct RetailRendererFrameObservation {
 RetailRendererMatrixValue modelling,world;
 std::uint8_t private_flags{};
 NativeRetailRendererFrameHandle parent,first_child,next_sibling,root;
};
struct RetailRendererFrameModuleObservation {std::size_t live_base_frames{},dirty_roots{};};
struct RetailRendererFrameUpdate {
 NativeRetailRendererFrameHandle frame;
 RetailRendererMatrixValue modelling;
};

class NativeRetailRendererFrames final:public std::enable_shared_from_this<NativeRetailRendererFrames> {
public:
 ~NativeRetailRendererFrames();
 NativeRetailRendererFrames(const NativeRetailRendererFrames&)=delete;
 NativeRetailRendererFrames& operator=(const NativeRetailRendererFrames&)=delete;
 // Source-proved base birth under the initial EMPTY frame-extension registry.
 // Nonempty game plugins/attached objects/clone are not silently skipped.
 std::optional<NativeRetailRendererFrameHandle> create_base_frame(RetailRendererFrameFailure&)noexcept;
 std::optional<RetailRendererFrameObservation> observe(
     const NativeRetailRendererFrameHandle&,RetailRendererFrameFailure&)const noexcept;
 std::optional<RetailRendererFrameModuleObservation> observe_module(RetailRendererFrameFailure&)const noexcept;
 std::optional<std::vector<NativeRetailRendererFrameHandle>> dirty_roots(RetailRendererFrameFailure&)const noexcept;
 std::optional<std::vector<NativeRetailRendererFrameObjectHandle>> objects(
     const NativeRetailRendererFrameHandle&,RetailRendererFrameFailure&)noexcept;
 std::optional<NativeRetailRendererFrameHandle> mark_dirty_with_identity(const NativeRetailRendererFrameHandle&,RetailRendererFrameFailure&)noexcept;
 bool mark_dirty(const NativeRetailRendererFrameHandle&,RetailRendererFrameFailure&)noexcept;
 bool set_modelling(const NativeRetailRendererFrameHandle&,const RetailRendererMatrixValue&,RetailRendererFrameFailure&)noexcept;
 bool synchronize_dirty(RetailRendererFrameFailure&)noexcept;
 bool add_child(const NativeRetailRendererFrameHandle& parent,const NativeRetailRendererFrameHandle& child,
     RetailRendererFrameFailure&)noexcept;
 bool detach(const NativeRetailRendererFrameHandle&,RetailRendererFrameFailure&)noexcept;
 bool destroy_leaf(const NativeRetailRendererFrameHandle&,RetailRendererFrameFailure&)noexcept;
 bool destroy_root_hierarchy(const NativeRetailRendererFrameHandle&,RetailRendererFrameFailure&)noexcept;
 // Refuses outstanding work; does NOT implement generic/game synchronization.
 bool require_fully_synchronized(const NativeRetailRendererFrameHandle&,RetailRendererFrameFailure&)const noexcept;
private:
 friend class NativeRetailRendererCore;
 friend class NativeRetailHAnimFrames;
 friend class NativeRetailSsfAtomic;
 friend class NativeRetailRendererCameraModule;
 friend class NativeRetailSsfAtomic;
 friend class NativeRetailRendererFrameObjectLink;
 friend class NativeRetailWorld;
 friend bool renderer_required::construct_core_plugin_0403(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0403(NativeRetailRendererCore&)noexcept;
 struct HAnimState {std::uint32_t id{0xffffffffu};std::shared_ptr<NativeRetailHAnimHierarchy> hierarchy;};
 bool configure_hanim_registration(RetailRendererFrameFailure&)noexcept;
 void bind_hanim_owner(const std::shared_ptr<NativeRetailHAnimFrames>&)noexcept;
 std::optional<HAnimState> hanim_state(NativeRetailRendererFrameHandle,const NativeRetailHAnimFrames*,RetailRendererFrameFailure&)const noexcept;
 bool write_hanim_state(NativeRetailRendererFrameHandle,const NativeRetailHAnimFrames*,HAnimState,RetailRendererFrameFailure&)noexcept;
 NativeRetailRendererFrameHandle hanim_child(NativeRetailRendererFrameHandle,RetailRendererFrameFailure&)const noexcept;
 NativeRetailRendererFrameHandle hanim_sibling(NativeRetailRendererFrameHandle,RetailRendererFrameFailure&)const noexcept;
 NativeRetailRendererFrameHandle hanim_parent(NativeRetailRendererFrameHandle,RetailRendererFrameFailure&)const noexcept;
 NativeRetailRendererFrames(std::weak_ptr<NativeRetailGameSession>,
     std::shared_ptr<NativeRetailRendererAllocatorService>)noexcept;
 static std::shared_ptr<NativeRetailRendererFrames> create(
     std::weak_ptr<NativeRetailGameSession>,std::shared_ptr<NativeRetailRendererAllocatorService>,
     RetailRendererFrameFailure&)noexcept;
 std::shared_ptr<NativeRetailGameSession> admit(RetailRendererFrameFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererFrameRecord> record(
     const NativeRetailRendererFrameHandle&,RetailRendererFrameFailure&)const noexcept;
 // Only the World combined publication admits this root-only batch. All
 // inputs are checked before allocation-free, callout-free model/dirty writes.
 bool set_root_modelling_batch(std::span<const RetailRendererFrameUpdate>,
     RetailRendererFrameFailure&)noexcept;
 NativeRetailRendererFrameHandle handle(NativeRetailRendererFrameRecord*)const noexcept;
 void mark_record(NativeRetailRendererFrameRecord*)noexcept;
 void unlink_dirty(NativeRetailRendererFrameRecord*)noexcept;
 void rewrite_roots(NativeRetailRendererFrameRecord*,NativeRetailRendererFrameRecord*)noexcept;
 void detach_record(NativeRetailRendererFrameRecord*)noexcept;
 void release_record(NativeRetailRendererFrameRecord*)noexcept;
 bool set_object_frame(NativeRetailRendererFrameObjectLink&,const NativeRetailRendererFrameHandle&,
     RetailRendererFrameFailure&)noexcept;
 bool update_object_frame(NativeRetailRendererFrameObjectLink&,RetailRendererFrameFailure&)noexcept;
 std::optional<NativeRetailRendererFrameHandle> object_frame(
     const NativeRetailRendererFrameObjectLink&,RetailRendererFrameFailure&)const noexcept;
 void release_object_link(NativeRetailRendererFrameObjectLink&)noexcept;
 void retire()noexcept;
 std::weak_ptr<NativeRetailGameSession> session_;
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator_;
 std::vector<std::shared_ptr<NativeRetailRendererFrameRecord>> records_;
 std::weak_ptr<NativeRetailHAnimFrames> hanim_;
 bool hanim_registered_{}; // Set only from actual Core21B640 registration.
 NativeRetailRendererFrameRecord* dirty_first_{};
 NativeRetailRendererFrameRecord* dirty_last_{};
 std::atomic<bool> active_{true};
 bool busy_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
}
