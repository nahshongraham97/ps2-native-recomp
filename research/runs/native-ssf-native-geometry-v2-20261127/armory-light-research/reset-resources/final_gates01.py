from pathlib import Path
import json,hashlib,csv,subprocess,os,sys,shutil,importlib.util
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';O=R/'final-gates01'
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=Path(p).stat().st_size,sha256=sha(p))
def save(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n',newline='\n')
def verify_map(p):
 d=read(p);assert all(sha(F/n)==h for n,h in d.items()),str(p);return len(d)
def main():
 O.mkdir();assert shutil.disk_usage(R).free>=12*(1<<30)
 baseline=read(R/'baseline-after03/RESULT.json');assert baseline['status']=='PASS'and baseline['targets']==59 and baseline['variants']==baseline['variants_passed']==65 and baseline['protected_unchanged']
 assert baseline['source_changes_during_build_and_run']==baseline['generated_changes_during_build_and_run']==[];verify_map(R/'baseline-after03/SOURCES_BEFORE.json')
 for row in baseline['results']:assert sha(row['binary']['path'])==row['binary']['sha256']
 allc=read(R/'all-02/RESULT.json');assert allc['status']=='PASS'and allc['clients_total']==allc['clients_passed']==28;verify_map(R/'all-02/SOURCE_FILES.json')
 for row in allc['client_results']:assert sha(row['argv'][0])==row['executable_sha256']
 for name in ('headless','negative'):
  d=read(R/(name+'-01/RESULT.json'));assert d['status']=='PASS'and d['exit']==0 and not d['game_run'];verify_map(R/(name+'-01/SOURCE_FILES.json'));assert sha(d['argv'][0])==d['executable_sha256']
 v=read(R/'validation-01/RESULT.json');assert v['status']=='PASS'and v['all_temporary_c_writes_restored']
 assert read(R/'prototype-refresh-02/VERIFICATION.json')['status']=='PASS'
 a=read(R/'auxiliary-falsification02/RESULT.json');assert a['status']=='PASS_FOCUSED_AUXILIARY_TEXTURE20_FALSIFICATION'and a['source_plant_count']==20 and a['private_positive_count']==1 and a['source_changes']==a['locked_input_changes']==[]
 assert read(R/'auxiliary-falsification02/INDEPENDENT_RECHECK.json')['locked_changes']==[];verify_map(R/'auxiliary-falsification02/SOURCES_AFTER_ALL.json')
 plants=read(a['driver_result']['path']);assert sha(a['driver_result']['path'])==a['driver_result']['sha256']and len(plants['cases'])==21
 for case in plants['cases']:
  assert case['status']=='PASS_EXPECTED_ASSERTION'and case['run']['exit_code']==case['expected_exit']and not case['run']['timed_out'];text=case['run']['stdout']+case['run']['stderr'];assert case['required_assertion']in text and case['required_ready_marker']in text
 audit=read(R/'source-audit01/AUDIT01.json');assert audit['status']=='PASS_BOUNDED_NATIVE_RESET_RESOURCE_SOURCE_AND_OBJECT_AUDIT';assert all(sha(F/n)==h for n,h in audit['sources'].items())
 registry=read(P/'research/ledger/ported_function_evidence.json')['placeholders'];assert len(registry)==25
 spec=importlib.util.spec_from_file_location('protection',Path(r'D:\Codex\work\mkar-retail-light-producers-20261130/native_final_gates02.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);protected=m.protection();assert protected['protected_files']==4730;save('PROTECTION.json',protected)
 env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1');checks=[]
 for name,args,expected,token in [('cpu-raster',['tools/acceptance/check_acceptance.py','--audit-cpu-raster','--checkout',str(F)],0,'0 violations'),('acceptance-open',['tools/acceptance/check_acceptance.py'],1,'acceptance.json required'),('sync',['tools/research/sync_verify.py'],0,'All 14 ledger artifacts and 3 synced docs match')]:
  x=subprocess.run([sys.executable,'-B',*args],cwd=P,env=env,capture_output=True);log=O/(name+'.log');log.write_bytes(x.stdout+x.stderr);assert x.returncode==expected and token.encode()in x.stdout,(name,x.returncode,x.stdout[-1000:],x.stderr[-1000:]);checks.append(dict(name=name,argv=args,exit_code=x.returncode,expected_exit=expected,log=pin(log)))
 sys.path.insert(0,str(P/'tools/research'));from generate_ledgers import validate_current_docs;from aot_inventory import verify_transformed_functions
 validate_current_docs(P);rows=list(csv.DictReader((P/'research/ledger/functions.csv').open(newline='')));counts=dict(verified_owners=sum(r['ownership_status'].startswith('verified-')for r in rows),transformed=len(verify_transformed_functions(P,read(P/'research/ledger/aot_coverage_inventory.json'),rows)),native=read(P/'research/ledger/function_classification_inventory.json')['credited_total']);assert counts==dict(verified_owners=20,transformed=2,native=236),counts
 assert sha(P/'research/doc-audit-20261118/inventory.json')=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
 tool=F/'tools/research/prove_executed_library_ownership.py';assert sha(tool)=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343';assert not subprocess.check_output(['git','ls-files','--','tools/research/prove_executed_library_ownership.py'],cwd=F)
 assert subprocess.check_output(['git','rev-parse','refs/heads/r192-aot-closure-proof'],cwd=F,text=True).strip()=='31d087fa59274d15e35dba1e6c62fe1c53001563'
 for root in (P,F):
  assert subprocess.check_output(['git','branch','--show-current'],cwd=root,text=True).strip()=='main';subprocess.run(['git','-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--check'],cwd=root,check=True,capture_output=True)
 result=dict(status='PASS_NATIVE_RESET_RESOURCE_COMPONENT_CLOSEOUT_GATES',baseline_targets=59,baseline_variants=65,component_clients=28,source_plants=20,positive_controls=1,locked_falsification_inputs=a['locked_input_count'],checks=checks,ledger=counts,ledger_delta=0,protected=pin(O/'PROTECTION.json'),untracked_tool_status='UNTRACKED_PRESERVED',game_frames=0,movie_frames_in_current_headless=0,oracle_runs=0,whole_game_acceptance='OPEN',native_queue='REQUIRED_UNBOUND_126F90',free_bytes=shutil.disk_usage(R).free)
 save('RESULT.json',result);print(result['status'],counts,flush=True)
if __name__=='__main__':main()
