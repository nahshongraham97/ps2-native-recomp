from pathlib import Path
import json,ast,hashlib,difflib
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
B=R/'model01/verifier15';O=R/'model01/verifier16';O.mkdir(exist_ok=False)
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def save(n,j):(O/n).write_bytes((json.dumps(j,indent=2)+'\n').encode())
def replace_once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)
gpu=R/'root-proposal/tests/test_retail_armory_rocks_gpu.cpp';gt=gpu.read_text()
target='test_native_retail_armory_rocks_gpu';fixture='tests/test_retail_armory_rocks_gpu.cpp';ready='NATIVE_ARMORY_ROCK_EFFECTS_GPU_READY';positive='PASS_NATIVE_ARMORY_ROCK_EFFECTS_GPU'
assert ready in gt and positive in gt and 'if(argc!=3)' in gt
s=(B/'verify_native_ssf_animation.py').read_text()
anchor="            'test_native_retail_armory_rocks_smoke': ('tests/test_retail_armory_rocks_smoke.cpp', [['{original_volume}']]),"
s=replace_once(s,anchor,anchor+"\n            'test_native_retail_armory_rocks_gpu': ('tests/test_retail_armory_rocks_gpu.cpp', [['{original_volume}', '{output}']]),")
anchor="                'test_native_retail_armory_rocks_smoke'}:"
s=replace_once(s,anchor,"                'test_native_retail_armory_rocks_smoke',\n                'test_native_retail_armory_rocks_gpu'}:")
anchor="                'test_native_retail_armory_rocks_smoke': ('NATIVE_ARMORY_ROCK_SMOKE_OWNER_READY', 'PASS actual fixed Armory smoke resource'),"
s=replace_once(s,anchor,anchor+"\n                'test_native_retail_armory_rocks_gpu': ('NATIVE_ARMORY_ROCK_EFFECTS_GPU_READY', 'PASS_NATIVE_ARMORY_ROCK_EFFECTS_GPU'),")
ast.parse(s);driver=O/'verify_native_ssf_animation.py';driver.write_bytes(s.encode())
original=F/'tools/research/verify_native_ssf_animation.py'
(O/'DRIVER_EXTENSION16.diff').write_bytes(''.join(difflib.unified_diff(original.read_text().splitlines(True),s.splitlines(True),fromfile=str(original),tofile=str(driver))).encode())
plan=json.loads((B/'NUMERIC_PLANT_PLAN15.json').read_bytes())
owner=R/'owner01/proposal/runtime/src/native/retail_armory_rocks_smoke.cpp';test=R/'owner01/proposal/tests/test_retail_armory_rocks_smoke.cpp';ot=owner.read_text();tt=test.read_text()
plan['families']['smoke_owner']={'target':'test_native_retail_armory_rocks_smoke','fixture':'tests/test_retail_armory_rocks_smoke.cpp','argv':['{original_volume}'],'ready_marker':'NATIVE_ARMORY_ROCK_SMOKE_OWNER_READY','positive_assertion':'PASS actual fixed Armory smoke resource'}
plan['families']['effects_gpu']={'target':target,'fixture':fixture,'argv':['{original_volume}','{output}'],'ready_marker':ready,'positive_assertion':positive}
newplants=[
 ('owner_strict_combined_kill','if(combined[i].value.age>24)','if(combined[i].value.age>=24)','smoke strict age24 remains live'),
 ('owner_old_overwrites_birth_prefix','combined[born+i]={update->particle,particles_[i].rotation};','combined[i]={update->particle,particles_[i].rotation};','smoke source-reference draw order and prefix birth position'),
 ('owner_constant_step_substitution','const auto step=std::bit_cast<float>(snapshot->material.value.bits);','const auto step=1.0f;','smoke zero current step produces no birth or defaultstep substitute'),
]
joins=[]
for name,before,after,expected in newplants:
 assert ot.count(before)==1,(name,ot.count(before));assert expected in tt
 plan['plants'].append({'name':name,'family':'smoke_owner','source':'runtime/src/native/retail_armory_rocks_smoke.cpp','before':before,'after':after,'expected_exit':1,'expected_assertion':expected})
 joins.append({'name':name,'before_count':1,'reviewed_source':pin(owner),'immutable_fixture_proposal':pin(test),'expected_assertion':expected,'status':'PROPOSED_SOURCE_INSPECTION_ONLY_NOT_EXECUTED_OR_ADMITTED'})
plan['status']='PENDING_CANONICAL_OWNER_GPU_ADOPTION_FOCUSED_RECEIPT_AND_ALL_POSITIVE_RUNS'
save('COMPLETE_PLANT_PLAN16.json',plan);save('OWNER_PLANT_SOURCE_JOINS16.json',{'plants':joins})
save('CLIENT_ADMISSION16.json',{'schema':'mkar.native-ssf-animation.fixture-admission-proposal.v1','numeric_ready_clients':json.loads((B/'NUMERIC_PLANT_PLAN15.json').read_bytes())['families'],
 'owner':{'status':'PENDING_CANONICAL_ADOPTION_BUILD_AND_PINNED_RECEIPT','family':plan['families']['smoke_owner'],'proposal':pin(test),'canonical_fixture_exists':(F/plan['families']['smoke_owner']['fixture']).is_file()},
 'gpu':{'status':'PENDING_CANONICAL_ADOPTION_BUILD_AND_PINNED_RECEIPT_DECODER_BLOCKED','family':plan['families']['effects_gpu'],'proposal':pin(gpu),'canonical_fixture_exists':(F/fixture).is_file(),'scope':'Actual Main/Scene5001/A010 + fixed resource2FF210 explicit component cadence; full global2FF060/Main FX admission OPEN. Actual BG103/104 remains decoder blocked.','guard_gap':'Current proposal aggregates rock/smoke pixels. No expected GPU failure claimed for hiding only smoke; CPU max_smoke does not isolate smoke draw. Root notified before fixture freeze.'},
 'unchanged_requirements':['Exact canonical fixture and target must exist and join focused receipt.','Current file/hash, actual compiler recipes, source/object/library/dependency closure and canonical .exe pins required by existing driver.','Missing source, missing target, stale recipe/dependency or absent READY is failure, never source rejection.','No fixture mutation or guessed source assertions; no native credit or whole-game acceptance.']})
save('EXTENSION_RECEIPT16.json',{'status':'D_ONLY_EXACT_SIX_CLIENT_EXTENSION_17_PROPOSED_RUNTIME_PLANTS_NO_EXECUTION','driver':pin(driver),'diff':pin(O/'DRIVER_EXTENSION16.diff'),'plan':pin(O/'COMPLETE_PLANT_PLAN16.json'),'owner_source_joins':pin(O/'OWNER_PLANT_SOURCE_JOINS16.json'),'admission':pin(O/'CLIENT_ADMISSION16.json'),'numeric14_source_joins':pin(B/'PLANT_SOURCE_JOINS15.json'),'numeric_only_plan_executable_after_proper_focused_receipt':pin(B/'NUMERIC_PLANT_PLAN15.json'),'prior_receipt':pin(B/'EXTENSION_RECEIPT15.json'),'families':6,'source_plants':17,'ast_parse':'PASS','canonical_edits':0,'builds':0,'tests_executed':0,'model_requests':0,'limitations':['No source plant has been executed; expected assertion/exit remains to be observed.','Owner/GPU sources are D proposals; canonical adoption, CMake targets, current pins and proper focused-build.v1 receipt still mandatory.','No schema guard relaxed; connected04 BUILD.json cannot substitute for required focused-build.v1.']})
print(json.dumps(pin(O/'EXTENSION_RECEIPT16.json'),indent=2))
