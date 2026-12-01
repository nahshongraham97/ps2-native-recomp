#pragma once
#include "mka/retail_renderer_textures.hpp"
#include <cstdint>
#include <memory>
#include <optional>

namespace mka::retail {
class NativeRetailGameSession;
enum class RetailAuxiliaryTextureError {
 none,owner,wrong_thread,reentrant,already_published,texture,raster,source_profile
};
struct RetailAuxiliaryTextureFailure {
 RetailAuxiliaryTextureError kind{RetailAuxiliaryTextureError::none};
 const char* operation{""};
 RetailRendererTextureFailure texture;
 RetailRendererRasterFailure raster;
};
struct RetailAuxiliaryTextureObservation {
 std::uint32_t gate_word{};
 bool has_texture{},has_cached_raster{},residency_retained{},clearing{};
};
// One Session-owned source64E860/64E864/64E868 projection. Handles and native
// residency ownership replace pointers/cache flags; no guest map or GS cache.
class NativeRetailAuxiliaryTexture final {
public:
 NativeRetailAuxiliaryTexture(const NativeRetailAuxiliaryTexture&)=delete;
 NativeRetailAuxiliaryTexture& operator=(const NativeRetailAuxiliaryTexture&)=delete;
 std::optional<RetailAuxiliaryTextureObservation> observe(RetailAuxiliaryTextureFailure&)const noexcept;
 bool store_gate_from_source(std::uint32_t,RetailAuxiliaryTextureFailure&)noexcept;
 // Final publication leaf, not the complete21FEA0 producer. The real producer
 // must prepare its original image/profile/sampler and resolve old references.
 // Success adopts exactly the new texture's first reference and the matching
 // lease; failure leaves caller ownership and both source slots unchanged.
 bool publish_native_texture_after_21ff14(
     const std::shared_ptr<NativeRetailRendererTextures>&,NativeRetailTextureHandle,
     const std::shared_ptr<NativeRetailRendererRasters>&,NativeRetailRasterResidencyLease&,
     RetailAuxiliaryTextureFailure&)noexcept;
 // Source21F9C0 effect for the admitted native producer profile: release
 // native residency before releasing
 // ONE texture ref, then clear both slots. Source null branch leaves cache
 // untouched. NativeMainReentry preserves already-completed teardown progress.
 bool clear_from_21f9c0(RetailAuxiliaryTextureFailure&);
private:
 friend class NativeRetailGameSession;
 explicit NativeRetailAuxiliaryTexture(NativeRetailGameSession& session)noexcept:session_(&session){}
 bool access(RetailAuxiliaryTextureFailure&)const noexcept;
 NativeRetailGameSession* session_;
 std::uint32_t gate_word_{};
 NativeRetailTextureHandle texture_;
 NativeRetailRasterHandle cached_raster_;
 NativeRetailRasterResidencyLease residency_;
 std::weak_ptr<NativeRetailRendererTextures> textures_;
 std::weak_ptr<NativeRetailRendererRasters> rasters_;
 bool clearing_{};
};
} // namespace mka::retail
