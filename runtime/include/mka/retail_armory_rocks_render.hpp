#pragma once
#include "mka/retail_scene_archive.hpp"
#include <memory>
#include <span>
#include <thread>
#include <vector>

namespace mka::retail {
enum class RetailArmoryRockRenderPolicy { diagnostic_native_vif_unlit_raw_rgba8 };
enum class RetailArmoryRockRenderError {
    none,unbound_policy,owner,retired,wrong_thread,reentrant,invalid_asset,
    invalid_capacity,invalid_update,content,frame,world,allocation,cleanup
};
struct RetailArmoryRockRenderFailure {
    RetailArmoryRockRenderError kind{RetailArmoryRockRenderError::none};
    const char* operation{""};
    RetailSceneArchiveFailure archive{};
    RetailRendererFrameFailure frame{};
    RetailRendererWorldFailure world{};
};
struct RetailArmoryRockRenderCapacities {
    std::size_t primary_per_atomic{},secondary{}; // Source birth data, not GPU limits.
};
struct RetailArmoryRockRenderInstance {
    RetailRendererMatrixValue modelling;
    bool draw_enabled{}; // Typed source instance flag0.
};
struct RetailArmoryRockRenderBatch {
    std::span<const RetailArmoryRockRenderInstance> active;
};
struct RetailArmoryRockRenderObservation {
    std::size_t primary_batches{},primary_active{},secondary_active{},world_objects{};
    bool retiring{},retired{};
};
// Real decoded ARMORY_ROCKS resources and ordinary native World draws. This
// explicit diagnostic policy does not implement atomic83/587F40 shading.
class NativeRetailArmoryRockRenderOwner final {
public:
    static std::shared_ptr<NativeRetailArmoryRockRenderOwner> create(
        const content::NativeContentVolume&,RetailArmoryRockRenderPolicy,
        RetailArmoryRockRenderCapacities,std::uint64_t reserved_base_object_id,
        std::shared_ptr<NativeRetailRendererRasters>,
        std::shared_ptr<NativeRetailRendererTextures>,
        std::shared_ptr<NativeRetailRendererMaterials>,
        std::shared_ptr<NativeRetailRendererFrames>,std::shared_ptr<NativeRetailWorld>,
        std::shared_ptr<NativeRetailArmoryRockRenderOwner>& failed_cleanup_owner,
        RetailArmoryRockRenderFailure&) noexcept;
    ~NativeRetailArmoryRockRenderOwner();
    NativeRetailArmoryRockRenderOwner(const NativeRetailArmoryRockRenderOwner&)=delete;
    NativeRetailArmoryRockRenderOwner& operator=(const NativeRetailArmoryRockRenderOwner&)=delete;
    // Primary order is source selectors1..6, not a caller-selected mapping.
    bool publish(std::span<const RetailArmoryRockRenderBatch> primary,
        RetailArmoryRockRenderBatch secondary,RetailArmoryRockRenderFailure&) noexcept;
    // Background/Scene retains this independently of task data. Failed cleanup
    // retains the journal; keep the owner and retry before module retirement.
    bool retire(RetailArmoryRockRenderFailure&) noexcept;
    std::optional<RetailArmoryRockRenderObservation> observe(RetailArmoryRockRenderFailure&) const noexcept;
private:
    friend class NativeRetailArmoryRocksSceneBinding;
    struct Slot {
        NativeRetailWorldSceneObjectHandle object;
        NativeRetailRendererFrameHandle frame;
        RetailRendererMatrixValue last_modelling;
    };
    NativeRetailArmoryRockRenderOwner()=default;
    std::shared_ptr<NativeRetailRendererRasters> rasters_;
    std::shared_ptr<NativeRetailRendererTextures> textures_;
    std::shared_ptr<NativeRetailRendererMaterials> materials_;
    std::shared_ptr<NativeRetailRendererFrames> frames_;
    std::shared_ptr<NativeRetailWorld> world_;
    std::unique_ptr<RetailSceneResources> resources_;
    std::vector<std::vector<Slot>> primary_;
    std::vector<Slot> secondary_;
    std::vector<RetailRendererFrameUpdate> frame_updates_;
    std::vector<RetailWorldSceneObjectUpdate> object_updates_;
    RetailArmoryRockRenderCapacities capacities_{};
    std::size_t primary_active_{},secondary_active_{};
    bool retirement_started_{},retired_{},busy_{};
    const std::thread::id thread_{std::this_thread::get_id()};
};
} // namespace mka::retail
