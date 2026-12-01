#include "mka/retail_renderer_core.hpp"
#include "mka/retail_renderer_geometry.hpp"

namespace mka::retail::renderer_required {

// Source0503 establishes Geometry module ownership. Real native Geometry
// records carry the resource lifetime; no console extension offset is retained.
bool construct_world_plugin_0503(NativeRetailRendererCore& core,
                                 RetailRendererCoreFailure& failure) {
    auto operation = core.begin_world_service(0x0503, failure);
    if (!operation) return false;
    if (core.geometry_ ||
        core.module_0503_count_.load(std::memory_order_relaxed) != 0) {
        failure = {RetailRendererCoreError::reentrant,
                   "0503 Geometry owner already constructed"};
        return false;
    }

    RetailRendererGeometryFailure geometry_failure;
    auto owner = NativeRetailRendererGeometry::create(core, geometry_failure);
    if (!owner) {
        failure = {RetailRendererCoreError::construction,
                   "0503 native Geometry-store creation failed"};
        failure.allocator = geometry_failure.allocator;
        return false;
    }
    if (!core.access(failure)) return false;
    if (core.geometry_ ||
        core.module_0503_count_.load(std::memory_order_relaxed) != 0) {
        failure = {RetailRendererCoreError::reentrant,
                   "0503 Geometry owner changed during construction"};
        return false;
    }
    core.geometry_ = std::move(owner);
    core.module_0503_count_.fetch_add(1, std::memory_order_relaxed);
    return true;
}

void destroy_world_plugin_0503(NativeRetailRendererCore& core) noexcept {
    if (core.module_0503_count_.load(std::memory_order_relaxed) == 0) return;
    if (core.geometry_) {
        core.geometry_->retire();
        core.geometry_.reset();
    }
    core.module_0503_count_.store(0, std::memory_order_relaxed);
}

} // namespace mka::retail::renderer_required
