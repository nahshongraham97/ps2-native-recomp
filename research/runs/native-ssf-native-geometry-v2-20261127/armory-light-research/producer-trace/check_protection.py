from pathlib import Path
import hashlib,json,subprocess,shutil
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as s:
  for b in iter(lambda:s.read(4<<20),b''):h.update(b)
 return h.hexdigest()
before=json.loads((R/'PROTECTED_BEFORE.json').read_text());after={p:dict(bytes=Path(p).stat().st_size,sha256=sha(Path(p))) for p in before}
changes=[p for p in before if before[p]!=after[p]]
inventory=P/'research/doc-audit-20261118/inventory.json';inv=sha(inventory)
ownership=F/'tools/research/prove_executed_library_ownership.py';owner=sha(ownership)
local=subprocess.check_output(['git','-C',str(F),'rev-parse','refs/heads/r192-aot-closure-proof'],text=True).strip();remote=subprocess.check_output(['git','-C',str(F),'ls-remote','origin','refs/heads/r192-aot-closure-proof'],text=True).split()[0]
okay=not changes and inv=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542' and owner=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343' and local==remote=='31d087fa59274d15e35dba1e6c62fe1c53001563' and shutil.disk_usage(R).free>=12*(1<<30)
(R/'PROTECTED_AFTER.json').write_text(json.dumps(after,indent=2)+'\n',newline='\n');(R/'PROTECTION_RESULT.json').write_text(json.dumps(dict(status='PASS' if okay else 'FAIL',protected_files=len(before),changes=changes,before_sha256=sha(R/'PROTECTED_BEFORE.json'),after_sha256=sha(R/'PROTECTED_AFTER.json'),parent_inventory_sha256=inv,untracked_ownership_script_sha256=owner,frozen_branch_local=local,frozen_branch_remote=remote,free_bytes=shutil.disk_usage(R).free,oracle_runs=0),indent=2)+'\n',newline='\n');assert okay;print('PASS_PROTECTED',len(before))
