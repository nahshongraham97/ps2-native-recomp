import pathlib,json,hashlib,time,ctypes,shutil
E=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');O=E/'connected-falsification01';F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp');ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(),15)
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for part in iter(lambda:f.read(4<<20),b''):h.update(part)
 return h.hexdigest()
def pin(p):return {'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size}
def verify(p):assert sha(pathlib.Path(p['path']))==p['sha256'],p['path'];assert pathlib.Path(p['path']).stat().st_size==p['bytes']
start=time.time();r=json.loads((O/'RESULT.json').read_text());assert r['status']=='PASS_FOCUSED_CONNECTED13_FALSIFICATION'
for k in ['driver_result','focused_receipt','sources_before','sources_after','commands']:verify(r[k])
assert r['source_changes']==[]and r['locked_input_changes']==[]and r['fixture_mutations']==0
focused=json.loads((O/'FOCUSED_BUILD_RECEIPT.json').read_text());driver=json.loads((O/'plants/RESULT.json').read_text());plan=json.loads((E/'connected-source-plants01/CONNECTED_CONTROL_PLANT_PLAN02.json').read_text());assert driver['status']=='PASS_NAMED_NATIVE_CAPABILITIES_ONLY'and not driver['source_changes'];assert len(driver['cases'])==16 and driver['positive_count']==3 and driver['source_plant_count']==13
cases=[]
for row in driver['cases']:
 assert row['status']=='PASS_EXPECTED_ASSERTION'
 assert row['artifacts_before_link']==row['artifacts_after_run']
 assert row['binary_before_run']==row['binary_after_run'];verify(row['binary_after_run']);verify(row['fixture_source']);verify(row['fixture_object'])
 run=row['run'];assert not run['timed_out']and run['exit_code']==row['expected_exit'];assert row['required_ready_marker']in run['stdout'];assert row['required_assertion']in(run['stderr']if row['source_mutation']else run['stdout'])
 for build in row['build']:assert build['exit_code']==0 and not build['timed_out']
 if row['source_mutation']:
  m=row['source_mutation'];verify(m['source']);verify(m['clone']);source=pathlib.Path(m['source']['path']).read_text();assert source.count(m['before'])==1;assert pathlib.Path(m['clone']['path']).read_text()==source.replace(m['before'],m['after'],1);assert run['exit_code']==1
 else:assert run['exit_code']==0
 family=plan['families'][next(p['family']for p in plan['plants']if p['name']==row['name'])]if row['source_mutation']else plan['families'][row['name'][len('positive_'):]]
 assert row['fixture_source']['sha256']==sha(F/family['fixture'])
 cases.append({'name':row['name'],'exit_code':run['exit_code'],'expected_assertion_matched':True,'fixture_and_binary_pins_current':True})
locked={str((F/n).resolve()):h for n,h in focused['source_pins'].items()}|focused['artifact_pins'];assert len(locked)==r['locked_input_count']==5005
changes=[]
for i,(p,h)in enumerate(locked.items()):
 if not pathlib.Path(p).is_file()or sha(p)!=h:changes.append(p)
 if(i+1)%1000==0:print('REHASHED',i+1,flush=True)
assert not changes,changes
assert focused['missing_historical_dependency_files']==[]and focused['actual_ninja_dependency_files']==2455 and focused['selected_compile_recipe_count']==8
for rel,h in plan['frozen_source_pins'].items():assert focused['source_pins'][rel]==h and sha(F/rel)==h
assert json.loads((O/'SOURCES_BEFORE.json').read_text())==json.loads((O/'SOURCES_AFTER_ALL.json').read_text())
result={'status':'PASS_INDEPENDENT_CURRENT_HASH_AND_RECEIPT_JOIN','final_result':pin(O/'RESULT.json'),'driver_result':pin(O/'plants/RESULT.json'),'focused_receipt':pin(O/'FOCUSED_BUILD_RECEIPT.json'),'plan02':pin(E/'connected-source-plants01/CONNECTED_CONTROL_PLANT_PLAN02.json'),'canonical_driver':pin(F/'tools/research/verify_native_ssf_animation.py'),'private_driver':pin(O/'STRICT_DRIVER.py'),'focused_positive_count':3,'private_positive_count':3,'source_plant_count':13,'private_cases':cases,'locked_current_files_rehashed':len(locked),'locked_current_changes':changes,'source_pin_count':len(focused['source_pins']),'artifact_pin_count':len(focused['artifact_pins']),'ninja_dependency_files':2455,'selected_compile_recipes':8,'selected_link_recipes':3,'sdk_superset_files':1055,'sequential_compilers':True,'focused_build_max_jobs':3,'affinity_mask':15,'fixture_mutations':0,'native_runtime_test_edits_during_run':0,'oracle_runs':0,'model_calls':0,'native_credit_added':0,'scope_note':'Canonical driver adoption b899 happened before focused source freeze and is separately recorded. Root baseline/all/headless/negative gates are separate receipts; inherited focused receipt limits describe focused evidence only. No whole-game/physicalEE/VU/raster/globalFX claim.','seconds':time.time()-start,'free_D_bytes':shutil.disk_usage(E).free}
(O/'INDEPENDENT_CURRENT_RECHECK.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(pin(O/'INDEPENDENT_CURRENT_RECHECK.json')));print('ALL_DONE_3_FOCUSED_3_PRIVATE_POSITIVES_13_PLANTS_5005_LOCKED_CURRENT')
