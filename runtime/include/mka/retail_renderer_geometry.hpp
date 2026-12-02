#pragma once
#include "mka/retail_renderer_core.hpp"
#include "mka/retail_skin_handles.hpp"
#include "mka/retail_skin_plugins.hpp"
#include "mka/retail_specular_state.hpp"
#include <cstdint>
#include <memory>
#include <optional>
#include <span>
#include <vector>

namespace mka::retail {

class NativeRetailRendererGeometry;
struct NativeRetailGeometryRecord;

enum class RetailRendererGeometryError {
    none,
    owner,
    wrong_thread,
    retired,
    foreign_owner,
    invalid_handle,
    retired_geometry,
    reentrant,
    allocator,
    allocation,
    ref_count_underflow,
    after_effect_unknown,
    native_exception,
    skin,
    specular
};

struct RetailRendererGeometryFailure {
    RetailRendererGeometryError kind{RetailRendererGeometryError::none};
    const char* operation{""};
    std::uint32_t source_code{0};
    RetailRendererAllocatorFailure allocator{};
    RetailSkinPluginFailure skin{};
};

// Generational typed handle: provides fail-closed lifecycle tracking and prevents
// dangling references during rollback/unwind without raw pointer retention.
class NativeRetailGeometryHandle final {
public:
    NativeRetailGeometryHandle() noexcept = default;
    bool empty() const noexcept { return !assigned_; }
    bool same_identity(const NativeRetailGeometryHandle& x) const noexcept {
        return assigned_ && x.assigned_ && !record_.owner_before(x.record_) && !x.record_.owner_before(record_);
    }

private:
    friend class NativeRetailRendererGeometry;
    NativeRetailGeometryHandle(
        std::weak_ptr<NativeRetailRendererGeometry> o,
        std::weak_ptr<NativeRetailGeometryRecord> r)
        : owner_(std::move(o)), record_(std::move(r)), assigned_(true) {}
    std::weak_ptr<NativeRetailRendererGeometry> owner_;
    std::weak_ptr<NativeRetailGeometryRecord> record_;
    bool assigned_{false};
};

// Native host description only. This is not a source object layout or the
// complete1CA7A0 producer: vertex/triangle/UV/material allocation remains required.
struct RetailRendererGeometryDescription {
    std::uint32_t flags{0};
    std::int32_t num_triangles{0};
    std::int32_t num_vertices{0};
};

struct RetailRendererGeometryObservation {
    std::uint32_t flags{0};
    std::int32_t num_triangles{0};
    std::int32_t num_vertices{0};
    std::size_t ref_count{1};
    bool destroying{false};
};

// Typed native Geometry description/refcount store used by component resources.
// Actual source0503 module callbacks establish its Core-owned lifetime. Original
//040B is a separate resource-entry service; no alias or full Geometry producer
// equivalence is implied by this store or its description-only creation API.
class NativeRetailRendererGeometry final
    : public std::enable_shared_from_this<NativeRetailRendererGeometry> {
public:
    ~NativeRetailRendererGeometry();
    NativeRetailRendererGeometry(const NativeRetailRendererGeometry&) = delete;
    NativeRetailRendererGeometry& operator=(const NativeRetailRendererGeometry&) = delete;
    NativeRetailRendererGeometry(NativeRetailRendererGeometry&&) = delete;
    NativeRetailRendererGeometry& operator=(NativeRetailRendererGeometry&&) = delete;

    static std::shared_ptr<NativeRetailRendererGeometry> create(
        NativeRetailRendererCore& core,
        RetailRendererGeometryFailure& f) noexcept;

    std::optional<NativeRetailGeometryHandle> create_geometry(
        RetailRendererGeometryFailure& f) noexcept;

    std::optional<NativeRetailGeometryHandle> create_geometry(
        RetailRendererGeometryDescription desc,
        RetailRendererGeometryFailure& f) noexcept;

    bool destroy_geometry(
        NativeRetailGeometryHandle handle,
        RetailRendererGeometryFailure& f) noexcept;

    std::optional<std::size_t> add_ref(
        NativeRetailGeometryHandle handle,
        RetailRendererGeometryFailure& f) noexcept;

    bool release(
        NativeRetailGeometryHandle handle,
        RetailRendererGeometryFailure& f) noexcept;

    std::optional<RetailRendererGeometryObservation> observe(
        NativeRetailGeometryHandle handle,
        RetailRendererGeometryFailure& f) const noexcept;

    // Installed source Skin state belongs to this actual Geometry lifetime.
    // Engaged-empty proves the plugin was absent when the base object was born.
    std::optional<NativeRetailSkinGeometryHandle> skin_state(NativeRetailGeometryHandle,RetailRendererGeometryFailure&) const noexcept;
    std::optional<std::size_t> read_skin(NativeRetailGeometryHandle,std::span<const std::byte>,bool compact_native,RetailRendererGeometryFailure&) noexcept;
    bool copy_skin(NativeRetailGeometryHandle destination,NativeRetailGeometryHandle source,RetailRendererGeometryFailure&) noexcept;

    // Installed 0x01FF Specular extension state belongs to Geometry lifetime
    // (2DFA80/2DFAB0/2DFB00). Engaged-null proves 0x01FF was absent at birth.
    std::optional<NativeRetailSpecularGeometryValues> specular_state(NativeRetailGeometryHandle, RetailRendererGeometryFailure&) const noexcept;
    bool set_specular_material_index(NativeRetailGeometryHandle, std::int32_t material_index, RetailRendererGeometryFailure&) noexcept;
    bool copy_specular(NativeRetailGeometryHandle destination, NativeRetailGeometryHandle source, RetailRendererGeometryFailure&) noexcept;

    std::size_t active_count() const noexcept;

    void retire() noexcept;

private:
    friend class NativeRetailRendererCore;
    NativeRetailRendererGeometry(
        std::weak_ptr<NativeRetailGameSession> session,
        std::shared_ptr<NativeRetailRendererAllocatorService> allocator);

    std::optional<std::shared_ptr<NativeRetailSkinResources>> skin_resources(RetailRendererGeometryFailure&)const noexcept;
    std::optional<bool> specular_registered(RetailRendererGeometryFailure&) const noexcept;
    bool access_owner(RetailRendererGeometryFailure& f) const noexcept;
    bool access(RetailRendererGeometryFailure& f) const noexcept;
    std::shared_ptr<NativeRetailGeometryRecord> validate(
        NativeRetailGeometryHandle handle,
        RetailRendererGeometryFailure& f) const noexcept;

    std::weak_ptr<NativeRetailGameSession> session_;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator_;
    std::vector<std::shared_ptr<NativeRetailGeometryRecord>> records_;
    const std::thread::id thread_{std::this_thread::get_id()};
    bool retired_{false};
    bool private_store_creation_{false};
};

} // namespace mka::retail
