#pragma once
#include "mka/retail_renderer_core.hpp"
#include "mka/retail_renderer_rasters.hpp"
#include "mka/retail_renderer_textures.hpp"
#include "mka/retail_display_service.hpp"
#include "mka/movie_gpu_completion.hpp"
#include <cstddef>
#include <memory>
#include <optional>
#include <vector>

namespace mka::retail {
class NativeRetailGameSession;
struct NativeRetailGpuTexturesState;
enum class RetailGpuTexturesError {
 none,owner,foreign_owner,wrong_thread,reentrant,allocation,context,operation,unbound,native_exception
};
struct RetailGpuTexturesFailure {
 RetailGpuTexturesError kind{RetailGpuTexturesError::none};const char* operation{""};
 RetailRendererCoreFailure core;
};
struct RetailGpuTextureEntry {
 NativeRetailTextureHandle texture;
 std::uint32_t gl_texture_id{};
 bool ready{};
 NativeRetailRasterHandle raster;
 std::vector<std::byte> source_bytes;
 std::int32_t width{},height{};
 RetailRendererTextureFilter filter{RetailRendererTextureFilter::none};
 RetailRendererTextureAddress address_u{RetailRendererTextureAddress::wrap},address_v{RetailRendererTextureAddress::wrap};
};
// Native platform upload/ownership service. The source Texture/Raster identities
// must be from this actual Session/Core0407/0408. There is no World0507,
// EngineOpen, render-pipeline, guest resource or arbitrary GL-name admission.
class NativeRetailGpuTextures final:public std::enable_shared_from_this<NativeRetailGpuTextures> {
public:
 ~NativeRetailGpuTextures();
 NativeRetailGpuTextures(const NativeRetailGpuTextures&)=delete;
 NativeRetailGpuTextures& operator=(const NativeRetailGpuTextures&)=delete;
 static std::shared_ptr<NativeRetailGpuTextures> create(
     std::shared_ptr<NativeRetailGameSession>,std::shared_ptr<NativeRetailRendererCore>,
     std::shared_ptr<NativeProductionDisplayService>,
     std::shared_ptr<video::NativeMovieGpuRetirementOwner>,RetailGpuTexturesFailure&)noexcept;
 // Actual native GL texture name, for native material binding/sampling. Cache
 // ownership remains here; callers may not delete or adopt the returned name.
 std::optional<std::uint32_t> resolve(const NativeRetailTextureHandle&,RetailGpuTexturesFailure&)noexcept;
 std::shared_ptr<NativeProductionDisplayService> display(RetailGpuTexturesFailure&)const noexcept;
 const std::vector<RetailGpuTextureEntry>& cache()const noexcept;
 // Revokes new uploads immediately. Wrong-context/pending cleanup retains all
 // names and the host retirement receipt; retry on the original current context.
 bool close(RetailGpuTexturesFailure&)noexcept;
private:
 NativeRetailGpuTextures(std::weak_ptr<NativeRetailGameSession>,std::weak_ptr<NativeRetailRendererCore>,
     std::shared_ptr<NativeRetailRendererRasters>,std::shared_ptr<NativeRetailRendererTextures>)noexcept;
 struct Lease;
 std::optional<Lease> admit(RetailGpuTexturesFailure&)const noexcept;
 std::weak_ptr<NativeRetailGameSession> session_;
 std::weak_ptr<NativeRetailRendererCore> core_;
 std::shared_ptr<NativeRetailRendererRasters> rasters_;
 std::shared_ptr<NativeRetailRendererTextures> textures_;
 std::shared_ptr<NativeRetailGpuTexturesState> state_;
 video::MovieGpuRetirementRegistration registration_;
};
}
