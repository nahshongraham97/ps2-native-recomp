from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parent;Q=R/'model01/publication23';O=R/'publication-final01';O.mkdir()
def read(p):return json.loads(p.read_bytes())
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
manifests=[R/'model01/publication22/PUBLICATION_ALLOWLIST22.json',Q/'REVIEWED_ADDITIONS23.json',Q/'REVIEWED_VERIFICATION_ADDITIONS23.json']
existing={r['destination_suffix']for m in manifests for r in read(m)['rows']}
paths=[]
# Explicit final receipt families selected by root. No recursive discovery or following JSON references.
for directory in ['baseline-01','baseline-02','all-01','all-02','headless-01','negative-01','validation-01','validation-02','validation-03','prototype-refresh-01','prototype-refresh-02','final-gates01','final-source-audit01','evidence-lines01','connected-source-plants01','connected-falsification01']:
 d=R/directory
 paths += [p for p in d.iterdir()if p.is_file()and p.suffix in('.json','.log','.py')and '.private'not in p.name]
paths += [R/'connected-falsification01/plants/RESULT.json']
for name in ['prepare_closeout_scripts01.py','refresh_prototypes01.py','refresh_prototypes02.py','update_prototype_measurement01.py','update_prototype_measurement02.py','run_validation02.py','run_validation03.py','run_validation04.py','retry_validation02.py','run_remaining_gates01.py','prepare_final_measurement02.py','final_gates01.py','closeout_records01.py','CURRENT_DOCUMENT_CLOSEOUT01.json','GATE_DRIVER_PROGRESS01.json','headless-driver01.log','negative-driver01.log','validation-driver01.log','validation-driver02.log','validation-driver03.log','run_connected13_falsification.py','adopt_connected_driver02.py','prepare_final_package01.py']:
 p=R/name
 if p.exists():paths.append(p)
rows=[]
for p in sorted(set(paths)):
 suffix=p.relative_to(R).as_posix()
 if suffix in existing:continue
 rows.append(dict(source_pin=pin(p),destination_suffix=suffix,reference_following_authorized=False,content_review='Root-selected authored final receipt/controller/log/hash map. Private binaries/assets/word tables/captures/vectors excluded; builder independently checks full contents. No reference following.'))
for name in ['publish_checkpoint.py','seal_source.py']:
 rows.append(dict(source_pin=pin(R/name),destination_suffix='publication/'+name,reference_following_authorized=False,content_review='Root-authored staging/publication guard; no original data/body embedded.'))
late=O/'REVIEWED_FINAL_ADDITIONS01.json'
save(late,dict(schema='mkar.rocks-emitter.reviewed-publication-additions.v1',status='EXPLICIT_CONTENT_REVIEWED_ADDITIONS',destination_root_relative_to_fork='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/rocks-emitter',reference_following_authorized=False,rows=rows))
args=[sys.executable,'-B',str(Q/'build_package23.py'),'--allowlist',str(manifests[0])]
for p in [*manifests[1:],late]:args+=['--reviewed-additions',str(p)+'='+pin(p)['sha256']]
save(O/'PLAN.json',dict(late=pin(late),count=len(rows),builder=pin(Q/'build_package23.py'),argv=args))
with (O/'preflight.log').open('wb')as log:x=subprocess.run([*args,'--verify-only'],stdout=log,stderr=subprocess.STDOUT)
assert x.returncode==0,'preserved final preflight log'
with (O/'stage.log').open('wb')as log:x=subprocess.run([*args,'--stage-root',str(O/'stage')],stdout=log,stderr=subprocess.STDOUT)
assert x.returncode==0,'preserved final staging log'
print('PACKAGE_FINAL_READY',len(rows),flush=True)

