from pathlib import Path
import hashlib,json,shutil
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
d=json.loads((R/'owner01/SMOKE_OWNER_DELIVERY01.json').read_bytes())
rows=[]
for row in d['files']:
 p=Path(row['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
 rel=p.relative_to(R/'owner01/proposal');q=F/rel;assert not q.exists()
 q.write_bytes(p.read_bytes());rows.append({'path':rel.as_posix(),'sha256':row['sha256'],'bytes':row['bytes']})
(R/'SMOKE_OWNER_ADOPTION01.json').write_text(json.dumps({'status':'ADOPTED_EXACT_REVIEWED_SOURCE_UNBUILT_CONNECTED','files':rows,'delivery_sha256':hashlib.sha256((R/'owner01/SMOKE_OWNER_DELIVERY01.json').read_bytes()).hexdigest(),'scope':'Per-resource2FF210 and diagnostic draw only; fullglobalFXtask/group and game admission OPEN. cleanup_from12FA00 refusal throws and is independently falsified.'},indent=2)+'\n',newline='\n')
print('Adopted three exact reviewed SmokeOwner files')

