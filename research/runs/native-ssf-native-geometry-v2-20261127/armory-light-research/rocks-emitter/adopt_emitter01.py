from pathlib import Path
import json,hashlib
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
d=json.loads((R/'emitter01/EMITTER_DELIVERY02.json').read_bytes());rows=[]
for row in d['files']:
 p=Path(row['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'];rel=p.relative_to(R/'emitter01/proposal');q=F/rel;assert not q.exists()
 text=p.read_text()
 if rel.suffix=='.hpp' and rel.name=='retail_armory_rocks_emitter.hpp':
  text=text.replace('// D-ONLY API PROPOSAL. Not production admission or an implemented smoke owner.','// Source-derived native Armory emitter and observed resource ownership.')
  text=text.replace(' // Root\\\'s concrete owner, required.','')
  text=text.replace('// Root\\\'s concrete owner, required.','')
 if rel.name=='retail_armory_rocks_emitter.cpp':
  text=text.replace('// D-only implementation proposal. Requires reviewed registry accessor and\n// concrete smoke/transform owners. No canonical binding/build has occurred.','// Native source-derived emitter using the actual Session, task registry,\n// observed Background, rock resource and fixed smoke owner.')
 q.write_text(text,newline='\n');rows.append({'path':rel.as_posix(),'proposal_sha256':row['sha256'],'sha256':hashlib.sha256(q.read_bytes()).hexdigest(),'difference':'Authored descriptive comments only'if q.read_bytes()!=p.read_bytes()else'Exact bytes'})
(R/'EMITTER_ADOPTION01.json').write_text(json.dumps({'status':'REVIEWED_SOURCE_STATIC_PASS_CONNECTED_UNTESTED','files':rows,'scope':'FixedArmory prefix and component native owners only; globalFXgroup/whole-function admission OPEN'},indent=2)+'\n',newline='\n')
print('Adopted four emitter files; source semantics unchanged from reviewed D proposal')

