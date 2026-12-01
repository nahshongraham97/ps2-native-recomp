"""Read-only final registry-fix evidence gate. No tests, generators or Git writes."""
from pathlib import Path
import argparse,csv,gzip,hashlib,io,json,re,shutil,subprocess
D=Path(__file__).resolve().parent;Q=D.parent;R=Q.parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
CORE='runtime/src/native/retail_renderer_core.cpp';HEADER='runtime/include/mka/retail_renderer_core.hpp';FIXTURE='tests/test_retail_renderer_registry_admission.cpp'
REQUIRED={'before','after','falsifier','source_review','independent_review','build_epochs','configure','focused','baseline','all','coordinator_delivery','headless','negative','validation','followups','protection','prototype','prototype_update','transformed_verifier','generation_correction','artifacts_current'}
SCHEMAS={'configure':'mkar.registry-only.configure.v1','focused':'mkar.registry-only.focused.v1','baseline':'mkar.registry-only.baseline.v1','all':'mkar.registry-only.all31.v1','followups':'mkar.registry-only.followups.v1','prototype_update':'mkar.prototype-measurement-only.update.v1'}
DOCS=['AGENTS.md','HANDOFF.md','PORT_STATUS.md','README.md','ROADMAP.md','TASK_BOARD.md']
SOURCE_ALLOW=DOCS+['cmake/native_game.cmake',CORE,FIXTURE,'tools/research/verify_native_renderer_registry_admission.py','research/runs/native-ssf-native-geometry-v2-20261127.json','research/ledger/functions.csv','research/ledger/ported_function_evidence.json','research/ledger/aot_coverage_inventory.json']
PARENT_ALLOW=DOCS+['research/ledger/functions.csv','research/ledger/ported_function_evidence.json','research/ledger/aot_coverage_inventory.json']
def need(v,m):
 if not v:raise RuntimeError(m)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):
 p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def checkpin(r):
 p=Path(r['path']);need(p.is_file() and sha(p)==r['sha256'],'pinned input '+str(p));return p
def save(p,d):
 with Path(p).open('x',encoding='utf-8',newline='\n') as f:json.dump(d,f,indent=2);f.write('\n')
def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
def source_map(row):
 p=checkpin(row);m=read(p)
 for n,h in m.items():
  if n.startswith(('runtime/','tests/','cmake/')) and Path(n).suffix in ('.cpp','.hpp','.h','.inc','.cmake'):
   need((F/n).is_file() and sha(F/n)==h,'actual compiled source epoch '+n)
 return pin(p)
def phase_rows(d,name):
 rows=d['client_results'] if name=='all' else d['results']
 for r in rows:
  need(r['status']=='PASS','actual passing case')
  if name=='all':need(r['exit']==0 and sha(r['argv'][0])==r['executable_sha256'],'actual all31 binary/exit')
  else:
   need(r['exit_code']==r['expected_exit'],'actual expected exit')
   for k in ['binary','stdout','stderr']:checkpin(r[k])
 return rows
def runcheck_log(path,d):
 candidates=[path.parent/'output.log',path.parent/'output.log.gz'];matches=[]
 for p in candidates:
  if not p.is_file():continue
  raw=p.read_bytes();raw=gzip.decompress(raw) if p.suffix=='.gz' else raw
  if hashlib.sha256(raw).hexdigest()==d['log_sha256']:matches.append((p,raw))
 need(len(matches)==1,'exact run_check uncompressed log digest')
 p,raw=matches[0];need(hashlib.sha256(raw).hexdigest()==d.get('uncompressed_log_sha256',d['log_sha256']),'uncompressed actual log pin');return raw.decode(errors='replace'),pin(p)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--inputs',type=Path,required=True);ap.add_argument('--out-dir',type=Path,required=True);a=ap.parse_args();out=a.out_dir.resolve()
 need(out.drive.upper()=='D:' and not out.exists() and shutil.disk_usage(R).free>=12*(1<<30),'fresh D-only output +12GiB reserve')
 inputs=read(a.inputs);need(inputs['schema']=='mkar.registry-bug.final-inputs.v1' and set(inputs['receipts'])==REQUIRED,'closed final input catalogue')
 rows=inputs['receipts'];need(all(r['state']=='VERIFIED' for r in rows.values()),'unfinished gates refuse before output')
 paths={n:checkpin(r) for n,r in rows.items()};data={n:read(p) for n,p in paths.items()}
 for n,s in SCHEMAS.items():need(data[n].get('schema')==s,'actual schema '+n)
 for n in REQUIRED-{'before','generation_correction','artifacts_current'}:need(str(data[n].get('status','')).startswith('PASS'),'actual passing receipt '+n)
 need(data['before']['status']=='PASS_EXPECTED_BEFORE_FIX_ASSERTION' and data['after']['status']=='PASS_FIXED_REGISTRY_AND_EXISTING_CORE','historical controls')
 delivery=data['coordinator_delivery'];need(delivery['schema']=='mkar.registry-only.completed-delivery.v2' and delivery['status']=='PASS_REGISTRY_FIX_BUILD_AND_COMPONENTS' and delivery['source_changes']==[] and delivery['old_build_files']==1072 and delivery['old_build_unchanged'] is True,'actual successful coordinator join')
 need({r['sha256'] for r in delivery['successful_receipts']}=={rows[n]['sha256'] for n in ['configure','focused','baseline','all']},'same actual successful phase receipts')
 for n in ['hydration','reproduce_aot_pipeline','generate_ledgers']:need(delivery[n]==0,'no user-skipped entrypoint in coordinator')
 correction=data['generation_correction'];need(correction['publish_files'],'append-only actual generation correction required')
 for r in correction['publish_files']:
  p=checkpin(r);need(p.resolve().is_relative_to(Q.resolve()) and p.suffix in ('.json','.py','.log','.gz','.txt') and '.private.' not in p.name,'correction publishes authored metadata/logs only')
 generation=read(checkpin(correction['authoritative_correction']))
 need(generation['user_skipped_script_invocations_found']==0 and generation['full_retail_AOT_or_VU_generator_invocations_found']==0,'actual three skipped entrypoints/full-retail codegen absent')
 need(generation['counts']['actual_generator_invocations']>=8 and generation['counts']['unique_generator_recipes']==4 and generation['counts']['retained_AOT_units']==395 and generation['counts']['retained_AOT_table']==1,'disclosed limitedDgeneration calls;395+table retained')
 need(sha(R/'registry-before-fix01/executable-before.exe')==data['before']['binary']['sha256']=='4e261a8b952a4f3cae12fcd7593d1dfffe042b27cb25d228224860969cd41234','private before binary')
 need(data['after']['binary']['sha256']=='256a429c22a826573d90a0eeb1b425d7f99123cc9f52481cd25b7665ada297af','historical after binary pin only; not current-build alias')
 need(data['after']['measured_counts']==dict(checks=244,allocation_positions=4,observers=16,allocation_refusals=4),'actual244 fixture')
 need(sha(F/CORE)=='064960926f2986a0af1d2e6ac400c1341b157506771d98dbf5ce38725044845b' and sha(F/FIXTURE)=='0608ac3caa22bab5a5dd464a77fcfb5e08f6809c180fdba17762d684fed9ed45','bug-only implementation/immutable fixture')
 need(sha(F/HEADER)=='1e6e665484506bfb66b0b33082ea09ec4cd6d5ea638e8f204590c0fc02f1c907' and not(F/'runtime/include/mka/retail_world_plugins.hpp').exists(),'World header WIP remains private')
 preserved=read(Q/'world-wip-preserved01/RECEIPT01.json')
 for r in preserved['files']:
  p=Path(r['preserved_path']);need(sha(p)==r['sha256'] and p.stat().st_size==r['bytes'],'preserved unbuilt World draft')
 manifests=[]
 for n in ['configure','focused','baseline','all']:
  d=data[n];need(d['status']=='PASS' and d['source_changes']==[] and d['old_build_unchanged'] is True,'coordinator phase +old1072 unchanged '+n);manifests.append(source_map(d['source_manifest']))
 need(data['focused']['build']['exit_code']==0 and data['baseline']['build']['exit_code']==0,'actual native target builds completed')
 need(data['configure']['exit_code']==0,'actual configure')
 for k in ['compiler','cmake','ninja']:checkpin(data['configure']['tools'][k])
 need((data['focused']['build_targets'],data['focused']['targets_executed'],data['focused']['targets_passed'])==(6,5,5),'actual6target5client focus');focused=phase_rows(data['focused'],'focused')
 need((data['baseline']['targets'],data['baseline']['variants'],data['baseline']['variants_executed'],data['baseline']['variants_passed'])==(59,65,65,65),'actual59/65');phase_rows(data['baseline'],'baseline')
 need((data['all']['clients_passed'],data['all']['clients_total'])==(31,31),'actual31clients');need(len(phase_rows(data['all'],'all'))==31,'actual31rows')
 failed_all=read(Q/'BUILD_AND_TEST_RESULT01.json');failed_clients=[read(Q/('all-01/CLIENT_'+str(i)+'.json'))for i in range(10)];need(failed_all['status']=='FAIL_PRESERVED' and sum(r['status']=='PASS'for r in failed_clients)==9 and failed_clients[-1]['name']=='test_native_retail_renderer_images' and failed_clients[-1]['exit_code']==1,'earlier all01 harness failure retained, not overwritten')
 focused_head=next(r for r in focused if r['name']=='test_native_headless_entry_run');text=Path(focused_head['stdout']['path']).read_text();need('PASS_REQUIRED_1CDBE0_STOP' in text and 'zero game/movie frames' in text,'focused actual Main stop +zero frames')
 run_logs=[]
 for n in ['headless','negative']:
  d=data[n];expected_target='test_native_headless_entry_run' if n=='headless' else 'test_native_startup_missing_bindings'
  need(d['status']=='PASS' and d['exit']==0 and d['game_run'] is False and d['phase']=='client' and len(d['argv'])==1 and Path(d['argv'][0]).stem==expected_target,'fresh explicit client followup '+n);need(sha(d['argv'][0])==d['executable_sha256'],'followup actual binary')
  sp=paths[n].parent/'SOURCE_FILES.json';need(sha(sp)==d['source_manifest_sha256'],'followup source snapshot');manifests.append(source_map(pin(sp)));text,lp=runcheck_log(paths[n],d);run_logs.append(lp)
  if n=='headless':need('PASS_REQUIRED_1CDBE0_STOP' in text and 'zero game/movie frames' in text and '1 distinct placeholders/1 calls' in text,'exact one Mainstop1CDBE0 before1861B0')
 v=data['validation'];need(v['status']=='PASS' and v['all_temporary_c_writes_restored'] is True and v['generator_entrypoints_executed'] is False and v['generation_calls']==[],'fresh fullvalidation/restored C writes/no skipped generation')
 need(all(not r['blocked'] for r in v['generation_processes']),'validation process guard admits no skipped entrypoint')
 checker=v.get('current_checker_sha',v.get('original_checker_sha256'));need(checker==sha(P/'research/runs/test_full_existence_validation.py'),'actual strict validator identity')
 follow=data['followups'];steps=follow['steps'];need(steps,'actual followup commands')
 forbidden={'hydrate_retail_inputs.py','reproduce_aot_pipeline.py','generate_ledgers.py'}
 for r in steps:
  need(not any(Path(x).name in forbidden for x in r['argv']),'no skipped generator entrypoint executed')
  acceptance_open=any(Path(x).name=='check_acceptance.py' for x in r['argv']) and '--audit-cpu-raster' not in r['argv']
  need(r['exit_code']==(1 if acceptance_open else 0),'actual followup expected exit')
  logs=[r[k] for k in ['stdout','stderr','log'] if k in r]
  need(logs,'actual followup log pins')
  for log in logs:checkpin(log)
 proto=data['prototype'];update=data['prototype_update'];need(proto['status']=='PASS' and proto['audit_only'] is True and proto['native_source_generation'] is False,'existing native transform outputs audited only')
 need(update['status']=='PASS_MEASUREMENT_ONLY_TWO_TRANSFORMS' and update['verified_transformed_count']==2 and update['semantic_inventory_difference']=='memory_abi_transform.measurement ONLY' and update['credit_delta']==0,'fresh read-only transformed verifier outcome after measurement-only update')
 need(update['receipt']['sha256']==rows['prototype']['sha256'] and update['baseline']['sha256']==rows['baseline']['sha256'] and update['verified_functions']==proto['functions'],'fresh audit/verifier/baseline joined')
 checkpin(update['proof'])
 for r in update['current_inventories']:checkpin(r)
 latest=data['transformed_verifier'];need(latest['status']=='PASS_CURRENT_VERIFIER_TWO_TRANSFORMS_AFTER_FINAL_GENERATION_APPENDIX' and latest['verified_transformed_count']==2 and latest['source_or_metadata_changes']==0,'actual supplemental final verifier05');checkpin(latest['inventory']);checkpin(latest['authoritative_correction']);checkpin(latest['current_delivery'])
 verified=read(Q/'ledger-review01/FRESH_VERIFICATION04.json');need(verified['inventory']==latest['inventory'],'supplemental05 and full04 share unchanged current inventory');need(verified['schema']=='mkar.prototype-fresh-readonly-verification.v1' and verified['status']=='PASS_CURRENT_UNCHANGED_VERIFIER_TWO_TRANSFORMS' and verified['counts']==dict(verified_owners=20,transformed=2,native=236),'actual fresh unchanged transformed verifier')
 need(verified['receipt']['sha256']==rows['prototype']['sha256'] and verified['updater']['sha256']==rows['prototype_update']['sha256'] and verified['verified_functions']==proto['functions'],'fresh verifier joins append-only audit02 +measurement')
 checkpin(verified['inventory']);checkpin(verified['fork_inventory'])
 need(Path(proto['external_build_dir']).resolve()==(R/'build').resolve(),'actual current native prototype build')
 # Preserve old withinrun strict closure; admit later compiled epochs ONLY by
 # the actual final coordinator artifact manifest, not by repinning old rows.
 f=data['falsifier'];need(f['schema']=='mkar.renderer-registry-admission.falsification.v1' and f['status']=='PASS_REGISTRY_ADMISSION_GUARD_FALSIFICATION' and f['changed_inputs']==[] and (f['source_plant_count'],f['private_positive_count'])==(2,1),'strict actual guard plants')
 need(data['independent_review']['actual_result']['sha256']==rows['falsifier']['sha256'],'independent review joins this exact falsifier')
 need(data['build_epochs']['status']=='PASS_IDENTICAL_COMPILE_LINK_ARGS_SELECTED_OBJECT_TIMESTAMP_ONLY_DELTA','explicit selected object epochs')
 artifacts=data['artifacts_current'];epochs=[]
 for name,h in f['locked'].items():
  p=Path(name);now=sha(p) if p.is_file() else None
  if now==h:continue
  need(p.resolve().is_relative_to((R/'build').resolve()),'no source or SDK drift after immutable falsification '+name);rel=p.relative_to(R/'build').as_posix()
  if p.name in ('.ninja_log','.ninja_deps'):
   # Scheduling bookkeeping may advance again during the explicitly recorded
   # followup prebuild. It is not a compiled-input equivalence exception.
   need(p.is_file(),'posthoc Ninja bookkeeping exists')
   epochs.append(dict(path=name,withinrun_sha256=h,coordinator_sha256=artifacts.get(rel,{}).get('sha256'),current_observed_sha256=now,kind='posthoc_ninja_bookkeeping',evidence=rows['followups']));continue
  need(rel in artifacts and artifacts[rel]['sha256']==now,'fresh coordinator artifact epoch '+name)
  epochs.append(dict(path=name,withinrun_sha256=h,current_coordinator_sha256=now,kind='ninja_configuration_metadata' if p.name in ('build.ninja','CMakeCache.txt','rules.ninja') else 'rebuilt_native_artifact'))
 for n in ['cache','build_ninja']:checkpin(data['configure'][n])
 protection=data['protection'];need(protection['status']=='PASS' and protection['protected_files']==4730 and protection['changes']==[],'fresh4730 protected identities')
 tool='tools/research/prove_executed_library_ownership.py';need(sha(F/tool)==protection['untracked_ownership_sha256']=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343' and git(F,'ls-files','--',tool)=='','untracked ownership tool preserved')
 need(sha(P/'research/doc-audit-20261118/inventory.json')==protection['inventory_sha256']=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542','unrelated inventory unchanged')
 counts={}
 for root in [P,F]:
  ledger=list(csv.DictReader((root/'research/ledger/functions.csv').open(newline='')));inventory=read(root/'research/ledger/aot_coverage_inventory.json');count=dict(verified_owners=sum(r['ownership_status'].startswith('verified-') for r in ledger),transformed=update['verified_transformed_count'],native=sum(r['status'] in ('ported','host-replaced','implemented-via-donor') for r in ledger));need(count==dict(verified_owners=20,transformed=2,native=236),'unchanged actual ledger20/2/236');counts=count
  need(inventory['memory_abi_transform']['transformed_count']==2,'recorded transform count matches fresh verifier')
  prior=read_json_git(root,'research/ledger/aot_coverage_inventory.json');cur=json.loads(json.dumps(inventory));prior['memory_abi_transform'].pop('measurement');cur['memory_abi_transform'].pop('measurement');need(prior==cur,'AOT measurement-only delta')
  old=list(csv.DictReader(io.StringIO(git(root,'show','HEAD:research/ledger/functions.csv'))));need(len(old)==len(ledger),'CSV row identities unchanged')
  allowed={'001a3480','001a66a0','001b72b0'}
  for x,y in zip(old,ledger):
   if x!=y:need(x['address'] in allowed and x['module']=='SLUS_214.10' and y==dict(x,evidence_path=y['evidence_path']),'only three source-reference CSV cells')
  old_evidence=read_json_git(root,'research/ledger/ported_function_evidence.json');new_evidence=read(root/'research/ledger/ported_function_evidence.json')
  need(set(old_evidence)==set(new_evidence) and all(old_evidence[n]==new_evidence[n] for n in old_evidence if n not in allowed),'only existing three evidence references relocate')
 for name in ['research/ledger/functions.csv','research/ledger/ported_function_evidence.json','research/ledger/aot_coverage_inventory.json']:need(sha(P/name)==sha(F/name),'parent/fork synchronized '+name)
 # The actual read-only sync command receipt is in followups; it must report
 # the existing14+3 comparison, not execute a copying synchronization mode.
 sync_steps=[r for r in steps if any(Path(x).name=='sync_verify.py' for x in r['argv']) and '--sync-to-fork' not in r['argv']];need(len(sync_steps)==1,'actual read-only sync command')
 sync_text=''.join(Path(sync_steps[0][k]['path']).read_text(errors='replace') for k in ['stdout','stderr','log'] if k in sync_steps[0]);need('All 14 ledger artifacts and 3 synced docs match' in sync_text,'actual14artifact/3doc sync result')
 for root,allowed in [(F,set(SOURCE_ALLOW)),(P,set(PARENT_ALLOW))]:
  need(git(root,'branch','--show-current')=='main','main only');changed=set(git(root,'diff','--name-only').splitlines());need(changed<=allowed,'bug-only explicit Git scope '+str(sorted(changed-allowed)))
 out.mkdir(parents=True)
 save(out/'POSTHOC_BUILD_EPOCHS.json',dict(status='EXPLICIT_COORDINATOR_REBUILD_EPOCH_NOT_OLD_RECEIPT_REPIN',historical_falsifier=rows['falsifier'],selected_object_comparison=rows['build_epochs'],coordinator_artifacts=rows['artifacts_current'],changes=epochs,withinrun_changed_inputs=[],original_receipts_rewritten=False))
 save(out/'PROTECTION.json',protection)
 report=dict(schema='mkar.registry-bug.final-gate.v1',status='PASS_REGISTRY_ONLY_PUBLICATION_GATES',receipts={n:pin(p) for n,p in paths.items()},source_manifests=manifests,historical_all01_failure=pin(Q/'BUILD_AND_TEST_RESULT01.json'),world_wip_metadata=pin(Q/'world-wip-preserved01/RECEIPT01.json'),posthoc_epochs=pin(out/'POSTHOC_BUILD_EPOCHS.json'),run_logs=run_logs,ledger=counts,protected_files=4730,baseline_targets=59,baseline_variants=65,component_clients=31,focused_build_targets=6,focused_clients=5,registry_checks=244,source_plants=2,private_positives=1,connected_headless_frontier='REQUIRED1CDBE0_BEFORE1861B0',game_frames=0,movie_frames=0,oracle_runs=0,native_credit_delta=0,whole_game_acceptance='OPEN',user_skipped_entrypoints=sorted(forbidden),generation_scope='The three user-skipped entrypoints did not run. Limited existing D native test/reference generation occurred in CMake and is disclosed separately; no blanket zero-generator claim. Audit-only flags describe the later audit itself.',scope='Native registration reentry/lifetime bug only. World source/header/implementation drafts remain D-only; no EngineStart/GPU/gameplay claim.',controller=pin(__file__))
 report['prepublication_heads']={name:git(root,'rev-parse','HEAD') for name,root in [('fork',F),('parent',P)]}
 save(out/'RESULT.json',report);print(json.dumps(pin(out/'RESULT.json'),indent=2))
def read_json_git(root,name):return json.loads(git(root,'show','HEAD:'+name))
if __name__=='__main__':main()
