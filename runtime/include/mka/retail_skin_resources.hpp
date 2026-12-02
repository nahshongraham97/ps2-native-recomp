#pragma once
#include "mka/retail_skin_plugins.hpp"
#include "mka/retail_skin_handles.hpp"
#include "mka/retail_renderer_geometry.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <optional>
#include <span>
#include <vector>

namespace mka::retail {
struct RetailSkinVertexInput {
    std::array<std::size_t,4> bones{};
    std::array<float,4> weights{};
};
struct RetailSkinInfluence {
    std::size_t bone{};
    float weight{};
    bool present{};
};
struct RetailSkinPreparedVertex {std::array<RetailSkinInfluence,4> influences;};
struct RetailSkinSplitData {
    std::uint32_t bone_limit{};
    std::vector<std::uint8_t> bone_remap;
    // Source stream entries are two bytes each. No unproved field meaning is
    // assigned to the pair; storing asset data is not a runtime object layout.
    std::vector<std::array<std::uint8_t,2>> mesh_entries,run_entries;
};
struct RetailSkinBindingDescription {
    bool native_geometry{};
    std::size_t vertex_count{},maximum_weights{};
    std::vector<std::size_t> used_bones;
    std::vector<std::array<float,16>> inverse_bind_matrices;
    std::vector<RetailSkinVertexInput> vertices;
    std::array<std::size_t,4> vertices_by_secondary_influences{};
    RetailSkinSplitData split;
};
struct RetailSkinDataObservation {
    RetailSkinBindingDescription binding;
    std::vector<RetailSkinPreparedVertex> prepared_vertices;
    bool attached{};
};
struct RetailSkinGeometryObservation {
    NativeRetailGeometryHandle geometry;
    NativeRetailSkinDataHandle binding;
    std::size_t vertex_count{};
    bool native_geometry{};
};
struct RetailSkinAtomicObservation {
    NativeRetailSkinGeometryHandle geometry;
    NativeRetailSkinHierarchyHandle hierarchy;
};
struct RetailSkinResourceObservation {std::size_t data{},geometries{},atomics{};};

// Actual native replacement for the Skin module's allocation/data service.
// It owns typed records and dynamically sized data, never a72-byte extension
// blob, raw source allocator callback, fixed scratch buffer or console quota.
class NativeRetailSkinResources final:public std::enable_shared_from_this<NativeRetailSkinResources> {
public:
    ~NativeRetailSkinResources();
    NativeRetailSkinResources(const NativeRetailSkinResources&)=delete;
    NativeRetailSkinResources& operator=(const NativeRetailSkinResources&)=delete;
    std::optional<RetailSkinResourceObservation> observe(RetailSkinPluginFailure&)const noexcept;
    // Source21A7F0 creation derives influence width and used-bone order from
    // the supplied vertices. Native-format bindings instead retain metadata.
    std::optional<NativeRetailSkinDataHandle> create_binding(const RetailSkinBindingDescription&,RetailSkinPluginFailure&)noexcept;
    bool destroy_binding(NativeRetailSkinDataHandle,RetailSkinPluginFailure&)noexcept;
    std::optional<RetailSkinDataObservation> observe_binding(NativeRetailSkinDataHandle,RetailSkinPluginFailure&)const noexcept;
    std::optional<NativeRetailSkinGeometryHandle> create_geometry_state(NativeRetailGeometryHandle,RetailSkinPluginFailure&)noexcept;
    bool destroy_geometry_state(NativeRetailSkinGeometryHandle,RetailSkinPluginFailure&)noexcept;
    bool copy_geometry_state(NativeRetailSkinGeometryHandle destination,NativeRetailSkinGeometryHandle source,RetailSkinPluginFailure&)noexcept;
    bool set_geometry_binding(NativeRetailSkinGeometryHandle,NativeRetailSkinDataHandle,RetailSkinPluginFailure&)noexcept;
    std::optional<RetailSkinGeometryObservation> observe_geometry(NativeRetailSkinGeometryHandle,RetailSkinPluginFailure&)const noexcept;
    std::optional<NativeRetailSkinAtomicHandle> create_atomic_state(NativeRetailSkinGeometryHandle,RetailSkinPluginFailure&)noexcept;
    bool destroy_atomic_state(NativeRetailSkinAtomicHandle,RetailSkinPluginFailure&)noexcept;
    bool copy_atomic_state(NativeRetailSkinAtomicHandle destination,NativeRetailSkinAtomicHandle source,RetailSkinPluginFailure&)noexcept;
    bool set_atomic_geometry(NativeRetailSkinAtomicHandle,NativeRetailSkinGeometryHandle,RetailSkinPluginFailure&)noexcept;
    bool set_atomic_hierarchy(NativeRetailSkinAtomicHandle,NativeRetailSkinHierarchyHandle,RetailSkinPluginFailure&)noexcept;
    std::optional<RetailSkinAtomicObservation> observe_atomic(NativeRetailSkinAtomicHandle,RetailSkinPluginFailure&)const noexcept;
    // Actual reader effects. Return the physical bytes consumed by the source
    // callback; an already-skinned Atomic skips exactly registered size4.
    std::optional<std::size_t> read_geometry(NativeRetailSkinGeometryHandle,std::span<const std::byte>,RetailSkinPluginFailure&)noexcept;
    // Actual22BD90 ->22AEB0 native SSF ingress. Its native payload ends after
    // the four influence-count words; unlike21ADA0 it has no split trailer.
    std::optional<std::size_t> read_compact_geometry(NativeRetailSkinGeometryHandle,std::span<const std::byte>,RetailSkinPluginFailure&)noexcept;
    std::optional<std::size_t> read_atomic(NativeRetailSkinAtomicHandle,std::span<const std::byte>,RetailSkinPluginFailure&)noexcept;
    std::optional<std::size_t> geometry_stream_size(NativeRetailSkinGeometryHandle,RetailSkinPluginFailure&)const noexcept;
    std::optional<std::size_t> atomic_stream_size(NativeRetailSkinAtomicHandle,RetailSkinPluginFailure&)const noexcept;
    bool post_stream(NativeRetailSkinAtomicHandle,RetailSkinPluginFailure&)const noexcept;
    bool rights(NativeRetailSkinAtomicHandle,std::uint32_t rights_extra,RetailSkinPluginFailure&)const noexcept;
private:
    friend class NativeRetailSkinPlugins;
    friend class NativeRetailRendererGeometry;
    struct Lease {
        std::shared_ptr<NativeRetailGameSession> session;
        std::shared_ptr<NativeRetailRendererCore> core;
        std::shared_ptr<NativeRetailSkinPlugins> owner;
        std::shared_ptr<NativeRetailSkinResources> self;
    };
    struct Operation;
    // Actual base Geometry birth stages both native records under their two
    // owner guards; neither handle is exposed until both commits complete.
    class GeometryBirth {
    public:
        GeometryBirth(GeometryBirth&&)noexcept;
        GeometryBirth(const GeometryBirth&)=delete;
        ~GeometryBirth();
        NativeRetailSkinGeometryHandle handle()const noexcept;
        bool commit(RetailSkinPluginFailure&)noexcept;
    private:
        friend class NativeRetailSkinResources;
        GeometryBirth(Lease,std::shared_ptr<NativeRetailSkinGeometryRecord>)noexcept;
        Lease lease_;
        std::shared_ptr<NativeRetailSkinGeometryRecord> row_;
        bool armed_{true},committed_{};
    };
    std::optional<GeometryBirth> prepare_geometry_birth(const std::shared_ptr<NativeRetailRendererGeometry>&,
        NativeRetailGeometryHandle,RetailRendererGeometryDescription,RetailSkinPluginFailure&)noexcept;
    void retire_geometry_exact(NativeRetailSkinGeometryHandle)noexcept;
    void drain_retired()noexcept;
    NativeRetailSkinResources(std::weak_ptr<NativeRetailSkinPlugins>,std::shared_ptr<NativeRetailRendererAllocatorService>)noexcept;
    static std::shared_ptr<NativeRetailSkinResources> create(const std::shared_ptr<NativeRetailSkinPlugins>&,
        const std::shared_ptr<NativeRetailRendererAllocatorService>&,RetailSkinPluginFailure&)noexcept;
    std::optional<Lease> admit(RetailSkinPluginFailure&,bool own_operation=false)const noexcept;
    std::shared_ptr<NativeRetailSkinDataRecord> data(NativeRetailSkinDataHandle,RetailSkinPluginFailure&)const noexcept;
    std::shared_ptr<NativeRetailSkinGeometryRecord> geometry(NativeRetailSkinGeometryHandle,RetailSkinPluginFailure&,bool base=true)const noexcept;
    std::shared_ptr<NativeRetailSkinAtomicRecord> atomic(NativeRetailSkinAtomicHandle,RetailSkinPluginFailure&)const noexcept;
    std::optional<NativeRetailSkinDataHandle> publish_binding(RetailSkinBindingDescription,bool derive,RetailSkinPluginFailure&)noexcept;
    bool attach(const std::shared_ptr<NativeRetailSkinGeometryRecord>&,const std::shared_ptr<NativeRetailSkinDataRecord>&,RetailSkinPluginFailure&)noexcept;
    void retire()noexcept;
    std::weak_ptr<NativeRetailSkinPlugins> owner_;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator_;
    std::vector<std::shared_ptr<NativeRetailSkinDataRecord>> data_;
    std::vector<std::shared_ptr<NativeRetailSkinGeometryRecord>> geometries_;
    std::vector<std::shared_ptr<NativeRetailSkinAtomicRecord>> atomics_;
    const std::thread::id thread_{std::this_thread::get_id()};
    bool active_{true},busy_{};
};
} // namespace mka::retail
