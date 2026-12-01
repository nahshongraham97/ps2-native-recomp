"""Authorized fixture-only startup+thread contract correction; no build/run."""
from pathlib import Path
import json,hashlib,shutil
E=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
O=E/'emitter01/fixture-startup-fix01';O.mkdir()
p=F/'tests/test_retail_armory_rocks_emitter.cpp'
def pin(path):
 b=path.read_bytes();return dict(path=str(path),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
before=p.read_bytes();newline=b'\r\n'if b'\r\n'in before else b'\n'
shutil.copyfile(p,O/'test_retail_armory_rocks_emitter.before.cpp')
binary=E/'build/test_native_retail_armory_rocks_emitter.exe'
shutil.copyfile(binary,O/binary.name)
refs=[E/'effects-connected01'/n for n in ['BUILD.json','COMMANDS.json','SOURCES_BEFORE.json','SOURCES_AFTER.json',
 'test_native_retail_armory_rocks_emitter.stdout.log','test_native_retail_armory_rocks_emitter.stderr.log']]
base=[F/'runtime/src/native/retail_armory_rocks_emitter.cpp',F/'runtime/src/native/retail_game_records_main.cpp',
 F/'runtime/src/native/retail_game_session.cpp',F/'runtime/include/mka/allocation_profile.hpp']
basepins=[pin(x)for x in base]
changes=[]
def replace(old,new):
 global before
 a=old.encode().replace(b'\n',newline);b=new.encode().replace(b'\n',newline)
 assert before.count(a)==1,old
 before=before.replace(a,b)
 changes.append(dict(old=old,new=new))
replace('#include "mka/retail_ssf_bundle.hpp"','#include "mka/retail_ssf_bundle.hpp"\n#include "mka/allocation_profile.hpp"\n#include "mka/retail_game_pool.hpp"')
replace('#include <type_traits>','#include <type_traits>\n#include <thread>')
replace(' static float captured_y(NativeRetailArmoryRocksEmitter& e){return data(e).captured_background_local_y_;}',
 ' static auto required_data(NativeRetailArmoryRocksEmitter& e){return e.data_.lock();}\n static float captured_y(NativeRetailArmoryRocksEmitter& e){return data(e).captured_background_local_y_;}')
replace('''  RetailGameSessionFailure gf;domain=startup.game_session->task_domain(gf);initial=startup.game_session->initial_game_tasks(gf);
  RetailInitialGameTaskFailure itf;RetailTaskDomainFailure tdf;auto pool=initial?initial->retained_pool(itf):nullptr;
  check(domain&&pool&&domain->reset_task_roots_from_12f0d0(pool,tdf),"emitter actual registry birth");''',
'''  // Explicit component reserve plan, not full GameRecord/profile initialization.
  // The ONE pool is retained by actual startup, Session list owners and registry.
  const auto reserve_plan=select_native_class_profile(0);
  check(!startup.game_pool,"emitter fixture begins without a duplicate task pool");
  RetailGamePoolFailure poolf;auto born_pool=NativeRetailGamePool::initialize(reserve_plan.object_counts.game_pool_records,poolf);
  check(bool(born_pool),"emitter actual source-profile component task pool birth");startup.game_pool=std::move(born_pool);
  RetailGameSessionFailure gf;
  check(startup.game_session->ensure_game_task_lists(startup.game_pool,gf)&&
    startup.game_session->ensure_initial_game_tasks(startup.game_pool,gf),"emitter actual same-pool list and initial-task owners");
  domain=startup.game_session->task_domain(gf);initial=startup.game_session->initial_game_tasks(gf);
  RetailInitialGameTaskFailure itf;RetailTaskDomainFailure tdf;auto pool=initial?initial->retained_pool(itf):nullptr;
  check(pool&&pool==startup.game_pool,"emitter list task and startup retain one actual pool");
  check(domain&&pool&&domain->reset_task_roots_from_12f0d0(pool,tdf),"emitter actual registry birth");''')
replace(''' Fixture x(root);verify_registration_refusal(x);x.start();RetailArmoryRocksEmitterFailure f;auto born=x.observe();''',
''' Fixture x(root);verify_registration_refusal(x);x.start();RetailArmoryRocksEmitterFailure f;auto born=x.observe();
 const auto binding=x.registration->binding();auto required_data=NativeRetailArmoryRocksEmitterTestAccess::required_data(*x.emitter);
 check(bool(required_data),"emitter foreign-thread probe retains actual required data");
 const auto binding_cookie=binding->source_cookie(),data_cookie=required_data->source_cookie();
 check(binding_cookie&&data_cookie,"emitter owner-thread source cookies begin live");
 std::uint32_t foreign_binding_cookie=1,foreign_data_cookie=1;
 std::thread foreign([&]{foreign_binding_cookie=binding->source_cookie();foreign_data_cookie=required_data->source_cookie();});
 foreign.join(); // No mutable owner fields are inspected while the worker runs.
 check(foreign_binding_cookie==0&&foreign_data_cookie==0,"emitter foreign thread cannot read mutable Binding or required-data cookie");
 check(binding->source_cookie()==binding_cookie&&required_data->source_cookie()==data_cookie,"emitter foreign cookie refusal preserves owner-thread identities");''')
p.write_bytes(before)
assert basepins==[pin(x)for x in base]
after=pin(p)
receipt=dict(schema='mkar.emitter-fixture-startup-correction.v1',status='SOURCE_CORRECTED_NOT_BUILT_OR_RUN',
 controller=pin(Path(__file__)),before=pin(O/'test_retail_armory_rocks_emitter.before.cpp'),after=after,
 failed_binary=pin(O/binary.name),retained_failed_run=[pin(x)for x in refs],unchanged_production_and_reference=basepins,
 exact_changes=changes,reason='Session/Core getters do not construct game pool/task-list/InitialGameTasks owners; initial fixture had not executed their real births.',
 assertions_preserved='Every existing assertion retained verbatim; adds actual same-pool startup steps and focused foreign-thread cookie boundary checks.',
 component_scope='select_native_class_profile(0) supplies initial reserve only; no claim full GameRecord/profile initialization or actual gameplay startup.',
 source_reference='Existing retail_game_records_main.cpp uses one startup-owned pool, same-pool list/task owners and Domain root birth; fixture does not duplicate/reset full profile state.',
 builds=0,runs=0,oracle_runs=0,canonical_files_changed=[str(p)])
(O/'FIXTURE_CORRECTION01.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(dict(after=after,receipt=pin(O/'FIXTURE_CORRECTION01.json')),indent=2))
