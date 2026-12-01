from pathlib import Path
import json
R=Path(__file__).resolve().parent
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
families={
 'step':dict(target='test_native_retail_main_settings',fixture='tests/test_retail_main_settings.cpp',argv=[],ready_marker='SOURCE_SHARED_GAME_STEP_READY',positive_assertion='PASS_NATIVE_SHARED_SOURCE_STEP'),
 'tasks':dict(target='test_native_retail_task_registry',fixture='tests/test_retail_task_registry.cpp',argv=[],ready_marker='SOURCE_ARMORY_TASK_BOUNDARY_READY',positive_assertion='PASS_NATIVE_ARMORY_TASK_BOUNDARY'),
 'random':dict(target='test_native_retail_armory_rocks_random',fixture='tests/test_retail_armory_rocks_random.cpp',argv=[],ready_marker='NATIVE_ARMORY_ROCKS_RANDOM_READY',positive_assertion='PASS retained-AOT random policy')}
plants=[]
def plant(name,family,path,before,after,assertion):
    source=(F/path).read_text();assert source.count(before)==1,(name,source.count(before))
    assert assertion in (F/families[family]['fixture']).read_text(),assertion
    plants.append(dict(name=name,family=family,source=path,before=before,after=after,expected_exit=1,expected_assertion=assertion))
task='runtime/src/native/retail_task_registry.cpp';step='runtime/src/native/material_maintenance.cpp';rng='runtime/src/native/retail_armory_rocks_random.cpp'
s=(F/task).read_text();start=s.index('bool NativeRetailTaskRegistry::dispatch_first_root_zero_flags_from_12e670(');end=s.index('std::optional<std::shared_ptr<NativeRetailTaskObject>>',start);body=s[start:end]
assert body.count('it=std::next(it);')==1
plant('task_saved_successor_instead_of_live','tasks',task,body,body.replace('it=std::next(it);','it=advance_to_saved_next();'),'live next after callback includes inserted successor and defers new predecessor')
plant('task_required_data_policy_removed','tasks',task,'task->armory_rocks_required_data_=true;','task->armory_rocks_required_data_=false;','expired required data cleans task before body and skips normal-return context clear')
plant('task_missing_data_cleanup_skipped','tasks',task,'if(missing_required_data) {','if(false) {','expired required data cleans task before body and skips normal-return context clear')
plant('step_session_expiry_ignored','step',step,'if(session_bound_){','if(false){','retained shared step refuses after actual Session expiry')
plant('step_only_zero_clobbers_companions','step',step,'state_.origin=MaterialGameStepOrigin::step_only_zero_17a9a0;','state_.companion_a={0};\n    state_.companion_b={0};\n    state_.origin=MaterialGameStepOrigin::step_only_zero_17a9a0;','17A9A0 only zeros step; no reciprocal/root recalculation')
plant('step_zero_setter_discards_sign','step',step,'state_.material.value=input;','state_.material.value={0};','122B90 zero branch preserves input/return sign and writes distinct zero companions')
plant('random_wrong_fixed_denominator','random',rng,'numerator / 65535u','numerator / 65536u','frozen independent random output SHA256 mismatch')
plant('random_host_doubled_point_six','random',rng,'{offset, 0x3F19999Au, 0x3F999999u}','{offset, 0x3F19999Au, 0x3F99999Au}','frozen independent random output SHA256 mismatch')
plant('random_second_entropy_draw','random',rng,'const auto word = random.next(random_failure);','random.next(random_failure);\n    const auto word = random.next(random_failure);','shared first draw maps frozen reference word')
j=dict(schema='mkar.native-ssf-animation.source-plans.v1',families=families,plants=plants,
       authentic_retail_binding='Original A010/data/caller and step contracts; random mapping is explicit retained-AOT finite policy, not physical EE or complete emitter admission.',
       limits=['No runtime emitter, wall FX, render pipeline or gameplay admission. Stable-pass gate inputs remain bounded.',
               'Immutable fixture assertions and objects; only cloned runtime sources are planted.'],native_credit_added=0)
out=R/'SOURCE_PLANTS09.json';assert not out.exists();out.write_text(json.dumps(j,indent=2)+'\n',newline='\n')
print('PREPARED_SOURCE_PLANTS',len(plants),len(families),flush=True)
