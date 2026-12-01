from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;Q=Path(r'D:\Codex\work\mkar-native-queue-completion-20261201')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
old=str(Q);new=str(R)
p=Q/'relocate_preserved_evidence01.py';t=p.read_text();assert t.count('658e710acf4a75ed760232dfe14671f2e2365f7b')==1
t=t.replace(old,new).replace('658e710acf4a75ed760232dfe14671f2e2365f7b','d6416852e108d78f0257a15604771e79b74f5ddf');(R/p.name).write_text(t,newline='\n')
p=Q/'run_validation01.py';t=p.read_text();assert t.count('139d6da0d0a7076a8bf83c63172ec126b75d66f2cbed653d95360c26ab9bcf11')==1
h=hashlib.sha256((P/'research/runs/test_full_existence_validation.py').read_bytes()).hexdigest()
t=t.replace(old,new).replace('139d6da0d0a7076a8bf83c63172ec126b75d66f2cbed653d95360c26ab9bcf11',h);(R/p.name).write_text(t,newline='\n')
print('MAINTENANCE_PREPARED_D_ONLY',h)
