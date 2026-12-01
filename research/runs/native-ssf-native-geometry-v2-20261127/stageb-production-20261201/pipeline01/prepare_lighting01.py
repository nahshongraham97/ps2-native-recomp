import ast,hashlib,json
from pathlib import Path
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');source=Path(r'D:\Codex\work\mkar-armory-light-proof/verify_armory_lighting.py')
text=source.read_text();changes=[]
pairs=[(r'D:\Codex\work\mkar-armory-light-proof\armory_lighting_proof.json',(R/'lighting01/armory_lighting_proof.json').as_posix()),('/mnt/d/Codex/work/mkar-armory-light-proof/armory_lighting_proof.json',(R/'lighting01/armory_lighting_proof.json').as_posix())]
for old,new in pairs:
 assert text.count(old)==1;text=text.replace(old,new);changes.append({'before':old,'after':new})
ast.parse(text);out=R/'pipeline01/verify_armory_lighting.py';out.write_text(text,newline='\n')
(R/'pipeline01/LIGHTING_ADAPTER01.json').write_text(json.dumps({'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'adapted':str(out),'adapted_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'changes':changes,'scope':'Authored Python mechanical source model and its existing defect checks only, not a native C++/GPU or hardware equivalence test.'},indent=2)+'\n')

