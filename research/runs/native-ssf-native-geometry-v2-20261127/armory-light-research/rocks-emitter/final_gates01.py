from pathlib import Path
import json,subprocess,hashlib,csv,os,sys,importlib.util,shutil
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
def verify_source_map(path):
 d=read(path);assert all(sha(F/n)==h for n,h in d.items()),str(path)
 return len(d)
def main():
 O=R/'final-gates01';O.mkdir()
 baseline=read(R/'baseline-02/RESULT.json')
 assert baseline['status']=='PASS'and baseline['targets']==59 and baseline['variants']==baseline['variants_passed']==65
 assert baseline['source_changes_during_build_and_run']==baseline['generated_changes_during_build_and_run']==[]
 verify_source_map(R/'baseline-02/SOURCES_BEFORE.json')
 for r in baseline['results']:assert sha(r['binary']['path'])==r['binary']['sha256']
 allc=read(R/'all-02/RESULT.json');assert allc['status']=='PASS'and allc['clients_total']==allc['clients_passed']==28
 verify_source_map(R/'all-02/SOURCE_FILES.json')
 for r in allc['client_results']:assert sha(r['argv'][0])==r['executable_sha256']
 for phase in ('headless','negative'):
  d=read(R/(phase+'-01/RESULT.json'));assert d['status']=='PASS'and d['exit']==0 and not d['game_run']
  assert sha(d['argv'][0])==d['executable_sha256']
  verify_source_map(R/(phase+'-01/SOURCE_FILES.json'))
 d=read(R/'validation-03/RESULT.json');assert d['status']=='PASS'and d['all_temporary_c_writes_restored']
 assert read(R/'prototype-refresh-02/VERIFICATION.json')['status']=='PASS'
 old=read(R/'model01/falsification19/RESULT.json')
 assert old['status']=='PASS_FOCUSED_CPU_OWNER21_FALSIFICATION'and old['source_plant_count']==21 and old['private_positive_count']==5
 assert old['locked_input_count']==4907 and old['locked_input_changes']==[]
 connected=read(R/'connected-falsification01/RESULT.json')
 assert connected['status']=='PASS_FOCUSED_CONNECTED13_FALSIFICATION' and connected['source_plant_count']==13 and connected['private_positive_count']==3
 assert connected['locked_input_count']==5005 and connected['locked_input_changes']==connected['source_changes']==[]
 assert sha(connected['driver_result']['path'])==connected['driver_result']['sha256']
 plants=read(connected['driver_result']['path'])
 assert plants['status']=='PASS_NAMED_NATIVE_CAPABILITIES_ONLY' and plants['source_plant_count']==13 and plants['positive_count']==3 and len(plants['cases'])==16
 for case in plants['cases']:
  assert case['status']=='PASS_EXPECTED_ASSERTION' and not case['run']['timed_out']
  assert case['run']['exit_code']==case['expected_exit']
  assert case['required_assertion'] in case['run']['stdout']+case['run']['stderr']
  assert case['required_ready_marker'] in case['run']['stdout']+case['run']['stderr']
 spec=importlib.util.spec_from_file_location('protection',Path(r'D:\Codex\work\mkar-retail-light-producers-20261130/native_final_gates02.py'))
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 protected=m.protection();assert protected['protected_files']==4730
 save(O/'PROTECTION.json',protected)
 env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1')
 checks=[]
 for name,args,expected,token in [
  ('cpu-raster',['tools/acceptance/check_acceptance.py','--audit-cpu-raster','--checkout',str(F)],0,'0 violations'),
  ('acceptance-open',['tools/acceptance/check_acceptance.py'],1,'acceptance.json required'),
  ('sync',['tools/research/sync_verify.py'],0,'All 14 ledger artifacts and 3 synced docs match')]:
  x=subprocess.run([sys.executable,'-B',*args],cwd=P,env=env,capture_output=True)
  log=O/(name+'.log');log.write_bytes(x.stdout+x.stderr)
  assert x.returncode==expected and token.encode()in x.stdout,(name,x.returncode,x.stderr[-500:])
  checks.append(dict(name=name,argv=args,exit_code=x.returncode,expected_exit=expected,log=pin(log)))
 sys.path.insert(0,str(P/'tools/research'))
 from generate_ledgers import validate_current_docs
 from aot_inventory import verify_transformed_functions
 validate_current_docs(P)
 rows=list(csv.DictReader((P/'research/ledger/functions.csv').open(newline='')))
 counts=dict(verified_owners=sum(r['ownership_status'].startswith('verified-')for r in rows),transformed=len(verify_transformed_functions(P,read(P/'research/ledger/aot_coverage_inventory.json'),rows)),native=read(P/'research/ledger/function_classification_inventory.json')['credited_total'])
 assert counts==dict(verified_owners=20,transformed=2,native=236),counts
 for root in(P,F):
  assert subprocess.check_output(['git','branch','--show-current'],cwd=root,text=True).strip()=='main'
  subprocess.run(['git','-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--check'],cwd=root,check=True,capture_output=True)
 assert shutil.disk_usage(R).free>=12*(1<<30)
 result=dict(status='PASS_NATIVE_ARMORY_ROCK_EFFECTS_COMPONENT_CLOSEOUT_GATES',checks=checks,ledger=counts,ledger_delta=0,
 baseline=pin(R/'baseline-02/RESULT.json'),components=pin(R/'all-02/RESULT.json'),validation=pin(R/'validation-03/RESULT.json'),
 earlier_cpu_source_plants=pin(R/'model01/falsification19/RESULT.json'),connected_source_plants=pin(R/'connected-falsification01/RESULT.json'),protection=pin(O/'PROTECTION.json'),
 whole_game_acceptance='OPEN',source_rebuild='Measured changed sources in existing D build, not clean checkout rebuild',driver=pin(Path(__file__)))
 save(O/'RESULT.json',result);print(result['status'],counts,flush=True)
if __name__=='__main__':main()

