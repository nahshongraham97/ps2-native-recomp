from pathlib import Path
import json,hashlib
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((R/'root-proposal-review01/SCENE_INTEGRATION_BASE.json').read_bytes())
for row in base['canonical_base']:assert sha(Path(row['path']))==row['sha256'],row
d=json.loads((R/'root-proposal-review02/GPU_SCENE_REVIEW02.json').read_bytes());rows=[]
for row in d['files']:
 p=Path(row['path']);assert sha(p)==row['sha256'];rel=p.relative_to(R/'root-proposal');q=F/rel
 if q.exists():
  old=R/'root-proposal-review02/canonical-before-adoption'/rel;old.parent.mkdir(parents=True,exist_ok=True);old.write_bytes(q.read_bytes())
 q.write_bytes(p.read_bytes());rows.append({'path':rel.as_posix(),'sha256':sha(q)})
(R/'GPU_SCENE_ADOPTION01.json').write_text(json.dumps({'status':'REVIEWED_STATIC_PASS_CANONICAL_CONNECTED_UNTESTED','files':rows,'scope':'Actual Scene cleanup ownership, explicit component scheduling and diagnostic GPU fixture; not whole gameplay or globalFX admission'},indent=2)+'\n',newline='\n')
print('Adopted three exact reviewed GPU/Scene files')

