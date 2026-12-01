// D-only implementation draft. Unknown source constructors remain required.
#include "mka/retail_world_plugins.hpp"
#include <cstdio>
#include <exception>
namespace mka::retail::renderer_required {
#define MKAR_REQUIRED_WORLD(ID, NAME) \
bool construct_world_plugin_##ID(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){ \
 auto active=core.begin_world_service(0x##ID,f);if(!active)return false; \
 f={RetailRendererCoreError::unbound_factory,NAME};return false; \
} \
void destroy_world_plugin_##ID(NativeRetailRendererCore&)noexcept{ \
 std::fputs(NAME " (teardown is unbound; constructor cannot succeed)\n",stderr);std::terminate(); \
}
MKAR_REQUIRED_WORLD(0502,"0502 native Mesh allocation/default owner 1CCA20 is unbound")
MKAR_REQUIRED_WORLD(0504,"0504 native Atomic/Clump pool owner 1C9730 is unbound")
MKAR_REQUIRED_WORLD(0505,"0505 native Light allocation/default owner 1CB7A0 is unbound")
MKAR_REQUIRED_WORLD(0507,"0507 native World owner/default-pipeline setup 1CD2C0 is unbound")
MKAR_REQUIRED_WORLD(0509,"0509 native World Camera cache/hooks 1CDD50 is unbound")
#undef MKAR_REQUIRED_WORLD
} // namespace mka::retail::renderer_required
