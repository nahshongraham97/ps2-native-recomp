#pragma once
// Source-derived native Armory emitter and observed resource ownership.
#include "mka/retail_armory_rocks_render.hpp"
#include "mka/retail_armory_rocks_motion.hpp"
#include "mka/retail_armory_rocks_smoke.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_task_registry.hpp"
#include "mka/retail_initial_game_tasks.hpp"
#include <array>
#include <memory>
#include <optional>
#include <span>
#include <thread>
#include <vector>
namespace mka::retail {
// Final names must use the concrete smoke owner's approved public header.
// This forward declaration is a required dependency, never a no-op substitute.
class NativeRetailArmoryRockSmokeOwner;
class NativeRetailArmoryRocksEmitter;
class NativeRetailArmoryRocksSceneRegistration;
class NativeRetailArmoryRocksEmitterTestAccess; // Defined only in immutable unit fixture.
struct RetailArmoryRocksInstanceState;
enum class RetailArmoryBackgroundPositionPolicy { source_constructor_position_only };
enum class RetailArmoryRocksEmitterError {
 none,wrong_thread,reentrant,owner,retired,unbound_level,unbound_startup,
 unbound_smoke,unbound_transform,task_domain,task_registry,observed_data,
 random,motion,frame,render,smoke,source_profile,cleanup,allocation,after_effect_unknown
};
struct RetailArmoryRocksEmitterFailure {
 RetailArmoryRocksEmitterError kind{};
 const char* operation{""};
 RetailGameSessionFailure session{};
 RetailTaskDomainFailure domain{};
 RetailTaskRegistryFailure registry{};
 RetailArmoryRocksMotionFailure motion{};
 RetailArmoryRocksRandomFailure random{};
 RetailRendererFrameFailure frame{};
 RetailArmoryRockRenderFailure render{};
 RetailArmoryRockSmokeFailure smoke{};
 RetailInitialGameTaskFailure initial_tasks{};
 RetailGameTaskListFailure lists{};
 RetailObserverListFailure observer{};
};
// Scene owns resources independently of required task data. Binding requires
// actual selector0x10's generational frame, not an integer ID or matrix copy.
class NativeRetailArmoryRocksSceneBinding final:public NativeRetailObservedObject {
public:
 NativeRetailArmoryRocksSceneBinding(const NativeRetailArmoryRocksSceneBinding&)=delete;
 NativeRetailArmoryRocksSceneBinding& operator=(const NativeRetailArmoryRocksSceneBinding&)=delete;
 static std::shared_ptr<NativeRetailArmoryRocksSceneRegistration> create(
   std::shared_ptr<NativeRetailGameSession>,
   std::shared_ptr<NativeRetailArmoryRockRenderOwner>,
   std::shared_ptr<NativeRetailRendererFrames>,
   std::shared_ptr<NativeRetailWorld>,std::shared_ptr<RetailSceneResources> background_resources,
   const NativeRetailLoadedSsfAtomicBinding& selector_0x10,
   const NativeRetailLoadedSsfAtomicBinding& source_child_selector_0x0f,
   std::shared_ptr<NativeRetailArmoryRockSmokeOwner>,
   RetailArmoryRocksMotionPolicy,RetailArmoryBackgroundPositionPolicy,
   std::shared_ptr<NativeRetailArmoryRocksSceneRegistration>& failed_registration,
   RetailArmoryRocksEmitterFailure&);
 // Separate source object-update ingress, never flushed by A010 callback.
 // Exact current model basis is preserved; cached localXYZ replaces only
 // translation, identity shortcut clears, and actual Frames marks dirty.
 // Actual5001/priority0F visitor consumes this on its next eligible pass.
 bool consume_background_position_from_13b180(RetailArmoryRocksEmitterFailure&) noexcept;
 // Explicit Scene lifetime revocation before render/resource module teardown.
 // Does not silently retire the task, RNG or another Scene's resources.
 bool revoke(RetailArmoryRocksEmitterFailure&) noexcept;
 bool retire(RetailArmoryRocksEmitterFailure&);
 std::uint32_t source_cookie() const noexcept override;
 void cleanup_from_12fa00() override;
private:
 NativeRetailArmoryRocksSceneBinding()=default;
 friend class NativeRetailArmoryRocksEmitter;
 friend class NativeRetailArmoryRocksEmitterData;
 friend class NativeRetailArmoryRocksEmitterTestAccess;
 class PositionVisitor;
 // Strong render/frame/smoke owners live here, not in TaskData.
 std::weak_ptr<NativeRetailGameSession> session_;
 std::shared_ptr<NativeRetailArmoryRockRenderOwner> render_;
 std::shared_ptr<NativeRetailRendererFrames> frames_;
 std::shared_ptr<NativeRetailWorld> world_;
 std::shared_ptr<RetailSceneResources> background_resources_;
 std::optional<NativeRetailLoadedSsfAtomicBinding> parent_binding_,child_binding_;
 NativeRetailRendererFrameHandle background_;
 std::shared_ptr<NativeRetailArmoryRockSmokeOwner> smoke_;
 std::shared_ptr<RetailArmoryRocksInstanceState> instances_;
 std::uint32_t cookie_{};
 std::weak_ptr<NativeRetailArmoryRocksEmitter> current_emitter_;
 std::weak_ptr<NativeRetailArmoryRocksSceneRegistration> registration_;
 RetailRendererPoint3 cached_position_{};
 RetailRendererAffine constructor_affine_{};
 RetailArmoryRocksMotionPolicy policy_;
 bool published_{},initial_position_sync_{true},position_sync_requested_{},retirement_started_{},retired_{},busy_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
// Scene retains this registration/cleanup journal separately. Root/list/link
// strongly own the actual observed object, which has only weak backrefs; no
// object -> own observer link -> object ownership cycle is introduced.
class NativeRetailArmoryRocksSceneRegistration final {
public:
 NativeRetailArmoryRocksSceneRegistration(const NativeRetailArmoryRocksSceneRegistration&)=delete;
 NativeRetailArmoryRocksSceneRegistration& operator=(const NativeRetailArmoryRocksSceneRegistration&)=delete;
 const std::shared_ptr<NativeRetailArmoryRocksSceneBinding>& binding() const noexcept {return binding_;}
 bool retire(RetailArmoryRocksEmitterFailure&);
private:
 friend class NativeRetailArmoryRocksSceneBinding;
 NativeRetailArmoryRocksSceneRegistration()=default;
 std::shared_ptr<NativeRetailArmoryRocksSceneBinding> binding_;
 std::shared_ptr<NativeRetailObserverList> root_;
 std::shared_ptr<NativeRetailObserverLink> link_;
 std::shared_ptr<NativeRetailInitialGameTasks> initial_;
 std::shared_ptr<NativeRetailObserverCallback> visitor_;
 bool callback_bound_{},busy_{},retired_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
// Source59FE40 header capability plus ordinary typed owned fields. Created
// before Domain-supplied130D00 cookie assignment; cleanup clears that cookie,
// retires its data and releases weak component refs only. Resource component
// particle/matrix/flag storage survives in Scene, as source212C60 does.
class NativeRetailArmoryRocksEmitterData final:public NativeRetailArmoryRockTaskData {
public:
 NativeRetailArmoryRocksEmitterData(const NativeRetailArmoryRocksEmitterData&)=delete;
 NativeRetailArmoryRocksEmitterData& operator=(const NativeRetailArmoryRocksEmitterData&)=delete;
 std::uint32_t source_cookie() const noexcept override;
 void cleanup_from_12fa00() override;
private:
 NativeRetailArmoryRocksEmitterData()=default;
 friend class NativeRetailArmoryRocksEmitter;
 friend class NativeRetailArmoryRocksEmitterTestAccess;
 std::weak_ptr<RetailArmoryRocksInstanceState> instances_;
 std::weak_ptr<NativeRetailArmoryRocksSceneBinding> scene_;
 std::uint32_t cookie_{};
 std::size_t next_primary_{};
 float remaining_interval_{}; // Source zero birth, min0/max10 exact startup.
 float captured_background_local_y_{}; // Actual task factory-time cached Y.
 bool suppressed_{},retired_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
struct RetailArmoryRocksEmitterObservation {
 std::array<std::size_t,6> primary_active{};
 std::size_t secondary_active{},next_primary{};
 float remaining_interval{};
 bool suppressed{},retired{},after_effect_unknown{};
};
// Scene retains this controller, independently of TaskData. No guest global
// or source address; actual task+savedcookie is the source callback31 reference.
class NativeRetailArmoryRocksEmitter final:public std::enable_shared_from_this<NativeRetailArmoryRocksEmitter> {
public:
 NativeRetailArmoryRocksEmitter(const NativeRetailArmoryRocksEmitter&)=delete;
 NativeRetailArmoryRocksEmitter& operator=(const NativeRetailArmoryRocksEmitter&)=delete;
 // Source startup ID5 has exact min0,max10,primary7,secondary85. Source level
 // index is a typed caller value from the actual selected Scene (must be2).
 // Body/data are real; registry publishes ONLY bornA010/plain/priority32.
 static std::shared_ptr<NativeRetailArmoryRocksEmitter> start_from_291c00(
   const std::shared_ptr<NativeRetailGameSession>&,
   const std::shared_ptr<NativeRetailArmoryRocksSceneBinding>&,
   std::int32_t selected_source_level_index,
   RetailArmoryRocksEmitterFailure&);
 // Native callback31/292030: exact referenced actual task -> expected cookie
 // -> effectful first-live E8 data. Stale absence is a normal no-effect result.
 // Unknown/foreign ownership or cleanup failure is named failure. Main
 // reentry propagates unchanged. True means scriptargument !=0; source
 // suppression stores !scriptargument, not a task destruction/reset.
 bool apply_callback31(bool script_argument_nonzero,RetailArmoryRocksEmitterFailure&);
 bool retire_task(RetailArmoryRocksEmitterFailure&);
 std::optional<RetailArmoryRocksEmitterObservation> observe(RetailArmoryRocksEmitterFailure&) const noexcept;
private:
 NativeRetailArmoryRocksEmitter()=default;
 friend class NativeRetailArmoryRocksEmitterTestAccess;
 class Body;
 bool update_from_292090(NativeRetailArmoryRocksEmitterData&,RetailArmoryRocksEmitterFailure&);
 std::weak_ptr<NativeRetailGameSession> session_;
 std::weak_ptr<NativeRetailArmoryRocksSceneBinding> scene_;
 std::weak_ptr<NativeRetailTaskObject> task_;
 std::weak_ptr<NativeRetailArmoryRocksEmitterData> data_; // Never a lookup fallback.
 std::uint32_t saved_task_cookie_{};
 RetailArmoryRocksEmitterFailure last_failure_{};
 bool busy_{},retired_{},after_effect_unknown_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
} // namespace mka::retail

