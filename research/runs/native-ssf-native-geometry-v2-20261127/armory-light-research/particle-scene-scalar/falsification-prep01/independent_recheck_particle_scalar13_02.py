"""Independently inspect completed particle-scalar falsification records and rehash inputs.

No compilation, fixture/oracle execution, canonical edits, or artifact repair.
The source/SDK hashes are recomputed from existing files on disk.
"""
from pathlib import Path
import hashlib,json,time
R=Path(r'D:\Codex\work\mkar-particle-scene-scalar-20261201')
O=R/'particle-falsification02'
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
P=R/'falsification-prep01/PARTICLE_SOURCE_PLANT_PLAN02.json'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as stream:
  for part in iter(lambda:stream.read(4<<20),b''):h.update(part)
 return h.hexdigest()
def pin(p):p=Path(p).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)}
def load(p):return json.loads(Path(p).read_bytes())
def same_pin(value):assert pin(value['path'])==value,value['path']
def save(p,value):
 with p.open('x',encoding='utf-8',newline='\n') as stream:stream.write(json.dumps(value,indent=2)+'\n')
start=time.monotonic();result=load(O/'RESULT.json');driver=load(O/'plants/RESULT.json');receipt=load(O/'FOCUSED_BUILD_RECEIPT.json');plan=load(P)
assert result['status']=='PASS_FOCUSED_PARTICLE_SCALAR13_FALSIFICATION'
assert driver['status']=='PASS_NAMED_NATIVE_CAPABILITIES_ONLY'
assert driver['positive_count']==1 and driver['source_plant_count']==13
assert len(driver['cases'])==14 and not driver['source_changes']
assert receipt['exit_code']==0 and receipt['source_changes']==[]
assert load(O/'SOURCES_BEFORE.json')==load(O/'SOURCES_AFTER_ALL.json')
assert result['source_changes']==[] and result['locked_input_changes']==[]
assert result['fixture_mutations']==result['canonical_edits']==result['oracle_runs']==result['native_credit_added']==0
assert not load(O/'LOCKED_BEFORE_DRIVER.json')['changes'] and not load(O/'LOCKED_AFTER_DRIVER.json')['changes']
canonical=load(O/'POSITIVE_RESULT.json');assert canonical['positive_count']==1
for row in canonical['clients']:
 family=plan['families'][row['family']];run=row['run']
 assert run['exit_code']==0 and not run['timed_out']
 same_pin(row['binary']);same_pin(run['stdout']);same_pin(run['stderr'])
 text=Path(run['stdout']['path']).read_text(errors='replace')
 assert family['ready_marker'] in text and family['positive_assertion'] in text
 assert text==row['stdout_verbatim']
locked={str((F/n).resolve()):h for n,h in receipt['source_pins'].items()}|receipt['artifact_pins']
changes=[]
for i,(path,digest) in enumerate(sorted(locked.items()),1):
 if not Path(path).is_file() or sha(path)!=digest:changes.append(path)
 if i%1000==0:print('independent locked hashes',i,'/',len(locked),flush=True)
assert not changes,changes
reference=R/'input-source-review/reference01/REFERENCE_SCALAR_ROWS.tsv'
assert sha(reference)=='f4982ded6599800dbcd6324204531c3be4e240602f07063560d89248df1c20d0'
assert locked[str(reference.resolve())]==sha(reference)
expected={'positive_'+family:{'family':family} for family in plan['families']}
expected.update({p['name']:p for p in plan['plants']})
assert len(expected)==14 and set(expected)=={row['name'] for row in driver['cases']}
fixture_objects={};summary=[]
for row in driver['cases']:
 spec=expected[row['name']];family=plan['families'][spec['family']];mutation='source' in spec
 assert row['status']=='PASS_EXPECTED_ASSERTION'
 assert row['expected_exit']==(1 if mutation else 0)
 assert row['required_assertion']==spec.get('expected_assertion',family['positive_assertion'])
 assert row['required_ready_marker']==family['ready_marker']
 run=row['run'];assert run['exit_code']==row['expected_exit'] and not run['timed_out']
 assert family['ready_marker'] in run['stdout']
 assert row['required_assertion'] in (run['stderr'] if mutation else run['stdout'])
 assert len(row['build'])==(3 if mutation else 2)
 assert all(b['exit_code']==0 and not b['timed_out'] for b in row['build'])
 same_pin(row['fixture_source']);same_pin(row['fixture_object'])
 assert sha(F/family['fixture'])==row['fixture_source']['sha256']
 previous=fixture_objects.setdefault(spec['family'],row['fixture_object'])
 assert row['fixture_object']==previous,'immutable family fixture object changed'
 assert row['artifacts_before_link']==row['artifacts_after_run']
 for item in row['artifacts_after_run']:same_pin(item)
 assert row['binary_before_run']==row['binary_after_run'];same_pin(row['binary_after_run'])
 for b in row['build']:same_pin(b['log'])
 same_pin(run['log'])
 assert Path(run['cwd']).resolve().is_relative_to(Path(r'D:\Codex').resolve())
 if mutation:
  actual=row['source_mutation'];assert actual['before']==spec['before'] and actual['after']==spec['after']
  assert Path(actual['source']['path']).resolve()==(F/spec['source']).resolve()
  same_pin(actual['source']);same_pin(actual['clone'])
  assert Path(actual['clone']['path']).read_text()==(F/spec['source']).read_text().replace(spec['before'],spec['after'],1)
 else:assert row['source_mutation'] is None
 summary.append({'name':row['name'],'status':row['status'],'exit_code':run['exit_code'],'assertion':row['required_assertion'],'compile_and_link_success':True,'fixture_object':row['fixture_object']})
report={'schema':'MKA_PARTICLE_SCALAR_FALSIFIER_INDEPENDENT_RECHECK_V1','status':'PASS_INDEPENDENT_RECORD_AND_ALL_LOCKED_HASH_RECHECK','controller':pin(Path(__file__)),'plan':pin(P),'focused_receipt':pin(O/'FOCUSED_BUILD_RECEIPT.json'),'collector_result':pin(O/'RESULT.json'),'strict_driver_result':pin(O/'plants/RESULT.json'),'canonical_positives':1,'private_positives':1,'actual_cpp_plants':13,'every_compile_and_link_succeeded':True,'all_expected_exit_and_immutable_assertions_present':True,'same_fixture_object_per_family':True,'locked_files_rehashed':len(locked),'locked_changes':changes,'reference_vectors':pin(reference),'required_retained_AOT_rows':2128,'case_summary':summary,'seconds':time.monotonic()-start,'oracle_runs':0,'canonical_edits_by_recheck':0,'native_credit_added':0,'scope':'Selected210570 raw scalar publication/storage/refusal capabilities only; scene writer gates and consumer scheduling, hardware/native gameplay acceptance OPEN.'}
p=O/'INDEPENDENT_RECHECK.json';save(p,report);print(json.dumps({'status':report['status'],'locked_files_rehashed':len(locked),'receipt':pin(p)},indent=2),flush=True)
