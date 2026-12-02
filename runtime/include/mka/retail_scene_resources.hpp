#pragma once
#include "mka/retail_renderer_world.hpp"
#include "mka/retail_ssf_objects.hpp"
#include <thread>
#include <type_traits>
#include <utility>

namespace mka::retail {
struct RetailSceneObjectResource final {
    std::uint64_t id; // Diagnostic lookup key; cleanup authority is identity.
    NativeRetailWorldSceneObjectHandle identity;
    RetailSceneObjectResource(std::uint64_t value, NativeRetailWorldSceneObjectHandle handle) noexcept
        : id(value), identity(std::move(handle)) {}
};
static_assert(std::is_nothrow_constructible_v<RetailSceneObjectResource,
    std::uint64_t,NativeRetailWorldSceneObjectHandle>);
static_assert(std::is_nothrow_copy_constructible_v<RetailSceneObjectResource>);
// Scene keeps this owner until explicit cleanup, before retiring its modules.
// Shared owners also make destructor rollback safe during construction unwind.
class RetailSceneResources final {
public:
    RetailSceneResources(std::shared_ptr<NativeRetailRendererRasters> r,
        std::shared_ptr<NativeRetailRendererTextures> t,
        std::shared_ptr<NativeRetailRendererMaterials> m,
        std::shared_ptr<NativeRetailRendererFrames> f,
        std::shared_ptr<NativeRetailWorld> w) noexcept
        : raster_owner(std::move(r)), texture_owner(std::move(t)), material_owner(std::move(m)),
          frame_owner(std::move(f)), world_owner(std::move(w)) {
        RetailRendererRasterFailure failure;
        diagnostic_profile_admitted=raster_owner&&raster_owner->seal_diagnostic_no_game_callouts(failure);
    }
    ~RetailSceneResources();
    RetailSceneResources(const RetailSceneResources&) = delete;
    RetailSceneResources& operator=(const RetailSceneResources&) = delete;
    RetailSceneResources(RetailSceneResources&&) = delete;
    RetailSceneResources& operator=(RetailSceneResources&&) = delete;
    bool cleanup(RetailRendererWorldFailure&) noexcept;
    bool matches(NativeRetailRendererRasters*, NativeRetailRendererTextures*,
        NativeRetailRendererMaterials*, NativeRetailRendererFrames*, NativeRetailWorld*) const noexcept;
    bool empty() const noexcept;

    // Ingestion journals only successfully created, actual generational handles.
    std::vector<NativeRetailRasterHandle> rasters;
    std::vector<NativeRetailTextureHandle> textures;
    std::vector<NativeRetailMaterialHandle> materials;
    std::vector<NativeRetailRendererFrameHandle> frames;
    std::vector<RetailSceneObjectResource> scene_objects;
    // Source Atomic extensions/Geometry refs detach before source Frame cleanup.
    std::vector<std::shared_ptr<NativeRetailSsfAtomic>> source_atomics;
    std::vector<std::shared_ptr<NativeRetailSsfClump>> source_clumps;
    std::vector<std::shared_ptr<NativeRetailSsfGeometry>> source_geometries;
    bool owns_bsp{false};
private:
    std::shared_ptr<NativeRetailRendererRasters> raster_owner;
    std::shared_ptr<NativeRetailRendererTextures> texture_owner;
    std::shared_ptr<NativeRetailRendererMaterials> material_owner;
    std::shared_ptr<NativeRetailRendererFrames> frame_owner;
    std::shared_ptr<NativeRetailWorld> world_owner;
    bool diagnostic_profile_admitted{false};
    const std::thread::id thread{std::this_thread::get_id()};
};
} // namespace mka::retail
