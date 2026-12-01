#include "mka/retail_renderer_core.hpp"
#include <cstdio>
#include <exception>

namespace mka::retail::renderer_required {
bool construct_core_plugin_040a(NativeRetailRendererCore& core,RetailRendererCoreFailure& failure) {
    if(!core.access(failure))return false;
    failure={RetailRendererCoreError::unbound_factory,"040a: native vertex/pipeline staging 1C49B0 is unbound"};
    return false;
}
void destroy_core_plugin_040a(NativeRetailRendererCore&)noexcept {
    // No successful source constructor is supplied, so the generic protocol
    // must never schedule this destructor. Refuse an invalid call explicitly.
    std::fputs("040a: required native source teardown is unbound\n",stderr);
    std::terminate();
}
} // namespace mka::retail::renderer_required
