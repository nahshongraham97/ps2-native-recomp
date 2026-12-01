#pragma once
#include "mka/retail_renderer_core.hpp"
#include <atomic>
#include <cstdint>
#include <memory>
#include <optional>
#include <thread>
#include <vector>

namespace mka::retail {
enum class RetailWorldObjectKind { camera,atomic,clump,light,geometry,world_leaf_sector,world,material };
enum class RetailWorldObjectLifecycle {
    none,camera_world,atomic_world,clump_world,light_world,clump_membership,
    geometry_cache,atomic_cache,sector_cache
};
enum class RetailWorldObjectStream { none,geometry_mesh,geometry_native,atomic_pipeline,material_pipeline };
struct RetailWorldObjectPluginSpec {
    RetailWorldObjectKind object{};
    std::uint32_t id{},source_payload_bytes{};
    RetailWorldObjectLifecycle lifecycle{};
    RetailWorldObjectStream stream{};
    bool post_stream_always{};
    bool operator==(const RetailWorldObjectPluginSpec&)const=default;
};
enum class RetailWorldPluginError { none,owner,wrong_thread,retired,allocation,native_exception,unknown_object,unbound_effect };
struct RetailWorldPluginFailure {RetailWorldPluginError kind{};const char* operation{""};};
struct RetailWorldPluginObservation {
    std::vector<RetailRendererPluginSpec> core_profiles;
    std::vector<RetailWorldObjectPluginSpec> object_profiles;
    std::size_t source_registration_operations{},source_no_effect_stream_setters{};
};
// Native immutable definitions installed by the real startup registration.
// Payload sizes describe original data; they never size a native byte block or
// compute an extension offset. No guest callback addresses are retained.
class NativeRetailWorldPlugins final {
public:
    NativeRetailWorldPlugins(const NativeRetailWorldPlugins&)=delete;
    NativeRetailWorldPlugins& operator=(const NativeRetailWorldPlugins&)=delete;
    std::optional<RetailWorldPluginObservation> observe(RetailWorldPluginFailure&)const noexcept;
    // Registered-extension dependency checks only: true never creates/admitsthe
    // wholeobject, allocator, Frame/Clump/World ownership or unrelatedplugins.
    bool require_birth(RetailWorldObjectKind,RetailWorldPluginFailure&)const noexcept;
    bool require_copy(RetailWorldObjectKind,RetailWorldPluginFailure&)const noexcept;
    // Selected-chunk preflight; not a substitute for classpost-streamcompletion.
    bool require_stream(RetailWorldObjectKind,std::uint32_t,RetailWorldPluginFailure&)const noexcept;
    bool require_post_stream(RetailWorldObjectKind,RetailWorldPluginFailure&)const noexcept;
private:
    friend class NativeRetailRendererCore;
    NativeRetailWorldPlugins(std::weak_ptr<NativeRetailGameSession> session,
        std::weak_ptr<NativeRetailRendererCore> core)noexcept:session_(std::move(session)),core_(std::move(core)){}
    std::shared_ptr<NativeRetailGameSession> admit(RetailWorldPluginFailure&)const noexcept;
    void retire()noexcept{active_.store(false,std::memory_order_release);}
    std::weak_ptr<NativeRetailGameSession> session_;
    std::weak_ptr<NativeRetailRendererCore> core_;
    std::vector<RetailWorldObjectPluginSpec> objects_;
    std::atomic<bool> active_{true};
    const std::thread::id thread_{std::this_thread::get_id()};
};
namespace renderer_required {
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
}
} // namespace mka::retail
