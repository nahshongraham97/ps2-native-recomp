from pathlib import Path
import json,hashlib
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
d=json.loads((R/'emitter01/task-retirement-proposal01/PROPOSAL02.json').read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for row in d['canonical_before']:assert sha(Path(row['path']))==row['sha256'],row
rows=[]
for row in d['files']:
 p=Path(row['path']);assert sha(p)==row['sha256'];q=F/row['canonical_relative']
 old=R/'emitter01/task-retirement-proposal01/canonical-before-adoption'/row['canonical_relative'];old.parent.mkdir(parents=True,exist_ok=True);old.write_bytes(q.read_bytes())
 q.write_bytes(p.read_bytes());rows.append({'path':row['canonical_relative'],'sha256':sha(q)})
(R/'TASK_RETIREMENT_ADOPTION01.json').write_text(json.dumps({'status':'REVIEWED_SOURCE_PROVED_ADOPTED_CONNECTED_UNTESTED','files':rows,'native_safety_divergence':'Refuse current/retention before destructive unlink, retain exact active task for real source12F030 cancellation. Generic registry retire unchanged.','component_boundary':'Explicit source186328/12F030 known-only-task-root preclose in fixture. Source125D60 is scalar-only; full1861B0 and globalFX task integration OPEN.'},indent=2)+'\n',newline='\n')
print('Adopted read-only task release guard and actual component source reset boundary')
s=(R/'effects_connected02.py').read_text().replace("R/'effects-connected02'","R/'effects-connected03'")
(R/'effects_connected03.py').write_text(s,newline='\n')

