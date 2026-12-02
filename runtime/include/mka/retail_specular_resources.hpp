#pragma once
#include "mka/retail_specular_lookup.hpp"
#include "mka/retail_renderer_images.hpp"
#include "mka/retail_renderer_textures.hpp"
#include <array>
#include <thread>

namespace mka::retail {
enum class RetailSpecularResourceError {none,owner,wrong_thread,retired,reentrant,
 allocation,lookup,image,raster,texture,engine_required,cleanup_pending,invalid_lookup,native_exception};
struct RetailSpecularResourceFailure {
 RetailSpecularResourceError kind{};const char* operation{""};
 RetailRendererCoreFailure core;RetailSpecularLookupFailure lookup;
 RetailRendererImageFailure image;RetailRendererRasterFailure raster;
 RetailRendererTextureFailure texture;
};
struct RetailSpecularResourceObservation {
 bool engine_constructed{},closing{},cleanup_pending{};
 std::uint32_t source_live_count{};
 std::optional<NativeRetailImageHandle> image;
 std::array<std::optional<NativeRetailTextureHandle>,3> textures;
 std::array<std::optional<NativeRetailRasterHandle>,3> orphan_rasters;
 RetailSpecularResourceFailure pending_failure;
};
class NativeRetailSpecularResources final:public std::enable_shared_from_this<NativeRetailSpecularResources> {
public:
 ~NativeRetailSpecularResources();
 std::optional<NativeRetailTextureHandle> texture(RetailSpecularLookup,RetailSpecularResourceFailure&)const noexcept;
 std::optional<RetailSpecularResourceObservation> observe(RetailSpecularResourceFailure&)const noexcept;
private:
 friend class NativeRetailRendererCore;
 struct Lease {
  std::shared_ptr<NativeRetailGameSession> session;
  std::shared_ptr<NativeRetailRendererCore> core;
  std::shared_ptr<const NativeRetailSpecularResources> self;
 };
 NativeRetailSpecularResources(std::weak_ptr<NativeRetailGameSession>,std::weak_ptr<NativeRetailRendererCore>)noexcept;
 static std::shared_ptr<NativeRetailSpecularResources> create(
  const std::shared_ptr<NativeRetailGameSession>&,const std::shared_ptr<NativeRetailRendererCore>&,
  RetailSpecularResourceFailure&)noexcept;
 std::optional<Lease> admit(RetailSpecularResourceFailure&,bool own_transition=false,bool cleanup=false)const noexcept;
 // Called only by actual CoreFF source constructor under its retained lease.
 // Metadata is already in the actual Core before the first fallible birth.
 bool construct_engine(RetailSpecularResourceFailure&);
 // Main transfer propagates with all remaining actual identities retained.
 // Core must complete/retry this BEFORE retiring0408/0407/0406 dependencies.
 bool destroy_engine(RetailSpecularResourceFailure&);
 bool retire(RetailSpecularResourceFailure&);
 // Pure metadata retirement after completed live-Session close. This never
 // substitutes for pending resource callouts when Session is already gone.
 bool retire_closed_metadata()noexcept;
 bool drain(RetailSpecularResourceFailure&);
 std::weak_ptr<NativeRetailGameSession> session_;
 std::weak_ptr<NativeRetailRendererCore> core_;
 std::shared_ptr<NativeRetailRendererImages> images_;
 std::shared_ptr<NativeRetailRendererRasters> rasters_;
 std::shared_ptr<NativeRetailRendererTextures> textures_;
 std::shared_ptr<NativeRetailImageBytes> pixel_backing_,palette_backing_;
 std::optional<NativeRetailImageHandle> image_;
 std::array<std::optional<NativeRetailTextureHandle>,3> textures_owned_{};
 std::array<std::optional<NativeRetailRasterHandle>,3> orphan_rasters_{};
 bool active_{true},busy_{},cancelled_{},constructed_{},closing_{},counted_{};
 std::uint32_t source_live_count_{};
 RetailSpecularResourceFailure pending_failure_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
namespace renderer_required {
bool construct_specular_plugin_00ff(NativeRetailRendererCore&,RetailRendererCoreFailure&);
// Source cleanup can transfer Main or refuse a live native borrow. This is a
// checked Core teardown callback, never adapted to a void/noexcept success.
bool destroy_specular_plugin_00ff(NativeRetailRendererCore&,RetailRendererCoreFailure&);
}
}
