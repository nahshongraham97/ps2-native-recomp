#pragma once
#include "mka/retail_renderer_core.hpp"
#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <optional>
#include <thread>
#include <utility>

namespace mka::retail {
class NativeRetailSkinResources;
namespace renderer_required {
bool construct_skin_plugin_0116(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_skin_plugin_0116(NativeRetailRendererCore&)noexcept;
}
enum class RetailSkinObjectKind { atomic, geometry };
enum class RetailSkinObjectLifecycle { atomic_binding, owned_geometry_binding };
enum class RetailSkinObjectCopy { shallow_atomic_binding, preserve_destination };
enum class RetailSkinStreamSize { zero, geometry_binding_required };

struct RetailSkinObjectPluginSpec {
    RetailSkinObjectKind object{};
    std::uint32_t id{},source_payload_bytes{};
    RetailSkinObjectLifecycle lifecycle{};
    RetailSkinObjectCopy copy{};
    RetailSkinStreamSize stream_size{};
    bool stream_read{},stream_write{},post_stream_always{},rights{};
    bool operator==(const RetailSkinObjectPluginSpec&)const=default;
};
struct RetailSkinPluginObservation {
    RetailRendererPluginSpec core_profile;
    std::array<RetailSkinObjectPluginSpec,2> object_profiles;
    std::size_t source_registration_operations{};
};
enum class RetailSkinPluginError { none,owner,wrong_thread,retired,unknown_object,engine_required,invalid_handle,foreign_owner,data,range,version,reentrant,allocator,allocation,native_exception };
struct RetailSkinPluginFailure { RetailSkinPluginError kind{};const char* operation{""};std::size_t offset{};RetailRendererAllocatorFailure allocator{}; };

// Immutable source registration data, owned by the actual Session Core.
// Source payload sizes describe serialized/extension data; no native byte
// block, offset calculation, callback address or GPU pipeline is stored here.
class NativeRetailSkinPlugins final {
public:
    NativeRetailSkinPlugins(const NativeRetailSkinPlugins&)=delete;
    NativeRetailSkinPlugins& operator=(const NativeRetailSkinPlugins&)=delete;
    std::optional<RetailSkinPluginObservation> observe(RetailSkinPluginFailure&)const noexcept;
    std::shared_ptr<NativeRetailSkinResources> resources(RetailSkinPluginFailure&)const noexcept;
private:
    friend class NativeRetailRendererCore;
    friend class NativeRetailSkinResources;
    friend bool renderer_required::construct_skin_plugin_0116(NativeRetailRendererCore&,RetailRendererCoreFailure&);
    friend void renderer_required::destroy_skin_plugin_0116(NativeRetailRendererCore&)noexcept;
    struct Lease {
        std::shared_ptr<NativeRetailGameSession> session;
        std::shared_ptr<NativeRetailRendererCore> core;
        std::shared_ptr<const NativeRetailSkinPlugins> self;
    };
    NativeRetailSkinPlugins(std::weak_ptr<NativeRetailGameSession> session,
        std::weak_ptr<NativeRetailRendererCore> core,
        std::shared_ptr<NativeRetailRendererAllocatorService> allocator)noexcept
        :session_(std::move(session)),core_(std::move(core)),allocator_(std::move(allocator)){}
    std::optional<Lease> admit(RetailSkinPluginFailure&)const noexcept;
    bool construct_engine(RetailSkinPluginFailure&)noexcept;
    void destroy_engine()noexcept;
    void retire()noexcept;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator_;
    std::shared_ptr<NativeRetailSkinResources> resources_;
    bool engine_transition_{},engine_cancelled_{};
    std::weak_ptr<NativeRetailGameSession> session_;
    std::weak_ptr<NativeRetailRendererCore> core_;
    std::atomic<bool> active_{true};
    const std::thread::id thread_{std::this_thread::get_id()};
};
namespace renderer_required {
bool construct_skin_plugin_0116(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_skin_plugin_0116(NativeRetailRendererCore&)noexcept;
}
} // namespace mka::retail
