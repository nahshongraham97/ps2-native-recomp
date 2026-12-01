from pathlib import Path
import hashlib,json,subprocess,os,sys,csv,importlib.util,shutil
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';O=R/'final-gates01'
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=Path(p).stat().st_size,sha256=sha(p))
def save(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n',newline='\n')
def verify_source_map(p):
 d=read(p);changed={n:(h,sha(F/n)) for n,h in d.items() if sha(F/n)!=h}
 if changed:
  assert Path(p)==R/'baseline-after03/SOURCES_BEFORE.json'
  assert changed=={'tools/research/verify_native_renderer_notifications.py':('f53d8bf82e2449ee6188a6f90e8bc2d41985f4877e2a7f7467ee3ee664d10920','ba7ca6bafcc3f1cb69513ae7d4bba25e5d95ef91e2806e05fb13dd188c9faa02')},changed
  delta=R/'notifications-tool-delta02/TOOL_DELTA_ADDENDUM02.json'
  assert sha(delta)=='04ad33a8c2c0473e3d1134617cf6e0517bd8af350c611d1f2a1a5a5d3b00034a'
  assert read(R/'notifications-falsification03/RESULT.json')['status']=='PASS_NOTIFICATION_HELPER_FALSIFICATION'
  save('BASELINE_UNUSED_TOOL_DELTA.json',dict(status='EXPLICIT_UNUSED_TOOL_CHANGE_TESTED_SEPARATELY',changed=changed,review=pin(delta),native_compiled_source_changes=0,baseline_receipt_rewritten=False))
 return len(d)
def git(root,*args):return subprocess.check_output(['git',*args],cwd=root,text=True).strip()
O.mkdir();assert shutil.disk_usage(R).free>=12*(1<<30)
b=read(R/'baseline-after03/RESULT.json');assert b['status']=='PASS' and b['targets']==59 and b['variants']==b['variants_passed']==65
assert b['source_changes_during_build_and_run']==[] and b['retained_Q_build_unchanged']
verify_source_map(R/'baseline-after03/SOURCES_BEFORE.json')
for row in b['results']:assert sha(row['binary']['path'])==row['binary']['sha256']
focus=read(R/'notifications-focused01/RESULT.json');assert focus['status']=='PASS' and focus['sources_unchanged'] and focus['actual_counts']['constructed_source_derived_vectors']==73
assert sha(focus['binary']['path'])==focus['binary']['sha256']
plants=read(R/'notifications-falsification03/RESULT.json');assert plants['status']=='PASS_NOTIFICATION_HELPER_FALSIFICATION' and plants['source_plant_count']==9 and plants['positive_count']==1 and plants['changed_inputs']==[]
assert all(c['status']=='PASS_EXPECTED_ASSERTION' for c in plants['cases'])
aux=read(R/'auxiliary-falsification02/RESULT.json');assert aux['status']=='PASS_FOCUSED_AUXILIARY_TEXTURE20_FALSIFICATION' and aux['source_plant_count']==20 and aux['private_positive_count']==1 and aux['locked_input_changes']==[] and aux['source_changes']==[]
assert read(R/'auxiliary-falsification02/INDEPENDENT_RECHECK.json')['locked_changes']==[]
a=read(R/'all-01/RESULT.json');assert a['status']=='PASS' and a['clients_total']==a['clients_passed']==29
verify_source_map(R/'all-01/SOURCE_FILES.json')
for row in a['client_results']:assert sha(row['argv'][0])==row['executable_sha256']
for name in ('headless','negative'):
 d=read(R/(name+'-01/RESULT.json'));assert d['status']=='PASS' and d['exit']==0 and not d['game_run'];verify_source_map(R/(name+'-01/SOURCE_FILES.json'));assert sha(d['argv'][0])==d['executable_sha256']
assert read(R/'validation-01/RESULT.json')['status']=='PASS'
assert read(R/'validation-01/RESULT.json')['all_temporary_c_writes_restored']
assert read(R/'prototype-refresh-02/VERIFICATION.json')['status']=='PASS'
assert read(R/'source-audit01/RESULT.json')['status']=='PASS_SCOPED_TYPED_NOTIFICATION_PREFIX_SOURCE_OBJECT_AUDIT'
spec=importlib.util.spec_from_file_location('protection',Path(r'D:\Codex\work\mkar-retail-light-producers-20261130/native_final_gates02.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
protected=m.protection();assert protected['protected_files']==4730;save('PROTECTION.json',protected)
env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1');checks=[]
for name,args,expected,token in [('cpu-raster',['tools/acceptance/check_acceptance.py','--audit-cpu-raster','--checkout',str(F)],0,'0 violations'),('acceptance-open',['tools/acceptance/check_acceptance.py'],1,'acceptance.json required'),('sync',['tools/research/sync_verify.py'],0,'All 14 ledger artifacts and 3 synced docs match')]:
 x=subprocess.run([sys.executable,'-B',*args],cwd=P,env=env,capture_output=True);log=O/(name+'.log');log.write_bytes(x.stdout+x.stderr);assert x.returncode==expected and token.encode() in x.stdout,(name,x.returncode,x.stdout[-1000:],x.stderr[-1000:]);checks.append(dict(name=name,exit_code=x.returncode,expected_exit=expected,log=pin(log)))
sys.path.insert(0,str(P/'tools/research'));from generate_ledgers import validate_current_docs;from aot_inventory import verify_transformed_functions
validate_current_docs(P);rows=list(csv.DictReader((P/'research/ledger/functions.csv').open(newline='')))
counts=dict(verified_owners=sum(r['ownership_status'].startswith('verified-')for r in rows),transformed=len(verify_transformed_functions(P,read(P/'research/ledger/aot_coverage_inventory.json'),rows)),native=read(P/'research/ledger/function_classification_inventory.json')['credited_total'])
assert counts==dict(verified_owners=20,transformed=2,native=236),counts
assert sha(P/'research/doc-audit-20261118/inventory.json')=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
tool=F/'tools/research/prove_executed_library_ownership.py';assert sha(tool)=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343' and not git(F,'ls-files','--','tools/research/prove_executed_library_ownership.py')
assert git(F,'rev-parse','refs/heads/r192-aot-closure-proof')=='31d087fa59274d15e35dba1e6c62fe1c53001563'
for root in (P,F):assert git(root,'branch','--show-current')=='main';subprocess.run(['git','-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--check'],cwd=root,check=True,capture_output=True)
result=dict(status='PASS_NATIVE_RENDERER_NOTIFICATION_PREFIX_CLOSEOUT',baseline_targets=59,baseline_variants=65,component_clients=29,notification_vectors=73,notification_checks=focus['actual_counts']['checks'],new_source_plants=9,retained_auxiliary_source_plants=20,private_positives=2,checks=checks,ledger=counts,ledger_delta=0,protected=pin(O/'PROTECTION.json'),untracked_tool_status='UNTRACKED_PRESERVED',connected_headless_frontier='REQUIRED126420_BEFORE1861B0',direct_reset_component_frontier='REQUIRED126F90',game_frames=0,movie_frames=0,audio='NONE',oracle_runs=0,whole_game_acceptance='OPEN',free_bytes=shutil.disk_usage(R).free)
save('RESULT.json',result);print(result['status'],counts,flush=True)
