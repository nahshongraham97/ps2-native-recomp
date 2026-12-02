#pragma once
#include "mka/retail_ssf_geometry.hpp"
#include "mka/retail_skin_resources.hpp"
#include "mka/retail_world_plugins.hpp"
#include "mka/retail_world_object_services.hpp"
#include "mka/retail_renderer_world.hpp"
#include <thread>

namespace mka::retail {
enum class RetailSsfObjectError {none,owner,wrong_thread,retired,reentrant,geometry,frame,skin,unsupported_rights,allocation,native_exception,pending_cleanup};
struct RetailSsfObjectFailure {
    RetailSsfObjectError kind{RetailSsfObjectError::none};
    const char* operation{""};
    RetailRendererCoreFailure core{};
    RetailRendererAllocatorFailure allocator{};
    RetailRendererGeometryFailure geometry{};
    RetailRendererFrameFailure frame{};
    RetailSkinPluginFailure skin{};
    RetailWorldPluginFailure world{};
    RetailWorldObjectServiceFailure world_service{};
};
class NativeRetailSsfInstanceCache;
class NativeRetailSsfClump;
class NativeRetailWorld;
class NativeRetailSsfObjects;
struct NativeRetailSsfObjectEngineLifetime;
// One real source Geometry resource per selected serialized Geometry. The
// immutable CPU mesh belongs here; World material subsets are derived views.
// This bounded SSF producer does not implement arbitrary1CA7A0 morph editing.
class NativeRetailSsfGeometry final:public std::enable_shared_from_this<NativeRetailSsfGeometry> {
public:
    static std::shared_ptr<NativeRetailSsfGeometry> create(
        const std::shared_ptr<NativeRetailGameSession>&,const std::shared_ptr<NativeRetailRendererCore>&,
        const RetailSsfGeometryData&,std::shared_ptr<NativeRetailSsfGeometry>& failed_cleanup_owner,
        RetailSsfObjectFailure&)noexcept;
    ~NativeRetailSsfGeometry();
    const RetailSsfGeometryData& mesh()const noexcept{return mesh_;}
    NativeRetailGeometryHandle geometry()const noexcept{return geometry_;}
    bool has_instance_cache()const noexcept{return bool(instance_cache_);}
    bool validate(RetailSsfObjectFailure&)const noexcept;
    bool retire(RetailSsfObjectFailure&)noexcept;
private:
    friend class NativeRetailSsfAtomic;
    friend class NativeRetailSsfClump;
    explicit NativeRetailSsfGeometry(std::weak_ptr<NativeRetailGameSession>,std::weak_ptr<NativeRetailRendererCore>,
        std::shared_ptr<NativeRetailRendererGeometry>,RetailSsfGeometryData&&)noexcept;
    bool validate_backing(RetailSsfObjectFailure&)const noexcept;
    std::weak_ptr<NativeRetailGameSession> session_;
    std::weak_ptr<NativeRetailRendererCore> core_;
    std::shared_ptr<NativeRetailRendererGeometry> store_;
    RetailSsfGeometryData mesh_;
    std::vector<std::vector<RetailWorldTriangleVertex>> draw_groups_;
    NativeRetailGeometryHandle geometry_;
    // Actual50F null resource slot. Its nonnull instancing producer is not
    // inferred from constructor metadata or replaced by a console cache blob.
    std::shared_ptr<NativeRetailSsfInstanceCache> instance_cache_;
    bool owns_reference_{},retired_{};
    const std::thread::id thread_{std::this_thread::get_id()};
};
struct RetailSsfAtomicObservation {
    NativeRetailGeometryHandle geometry;
    NativeRetailRendererFrameHandle frame;
    NativeRetailSkinAtomicHandle skin;
    std::uint32_t source_flags{};
    RetailRendererPoint3 local_center{};
    float local_radius{};
    bool local_bounds_dirty{},frame_bounds_dirty{};
    std::optional<std::uint16_t> stale_world_serial;
    bool has_instance_cache{};
};
// One source Atomic, independent of its number of materials/draw subsets.
// Owns one Geometry reference and actual FrameObjectLink membership; Skin
// hierarchy remains a borrowed, revocable HAnim identity.
class NativeRetailSsfAtomic final:public std::enable_shared_from_this<NativeRetailSsfAtomic>,public NativeRetailFrameObjectSynchronizer {
public:
    class Draw final {
    public:
        Draw(Draw&&)noexcept;
        Draw(const Draw&)=delete;
        ~Draw();
        NativeRetailRendererFrameHandle frame()const noexcept{return frame_;}
        std::span<const RetailWorldTriangleVertex> vertices()const noexcept{return vertices_;}
        // CPU input borrow only. True still requires the actual produced
        // HAnim palette consumer before rendering; it is not a render permit.
        bool requires_skin_pose()const noexcept{return requires_skin_pose_;}
        bool validate(RetailSsfObjectFailure&)const noexcept;
    private:
        friend class NativeRetailSsfAtomic;
        Draw(std::shared_ptr<NativeRetailSsfAtomic>,std::shared_ptr<NativeRetailGameSession>,
            std::shared_ptr<NativeRetailRendererCore>,NativeRetailRendererFrameHandle,std::span<const RetailWorldTriangleVertex>,bool)noexcept;
        std::shared_ptr<NativeRetailSsfAtomic> owner_;
        std::shared_ptr<NativeRetailGameSession> session_;
        std::shared_ptr<NativeRetailRendererCore> core_;
        NativeRetailRendererFrameHandle frame_;
        std::span<const RetailWorldTriangleVertex> vertices_;
        bool requires_skin_pose_{};
        bool armed_{true};
    };
    static std::shared_ptr<NativeRetailSsfAtomic> create(
        const std::shared_ptr<NativeRetailGameSession>&,const std::shared_ptr<NativeRetailRendererCore>&,
        std::shared_ptr<NativeRetailSsfGeometry>,NativeRetailRendererFrameHandle,std::uint32_t source_flags,
        std::span<const std::byte> legacy_skin,std::optional<std::array<std::uint32_t,2>> rights,
        std::shared_ptr<NativeRetailSsfAtomic>& failed_cleanup_owner,RetailSsfObjectFailure&)noexcept;
    ~NativeRetailSsfAtomic();
    std::optional<RetailSsfAtomicObservation> observe(RetailSsfObjectFailure&)const noexcept;
    bool set_hierarchy(NativeRetailSkinHierarchyHandle,RetailSsfObjectFailure&)noexcept;
    bool copy_skin_from(const NativeRetailSsfAtomic&,RetailSsfObjectFailure&)noexcept;
    bool set_frame(NativeRetailRendererFrameHandle,RetailSsfObjectFailure&)noexcept;
    std::optional<Draw> begin_draw(std::size_t material,RetailSsfObjectFailure&)noexcept;
    bool retire(RetailSsfObjectFailure&)noexcept;
private:
    friend class NativeRetailSsfClump;
    friend class NativeRetailSsfObjects;
    NativeRetailSsfAtomic(std::weak_ptr<NativeRetailGameSession>,std::weak_ptr<NativeRetailRendererCore>,
        std::shared_ptr<NativeRetailRendererFrames>,std::shared_ptr<NativeRetailSsfGeometry>,std::uint32_t)noexcept;
    bool validate(RetailSsfObjectFailure&,bool own_draw=false)const noexcept;
    std::optional<bool> skin_pose_requirement(RetailSsfObjectFailure&)const noexcept;
    bool synchronize_frame_object(RetailRendererFrameFailure&)noexcept override;
    std::weak_ptr<NativeRetailGameSession> session_;
    std::weak_ptr<NativeRetailRendererCore> core_;
    std::shared_ptr<NativeRetailRendererFrames> frames_;
    std::shared_ptr<NativeRetailSsfGeometry> geometry_;
    std::shared_ptr<NativeRetailSkinResources> skin_owner_;
    NativeRetailSkinAtomicHandle skin_;
    NativeRetailRendererFrameObjectLink frame_link_;
    std::weak_ptr<NativeRetailSsfClump> clump_;
    bool clump_assigned_{};
    std::weak_ptr<NativeRetailSsfObjects> object_store_;
    std::weak_ptr<NativeRetailSsfObjectEngineLifetime> engine_lifetime_;
    bool registered_{};
    std::optional<NativeRetailWorldObjectBirthContext> world_context_;
    std::weak_ptr<NativeRetailRenderWorld> source_world_;
    bool source_world_assigned_{};
    std::shared_ptr<NativeRetailSsfInstanceCache> instance_cache_;
    std::uint32_t flags_{};
    RetailRendererPoint3 local_center_{};
    float local_radius_{};
    bool local_bounds_dirty_{true},frame_bounds_dirty_{true};
    bool owns_geometry_reference_{},retired_{},busy_{};
    const std::thread::id thread_{std::this_thread::get_id()};
};
struct RetailSsfClumpObservation {
    NativeRetailRendererFrameHandle root;
    std::size_t atomics{},owned_frames{};
    std::optional<RetailWorldClumpCapturedContext> captured_context;
};
// Actual native Clump ownership for the decoder's closed zero-Light/Camera
// profile. Its child list and Frame graph are owned resources, not metadata.
class NativeRetailSsfClump final:public std::enable_shared_from_this<NativeRetailSsfClump> {
public:
    // Frame ownership transfers only after all native allocations/admission
    // checks. The supplied journal must be in parent-before-child birth order.
    static std::shared_ptr<NativeRetailSsfClump> create(
        const std::shared_ptr<NativeRetailGameSession>&,const std::shared_ptr<NativeRetailRendererCore>&,
        NativeRetailRendererFrameHandle root,std::vector<NativeRetailRendererFrameHandle>& frame_journal,
        std::uint32_t source_lights,std::uint32_t source_cameras,RetailSsfObjectFailure&)noexcept;
    ~NativeRetailSsfClump();
    std::optional<RetailSsfClumpObservation> observe(RetailSsfObjectFailure&)const noexcept;
    bool append_atomic(const std::shared_ptr<NativeRetailSsfAtomic>&,RetailSsfObjectFailure&)noexcept;
    bool detach_atomic(const std::shared_ptr<NativeRetailSsfAtomic>&,RetailSsfObjectFailure&)noexcept;
    bool retire(RetailSsfObjectFailure&)noexcept;
private:
    friend class NativeRetailSsfAtomic;
    friend class NativeRetailSsfObjects;
    NativeRetailSsfClump(std::weak_ptr<NativeRetailGameSession>,std::weak_ptr<NativeRetailRendererCore>,
        std::shared_ptr<NativeRetailRendererFrames>)noexcept;
    bool validate(RetailSsfObjectFailure&)const noexcept;
    std::weak_ptr<NativeRetailGameSession> session_;
    std::weak_ptr<NativeRetailRendererCore> core_;
    std::shared_ptr<NativeRetailRendererFrames> frames_;
    NativeRetailRendererFrameHandle root_;
    std::vector<NativeRetailRendererFrameHandle> frame_graph_;
    std::vector<std::shared_ptr<NativeRetailSsfAtomic>> atomics_;
    std::optional<NativeRetailWorldObjectBirthContext> world_context_;
    std::weak_ptr<NativeRetailSsfObjects> object_store_;
    std::weak_ptr<NativeRetailSsfObjectEngineLifetime> engine_lifetime_;
    bool registered_{};
    bool closing_{},closed_{},busy_{};
    const std::thread::id thread_{std::this_thread::get_id()};
};
} // namespace mka::retail
