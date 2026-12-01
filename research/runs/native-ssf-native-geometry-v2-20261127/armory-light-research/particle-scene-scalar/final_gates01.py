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
 baseline=read(R/'baseline-01/RESULT.json')
 assert baseline['status']=='PASS'and baseline['targets']==59 and baseline['variants']==baseline['variants_passed']==65
 assert baseline['source_changes_during_build_and_run']==baseline['generated_changes_during_build_and_run']==[]
 verify_source_map(R/'baseline-01/SOURCES_BEFORE.json')
 for r in baseline['results']:assert sha(r['binary']['path'])==r['binary']['sha256']
 allc=read(R/'all-01/RESULT.json');assert allc['status']=='PASS'and allc['clients_total']==allc['clients_passed']==28
 verify_source_map(R/'all-01/SOURCE_FILES.json')
 for r in allc['client_results']:assert sha(r['argv'][0])==r['executable_sha256']
 for phase,suffix in [('headless','02'),('negative','01')]:
  d=read(R/(phase+'-'+suffix+'/RESULT.json'));assert d['status']=='PASS'and d['exit']==0 and not d['game_run']
  assert sha(d['argv'][0])==d['executable_sha256']
  verify_source_map(R/(phase+'-'+suffix+'/SOURCE_FILES.json'))
 d=read(R/'validation-01/RESULT.json');assert d['status']=='PASS'and d['all_temporary_c_writes_restored']
 assert read(R/'prototype-refresh-01/VERIFICATION.json')['status']=='PASS'
 phase=read(R/'particle-falsification02/RESULT.json')
 assert phase['status']=='PASS_FOCUSED_PARTICLE_SCALAR13_FALSIFICATION' and phase['source_plant_count']==13 and phase['private_positive_count']==1
 assert phase['locked_input_count']==3888 and phase['source_changes']==phase['locked_input_changes']==[]
 assert sha(phase['driver_result']['path'])==phase['driver_result']['sha256']
 plants=read(phase['driver_result']['path']);assert plants['source_plant_count']==13 and plants['positive_count']==1
 for case in plants['cases']:
  assert case['status']=='PASS_EXPECTED_ASSERTION' and not case['run']['timed_out']
  assert case['run']['exit_code']==case['expected_exit']
  assert case['required_assertion'] in case['run']['stdout']+case['run']['stderr']
  assert case['required_ready_marker'] in case['run']['stdout']+case['run']['stderr']
 recheck=read(R/'particle-falsification02/INDEPENDENT_RECHECK.json');assert recheck['locked_changes']==[]
 assert read(R/'reference-input-negatives01/RESULT.json')['status']=='PASS_9_REFERENCE_INPUT_AND_EXPECTED_OUTPUT_NEGATIVES'
 cw=read(R/'input-source-review/COMPILER_MATRIX_SUMMARY01.json');assert cw['cells']==cw['exact']==12 and cw['bodies']==2
 ref=read(R/'input-source-review/REFERENCE_SUMMARY01.json');assert ref['rows']==2128 and ref['unique_inputs']==2125 and ref['helper_width_controls']==32 and ref['rounding_mode_controls']==3
 assert sha(R/'input-source-review/reference01/REFERENCE_SCALAR_ROWS.tsv')=='f4982ded6599800dbcd6324204531c3be4e240602f07063560d89248df1c20d0'
 assert read(R/'final-source-audit02/AUDIT01.json')['status']=='PASS_BOUNDED_PARTICLE_SCALAR_NATIVE_SOURCE_REVIEW'
 registry=read(P/'research/ledger/ported_function_evidence.json')['placeholders'];assert len(registry)==25 and all(r['function']!='00210570'for r in registry)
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
 result=dict(status='PASS_NATIVE_PARTICLE_SCENE_SCALAR_COMPONENT_CLOSEOUT_GATES',checks=checks,ledger=counts,ledger_delta=0,
 baseline=pin(R/'baseline-01/RESULT.json'),components=pin(R/'all-01/RESULT.json'),validation=pin(R/'validation-01/RESULT.json'),
 source_plants=pin(R/'particle-falsification02/RESULT.json'),independent_recheck=pin(R/'particle-falsification02/INDEPENDENT_RECHECK.json'),reference_negatives=pin(R/'reference-input-negatives01/RESULT.json'),matching=pin(R/'input-source-review/COMPILER_MATRIX_SUMMARY01.json'),protection=pin(O/'PROTECTION.json'),
 whole_game_acceptance='OPEN',source_rebuild='Fresh D build configured and baseline reference targets compiled from current working source; not clean checkout/package gameplay acceptance',driver=pin(Path(__file__)))
 save(O/'RESULT.json',result);print(result['status'],counts,flush=True)
if __name__=='__main__':main()

