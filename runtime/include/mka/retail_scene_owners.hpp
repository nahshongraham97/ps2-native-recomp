#pragma once
#include "mka/retail_camera_world.hpp"
#include "mka/retail_renderer_core.hpp"
#include "mka/retail_renderer_world.hpp"
#include "mka/retail_scene_archive.hpp"
#include "mka/retail_scene_resources.hpp"
#include "mka/retail_scene_light_owners.hpp"
#include <array>
#include <cstdint>
#include <memory>
#include <optional>
#include <string>

namespace mka::retail {

class NativeProductionDisplayService;
class NativeRetailArmoryRockRenderOwner;
class NativeRetailArmoryRockSmokeOwner;
class NativeRetailArmoryRocksSceneRegistration;
class NativeRetailArmoryRocksEmitter;

struct RetailFirstSceneLightingRequest {
    std::string resource_key;
    std::uint64_t first_world_light_id{1};
    std::vector<RetailSceneCommonLightGroupBinding> common_groups;
    RetailSceneLightOwnerBindings bindings;
};

struct RetailFirstSceneConfig {
    std::string txd_resource_key{"scene/first.txd"};
    std::string world_resource_key{"scene/first.bsp"};
    std::string geometry_resource_key{"scene/first.dff"};
    std::uint64_t base_sector_id{1};
    std::uint64_t base_object_id{1};
    std::int32_t viewport_width{640};
    std::int32_t viewport_height{448};
    float fov_degrees{60.0f};
    float near_clip{0.5f};
    float far_clip{125.0f};
    std::array<float, 4> clear_color{0.05f, 0.08f, 0.14f, 1.0f};
    std::uint32_t clear_flags{0x3u};
    bool call_show_raster{true};
    std::shared_ptr<NativeProductionDisplayService> display;
    std::shared_ptr<video::NativeMovieGpuRetirementOwner> gpu_retirement;
    // Explicit source selection; never a fallback search or guessed SEC layout.
    std::optional<RetailArchiveSceneStreams> archive_streams;
    std::optional<RetailSsfSceneSelection> ssf_scene;
    // Explicit native asset and proved owner bindings. Never a fallback or
    // inferred empty common group. Scene-yield continuation remains separate.
    std::optional<RetailFirstSceneLightingRequest> lighting;
    std::optional<RetailHudSubmission> hud;
    bool diagnostic_headless_without_display{false};
};

struct NativeRetailSceneOwners {
    RetailFirstSceneConfig config;
    std::shared_ptr<NativeRetailRendererCore> core;
    std::shared_ptr<NativeRetailRendererWorldModule> world_module;
    NativeRetailWorldHandle world_handle;
    std::shared_ptr<NativeRetailWorld> world;
    std::shared_ptr<NativeRetailRendererFrames> frames;
    std::shared_ptr<NativeRetailRendererCameraModule> cameras;
    std::shared_ptr<NativeRetailRendererRasters> rasters;
    std::shared_ptr<NativeRetailRendererTextures> textures;
    std::shared_ptr<NativeRetailRendererMaterials> materials;
    std::shared_ptr<NativeProductionDisplayService> display;
    std::shared_ptr<video::NativeMovieGpuRetirementOwner> gpu_retirement;
    // One journal shared with the actual observed Background owner. Native
    // task/resource references may retain it across a refused scene cleanup.
    std::shared_ptr<RetailSceneResources> stream_resources;
    // Background-scoped resource lifetime is independent of A010 task data.
    // Also retains a failed creation journal until explicit close can retry.
    std::shared_ptr<NativeRetailArmoryRockRenderOwner> armory_rocks_render;
    std::shared_ptr<NativeRetailArmoryRockSmokeOwner> armory_rocks_smoke;
    // Retire actual registration/task references before orphan resources.
    // These fields do not install a global FX cadence or default groups.
    std::shared_ptr<NativeRetailArmoryRocksSceneRegistration> armory_rocks_registration;
    std::shared_ptr<NativeRetailArmoryRocksEmitter> armory_rocks_emitter;
    std::shared_ptr<NativeRetailSceneLightOwners> lights;
    std::optional<RetailCameraInit180ED0Result> camera_init;
    RetailSceneStreamLoadResult stream_result{};
    // Retain source morph/material/texture metadata with the live scene. These
    // selected serialized resource extents are separate from loose-stream I/O.
    std::optional<RetailDecodedSsfScene> ssf_data;
    std::uint64_t frames_rendered{0};
    bool scene_loaded{false};
    bool gl_context_active{false};
    bool geometry_ingested{false};
    ~NativeRetailSceneOwners() noexcept;
};

} // namespace mka::retail
