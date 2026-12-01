#include "mka/retail_renderer_core.hpp"
#include <cstdio>
#include <exception>

namespace mka::retail::renderer_required {
bool construct_core_plugin_0412(NativeRetailRendererCore& core,RetailRendererCoreFailure& failure) {
    if(!core.access(failure))return false;
    failure={RetailRendererCoreError::unbound_factory,"0412: native pool owner 1A3DF0 is unbound"};
    return false;
}
void destroy_core_plugin_0412(NativeRetailRendererCore&)noexcept {
    // No successful source constructor is supplied, so the generic protocol
    // must never schedule this destructor. Refuse an invalid call explicitly.
    std::fputs("0412: required native source teardown is unbound\n",stderr);
    std::terminate();
}
} // namespace mka::retail::renderer_required
