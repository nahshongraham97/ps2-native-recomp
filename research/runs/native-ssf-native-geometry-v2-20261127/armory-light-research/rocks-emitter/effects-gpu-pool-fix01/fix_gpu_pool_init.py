import pathlib,json,hashlib,difflib
E=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');O=E/'effects-gpu-pool-fix01';F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp');p=F/'tests/test_retail_armory_rocks_gpu.cpp'
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
measured=json.loads((E/'effects-connected01/SOURCES_BEFORE.json').read_text())['tests/test_retail_armory_rocks_gpu.cpp'];assert pin(p)['sha256']==measured
before=p.read_bytes();(O/'test_retail_armory_rocks_gpu.measured-connected01.cpp').write_bytes(before);s=before.decode()
s=s.replace('#include "mka/retail_renderer_allocator.hpp"','#include "mka/retail_renderer_allocator.hpp"\n#include "mka/allocation_profile.hpp"')
old=''' RetailGameSessionFailure gf;auto* domain=x.startup.game_session->task_domain(gf);auto lists=x.startup.game_session->game_task_lists(gf);
 auto initial=x.startup.game_session->initial_game_tasks(gf);RetailInitialGameTaskFailure initialf;RetailTaskDomainFailure domainf;
 auto pool=initial?initial->retained_pool(initialf):nullptr;
 check(domain&&pool&&domain->reset_task_roots_from_12f0d0(pool,domainf),"effects actual single source task registry birth");'''
new=''' // Explicit component initialization only: the getters below do not birth
 // persistent task owners. Reuse the verified profile0 reserve without calling
 // full130350 startup, whose other required owners are outside this fixture.
 RetailGamePoolFailure poolf;const auto profile=select_native_class_profile(0);
 check(!x.startup.game_pool,"effects component actual shared game pool initially unborn");
 x.startup.game_pool=NativeRetailGamePool::initialize(profile.object_counts.game_pool_records,poolf);
 check(x.startup.game_pool&&x.startup.game_pool->observe(poolf)->configured_initial_records==profile.object_counts.game_pool_records,"effects component creates one actual profile0 game pool reserve");
 RetailGameSessionFailure gf;
 check(x.startup.game_session->ensure_game_task_lists(x.startup.game_pool,gf)&&x.startup.game_session->ensure_initial_game_tasks(x.startup.game_pool,gf),"effects component births actual persistent task lists and initial-task owner");
 auto* domain=x.startup.game_session->task_domain(gf);auto lists=x.startup.game_session->game_task_lists(gf);
 auto initial=x.startup.game_session->initial_game_tasks(gf);RetailInitialGameTaskFailure initialf;RetailTaskDomainFailure domainf;
 auto pool=initial?initial->retained_pool(initialf):nullptr;
 check(lists&&initial&&pool==x.startup.game_pool&&initial->same_lists(lists,initialf)&&initial->same_pool(pool,initialf),"effects component task owners share the one actual startup game pool");
 check(domain&&pool&&domain->reset_task_roots_from_12f0d0(pool,domainf),"effects actual single source task registry birth");'''
assert old in s;s=s.replace(old,new);p.write_text(s,newline='\n')
patch=''.join(difflib.unified_diff(before.decode().splitlines(True),s.splitlines(True),fromfile='a/tests/test_retail_armory_rocks_gpu.cpp',tofile='b/tests/test_retail_armory_rocks_gpu.cpp'));(O/'GPU_COMPONENT_POOL_INIT.patch').write_text(patch,newline='\n')
r={'status':'CANONICAL_TEST_ONLY_FIX_FROZEN_NOT_BUILT','scope':'Only tests/test_retail_armory_rocks_gpu.cpp. Actual one profile0 configured reserve pool, explicit Session task owner birth before getters/Domain root reset. Component initialization only, not full130350.','measured_before':pin(O/'test_retail_armory_rocks_gpu.measured-connected01.cpp'),'measured_source_record':pin(E/'effects-connected01/SOURCES_BEFORE.json'),'after':pin(p),'patch':pin(O/'GPU_COMPONENT_POOL_INIT.patch'),'production_changes':0,'builds':0,'runs':0,'gpu_runs':0,'oracle_runs':0,'model_calls':0,'credit_change':0,'preserved_assertions':'All previous GPU/step/owner/registry assertions retained; new real initialization and shared identity checks added.'}
(O/'FIX_RECEIPT.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(pin(p)));print(json.dumps(pin(O/'FIX_RECEIPT.json')))
