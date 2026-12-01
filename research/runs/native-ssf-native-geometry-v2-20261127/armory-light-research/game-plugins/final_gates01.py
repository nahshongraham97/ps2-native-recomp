from pathlib import Path
import argparse,ast,csv,hashlib,importlib.util,json,os,shutil,subprocess,sys
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
Q=Path(r'D:\Codex\work\mkar-native-queue-completion-20261201')
O=R/'final-gates01'
BOOKKEEPING_OBSERVATIONS=[]
CHECKER='tools/research/verify_native_render_definitions.py'
CHECKER_BEFORE='6d116e61e36668ec34104eb4983d832c230299f72ceae09f2f2da876aacd751e'
CHECKER_AFTER='eb22fcb417d3ef93eb518551f6de85ff1e05f8607e5f1cad84637dc296fabd1b'
FIX_SHA='db148b2c0da09dbe83999ce8ba37151d4ac6ee8ce731b3033465e59921adc9c9'
PATHS=dict(baseline='baseline-after01/RESULT.json',focus='focused-01/RESULT.json',plants='falsification02/RESULT.json',all='all-02/RESULT.json',notifications='notifications-falsification01/RESULT.json',auxiliary='auxiliary-falsification01/RESULT.json',auxiliary_recheck='auxiliary-falsification01/INDEPENDENT_RECHECK.json',prototype='prototype-refresh-02/VERIFICATION.json',validation='validation-01/RESULT.json',headless='headless-01/RESULT.json',negative='negative-01/RESULT.json')
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4<<20),b''):h.update(b)
 return h.hexdigest()
def pin(p):p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def save(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n',newline='\n')
def verify_pin(x):
 p=Path(x['path']);assert p.is_file(),p
 assert sha(p)==x['sha256'],p
 if 'bytes' in x:assert p.stat().st_size==x['bytes'],p
 return p

def checker_delta():
 p=R/'falsifier-quote-search-fix01/FIX_RECEIPT01.json';assert sha(p)==FIX_SHA
 d=read(p);assert d['before']['sha256']==CHECKER_BEFORE and d['after']['sha256']==CHECKER_AFTER
 assert Path(d['after']['path']).resolve()==(F/CHECKER).resolve() and sha(F/CHECKER)==CHECKER_AFTER
 verify_pin(d['before']);verify_pin(d['after']);verify_pin(d['diff'])
 return pin(p)

def source_map(p,allow_focus_suffix=False):
 d=read(p);assert isinstance(d,dict) and d
 changes=[];review=read(R/'suffix-fixture-repair01/INDEPENDENT_REVIEW01.json')
 assert sha(R/'suffix-fixture-repair01/INDEPENDENT_REVIEW01.json')=='045ee238aa2da5bc857e4f523894375bcc5774714b0cb97fdd563f0a37990bb0'
 fixtures={Path(x['after']['path']).relative_to(F).as_posix():x for x in review['files']}
 for n,h in d.items():
  assert not Path(n).is_absolute() and '..' not in Path(n).parts,n
  current=sha(F/n) if (F/n).is_file() else None
  if current==h:continue
  if n==CHECKER and h==CHECKER_BEFORE and current==CHECKER_AFTER:
   changes.append(dict(path=n,before=h,after=current,reason='exact reviewed checker-only -iquote fix; no compiled input exception'));continue
  if allow_focus_suffix and n in fixtures:
   x=fixtures[n];assert h==x['before']['sha256'] and current==x['after']['sha256']
   # These four renderer fixture TUs are outside the focused four targets.
   assert Path(n).stem not in {'test_retail_render_definitions','test_retail_renderer_profiles','test_retail_renderer_core','test_native_headless_entry_run'}
   changes.append(dict(path=n,before=h,after=current,reason='reviewed suffix-only fixture update; fresh all02+baseline exercise this epoch'));continue
  raise AssertionError(('Unapproved manifest delta',str(p),n,h,current))
 return dict(manifest=pin(p),paths=len(d),explicit_epoch_deltas=changes)

def check_cases(d,count,positives,require_fixture_object,receipt_path):
 assert d['fixture_mutations']==d['oracle_runs']==d['native_credit_added']==0
 assert d['changed_inputs']==[]
 assert len(d['cases'])==count+positives
 assert sum(x['expected_assertion'] is None for x in d['cases'])==positives
 for x in d['cases']:
  assert x['status']=='PASS_EXPECTED_ASSERTION'
  for name in ('source','object','binary'):verify_pin(x[name])
  if require_fixture_object:verify_pin(x['fixture_object'])
  for dependency in x['compiled_dependencies']:verify_pin(dependency)
  run=x['run'];assert not run['timed_out'] and run['exit_code']==(0 if x['expected_assertion'] is None else 1)
  log=verify_pin(run['log']).read_text(errors='replace')
  if x['expected_assertion'] is not None:assert x['expected_assertion'] in log
 for command in d['commands']:
  assert not command['timed_out']
  # Expected source-plant assertion runs exit1; all tool/compiler/link invocations must exit0.
  if Path(command['argv'][0]).name.startswith('test_'):assert command['exit_code'] in (0,1)
  else:assert command['exit_code']==0
  verify_pin(command['log'])
 # Only two exact native Ninja bookkeeping paths may be reported post hoc.
 # Original within-run changed_inputs[] above remains required and unchanged.
 # This exception is not a source/object/lib/exe/recipe/SDK/input exception.
 baseline_before=read(R/'baseline-after01/ARTIFACTS_BEFORE.json')
 baseline_after=read(R/'baseline-after01/ARTIFACTS_AFTER.json')
 allowed={(R/'build/.ninja_deps').resolve():'.ninja_deps',(R/'build/.ninja_log').resolve():'.ninja_log'}
 notifications=read(R/'notifications-falsification01/RESULT.json')
 historical=[];strict_count=0
 for p,h in d['locked'].items():
  path=Path(p);current=sha(path)
  if current==h:strict_count+=1;continue
  name=allowed.get(path.resolve())
  assert name is not None,('Locked non-bookkeeping input changed',p,h,current)
  previous=baseline_before[name];following=baseline_after[name]
  assert set(previous)==set(following)=={'bytes','sha256'}
  if count==14:assert h==previous['sha256'],'New14 lock does not join baseline-before bookkeeping pin'
  notif_lock=next((value for key,value in notifications['locked'].items() if Path(key).resolve()==path.resolve()),None)
  historical.append(dict(path=str(path.resolve()),measured_lock_sha256=h,current=pin(path),baseline_before=previous,baseline_after=following,notification_measured_lock_sha256=notif_lock,baseline_after_equals_current=following['sha256']==current,scope='Post-hoc mutable Ninja bookkeeping only; intermediate journal chain not reconstructed. Content is not behavior evidence. Original run changed_inputs=[] remains authoritative.'))
 if count==14:assert strict_count>=1730,'Unexpected non-bookkeeping lock loss'
 BOOKKEEPING_OBSERVATIONS.append(dict(receipt=pin(receipt_path),measured_changed_inputs=d['changed_inputs'],locked_paths=len(d['locked']),current_strict_matches=strict_count,posthoc_bookkeeping_exceptions=historical,baseline_before_receipt=pin(R/'baseline-after01/ARTIFACTS_BEFORE.json'),baseline_after_receipt=pin(R/'baseline-after01/ARTIFACTS_AFTER.json'),limitation='No full intermediate Ninja bookkeeping chain reconstructed. No receipt rewritten, rerun admission or compiled/runtime exception.'))
 return len(d['locked'])

def main():
 parser=argparse.ArgumentParser(description='Strict final game-plugin metadata closeout gates. No builds or game/oracle execution. Requires completed receipts.')
 parser.add_argument('--paths',type=Path,help='Optional explicit JSON path overrides ONLY for known pending receipt names; no expected values/schema overrides')
 args=parser.parse_args();paths=PATHS.copy()
 if args.paths:
  overrides=read(args.paths);assert set(overrides)<=set(paths)
  paths.update(overrides)
 resolved={k:(Path(v) if Path(v).is_absolute() else R/v) for k,v in paths.items()}
 for k,p in resolved.items():
  assert p.resolve().is_relative_to(R.resolve()),(k,p)
  assert p.is_file(),('Required closeout receipt missing',k,p)
 assert not O.exists(),'Preserve any prior final-gate attempt'
 O.mkdir();assert shutil.disk_usage(R).free>=12*(1<<30)
 checker=checker_delta();manifests=[];receipts={k:pin(p) for k,p in resolved.items()}
 b=read(resolved['baseline'])
 assert b['schema']=='mkar.native-game-plugins.after-baseline.v1' and b['status']=='PASS'
 assert b['targets']==59 and b['variants']==b['variants_executed']==b['variants_passed']==65
 assert b['source_changes_during_build_and_run']==[] and b['original_Q_unchanged']
 assert b['live_oracle_runs']==b['game_runs']==b['ledger_delta']==0
 verify_pin(b['source_manifest']);verify_pin(b['final_verifier']);assert b['final_verifier']['sha256']==CHECKER_AFTER
 for name in ('SOURCES_BEFORE.json','SOURCES_AFTER.json'):manifests.append(source_map(resolved['baseline'].parent/name))
 for x in b['results']:assert x['status']=='PASS' and x['exit_code']==x['expected_exit'];verify_pin(x['binary']);verify_pin(x['stdout']);verify_pin(x['stderr'])
 recipes=(resolved['baseline'].parent/'NINJA_RECIPES.stdout.log').read_text(errors='replace');assert Path(CHECKER).name not in recipes
 focus=read(resolved['focus']);assert focus['schema']=='mkar.game-plugins.focused-four.v1' and focus['status']=='PASS'
 assert focus['targets']==focus['targets_executed']==focus['targets_passed']==4 and focus['source_changes']==[] and focus['original_Q_unchanged']
 verify_pin(focus['source_manifest']);manifests.append(source_map(focus['source_manifest']['path'],True))
 expected={'test_native_retail_render_definitions':'PASS_NATIVE_RENDER_DEFINITIONS 292 checks','test_native_retail_renderer_profiles':'PASS_NATIVE_RENDERER_PROFILES 357 checks','test_native_retail_renderer_core':'PASS_NATIVE_RENDERER_REGISTRY_ERROR_DOMAIN_SOURCE','test_native_headless_entry_run':'PASS_REQUIRED_1CDBE0_STOP'}
 assert {x['target'] for x in focus['results']}==set(expected)
 for x in focus['results']:
  assert x['status']=='PASS' and x['exit_code']==0;verify_pin(x['binary']);verify_pin(x['stdout']);verify_pin(x['stderr'])
  assert expected[x['target']] in '\n'.join(x['actual_summary'])
 plants=read(resolved['plants']);assert plants['schema']=='mkar.render-definitions.falsification.v1' and plants['status']=='PASS_RENDER_DEFINITIONS_AND_PROFILES_FALSIFICATION'
 assert plants['source_plant_count']==14 and plants['private_positive_count']==2
 locked_new=check_cases(plants,14,2,True,resolved['plants'])
 a=read(resolved['all']);assert a['status']=='PASS' and a['clients_total']==a['clients_passed']==len(a['client_results'])==31
 ap=resolved['all'].parent/'SOURCE_FILES.json';assert sha(ap)==a['source_manifest_sha256'];manifests.append(source_map(ap))
 for x in a['client_results']:assert x['status']=='PASS' and x['exit']==0 and sha(x['argv'][0])==x['executable_sha256']
 nf=read(resolved['notifications']);assert nf['schema']=='mkar.renderer-notifications.falsifier.v1' and nf['status']=='PASS_NOTIFICATION_HELPER_FALSIFICATION'
 assert nf['source_plant_count']==9 and nf['positive_count']==1
 locked_notifications=check_cases(nf,9,1,False,resolved['notifications'])
 aux=read(resolved['auxiliary']);assert aux['status']=='PASS_FOCUSED_AUXILIARY_TEXTURE20_FALSIFICATION'
 assert aux['source_plant_count']==20 and aux['private_positive_count']==1 and aux['source_changes']==aux['locked_input_changes']==[]
 assert aux['fixture_mutations']==aux['canonical_edits']==aux['oracle_runs']==aux['native_credit_added']==0
 assert read(resolved['auxiliary_recheck'])['locked_changes']==[]
 # Auxiliary controller owns its strict generic driver closure and independent rehash.
 verify_pin(aux['driver_result']);verify_pin(aux['focused_receipt'])
 for name in ('headless','negative'):
  d=read(resolved[name]);assert d['status']=='PASS' and d['exit']==0 and d['game_run'] is False
  sm=resolved[name].parent/'SOURCE_FILES.json';assert sha(sm)==d['source_manifest_sha256'];manifests.append(source_map(sm))
  assert sha(d['argv'][0])==d['executable_sha256']
 validation=read(resolved['validation']);assert validation['status']=='PASS' and validation['all_temporary_c_writes_restored']
 assert sha(P/'research/runs/test_full_existence_validation.py')==validation['original_checker_sha256']
 proto=read(resolved['prototype']);assert proto['status']=='PASS'
 assert Path(proto['external_build_dir']).resolve()==(R/'build').resolve()
 assert proto['binary_path']=='b/test_phase5_generated_transform.exe'
 assert sha(R/'build/test_phase5_generated_transform.exe')==proto['binary_sha256']
 # refresh_prototypes02.py explicitly authors b/native-overlay-initializers/
 # keys from this actual external build's transform_proof outputs; they are
 # logical D-build aliases, not source checkout F/b paths.
 proof_path=R/'build/native-overlay-initializers/transform_proof.json'
 assert sha(proof_path)==proto['proof_sha256'];proof=read(proof_path)
 aliases={'b/native-overlay-initializers/'+name:(R/'build/native-overlay-initializers'/name) for name in proof['outputs']}
 seen_aliases=[]
 for n,h in proto['source_sha256'].items():
  if n.startswith('b/'):
   assert n in aliases,('Unknown prototype build alias',n)
   original=n.removeprefix('b/native-overlay-initializers/')
   assert h==proof['outputs'][original] and sha(aliases[n])==h
   seen_aliases.append(dict(alias=n,actual=pin(aliases[n])))
  else:assert sha(F/n)==h
 assert set(x['alias'] for x in seen_aliases)==set(aliases)
 save('PROTOTYPE_BUILD_ALIASES.json',dict(status='PASS_EXPLICIT_EXTERNAL_BUILD_ALIASES',verification=pin(resolved['prototype']),authoring_controller=pin(R/'refresh_prototypes02.py'),proof=pin(proof_path),aliases=seen_aliases,source_checkout_b_not_used=True))
 audit=read(R/'source-audit01/RESULT.json');assert audit['status']=='PASS_BOUNDED_NATIVE_CORE_SOURCE_OBJECT_AUDIT'
 assert audit['counts']['source_files']==18 and audit['counts']['objects']==15
 assert audit['source_matches']==audit['object_symbol_matches']==[]
 for x in audit['source_files']:verify_pin(x)
 # Object hashes here are independently retained audit epoch, not rebuilt-source equivalence.
 verify_pin(audit['controller']);verify_pin(audit['commands'])
 spec=importlib.util.spec_from_file_location('existing_protection',Path(r'D:\Codex\work\mkar-retail-light-producers-20261130/native_final_gates02.py'))
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 protected=m.protection();assert protected['protected_files']==4730;save('PROTECTION.json',protected)
 temp=O/'temp';temp.mkdir();env=dict(os.environ,TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),PYTHONDONTWRITEBYTECODE='1');checks=[]
 for name,argv,code,token in [('cpu-raster',['tools/acceptance/check_acceptance.py','--audit-cpu-raster','--checkout',str(F)],0,'0 violations'),('acceptance-open',['tools/acceptance/check_acceptance.py'],1,'acceptance.json required'),('sync',['tools/research/sync_verify.py'],0,'All 14 ledger artifacts and 3 synced docs match')]:
  x=subprocess.run([sys.executable,'-B',*argv],cwd=P,env=env,capture_output=True);log=O/(name+'.log');log.write_bytes(x.stdout+x.stderr)
  assert x.returncode==code and token.encode() in x.stdout,(name,x.returncode,x.stdout[-1000:],x.stderr[-1000:]);checks.append(dict(name=name,exit_code=x.returncode,log=pin(log)))
 sys.path.insert(0,str(P/'tools/research'));from generate_ledgers import validate_current_docs;from aot_inventory import verify_transformed_functions
 validate_current_docs(P);rows=list(csv.DictReader((P/'research/ledger/functions.csv').open(newline='')))
 counts=dict(verified_owners=sum(x['ownership_status'].startswith('verified-') for x in rows),transformed=len(verify_transformed_functions(P,read(P/'research/ledger/aot_coverage_inventory.json'),rows)),native=read(P/'research/ledger/function_classification_inventory.json')['credited_total'])
 assert counts==dict(verified_owners=20,transformed=2,native=236)
 for root in (P,F):
  assert subprocess.check_output(['git','branch','--show-current'],cwd=root,text=True).strip()=='main'
  subprocess.run(['git','-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--check'],cwd=root,check=True,capture_output=True)
 save('POSTHOC_NINJA_BOOKKEEPING.json',dict(status='REPORTED_EXACT_TWO_PATHS_ONLY',observations=BOOKKEEPING_OBSERVATIONS,original_receipts_rewritten=False,compiled_input_exceptions=0,behavior_evidence=False))
 save('RESULT.json',dict(status='PASS_NATIVE_GAME_PLUGIN_METADATA_PREFIX_CLOSEOUT',receipts=receipts,source_manifests=manifests,explicit_unused_checker_delta=checker,baseline_targets=59,baseline_variants=65,focused_clients=4,component_clients=31,new_source_plants=14,retained_notification_plants=9,retained_auxiliary_plants=20,private_positives=4,locked_new_inputs=locked_new,locked_notification_inputs=locked_notifications,posthoc_ninja_bookkeeping=pin(O/'POSTHOC_NINJA_BOOKKEEPING.json'),checks=checks,ledger=counts,ledger_delta=0,protected=pin(O/'PROTECTION.json'),connected_headless_frontier='REQUIRED1CDBE0_BEFORE1861B0',direct_reset_component_frontier='REQUIRED126F90',game_frames=0,movie_frames=0,audio='NONE',oracle_runs=0,whole_game_acceptance='OPEN',scope='Pending registration metadata and explicit diagnostic source separation only; no rights/factory/EngineStart/queue success admission.',controller=pin(__file__)))
 print('PASS_NATIVE_GAME_PLUGIN_METADATA_PREFIX_CLOSEOUT',counts,flush=True)
if __name__=='__main__':main()
