from pathlib import Path
import json,hashlib,subprocess,sys,csv,re,os,shutil
R=Path(r'D:\Codex\work\mkar-material-light-20261130');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
O=R/'armory-final-gates-01';O.mkdir()
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p))
checks=[]
for name,argv,exitcode,token in [
 ('cpu-raster',['tools/acceptance/check_acceptance.py','--audit-cpu-raster','--checkout',str(F)],0,'0 violations'),
 ('acceptance-open',['tools/acceptance/check_acceptance.py'],1,'acceptance.json required'),
 ('sync',['tools/research/sync_verify.py'],0,'All 14 ledger artifacts and 3 synced docs match')]:
 x=subprocess.run([sys.executable,'-B',*argv],cwd=P,capture_output=True,env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1'))
 (O/(name+'.log')).write_bytes(x.stdout+x.stderr)
 assert x.returncode==exitcode and token.encode() in x.stdout,(name,x.returncode,x.stdout[-1000:],x.stderr[-1000:])
 checks.append(dict(name=name,argv=argv,exit_code=x.returncode,expected_exit=exitcode,log=pin(O/(name+'.log'))))
assert read(R/'validation-03/RESULT.json')['status']=='PASS'
assert read(R/'validation-03/RESULT.json')['all_temporary_c_writes_restored']
assert read(R/'armory-protection-01/PROTECTION_RESULT.json')['status']=='PASS'
s=read(R/'all-02/SOURCE_FILES.json');assert all(sha(F/n)==h for n,h in s.items())
focused=read(R/'armory-focused-build-01/BUILD.json')
assert all(sha(F/n)==h for n,h in focused['source_pins'].items())
baseline=read(R/'baseline-03/RESULT.json');assert baseline['status']=='PASS' and baseline['targets']==59 and baseline['variants_passed']==65
component=read(R/'all-02/RESULT.json');assert component['status']=='PASS' and component['clients_passed']==component['clients_total']==28
for phase in ('headless','negative'):assert read(R/(phase+'-02/RESULT.json'))['status']=='PASS'
mutants=read(R/'armory-falsifier-01/RESULT.json');assert mutants['source_changes']==[] and mutants['source_plant_count']==11 and mutants['positive_count']==2
for c in mutants['cases']:
 assert c['status']=='PASS_EXPECTED_ASSERTION'
 assert all(x['exit_code']==0 and not x['timed_out'] for x in c['build'])
 assert c['run']['exit_code']==c['expected_exit'] and not c['run']['timed_out']
 assert sha(Path(c['binary_after_run']['path']))==c['binary_before_run']['sha256']==c['binary_after_run']['sha256']
 assert c['required_ready_marker'] in c['run']['stdout']+c['run']['stderr']
 assert c['required_assertion'] in c['run']['stdout']+c['run']['stderr']
for root in (P,F):
 assert subprocess.check_output(['git','branch','--show-current'],cwd=root,text=True).strip()=='main'
 subprocess.run(['git','diff','--check'],cwd=root,check=True,capture_output=True)
sys.path.insert(0,str(P/'tools/research'))
from generate_ledgers import validate_current_docs
from aot_inventory import verify_transformed_functions
validate_current_docs(P)
rows=list(csv.DictReader((P/'research/ledger/functions.csv').open(newline='')))
counts=dict(verified_owners=sum(r['ownership_status'].startswith('verified-') for r in rows),transformed=len(verify_transformed_functions(P,read(P/'research/ledger/aot_coverage_inventory.json'),rows)),native=read(P/'research/ledger/function_classification_inventory.json')['credited_total'])
assert counts==dict(verified_owners=20,transformed=2,native=236),counts
for n in ('runtime/include/mka/retail_armory_lighting.hpp','runtime/src/native/retail_armory_lighting.cpp'):
 assert not re.search(r'c\.r\s*\[|\bg_ram\b|\$gp',(F/n).read_text())
result=dict(status='PASS_COMPONENT_CLOSEOUT_GATES',checks=checks,compiled_source_pins=len(s),focused_source_pins=len(focused['source_pins']),baseline_targets=59,baseline_variants=65,clients=28,source_plants=11,positive_controls=2,ledger=counts,ledger_delta=dict(verified_owners=0,transformed=0,native=0),whole_game_acceptance='OPEN',original_vu_equivalence='NOT_VERIFIED',retail_light_defaults='NOT_VERIFIED',validation=pin(R/'validation-03/RESULT.json'),protection=pin(R/'armory-protection-01/PROTECTION_RESULT.json'),free_bytes=shutil.disk_usage(R).free,driver=pin(Path(__file__)))
(O/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
print('PASS_ARMORY_CLOSEOUT',counts,len(s),len(focused['source_pins']))
