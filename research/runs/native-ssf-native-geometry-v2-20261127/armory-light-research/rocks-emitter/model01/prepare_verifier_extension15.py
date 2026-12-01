from pathlib import Path
import json,hashlib,ast,difflib
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130')
O=R/'model01/verifier15';O.mkdir(exist_ok=False)
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def save(n,v):(O/n).write_bytes((json.dumps(v,indent=2)+'\n').encode())
def replace_once(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b,1)
driver=F/'tools/research/verify_native_ssf_animation.py';original=driver.read_text();s=original
specs={
 'test_native_retail_armory_rocks_motion':('tests/test_retail_armory_rocks_motion.cpp',[[]],'NATIVE_ARMORY_ROCKS_MOTION_READY','PASS retained-AOT motion policy'),
 'test_native_retail_armory_rocks_transform':('tests/test_retail_armory_rocks_transform.cpp',[[]],'NATIVE_ARMORY_ROCKS_TRANSFORM_READY','PASS retained-AOT transform policy'),
 'test_native_retail_armory_smoke_program':('tests/test_retail_armory_smoke_program.cpp',[[]],'NATIVE_ARMORY_SMOKE_PROGRAM_READY','PASS retained-AOT smoke program'),
 'test_native_retail_armory_smoke_rotation':('tests/test_retail_armory_smoke_rotation.cpp',[[]],'NATIVE_ARMORY_SMOKE_ROTATION_READY','PASS retained-AOT smoke rotation'),
 'test_native_retail_armory_rocks_smoke':('tests/test_retail_armory_rocks_smoke.cpp',[['{original_volume}']],'NATIVE_ARMORY_ROCK_SMOKE_OWNER_READY','PASS actual fixed Armory smoke resource'),
}
anchor='            "test_native_retail_armory_rocks_random": ("tests/test_retail_armory_rocks_random.cpp", [[]]),'
entries='\n'.join('            '+repr(k)+': ('+repr(v[0])+', '+repr(v[1])+'),' for k,v in specs.items())
s=replace_once(s,anchor,anchor+'\n'+entries)
anchor='                "test_native_retail_armory_rocks_random"}:'
s=replace_once(s,anchor,'                "test_native_retail_armory_rocks_random",\n'+',\n'.join('                '+repr(k) for k in specs)+'}:')
anchor='                "test_native_retail_armory_rocks_random": ("NATIVE_ARMORY_ROCKS_RANDOM_READY", "PASS retained-AOT random policy"),'
entries='\n'.join('                '+repr(k)+': ('+repr(v[2])+', '+repr(v[3])+'),' for k,v in specs.items())
s=replace_once(s,anchor,anchor+'\n'+entries)
ast.parse(s)
proposal=O/'verify_native_ssf_animation.py';proposal.write_bytes(s.encode())
(O/'DRIVER_EXTENSION15.diff').write_bytes(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile=str(driver),tofile=str(proposal))).encode())
families={};markers=[]
shorts={'retail_armory_rocks_motion.cpp':'motion','retail_armory_rocks_transform.cpp':'transform','retail_armory_smoke_program.cpp':'smoke_program','retail_armory_smoke_rotation.cpp':'rotation'}
for target,(fixture,argv,ready,positive) in specs.items():
 if target.endswith('_rocks_smoke'):continue
 short=shorts[fixture.split('test_')[1]]
 t=(F/fixture).read_text();assert ready in t and positive in t
 families[short]={'target':target,'fixture':fixture,'argv':argv[0],'ready_marker':ready,'positive_assertion':positive}
 markers.append({'target':target,'fixture':pin(F/fixture),'ready_marker':ready,'positive_assertion':positive})
motion_anchor=R/'motion01/FALSIFIER_ANCHORS_PROPOSED.json';smoke_anchor=R/'smoke-program01/SMOKE_FALSIFIER_ANCHORS_PROPOSED.json'
chosen={
 'primary_height':'independent frozen motion digest',
 'floor_equality':'independent frozen motion digest',
 'removal_equality':'independent frozen motion digest',
 'axis_composition_order':'frozen full-transform digest',
 'row_scale_axis':'frozen full-transform digest',
 'old_positive_carry_refusal':'fixed emission progress',
 'reset_cumulative_time':'reset preserves cumulative time and clears only source reset fields',
 'size_authored_literal':'independent smoke program hash',
 'uv_hold_threshold_tie':'independent smoke program hash',
 'strict_kill_age24':'independent smoke program hash',
 'source_fade_slope':'independent smoke program hash',
 'origin_addition':'independent smoke program hash',
 'rotation_reduce_step':'independent allphase original sine/cosine hash',
 'rotation_cosine_sign':'independent allphase original sine/cosine hash',
}
plants=[];joins=[]
for anchors in [motion_anchor,smoke_anchor]:
 for a in json.loads(anchors.read_bytes())['plants']:
  if a['name'] not in chosen:continue
  basename=Path(a['file']['path']).name;source='runtime/src/native/'+basename;family=shorts[basename];fixture=F/families[family]['fixture'];text=(F/source).read_text()
  assert text.count(a['before'])==1,(a['name'],text.count(a['before']))
  assert chosen[a['name']] in fixture.read_text(),a['name']
  row={'name':'armory_'+a['name'],'family':family,'source':source,'before':a['before'],'after':a['after'],'expected_exit':1,'expected_assertion':chosen[a['name']]}
  plants.append(row);joins.append({'name':row['name'],'source':pin(F/source),'fixture':pin(fixture),'unique_before_count':1,'original_agent_anchor':a,'anchor_receipt':pin(anchors),'expected_assertion':chosen[a['name']],'status':'STATICALLY_INSPECTED_NOT_EXECUTED'})
assert len(plants)==14
plan={'schema':'mkar.native-ssf-animation.source-plans.v1','families':families,'plants':plants,'authentic_retail_binding':'OPEN: source-derived retained-AOT numerical component policies; no physical EE/VU/raster, full FX/Main or whole-game claim','status':'PROPOSED_STATIC_VALIDATION_ONLY_NO_PLANTS_EXECUTED'}
save('NUMERIC_PLANT_PLAN15.json',plan);save('PLANT_SOURCE_JOINS15.json',{'plants':joins,'source_pins_required':markers,'fixture_mutations':0})
owner=R/'owner01/proposal/tests/test_retail_armory_rocks_smoke.cpp';ot=owner.read_text();target='test_native_retail_armory_rocks_smoke';fixture,argv,ready,positive=specs[target];assert ready in ot and positive in ot
save('PENDING_CLIENT_ADMISSION15.json',{'owner':{'status':'D_PROPOSAL_REVIEWED_WAIT_CANONICAL_ADOPTION_AND_FOCUSED_RECEIPT','target':target,'fixture':fixture,'argv':argv[0],'ready_marker':ready,'positive_assertion':positive,'reviewed_proposal':pin(owner),'canonical_fixture_exists':(F/fixture).is_file()},'combined_gpu':{'status':'BLOCKED_WAIT_ACTUAL_FIXTURE_TARGET_MARKERS','argv_required':['{original_volume}','{output}'],'reason':'No actual combined rock/smoke GPU source was present during inventory. Do not invent target, fixture, markers, assertions or register an uninspected family. Existing repo_file/receipt/marker checks must refuse missing or unpinned files.'}})
save('EXTENSION_RECEIPT15.json',{'status':'D_ONLY_STATIC_EXTENSION_AND_14_RUNTIME_PLANTS_READY_NOT_EXECUTED','original_driver':pin(driver),'proposal_driver':pin(proposal),'driver_diff':pin(O/'DRIVER_EXTENSION15.diff'),'plan':pin(O/'NUMERIC_PLANT_PLAN15.json'),'joins':pin(O/'PLANT_SOURCE_JOINS15.json'),'pending_clients':pin(O/'PENDING_CLIENT_ADMISSION15.json'),'provenance':[pin(R/'motion01/DELIVERABLES.json'),pin(R/'smoke-program01/SMOKE_PROGRAM_DELIVERABLES.json'),pin(motion_anchor),pin(smoke_anchor)],'schemas_unchanged':['mkar.native-ssf-animation.focused-build.v1','mkar.native-ssf-animation.source-plans.v1','mkar.native-ssf-animation.falsification.v2'],'build_receipt_observation':{'connected04_BUILD':'status PASS_CONNECTED_BUILD_ONLY; no focused-build.v1 schema; not acceptable to this verifier without a newly inspected focused receipt','must_pin':['All selected runtime/header/fixture sources, including unchanged REQUIRED animation basis sources.','Compiler, Ninja, CMakeCache.txt, build.ninja, SDL2.dll, each canonical fixture/runtime object and target .exe.','Every actual compiler dependency and actual link .a/.obj/.o/.dll input.','Actual original MKDA.PAK hash checked by existing driver; Armory lighting asset remains required only for existing named lighting families.']},'preserved_guards':['Only pinned runtime/src/native C++ mutation; fixture byte clone never edited.','Unique before-site, existing exact immutable assertion, required READY stdout, expected exit1 and expected assertion stderr.','Compiler/link failure, timeout or missing READY never counts as rejection.','Actual recipes/dependency closure/private objects and binaries before/after remain authenticated; canonical source hashes must not change.','Sequential private compilers, D-only outputs/temp/cache and no canonical build/oracle/native credit.'],'limits':['Assertion choice is source-inspected expectation, not observed mutation result; root must run all positive and planted cases after correct focused receipt.','Owner family cannot execute until actual canonical fixture/CMake target/receipt exist.','GPU admission intentionally pending actual client bytes; no false completion.'],'canonical_edits':0,'builds':0,'test_runs':0,'model_requests':0})
print(json.dumps(pin(O/'EXTENSION_RECEIPT15.json'),indent=2))
