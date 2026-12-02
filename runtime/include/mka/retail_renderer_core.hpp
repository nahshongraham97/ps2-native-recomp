#pragma once
#include "mka/retail_renderer_allocator.hpp"
#include "mka/content_volume.hpp"
#include <atomic>
#include <cstdint>
#include <memory>
#include <optional>
#include <span>
#include <thread>
#include <utility>
#include <vector>
namespace mka::graphics { class NativeGlTextureUpload; }
namespace mka::retail {
class NativeRetailGameSession;
class NativeRetailRendererCore;
class NativeRetailRendererErrorDomain;
class NativeRetailRendererTransforms;
class NativeRetailRendererMatrixDomain;
class NativeRetailRendererFrames;
class NativeRetailRendererStreams;
class NativeRetailRendererCameraModule;
class NativeRetailRendererImages;
struct RetailRendererImageExtension;
class NativeRetailRendererRasters;
struct RetailRendererRasterExtension;
class NativeRetailRendererTextures;
class NativeRetailRendererTextureDictionaries;
class NativeRetailRendererWorldModule;
class NativeRetailRendererMaterials;
class NativeRetailRendererGeometry;
class NativeRetailRenderDefinitions;
class NativeRetailWorldPlugins;
class NativeRetailSkinPlugins;
class NativeAnimationTypeRegistry;
class NativeRetailHAnimFrames;
class NativeRetailWorldObjectServices;
class NativeRetailSsfObjects;
class NativeRetailSpecularResources;
enum class RetailRendererCoreError {none,owner,wrong_thread,allocation,native_exception,allocator,content,unbound_factory,registration_closed,reentrant,construction,after_effect_unknown,pending_cleanup};
struct RetailRendererCoreFailure {
 RetailRendererCoreError kind{RetailRendererCoreError::none};const char* operation{""};
 RetailRendererAllocatorFailure allocator;content::ContentVolumeFailure content,cleanup_content;
 std::uint32_t cleanup_plugin_id{};const char* cleanup_operation{""};
};
struct RetailRendererErrorRecord {std::uint32_t plugin{},code{};bool operator==(const RetailRendererErrorRecord&)const=default;};
struct RetailRendererPluginSpec {std::uint32_t id{},source_payload_bytes{};bool operator==(const RetailRendererPluginSpec&)const=default;};
// Selected Xbox2C84D0 registers metadata only. The source's24-byte device
// extension and registry offset are NOT a native object layout or GPU owner.
struct RetailRendererRasterExtensionSpec {
 std::uint32_t id{};
 bool construct_callback{},destroy_callback{},copy_callback{};
 bool operator==(const RetailRendererRasterExtensionSpec&)const=default;
};
class NativeRetailRendererRasterExtensionRegistration final {
public:
 NativeRetailRendererRasterExtensionRegistration(const NativeRetailRendererRasterExtensionRegistration&)=delete;
 NativeRetailRendererRasterExtensionRegistration& operator=(const NativeRetailRendererRasterExtensionRegistration&)=delete;
 std::optional<RetailRendererRasterExtensionSpec> observe(RetailRendererCoreFailure&)const noexcept;
private:
 friend class NativeRetailRendererCore;
 explicit NativeRetailRendererRasterExtensionRegistration(std::weak_ptr<NativeRetailGameSession> session):session_(std::move(session)){}
 std::weak_ptr<NativeRetailGameSession> session_;
 std::atomic<bool> active_{true};
 const std::thread::id thread_{std::this_thread::get_id()};
};
// Native code references, never source addresses or a numeric dispatch table.
// Constructors own typed native data in the actual Core; no guest extensions.
struct RetailRendererPluginCallbacks {
 bool(*construct)(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 void(*destroy)(NativeRetailRendererCore&) noexcept;
 // Checked native teardown is a retained, resumable resource operation.
 // Exactly one destroy form is registered; legacy two-field rows are unchanged.
 bool(*destroy_checked)(NativeRetailRendererCore&,RetailRendererCoreFailure&){nullptr};
};
namespace renderer_required {
bool construct_specular_plugin_00ff(NativeRetailRendererCore&,RetailRendererCoreFailure&);
bool destroy_specular_plugin_00ff(NativeRetailRendererCore&,RetailRendererCoreFailure&);
bool construct_animation_plugin_01b7(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_animation_plugin_01b7(NativeRetailRendererCore&)noexcept;
bool construct_hanim_plugin_011e(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_hanim_plugin_011e(NativeRetailRendererCore&)noexcept;
bool construct_skin_plugin_0116(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_skin_plugin_0116(NativeRetailRendererCore&)noexcept;

bool construct_world_plugin_0501(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world_plugin_0501(NativeRetailRendererCore&)noexcept;
bool construct_world_plugin_0502(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world_plugin_0502(NativeRetailRendererCore&)noexcept;
bool construct_world_plugin_0503(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world_plugin_0503(NativeRetailRendererCore&)noexcept;
bool construct_world_plugin_0504(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world_plugin_0504(NativeRetailRendererCore&)noexcept;
bool construct_world_plugin_0505(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world_plugin_0505(NativeRetailRendererCore&)noexcept;
bool construct_world_plugin_050a(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world_plugin_050a(NativeRetailRendererCore&)noexcept;
bool construct_world_plugin_0507(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world_plugin_0507(NativeRetailRendererCore&)noexcept;
bool construct_world_plugin_050b(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world_plugin_050b(NativeRetailRendererCore&)noexcept;
bool construct_world_plugin_0509(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world_plugin_0509(NativeRetailRendererCore&)noexcept;

bool construct_core_plugin_0401(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0401(NativeRetailRendererCore&)noexcept;
bool construct_core_plugin_0402(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0402(NativeRetailRendererCore&)noexcept;
bool construct_core_plugin_0403(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0403(NativeRetailRendererCore&)noexcept;
bool construct_core_plugin_0404(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0404(NativeRetailRendererCore&)noexcept;
bool construct_core_plugin_0405(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0405(NativeRetailRendererCore&)noexcept;
bool construct_core_plugin_0406(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0406(NativeRetailRendererCore&)noexcept;
bool construct_core_plugin_0407(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0407(NativeRetailRendererCore&)noexcept;
bool destroy_core_plugin_0407_checked(NativeRetailRendererCore&,RetailRendererCoreFailure&);
bool construct_core_plugin_0408(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0408(NativeRetailRendererCore&)noexcept;
bool destroy_core_plugin_0408_checked(NativeRetailRendererCore&,RetailRendererCoreFailure&);
bool construct_core_plugin_0409(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0409(NativeRetailRendererCore&)noexcept;
bool construct_core_plugin_0412(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0412(NativeRetailRendererCore&)noexcept;
bool construct_core_plugin_040a(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_040a(NativeRetailRendererCore&)noexcept;
bool construct_core_plugin_040b(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_040b(NativeRetailRendererCore&)noexcept;
bool construct_core_plugin_040d(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_040d(NativeRetailRendererCore&)noexcept;
std::optional<bool> register_object_extensions_1b72b0(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void discard_object_extensions_after_core_init(NativeRetailRendererCore&)noexcept;
}
class NativeRetailRendererPluginRegistration final {
public:
 RetailRendererPluginSpec spec()const noexcept{return spec_;}
private:
 friend class NativeRetailRendererCore;
 NativeRetailRendererPluginRegistration(RetailRendererPluginSpec s,RetailRendererPluginCallbacks c):spec_(s),callbacks_(c){}
 const RetailRendererPluginSpec spec_;const RetailRendererPluginCallbacks callbacks_;
};
class NativeRetailRendererErrorDomain final {
public:
 ~NativeRetailRendererErrorDomain();
 NativeRetailRendererErrorDomain(const NativeRetailRendererErrorDomain&)=delete;
 NativeRetailRendererErrorDomain& operator=(const NativeRetailRendererErrorDomain&)=delete;
 bool store(RetailRendererErrorRecord,RetailRendererCoreFailure&) noexcept;
 std::optional<RetailRendererErrorRecord> take(RetailRendererCoreFailure&) noexcept;
private:
 friend class NativeRetailRendererCore;
 struct State;
 explicit NativeRetailRendererErrorDomain(std::shared_ptr<State> s):state_(std::move(s)){}
 std::shared_ptr<State> state_;
 bool counted_{};
};
namespace renderer_diagnostic {
bool construct_texture_dictionaries(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_texture_dictionaries(NativeRetailRendererCore&)noexcept;
bool construct_materials(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_materials(NativeRetailRendererCore&)noexcept;
bool construct_geometry(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_geometry(NativeRetailRendererCore&)noexcept;
bool construct_world(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world(NativeRetailRendererCore&)noexcept;
}
class NativeRetailRendererCore final {
 enum class ConstructionProfile { unselected,retail,diagnostic };
 struct ConstructionOverride {std::uint32_t id;RetailRendererPluginCallbacks callbacks;};
 struct ConstructedPlugin {
  std::shared_ptr<NativeRetailRendererPluginRegistration> definition;
  RetailRendererPluginCallbacks effective_callbacks;
 };
 class DiagnosticServiceLease {
 public:
  DiagnosticServiceLease(DiagnosticServiceLease&&)noexcept;
  DiagnosticServiceLease(const DiagnosticServiceLease&)=delete;
  DiagnosticServiceLease& operator=(const DiagnosticServiceLease&)=delete;
  ~DiagnosticServiceLease();
 private:
  friend class NativeRetailRendererCore;
  DiagnosticServiceLease(NativeRetailRendererCore* core,std::shared_ptr<NativeRetailGameSession> session)noexcept
   :core_(core),session_(std::move(session)){}
  NativeRetailRendererCore* core_;
  std::shared_ptr<NativeRetailGameSession> session_;
 };
 class SourceWorldServiceLease {
 public:
  SourceWorldServiceLease(SourceWorldServiceLease&&)noexcept;
  SourceWorldServiceLease(const SourceWorldServiceLease&)=delete;
  SourceWorldServiceLease& operator=(const SourceWorldServiceLease&)=delete;
  ~SourceWorldServiceLease();
 private:
  friend class NativeRetailRendererCore;
  SourceWorldServiceLease(NativeRetailRendererCore* core,std::shared_ptr<NativeRetailGameSession> session)noexcept
   :core_(core),session_(std::move(session)){}
  NativeRetailRendererCore* core_;
  std::shared_ptr<NativeRetailGameSession> session_;
 };
 class SourceSkinServiceLease {
 public:
  SourceSkinServiceLease(SourceSkinServiceLease&&)noexcept;
  SourceSkinServiceLease(const SourceSkinServiceLease&)=delete;
  SourceSkinServiceLease& operator=(const SourceSkinServiceLease&)=delete;
  ~SourceSkinServiceLease();
 private:
  friend class NativeRetailRendererCore;
  SourceSkinServiceLease(NativeRetailRendererCore* core,std::shared_ptr<NativeRetailGameSession> session,
      std::shared_ptr<NativeRetailRendererCore> retained)noexcept
   :core_(core),session_(std::move(session)),retained_(std::move(retained)){}
  NativeRetailRendererCore* core_;
  std::shared_ptr<NativeRetailGameSession> session_;
  std::shared_ptr<NativeRetailRendererCore> retained_;
 };

 class SourceAnimationServiceLease {
 public:
  SourceAnimationServiceLease(SourceAnimationServiceLease&&)noexcept;
  SourceAnimationServiceLease(const SourceAnimationServiceLease&)=delete;
  SourceAnimationServiceLease& operator=(const SourceAnimationServiceLease&)=delete;
  ~SourceAnimationServiceLease();
 private:
  friend class NativeRetailRendererCore;
  SourceAnimationServiceLease(NativeRetailRendererCore* core,std::shared_ptr<NativeRetailGameSession> session,
      std::shared_ptr<NativeRetailRendererCore> retained)noexcept
   :core_(core),session_(std::move(session)),retained_(std::move(retained)){}
  NativeRetailRendererCore* core_;
  std::shared_ptr<NativeRetailGameSession> session_;
  std::shared_ptr<NativeRetailRendererCore> retained_;
 };
public:
 bool same_session(const std::shared_ptr<NativeRetailGameSession>& session) const noexcept {
  return session && session_.lock()==session;
 }
 bool native_plugins_constructed() const noexcept {
  return construction_profile_==ConstructionProfile::retail && initialized_ && !entries_.empty() && constructed_.size()==entries_.size() && !after_effect_unknown_;
 }
 // Explicit authored component services; never a retail EngineStart result.
 bool diagnostic_services_constructed()const noexcept {
  return construction_profile_==ConstructionProfile::diagnostic && initialized_ && !entries_.empty() && constructed_.size()==entries_.size() && !after_effect_unknown_;
 }
 ~NativeRetailRendererCore();
 NativeRetailRendererCore(const NativeRetailRendererCore&)=delete;
 NativeRetailRendererCore& operator=(const NativeRetailRendererCore&)=delete;
 NativeRetailRendererCore(NativeRetailRendererCore&&)=delete;
 NativeRetailRendererCore& operator=(NativeRetailRendererCore&&)=delete;
 // Persistent actual Session owner; weak Session identity prevents a cycle.
 static std::shared_ptr<NativeRetailRendererCore> for_session(
  std::shared_ptr<NativeRetailGameSession>,std::shared_ptr<NativeRetailRendererAllocatorService>,
  const content::NativeContentVolume&,RetailRendererCoreFailure&) noexcept;
 std::optional<std::shared_ptr<const NativeRetailRendererPluginRegistration>> register_factory(
  RetailRendererPluginSpec,RetailRendererPluginCallbacks,RetailRendererCoreFailure&) noexcept;
 // Complete source1A6DD0 core-init phase only; no platformopen/start/GPU success.
 std::optional<bool> initialize_core(RetailRendererCoreFailure&);
 std::optional<std::vector<RetailRendererPluginSpec>> registered(RetailRendererCoreFailure&)const noexcept;
 bool initialize_world_plugins(RetailRendererCoreFailure&)noexcept;
 bool initialize_skin_plugins(RetailRendererCoreFailure&)noexcept;
 bool initialize_animation_types(RetailRendererCoreFailure&)noexcept;
 bool initialize_hanim_plugins(RetailRendererCoreFailure&)noexcept;
 bool initialize_specular_plugins(RetailRendererCoreFailure&)noexcept;
 std::optional<bool> specular_geometry_registered(RetailRendererCoreFailure&)const noexcept;
 std::optional<bool> specular_material_registered(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeAnimationTypeRegistry> animation_types(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailHAnimFrames> hanim_frames(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailSkinPlugins> skin_plugins(RetailRendererCoreFailure&)const noexcept;
 // Engaged-null proves registry absence under actual live Core admission.
 std::optional<std::shared_ptr<NativeRetailSkinPlugins>> skin_plugins_if_registered(RetailRendererCoreFailure&)const noexcept;

 std::shared_ptr<NativeRetailWorldPlugins> world_plugins(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::shared_ptr<NativeRetailWorldPlugins>> world_plugins_if_registered(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailWorldObjectServices> world_object_services(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::shared_ptr<NativeRetailWorldObjectServices>> world_object_services_if_registered(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailSsfObjects> ssf_objects(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::shared_ptr<NativeRetailSsfObjects>> ssf_objects_if_registered(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::size_t> module_0501_count(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::size_t> module_0503_count(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::size_t> module_050a_count(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::size_t> module_050b_count(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererErrorDomain> construct_error_domain(RetailRendererCoreFailure&) noexcept;
 std::optional<std::uint32_t> error_domain_count(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererMatrixDomain> matrix_domain(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> matrix_domain_count(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_040d_count(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_0401_count(RetailRendererCoreFailure&)const noexcept;
  std::shared_ptr<NativeRetailRendererTransforms> transforms(RetailRendererCoreFailure&)const noexcept;
  std::shared_ptr<const NativeRetailRendererRasterExtensionRegistration> raster_extension(
      RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererFrames> frames(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_0403_count(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererStreams> streams(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_0404_count(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererCameraModule> camera_module(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_0405_count(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererImages> images(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_0406_count(RetailRendererCoreFailure&)const noexcept;
 bool register_image_extension(std::shared_ptr<const RetailRendererImageExtension>,RetailRendererCoreFailure&)noexcept;
 std::shared_ptr<NativeRetailRendererRasters> rasters(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_0407_count(RetailRendererCoreFailure&)const noexcept;
 bool register_raster_extension(std::shared_ptr<const RetailRendererRasterExtension>,RetailRendererCoreFailure&)noexcept;
 std::shared_ptr<NativeRetailRendererTextures> textures(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_0408_count(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererTextureDictionaries> texture_dictionaries(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_0409_count(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererWorldModule> world_module(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_0412_count(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererMaterials> materials(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_040a_count(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailRendererGeometry> geometry(RetailRendererCoreFailure&)const noexcept;
 std::optional<std::uint32_t> module_040b_count(RetailRendererCoreFailure&)const noexcept;
 bool attach_gpu_device(std::shared_ptr<graphics::NativeGlTextureUpload>,RetailRendererCoreFailure&)noexcept;
 //1A3480 forward construction/reverse prior-success unwind. Explicitly later
 // than CoreInit; production EngineOpen/Start producers remain required.
 bool construct_registered(RetailRendererCoreFailure&);
 // Diagnostic scene/data tests only. This cannot follow a retail construction
 // attempt or a real game-definition registration on the same Core.
 bool construct_diagnostic_services(RetailRendererCoreFailure&);
 // Actual30E5B0 pending definitions belong to this Session's actual Core.
 std::shared_ptr<NativeRetailRenderDefinitions> initialize_game_render_definitions(RetailRendererCoreFailure&)noexcept;
 std::shared_ptr<NativeRetailRenderDefinitions> game_render_definitions(RetailRendererCoreFailure&)const noexcept;
 std::shared_ptr<NativeRetailSpecularResources> specular_resources(RetailRendererCoreFailure&)const noexcept;
 bool destroy_constructed(RetailRendererCoreFailure&);
 std::optional<content::NativeContentFile> open_resource(std::string_view,RetailRendererCoreFailure&)const;
 memory::NativeHeapIdentity allocator_identity()const noexcept{return allocator_->owner_identity();}
private:
 NativeRetailRendererCore(std::weak_ptr<NativeRetailGameSession>,std::shared_ptr<NativeRetailRendererAllocatorService>,content::NativeContentVolume&&);
 bool access(RetailRendererCoreFailure&,bool allow_pending_cleanup=false)const noexcept;
 bool construct_with_profile(ConstructionProfile,std::span<const ConstructionOverride>,RetailRendererCoreFailure&);
 bool close_constructed_back(RetailRendererCoreFailure&);
 bool construct_specular_resources(RetailRendererCoreFailure&);
 bool close_specular_resources(RetailRendererCoreFailure&);
 friend class NativeRetailSpecularResources;
 friend bool renderer_required::construct_specular_plugin_00ff(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend bool renderer_required::destroy_specular_plugin_00ff(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 std::optional<DiagnosticServiceLease> begin_diagnostic_service(std::uint32_t,RetailRendererCoreFailure&)noexcept;
 bool activate_game_render_definitions(RetailRendererCoreFailure&);
 void retire_game_render_definitions()noexcept;
 void store_error(RetailRendererErrorRecord)noexcept;
 bool register_core_plugins(RetailRendererCoreFailure&)noexcept;
 void discard_object_extensions()noexcept;
 bool construct_transforms(RetailRendererCoreFailure&)noexcept;
  void destroy_transforms()noexcept;
  std::optional<bool> register_native_raster_extension(RetailRendererCoreFailure&)noexcept;
  void discard_native_raster_extension()noexcept;
 std::weak_ptr<NativeRetailGameSession> session_;
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator_;
 content::NativeContentVolume content_;
 std::shared_ptr<NativeRetailRendererErrorDomain::State> errors_;
 std::shared_ptr<NativeRetailRendererErrorDomain> error_domain_;
 std::shared_ptr<NativeRetailRendererTransforms> transforms_;
 std::vector<std::shared_ptr<NativeRetailRendererPluginRegistration>> entries_;
 std::vector<ConstructedPlugin> constructed_;
 std::shared_ptr<NativeRetailSpecularResources> specular_resources_;
 bool specular_registered_{};
 bool specular_factory_active_{},checked_cleanup_pending_{},in_destructor_{};
 std::uint32_t checked_cleanup_plugin_{};
 const char* checked_cleanup_operation_{""};
 ConstructionProfile construction_profile_{ConstructionProfile::unselected};
 std::uint32_t active_constructor_id_{};
 bool diagnostic_factory_active_{};
 std::shared_ptr<NativeRetailRenderDefinitions> game_render_definitions_;
  std::shared_ptr<NativeRetailRendererMatrixDomain> matrix_domain_;
  std::shared_ptr<NativeRetailRendererRasterExtensionRegistration> raster_extension_;
 std::shared_ptr<NativeRetailRendererFrames> frames_;
 std::atomic<std::uint32_t> module_0403_count_{};
 std::shared_ptr<NativeRetailRendererStreams> streams_;
 std::atomic<std::uint32_t> module_0404_count_{};
 std::shared_ptr<NativeRetailRendererCameraModule> camera_module_;
 std::atomic<std::uint32_t> module_0405_count_{};
 std::shared_ptr<NativeRetailRendererImages> images_;
 std::vector<std::shared_ptr<const RetailRendererImageExtension>> image_extensions_;
 std::shared_ptr<NativeRetailRendererRasters> rasters_;
 std::vector<std::shared_ptr<const RetailRendererRasterExtension>> raster_extensions_;
 std::atomic<std::uint32_t> module_0407_count_{};
 std::shared_ptr<NativeRetailRendererTextures> textures_;
 bool construct_texture_context_0408(RetailRendererCoreFailure&);
 bool close_texture_context_0408(RetailRendererCoreFailure&);
 bool texture_factory_active_{};
 std::atomic<std::uint32_t> module_0408_count_{};
 std::shared_ptr<NativeRetailRendererTextureDictionaries> texture_dictionaries_;
 std::atomic<std::uint32_t> module_0409_count_{};
 std::shared_ptr<NativeRetailRendererWorldModule> world_module_;
 std::atomic<std::uint32_t> module_0412_count_{};
 std::shared_ptr<NativeRetailRendererMaterials> materials_;
 std::atomic<std::uint32_t> module_040a_count_{};
 std::shared_ptr<NativeRetailRendererGeometry> geometry_;
 std::atomic<std::uint32_t> module_040b_count_{};
 content::ContentVolumeFailure cleanup_content_failure_;
 std::atomic<std::uint32_t> matrix_domain_count_{};
 std::atomic<std::uint32_t> module_040d_count_{};
 std::atomic<std::uint32_t> module_0401_count_{};
 bool object_extensions_prepared_{},initialized_{},initializing_{},busy_{},sealed_{},after_effect_unknown_{};
 const std::thread::id thread_{std::this_thread::get_id()};
 friend bool renderer_required::construct_core_plugin_0402(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0402(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_core_plugin_040d(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend bool renderer_required::construct_core_plugin_0401(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0401(NativeRetailRendererCore&)noexcept;
 friend void renderer_required::destroy_core_plugin_040d(NativeRetailRendererCore&)noexcept;
 friend bool construct_native_renderer_error(NativeRetailRendererCore&,RetailRendererCoreFailure&);
  friend void destroy_native_renderer_error(NativeRetailRendererCore&)noexcept;
  friend std::optional<bool> renderer_required::register_object_extensions_1b72b0(NativeRetailRendererCore&,RetailRendererCoreFailure&);
  friend void renderer_required::discard_object_extensions_after_core_init(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_core_plugin_0403(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0403(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_core_plugin_0404(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0404(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_core_plugin_0405(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0405(NativeRetailRendererCore&)noexcept;

 friend class NativeRetailRenderDefinitions;
 friend class NativeRetailWorldPlugins;
 std::optional<SourceWorldServiceLease> begin_world_service(std::uint32_t,RetailRendererCoreFailure&)noexcept;
 std::shared_ptr<NativeRetailWorldPlugins> world_plugins_;
 std::shared_ptr<NativeRetailWorldObjectServices> world_object_services_;
 bool construct_world_object_services(RetailRendererCoreFailure&);
 void retire_world_object_services()noexcept;
 friend class NativeRetailSsfObjects;
 std::shared_ptr<NativeRetailSsfObjects> ssf_objects_;
 bool ssf_cleanup_pending_{};
 const char* ssf_cleanup_operation_{""};
 bool construct_ssf_objects(RetailRendererCoreFailure&);
 bool finish_ssf_object_cleanup(RetailRendererCoreFailure&)noexcept;
 void retire_ssf_objects()noexcept;
 std::shared_ptr<NativeRetailSkinPlugins> skin_plugins_;
 std::shared_ptr<NativeAnimationTypeRegistry> animation_types_;
 std::shared_ptr<NativeRetailHAnimFrames> hanim_frames_;
 bool animation_types_registered_{},hanim_registered_{},animation_factory_active_{};
 bool register_animation_service(std::uint32_t,RetailRendererPluginCallbacks,bool&,RetailRendererCoreFailure&)noexcept;
 std::optional<SourceAnimationServiceLease> begin_animation_service(std::uint32_t,RetailRendererCoreFailure&)noexcept;
 bool construct_animation_types(RetailRendererCoreFailure&);
 bool construct_hanim_frames(RetailRendererCoreFailure&);
 void retire_animation_types()noexcept;
 void retire_hanim_frames()noexcept;
 friend bool renderer_required::construct_animation_plugin_01b7(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_animation_plugin_01b7(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_hanim_plugin_011e(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_hanim_plugin_011e(NativeRetailRendererCore&)noexcept;
 bool skin_factory_active_{};
 std::optional<SourceSkinServiceLease> begin_skin_service(std::uint32_t,RetailRendererCoreFailure&)noexcept;
 friend class NativeRetailSkinPlugins;
 friend bool renderer_required::construct_skin_plugin_0116(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_skin_plugin_0116(NativeRetailRendererCore&)noexcept;

 bool world_factory_active_{};
 std::atomic<std::size_t> module_0501_count_{},module_0503_count_{},module_050a_count_{},module_050b_count_{};
 friend bool renderer_required::construct_world_plugin_0501(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_world_plugin_0501(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_world_plugin_0502(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_world_plugin_0502(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_world_plugin_0503(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_world_plugin_0503(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_world_plugin_0504(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_world_plugin_0504(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_world_plugin_0505(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_world_plugin_0505(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_world_plugin_050a(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_world_plugin_050a(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_world_plugin_0507(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_world_plugin_0507(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_world_plugin_050b(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_world_plugin_050b(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::construct_world_plugin_0509(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_world_plugin_0509(NativeRetailRendererCore&)noexcept;
 friend bool renderer_diagnostic::construct_texture_dictionaries(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_diagnostic::destroy_texture_dictionaries(NativeRetailRendererCore&)noexcept;
 friend bool renderer_diagnostic::construct_materials(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_diagnostic::destroy_materials(NativeRetailRendererCore&)noexcept;
 friend bool renderer_diagnostic::construct_geometry(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_diagnostic::destroy_geometry(NativeRetailRendererCore&)noexcept;
 friend bool renderer_diagnostic::construct_world(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_diagnostic::destroy_world(NativeRetailRendererCore&)noexcept;
 friend class NativeRetailRendererImages;
 friend bool renderer_required::construct_core_plugin_0406(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0406(NativeRetailRendererCore&)noexcept;
 friend class NativeRetailRendererRasters;
 friend bool renderer_required::construct_core_plugin_0407(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0407(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::destroy_core_plugin_0407_checked(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend class NativeRetailRendererTextures;
 friend class NativeRetailRendererTextureDictionaries;
 friend bool renderer_required::construct_core_plugin_0408(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0408(NativeRetailRendererCore&)noexcept;
 friend bool renderer_required::destroy_core_plugin_0408_checked(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend bool renderer_required::construct_core_plugin_0409(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0409(NativeRetailRendererCore&)noexcept;
 friend class NativeRetailRendererWorldModule;
 friend bool renderer_required::construct_core_plugin_0412(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_0412(NativeRetailRendererCore&)noexcept;
 friend class NativeRetailRendererMaterials;
 friend bool renderer_required::construct_core_plugin_040a(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_040a(NativeRetailRendererCore&)noexcept;
 friend class NativeRetailRendererGeometry;
 friend bool renderer_required::construct_core_plugin_040b(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_core_plugin_040b(NativeRetailRendererCore&)noexcept;
};
bool construct_native_renderer_error(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_native_renderer_error(NativeRetailRendererCore&)noexcept;
namespace renderer_required {
bool construct_core_plugin_0401(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0401(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_040d(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_040d(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_0402(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0402(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_0403(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0403(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_0404(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0404(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_0405(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0405(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_0406(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0406(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_0407(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0407(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_0408(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0408(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_0409(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0409(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_0412(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_0412(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_040a(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_040a(NativeRetailRendererCore&) noexcept;
bool construct_core_plugin_040b(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_core_plugin_040b(NativeRetailRendererCore&) noexcept;
// Historical native integration name; selected Xbox2C84D0 now registers the
// real native raster-extension definition. PS2 device/stream layouts are not
// adopted. No raster construction, device open/start or GPU effect is implied.
std::optional<bool> register_object_extensions_1b72b0(NativeRetailRendererCore&,RetailRendererCoreFailure&);
// Retire actual typed metadata on partial CoreInit failure or Core retirement.
void discard_object_extensions_after_core_init(NativeRetailRendererCore&)noexcept;
}
}
