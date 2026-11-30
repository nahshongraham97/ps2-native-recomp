from pathlib import Path
import hashlib,json,subprocess,csv,sys,os
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=Path(r'D:\Codex\work\mkar-material-light-20261130')
pins=json.loads((old/'all-02/SOURCE_FILES.json').read_bytes())
assert len(pins)==1018 and all(sha(F/n)==h for n,h in pins.items())
for name,status in [('INDEPENDENT_LIGHT_SOURCE_REVIEW.json','PASS_INDEPENDENT_ORIGINAL_WORD_REJOIN'),('INDEPENDENT_RASTER_SOURCE_REVIEW.json','PASS_INDEPENDENT_RASTER_IDENTITY_REJOIN'),('PROTECTION_RESULT.json','PASS')]:
 assert json.loads((R/name).read_bytes())['status']==status
base=json.loads((old/'baseline-03/RESULT.json').read_bytes());assert base['status']=='PASS' and base['variants_passed']==65
for row in base['results']:assert sha(Path(row['binary']['path']))==row['binary']['sha256']
index_path=F/'research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/producer-trace/INDEX.json'
index=json.loads(index_path.read_bytes())
for row in index['files']:assert sha(F/row['path'])==row['sha256']
x=subprocess.run([sys.executable,'-B',str(P/'tools/research/sync_verify.py')],cwd=P,capture_output=True);assert x.returncode==0
(R/'sync-source-gate.log').write_bytes(x.stdout+x.stderr)
for root in (P,F):assert subprocess.check_output(['git','branch','--show-current'],cwd=root,text=True).strip()=='main'
sys.path.insert(0,str(P/'tools/research'))
from generate_ledgers import validate_current_docs
from aot_inventory import verify_transformed_functions
validate_current_docs(P)
rows=list(csv.DictReader((P/'research/ledger/functions.csv').open(newline='')))
counts=dict(owners=sum(x['ownership_status'].startswith('verified-')for x in rows),transformed=len(verify_transformed_functions(P,json.loads((P/'research/ledger/aot_coverage_inventory.json').read_bytes()),rows)),native=json.loads((P/'research/ledger/function_classification_inventory.json').read_bytes())['credited_total'])
assert counts==dict(owners=20,transformed=2,native=236)
result=dict(status='PASS_SOURCE_ONLY_CHECKPOINT',native_source_snapshot_files_unchanged=1018,full_baseline='REUSED_SOURCE_IDENTICAL_PRIOR_COMPONENT_59_TARGETS_65_VARIANTS',fresh_native_or_GPU_runs=0,artifact_count=len(index['files']),protected_files_unchanged=4730,ledger=counts,new_credit=0,whole_game_acceptance='OPEN',scope='Publishing verified source identity research before any dependent matching/MKO/native work, per owner15bb attachment.')
(R/'SOURCE_CHECKPOINT_GATES.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
print('PASS_SOURCE_CHECKPOINT',counts,len(index['files']))
