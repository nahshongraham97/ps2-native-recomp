from pathlib import Path
import csv,hashlib,json,os,subprocess,sys
from verify_phase_receipts01 import R,P,F,read,sha,pin,save,verify
O=R/'final-gates01';O.mkdir()
env=dict(os.environ,TEMP=str(R/'verification-temp02'),TMP=str(R/'verification-temp02'),PYTHONDONTWRITEBYTECODE='1')
checks=[]
for name,args,expected,token in[
    ('cpu-raster',['tools/acceptance/check_acceptance.py','--audit-cpu-raster','--checkout',str(F)],0,'0 violations'),
    ('acceptance-open',['tools/acceptance/check_acceptance.py'],1,'acceptance.json required'),
    ('sync',['tools/research/sync_verify.py'],0,'All 14 ledger artifacts and 3 synced docs match')]:
    x=subprocess.run([sys.executable,'-B',*args],cwd=P,env=env,capture_output=True)
    log=O/(name+'.log');log.write_bytes(x.stdout+x.stderr)
    assert x.returncode==expected and token.encode()in x.stdout,(name,x.returncode,x.stdout[-500:])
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
identity=verify();protection=read(R/'RECEIPTS_AND_PROTECTION01.json')['protection']
assert protection['status']=='PASS' and protection['protected_files']==4730
audit=read(R/'PRODUCTION_SOURCE_AUDIT01.json');assert audit['status']=='PASS_CHANGED_NATIVE_SOURCE_NO_GUEST_RUNTIME_DEPENDENCY'
for row in audit['production']:assert sha(F/row['path'])==row['sha256'],row['path']
result=dict(status='PASS_NATIVE_ARMORY_DEPENDENCIES_CLOSEOUT_GATES',checks=checks,ledger=counts,ledger_delta=0,
            measured=identity,production_audit=pin(R/'PRODUCTION_SOURCE_AUDIT01.json'),protection=pin(R/'RECEIPTS_AND_PROTECTION01.json'),whole_game_acceptance='OPEN',driver=pin(Path(__file__)))
save(O/'RESULT.json',result);print(result['status'],counts,flush=True)
