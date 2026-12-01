#include "mka/retail_renderer_core.hpp"
#include <cstdio>
#include <exception>

namespace mka::retail::renderer_required {
bool construct_core_plugin_040b(NativeRetailRendererCore& core,RetailRendererCoreFailure& failure) {
    if(!core.access(failure))return false;
    failure={RetailRendererCoreError::unbound_factory,"040b: native resource-entry lifetime 1A1B30 is unbound"};
    return false;
}
void destroy_core_plugin_040b(NativeRetailRendererCore&)noexcept {
    // No successful source constructor is supplied, so the generic protocol
    // must never schedule this destructor. Refuse an invalid call explicitly.
    std::fputs("040b: required native source teardown is unbound\n",stderr);
    std::terminate();
}
} // namespace mka::retail::renderer_required
