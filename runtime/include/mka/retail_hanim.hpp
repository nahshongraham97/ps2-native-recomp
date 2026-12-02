#pragma once
#include "mka/retail_renderer_frames.hpp"
#include "mka/retail_skin_handles.hpp"
#include "mka/retail_animation_types.hpp"
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <optional>
#include <span>
#include <thread>
#include <vector>
namespace mka::retail {
namespace renderer_required {
bool construct_hanim_plugin_011e(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_hanim_plugin_011e(NativeRetailRendererCore&)noexcept;
}
std::optional<std::vector<NativeAnimationHAnimKeyframe>> read_hanim_keyframes(
 std::span<const std::uint8_t>,std::uint32_t frame_count,NativeAnimationFailure&)noexcept;
std::uint32_t hanim_keyframe_stream_size(std::uint32_t frame_count)noexcept;
class NativeAnimationTypeRegistry;
class NativeAnimationInterpolator;
class NativeRetailHAnimFrames;
struct NativeRetailHAnimHierarchyLifetime;
enum class RetailHAnimError {
 none,owner,wrong_thread,retired,reentrant,foreign_owner,invalid_frame,
 range,version,allocation,native_exception,interpolator,
 subhierarchy_producer_required,unproduced_matrix,uninitialized_node
};
struct RetailHAnimFailure {
 RetailHAnimError kind{};const char* operation{""};std::size_t offset{};
 RetailRendererFrameFailure frame{};
 NativeAnimationFailure animation{};
};
struct RetailHAnimNode {
 std::optional<std::uint32_t> id;
 std::uint32_t index{};
 std::optional<std::uint32_t> flags;
 NativeRetailRendererFrameHandle frame;
};
struct RetailHAnimHierarchyDescription {
 std::uint32_t flags{},maximum_interpolation_frame_size{};
 // Source count is signed; native host capacity is dynamic. Negative source
 // counts are not native allocation sizes. Null constructor inputs are retained
 // as unproduced ID/flags rather than invented zeros.
 std::vector<RetailHAnimNode> nodes;
};
struct RetailHAnimHierarchyObservation {
 RetailHAnimHierarchyDescription description;
 NativeRetailRendererFrameHandle owner_frame;
 bool matrices_allocated{};
 std::vector<std::optional<RetailRendererMatrixValue>> matrices;
};
struct RetailHAnimFrameObservation {
 std::uint32_t node_id{0xffffffffu};
 std::shared_ptr<const class NativeRetailHAnimHierarchy> hierarchy;
};
class NativeRetailHAnimHierarchy final:public std::enable_shared_from_this<NativeRetailHAnimHierarchy> {
public:
 ~NativeRetailHAnimHierarchy();
 NativeRetailSkinHierarchyHandle skin_handle()const noexcept;
 std::optional<RetailHAnimHierarchyObservation> observe(RetailHAnimFailure&)const noexcept;
private:
 friend class NativeRetailHAnimFrames;
 struct Borrow;
 NativeRetailHAnimHierarchy(std::weak_ptr<NativeRetailHAnimFrames>,
    std::weak_ptr<NativeRetailRendererCore>)noexcept;
 void retire()noexcept;
 void finish_retirement()noexcept;
 std::weak_ptr<NativeRetailHAnimFrames> owner_;
 std::weak_ptr<NativeRetailRendererCore> core_;
 std::shared_ptr<NativeRetailHAnimHierarchyLifetime> lifetime_;
 RetailHAnimHierarchyDescription description_;
 std::vector<std::optional<RetailRendererMatrixValue>> matrices_;
 std::shared_ptr<NativeAnimationInterpolator> interpolator_;
 NativeRetailRendererFrameHandle owner_frame_;
 bool active_{true};
 std::size_t borrows_{};bool retirement_pending_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
class NativeRetailHAnimFrames final:public std::enable_shared_from_this<NativeRetailHAnimFrames> {
public:
 ~NativeRetailHAnimFrames();
 std::optional<RetailHAnimFrameObservation> observe_frame(NativeRetailRendererFrameHandle,RetailHAnimFailure&)const noexcept;
 std::optional<std::shared_ptr<NativeRetailHAnimHierarchy>> hierarchy(NativeRetailRendererFrameHandle,RetailHAnimFailure&)const noexcept;
 std::optional<std::shared_ptr<NativeRetailHAnimHierarchy>> select_child_hierarchy(NativeRetailRendererFrameHandle,RetailHAnimFailure&)const noexcept;
 std::optional<std::shared_ptr<NativeRetailHAnimHierarchy>> create_hierarchy(const RetailHAnimHierarchyDescription&,RetailHAnimFailure&)noexcept;
 bool destroy_hierarchy(const std::shared_ptr<NativeRetailHAnimHierarchy>&,RetailHAnimFailure&)noexcept;
 bool set_hierarchy(NativeRetailRendererFrameHandle,const std::shared_ptr<NativeRetailHAnimHierarchy>&,RetailHAnimFailure&)noexcept;
 bool copy_frame(NativeRetailRendererFrameHandle destination,NativeRetailRendererFrameHandle source,RetailHAnimFailure&)noexcept;
 std::optional<std::size_t> read_frame(NativeRetailRendererFrameHandle,std::span<const std::byte>,RetailHAnimFailure&)noexcept;
 std::optional<std::size_t> stream_size(NativeRetailRendererFrameHandle,RetailHAnimFailure&)const noexcept;
private:
 friend class NativeRetailRendererCore;
 friend bool renderer_required::construct_hanim_plugin_011e(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_hanim_plugin_011e(NativeRetailRendererCore&)noexcept;
 friend class NativeRetailRendererFrames;
 friend class NativeRetailHAnimHierarchy;
 struct Operation;
 struct Lease {
  std::shared_ptr<NativeRetailGameSession> session;
  std::shared_ptr<NativeRetailRendererCore> core;
  std::shared_ptr<const NativeRetailHAnimFrames> self;
 };
 NativeRetailHAnimFrames(std::weak_ptr<NativeRetailGameSession>,
    std::weak_ptr<NativeRetailRendererCore>,std::shared_ptr<NativeRetailRendererFrames>,
    std::shared_ptr<NativeAnimationTypeRegistry>)noexcept;
 static std::shared_ptr<NativeRetailHAnimFrames> create(
    const std::shared_ptr<NativeRetailGameSession>&,
    const std::shared_ptr<NativeRetailRendererCore>&,
    const std::shared_ptr<NativeRetailRendererFrames>&,
    const std::shared_ptr<NativeAnimationTypeRegistry>&,RetailHAnimFailure&)noexcept;
 std::optional<Lease> admit(RetailHAnimFailure&,bool own_operation=false)const noexcept;
 std::shared_ptr<NativeRetailHAnimHierarchy> prepare_hierarchy(const RetailHAnimHierarchyDescription&,RetailHAnimFailure&,bool constructor_indices=false)noexcept;
 bool validate_hierarchy(const std::shared_ptr<NativeRetailHAnimHierarchy>&,RetailHAnimFailure&)const noexcept;
 // Invoked by the actual Frame owner before its record becomes retired. This
 // is source21B1F0, not a separate weak-cache housekeeping pass.
 void frame_destroyed(NativeRetailRendererFrameHandle,std::uint32_t&,
    std::shared_ptr<NativeRetailHAnimHierarchy>&)noexcept;
 void retire_hierarchy(const std::shared_ptr<NativeRetailHAnimHierarchy>&)noexcept;
 void retire()noexcept;
 std::weak_ptr<NativeRetailGameSession> session_;
 std::weak_ptr<NativeRetailRendererCore> core_;
 std::shared_ptr<NativeRetailRendererFrames> frames_;
 std::shared_ptr<NativeAnimationTypeRegistry> animations_;
 std::vector<std::shared_ptr<NativeRetailHAnimHierarchy>> hierarchies_;
 bool active_{true};mutable bool busy_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
} // namespace mka::retail

