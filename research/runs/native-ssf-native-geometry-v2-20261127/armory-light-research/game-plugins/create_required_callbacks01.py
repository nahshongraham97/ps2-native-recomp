from pathlib import Path
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
rows=[('0409','native pipeline allocation/context 1C4A80'),('040a','native vertex/pipeline staging 1C49B0'),('040b','native resource-entry lifetime 1A1B30'),('0412','native pool owner 1A3DF0')]
for identity,effect in rows:
 p=F/('runtime/src/native/retail_renderer_required_'+identity+'.cpp');assert not p.exists()
 text='''#include "mka/retail_renderer_core.hpp"
#include <cstdio>
#include <exception>

namespace mka::retail::renderer_required {
bool construct_core_plugin_ID(NativeRetailRendererCore& core,RetailRendererCoreFailure& failure) {
    if(!core.access(failure))return false;
    failure={RetailRendererCoreError::unbound_factory,"ID: EFFECT is unbound"};
    return false;
}
void destroy_core_plugin_ID(NativeRetailRendererCore&)noexcept {
    // No successful source constructor is supplied, so the generic protocol
    // must never schedule this destructor. Refuse an invalid call explicitly.
    std::fputs("ID: required native source teardown is unbound\\n",stderr);
    std::terminate();
}
} // namespace mka::retail::renderer_required
'''.replace('ID',identity).replace('EFFECT',effect)
 p.write_text(text,encoding='utf-8',newline='\n')
print('SOURCE_CALLBACKS_FAIL_BY_NAME_DIAGNOSTIC_SERVICES_PRESERVED')
