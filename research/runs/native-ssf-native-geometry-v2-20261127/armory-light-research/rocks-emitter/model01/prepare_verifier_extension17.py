from pathlib import Path
import json,hashlib
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
B=R/'model01/verifier16';O=R/'model01/verifier17';O.mkdir(exist_ok=False)
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def save(n,j):(O/n).write_bytes((json.dumps(j,indent=2)+'\n').encode())
plan=json.loads((B/'COMPLETE_PLANT_PLAN16.json').read_bytes());joins=[]
rows=[
 ('fx_stale_return','smoke_program','runtime/src/native/retail_fx_random.cpp',
  '    state_ = state_ * 0x41C64E6Du + 0x3039u;\n    return (state_ >> 6) & 0x7FFFFFu;',
  '    const auto stale = (state_ >> 6) & 0x7FFFFFu;\n    state_ = state_ * 0x41C64E6Du + 0x3039u;\n    return stale;',
  'independent smoke program hash','State still advances exactly once, but the published mantissa belongs to the prior state. Frozen source creation vectors and stream order detect this.'),
 ('dropped_full_transform','transform','runtime/src/native/retail_armory_rocks_transform.cpp',
  'if(pose.stage==RetailArmoryRockPoseStage::placement_reset){',
  'if(pose.stage==RetailArmoryRockPoseStage::placement_reset||pose.stage==RetailArmoryRockPoseStage::scaled_euler){',
  'frozen full-transform digest','Uses the existing correctly typed identity-basis return for scaled_euler too; compiles as the same function and preserves input-domain checks while dropping scale/rotation. The immutable stage1 basis digest must fail, not a grammar/compiler failure.'),
 ('smoke_teardown_cleanup_skip','smoke_owner','runtime/src/native/retail_armory_rocks_smoke.cpp',
  ' if(resources_){\n  // Exact journal handles',
  ' if(false && resources_){\n  // Exact journal handles',
  'smoke revokes cookie before refused cleanup and retains journal','Skips the actual resource cleanup block while returning retirement success. Real submission-borrow refusal assertion must catch false success before journal disposal.'),
 ('smoke_swallowed_observer_refusal','smoke_owner','runtime/src/native/retail_armory_rocks_smoke.cpp',
  'if(!retire(failure))throw std::logic_error(failure.operation);',
  '(void)retire(failure);',
  'smoke observer cleanup refusal must propagate named failure instead of reporting success','Suppresses the real12FA00 cleanup exception. Already independently rejected in observer-ignored-refusal-plant01; this new driver plan retains that evidence without claiming another run.'),
]
for name,family,source,before,after,expected,why in rows:
 p=F/source;t=p.read_text();fixture=F/plan['families'][family]['fixture'];assert t.count(before)==1,(name,t.count(before));assert expected in fixture.read_text()
 plan['plants'].append({'name':name,'family':family,'source':source,'before':before,'after':after,'expected_exit':1,'expected_assertion':expected})
 joins.append({'name':name,'source':pin(p),'fixture':pin(fixture),'before_count':1,'meaning':why,'status':'UNEXECUTED_EXTENSION_PLAN'})
# Revalidate every previous numeric/owner anchor against actual adopted bytes.
for plant in plan['plants']:
 source=F/plant['source'];fixture=F/plan['families'][plant['family']]['fixture'];assert source.is_file() and source.read_text().count(plant['before'])==1,plant['name'];assert plant['expected_assertion'] in fixture.read_text(),plant['name']
gpu=R/'root-proposal/tests/test_retail_armory_rocks_gpu.cpp';g=gpu.read_text()
assert 'object.visible&&member' in g and 'capture(x,display,false)' in g and 'effects actual smoke GPU color contribution' in g
owner=F/'runtime/src/native/retail_armory_rocks_smoke.cpp';needle='update.submission={i<live_particles_,52};';assert owner.read_text().count(needle)==1
save('GPU_PLANT_PENDING_FINAL_PIN17.json',{'status':'NOT_IN_EXECUTABLE_PLAN_WAIT_ROOT_FINAL_FIXTURE_FREEZE','reviewed_draft':pin(gpu),'family':plan['families']['effects_gpu'],'proposed_runtime_change':{'name':'smoke_hidden_gpu_contribution','family':'effects_gpu','source':'runtime/src/native/retail_armory_rocks_smoke.cpp','before':needle,'after':'update.submission={false,52};','expected_exit':1,'expected_assertion':'effects actual smoke GPU color contribution'},'review':'Updated mask uses saved produced visibility AND family membership, capture(false) avoids republishing it, isolated smoke readback compares against blank, and assertion requires smoke_color_pixels>0. Thus hidden smoke cannot be silently made visible by fixture masks.','activation_requirement':'Root must pin final adopted immutable fixture and target, plus current build/closure receipts. Do not treat this mutable D draft hash as final admission.'})
plan['status']='21_RUNTIME_PLANTS_STATICALLY_JOINED_CANONICAL_OWNER_GPU_FAMILY_PENDING_FINAL_FIXTURE'
save('PLANT_PLAN17.json',plan);save('NEW_SOURCE_JOINS17.json',{'new_plants':joins,'all_plant_count':len(plan['plants']),'prior_observer_rejection':pin(R/'owner01/observer-ignored-refusal-plant01/RESULT.json')})
save('EXTENSION_RECEIPT17.json',{'status':'D_ONLY_21_RUNTIME_PLANTS_STATICALLY_JOINED_NO_NEW_EXECUTION','plan':pin(O/'PLANT_PLAN17.json'),'source_joins':pin(O/'NEW_SOURCE_JOINS17.json'),'driver_unchanged_from':pin(B/'verify_native_ssf_animation.py'),'gpu_pending':pin(O/'GPU_PLANT_PENDING_FINAL_PIN17.json'),'source_plant_count':len(plan['plants']),'canonical_edits':0,'builds':0,'tests_executed':0,'inference':0,'limit':'The existing observer rejection is prior independent evidence. Other expected assertions still require actual private compilation and execution; compiler failure never qualifies.'})
print(json.dumps(pin(O/'EXTENSION_RECEIPT17.json'),indent=2))
