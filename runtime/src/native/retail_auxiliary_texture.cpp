#include "mka/retail_auxiliary_texture.hpp"
#include "mka/retail_game_session.hpp"

namespace mka::retail {
namespace {
bool fail(RetailAuxiliaryTextureFailure& f,RetailAuxiliaryTextureError kind,const char* operation)noexcept {
 f.kind=kind;f.operation=operation;return false;
}
}
bool NativeRetailAuxiliaryTexture::access(RetailAuxiliaryTextureFailure& f)const noexcept {
 f={};RetailGameSessionFailure sf;
 if(!session_||!session_->validate_current_thread(sf))return fail(f,
     sf.kind==RetailGameSessionError::wrong_thread?RetailAuxiliaryTextureError::wrong_thread:RetailAuxiliaryTextureError::owner,
     "auxiliary texture actual Session/thread");
 return true;
}
std::optional<RetailAuxiliaryTextureObservation> NativeRetailAuxiliaryTexture::observe(
 RetailAuxiliaryTextureFailure& f)const noexcept {
 if(!access(f))return {};
 return RetailAuxiliaryTextureObservation{gate_word_,!texture_.empty(),!cached_raster_.empty(),!residency_.empty(),clearing_};
}
bool NativeRetailAuxiliaryTexture::store_gate_from_source(std::uint32_t value,
 RetailAuxiliaryTextureFailure& f)noexcept {
 if(!access(f))return false;
 gate_word_=value;return true;
}
bool NativeRetailAuxiliaryTexture::publish_native_texture_after_21ff14(
 const std::shared_ptr<NativeRetailRendererTextures>& textures,NativeRetailTextureHandle texture,
 const std::shared_ptr<NativeRetailRendererRasters>& rasters,NativeRetailRasterResidencyLease& residency,
 RetailAuxiliaryTextureFailure& f)noexcept {
 if(!access(f))return false;
 if(clearing_)return fail(f,RetailAuxiliaryTextureError::reentrant,"auxiliary texture publication during cleanup");
 if(!texture_.empty())return fail(f,RetailAuxiliaryTextureError::already_published,"auxiliary texture prior reference must be resolved by its actual producer");
 RetailGameSessionFailure sf;const auto core=session_->renderer_core(sf);RetailRendererCoreFailure cf;
 if(!core||!textures||!rasters||core->textures(cf)!=textures||core->rasters(cf)!=rasters)
  return fail(f,RetailAuxiliaryTextureError::owner,"auxiliary texture requires actual same-Session renderer modules");
 const auto value=textures->observe(texture,f.texture);
 if(!value||value->is_default||value->destroying||value->ref_count!=1)
  return fail(f,RetailAuxiliaryTextureError::texture,"auxiliary texture publication requires a new owned first reference");
 const auto raster=textures->raster(texture,f.texture);
 if(!raster||raster->empty()||!rasters->observe(*raster,f.raster)||residency.empty()||!residency.same_raster(*raster))
  return fail(f,RetailAuxiliaryTextureError::raster,"auxiliary texture actual current-raster residency lease required");
 // Only nonthrowing handle/weak-owner moves follow the full native preflight.
 textures_=textures;rasters_=rasters;texture_=texture;cached_raster_=*raster;
 residency_=std::move(residency);return true;
}
bool NativeRetailAuxiliaryTexture::clear_from_21f9c0(RetailAuxiliaryTextureFailure& f) {
 if(!access(f))return false;
 // Keep the enclosing owner alive across actual raster/backend callouts,
 // including direct callers outside the already-retained Main prefix.
 const auto retained_session=session_->shared_from_this();
 if(clearing_)return fail(f,RetailAuxiliaryTextureError::reentrant,"recursive auxiliary texture cleanup");
 if(texture_.empty())return true; // No cache clear on the original null branch.
 const auto textures=textures_.lock();const auto rasters=rasters_.lock();
 if(!textures||!rasters)return fail(f,RetailAuxiliaryTextureError::owner,"auxiliary texture retained native resource owner expired");
 const auto raster=textures->raster(texture_,f.texture);
 if(!raster||raster->empty()||!raster->same_identity(cached_raster_))
  return fail(f,RetailAuxiliaryTextureError::source_profile,"auxiliary texture retargeted/empty-raster producer is unbound");
 struct Busy {bool& value;explicit Busy(bool& v):value(v){value=true;}~Busy(){value=false;}} guard(clearing_);
 // Native residency release replaces1C3A60(false). It does not destroy the
 // raster; a remaining texture alias continues to own the actual resource.
 residency_.reset();
 if(!textures->destroy_texture(texture_,f.texture))
  return fail(f,RetailAuxiliaryTextureError::texture,f.texture.operation);
 texture_={};cached_raster_={};textures_.reset();rasters_.reset();
 return true;
}
} // namespace mka::retail
