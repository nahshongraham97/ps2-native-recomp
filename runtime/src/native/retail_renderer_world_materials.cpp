#include "mka/retail_renderer_core.hpp"
#include "mka/retail_renderer_materials.hpp"

namespace mka::retail::renderer_required {

// Source0501 owns the Material allocation service. Its source pool sizing and
// engine offset are replaced by the actual native typed store, not copied.
bool construct_world_plugin_0501(NativeRetailRendererCore& core,
                                 RetailRendererCoreFailure& failure) {
    auto operation = core.begin_world_service(0x0501, failure);
    if (!operation) return false;
    if (core.materials_ ||
        core.module_0501_count_.load(std::memory_order_relaxed) != 0) {
        failure = {RetailRendererCoreError::reentrant,
                   "0501 Material owner already constructed"};
        return false;
    }

    RetailRendererMaterialFailure material_failure;
    auto owner = NativeRetailRendererMaterials::create(core, material_failure);
    if (!owner) {
        failure = {RetailRendererCoreError::construction,
                   "0501 native Material-store creation failed"};
        failure.allocator = material_failure.allocator;
        return false;
    }
    // The actual Core and Session remain owned by operation across allocation.
    // A native allocation callout cannot publish into a retired/changed Core.
    if (!core.access(failure)) return false;
    if (core.materials_ ||
        core.module_0501_count_.load(std::memory_order_relaxed) != 0) {
        failure = {RetailRendererCoreError::reentrant,
                   "0501 Material owner changed during construction"};
        return false;
    }
    core.materials_ = std::move(owner);
    core.module_0501_count_.fetch_add(1, std::memory_order_relaxed);
    return true;
}

void destroy_world_plugin_0501(NativeRetailRendererCore& core) noexcept {
    // Core calls this only for its successfully constructed source row. The
    // separate source count also protects a diagnostic store from a stray call.
    if (core.module_0501_count_.load(std::memory_order_relaxed) == 0) return;
    if (core.materials_) {
        core.materials_->retire();
        core.materials_.reset();
    }
    core.module_0501_count_.store(0, std::memory_order_relaxed);
}

} // namespace mka::retail::renderer_required
