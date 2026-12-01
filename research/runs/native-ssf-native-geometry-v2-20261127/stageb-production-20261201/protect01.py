from pathlib import Path
import json,hashlib,subprocess,shutil
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');src=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130/PROTECTED_BEFORE.json')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(4<<20),b''):h.update(b)
 return h.hexdigest()
assert sha(src)=='deafbeeb7aa09f1fdcb4bb9e508f0bfb5071e6610d4092db7cd0b10b7c0e0805'
rows=json.loads(src.read_bytes());changes=[]
for n,x in rows.items():
 p=Path(n)
 if not p.is_file()or p.stat().st_size!=x['bytes']or sha(p)!=x['sha256']:changes.append(n)
p=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');f=p/'external/forks/ps2-native-recomp'
assert sha(p/'research/doc-audit-20261118/inventory.json')=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
t='tools/research/prove_executed_library_ownership.py'
assert sha(f/t)=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343'
assert not subprocess.check_output(['git','ls-files','--',t],cwd=f)
ref=subprocess.check_output(['git','rev-parse','refs/heads/r192-aot-closure-proof'],cwd=f,text=True).strip()
assert ref=='31d087fa59274d15e35dba1e6c62fe1c53001563'
d=dict(status='PASS'if not changes else'FAIL',protected_files=len(rows),protected_bytes=sum(x['bytes']for x in rows.values()),protected_changes=changes,original_manifest_sha256=sha(src),preserved_inventory_sha256=sha(p/'research/doc-audit-20261118/inventory.json'),untracked_ownership_script_sha256=sha(f/t),ownership_script_status='UNTRACKED_PRESERVED',frozen_closure_branch=ref,free_bytes_D=shutil.disk_usage(R).free,oracle_run=False)
assert not(R/'PROTECTION01.json').exists();(R/'PROTECTION01.json').write_text(json.dumps(d,indent=2)+'\n',newline='\n');print(json.dumps(d));assert not changes
