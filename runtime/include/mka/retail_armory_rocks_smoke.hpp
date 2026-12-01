#pragma once
#include "mka/retail_armory_smoke_definition.hpp"
#include "mka/retail_armory_smoke_program.hpp"
#include "mka/retail_armory_smoke_rotation.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_scene_resources.hpp"
#include "mka/retail_renderer_cameras.hpp"
#include <array>
#include <memory>
#include <optional>
#include <thread>

namespace mka::retail {
enum class RetailArmoryRockSmokePolicy {diagnostic_camera_facing_unlit_raw_rgba8};
enum class RetailArmoryRockSmokeError {
 none,owner,wrong_thread,reentrant,retired,unbound_policy,invalid_definition,
 content,texture,raster,material,frame,world,program,allocation,cleanup,
 after_effect_unknown
};
struct RetailArmoryRockSmokeFailure {
 RetailArmoryRockSmokeError kind{RetailArmoryRockSmokeError::none};
 const char* operation{""};
 RetailGameSessionFailure session{};
 RetailArmorySmokeProgramFailure program{};
 RetailRendererFrameFailure frame{};
 RetailRendererCameraFailure camera{};
 RetailRendererWorldFailure world{};
};
struct RetailArmoryRockSmokeObservation {
 std::size_t active_emitters{},live_particles{};
 std::array<RetailArmorySmokeEmitterProgress,6> emitters;
 bool active{},retiring{},retired{},after_effect_unknown{};
};

// Actual fixed Armory effect resource. Source definition admission, native
// texture/World ownership, source particle programs and retirement are distinct
// from global task/group registration and from retail VU/raster equivalence.
class NativeRetailArmoryRockSmokeOwner final : public NativeRetailObservedObject {
public:
 static std::shared_ptr<NativeRetailArmoryRockSmokeOwner> create(
   const content::NativeContentVolume&,const NativeRetailArmorySmokeDefinition&,
   const std::shared_ptr<NativeRetailGameSession>&,RetailArmoryRockSmokePolicy,
   std::uint64_t first_native_world_object_id,
   std::shared_ptr<NativeRetailRendererRasters>,
   std::shared_ptr<NativeRetailRendererTextures>,
   std::shared_ptr<NativeRetailRendererMaterials>,
   std::shared_ptr<NativeRetailRendererFrames>,std::shared_ptr<NativeRetailWorld>,
   std::shared_ptr<NativeRetailArmoryRockSmokeOwner>& failed_cleanup_owner,
   RetailArmoryRockSmokeFailure&) noexcept;
 ~NativeRetailArmoryRockSmokeOwner();
 // Engagedfalse is ONLY actual source pool exhaustion. Missing/unproved or
 // stale ownership is a named failure, never synthesized null acquisition.
 std::optional<bool> spawn(RetailRendererPoint3,RetailArmoryRockSmokeFailure&) noexcept;
 // Source2FF210 resource body: one current Session-step read, no clock refresh.
 bool update_owned_resource_from_2ff210(RetailArmoryRockSmokeFailure&) noexcept;
 // Rendering-only native camera-facing policy. Uses an actual live camera's
 // synchronized Frame; no caller-supplied matrix or cached angle sentinel.
 bool prepare_diagnostic_billboards(NativeRetailRendererCameraModule&,
   const NativeRetailRendererCameraHandle&,RetailArmoryRockSmokeFailure&) noexcept;
 bool retire(RetailArmoryRockSmokeFailure&) noexcept;
 std::optional<RetailArmoryRockSmokeObservation> observe(RetailArmoryRockSmokeFailure&) const noexcept;
 std::uint32_t source_cookie() const noexcept override;
 void cleanup_from_12fa00() override;
private:
 friend class NativeRetailArmoryRocksSceneBinding;
 struct Emitter {RetailRendererPoint3 position;RetailArmorySmokeEmitterProgress progress;};
 struct Particle {RetailArmorySmokeParticle value;RetailArmorySmokeRotation rotation;};
 NativeRetailArmoryRockSmokeOwner()=default;
 bool admit(RetailArmoryRockSmokeFailure&,std::shared_ptr<NativeRetailGameSession>&) const noexcept;
 std::weak_ptr<NativeRetailGameSession> session_;
 std::shared_ptr<NativeRetailRendererRasters> rasters_;
 std::shared_ptr<NativeRetailRendererTextures> textures_;
 std::shared_ptr<NativeRetailRendererMaterials> materials_;
 std::shared_ptr<NativeRetailRendererFrames> frames_;
 std::shared_ptr<NativeRetailWorld> world_;
 std::unique_ptr<RetailSceneResources> resources_;
 std::array<Emitter,6> emitters_{};
 std::array<Particle,12> particles_{};
 std::array<NativeRetailWorldSceneObjectHandle,12> objects_{};
 std::array<RetailWorldDiagnosticBillboardUpdate,12> updates_{};
 NativeRetailRendererFrameHandle geometry_frame_;
 std::size_t live_particles_{};
 std::uint32_t cookie_{};
 bool active_{},retirement_started_{},retired_{},busy_{},after_effect_unknown_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
} // namespace mka::retail
