from pathlib import Path
import hashlib,json
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130')
m=json.loads((R/'model01/world-batch18/WORLD_BILLBOARD_NEGATIVE_TEST_PROPOSAL18.json').read_bytes())
def check(row):p=Path(row['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'];return p
for name in ['runtime_header','runtime_implementation','base_fixture']:check(m[name])
p=check(m['proposal']);base=Path(m['base_fixture']['path'])
(R/'model01/world-batch18/actual-before-adoption.cpp').write_bytes(base.read_bytes())
base.write_bytes(p.read_bytes())
(R/'WORLD_BILLBOARD_TEST_ADOPTION01.json').write_text(json.dumps({'adopted':m['proposal'],'canonical':str(base),'original':m['base_fixture'],'scope':'Additional negative whole-batch/lifetime checks only; earlier assertions unchanged; connected run pending'},indent=2)+'\n',newline='\n')
print('Adopted reviewed direct billboard batch negative fixture')

