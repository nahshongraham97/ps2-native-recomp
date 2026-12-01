from pathlib import Path
import hashlib,json,shutil,subprocess,time
R=Path(__file__).resolve().parent
P=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as s:
  for b in iter(lambda:s.read(4<<20),b''):h.update(b)
 return h.hexdigest()
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n',newline='\n')
assert shutil.disk_usage(R).free>=12*(1<<30)
repos=[]
for q,expected in [(P,'1765c5049d0da334e41ea6c71d31ad22ef2f2612'),(F,'658e710acf4a75ed760232dfe14671f2e2365f7b')]:
 def git(*a):return subprocess.check_output(['git',*a],cwd=q,text=True).strip()
 branch=git('branch','--show-current');head=git('rev-parse','HEAD');remote=git('ls-remote','origin','refs/heads/main').split()[0]
 assert branch=='main' and head==remote==expected,(q,branch,head,remote)
 repos.append(dict(path=str(q),branch=branch,head=head,remote_main=remote,tracked_dirty=git('status','--short','--untracked-files=no'),local_branches=git('for-each-ref','--format=%(refname:short) %(objectname)','refs/heads/')))
protected=Path('D:/Codex/work/mkar-retail-light-producers-20261130/PROTECTED_BEFORE.json')
rows=json.loads(protected.read_bytes());assert len(rows)==4730
fail=[];total_bytes=0;t=time.monotonic()
for name,row in rows.items():
 p=Path(name)
 if not p.is_file()or p.stat().st_size!=row['bytes']or sha(p)!=row['sha256']:fail.append(name)
 total_bytes+=row['bytes']
tool=F/'tools/research/prove_executed_library_ownership.py';tool_hash=sha(tool)
assert tool_hash=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343'
assert not subprocess.check_output(['git','ls-files','--',str(tool.relative_to(F))],cwd=F)
inventory=P/'research/doc-audit-20261118/inventory.json'
assert sha(inventory)=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
out=dict(status='PASS'if not fail else'FAIL',repositories=repos,protected_files=len(rows),protected_bytes=total_bytes,protected_manifest_sha256=sha(protected),mismatches=fail,seconds=time.monotonic()-t,ownership_tool=dict(status='UNTRACKED_PRESERVED',sha256=tool_hash),inventory_sha256=sha(inventory),free_bytes=shutil.disk_usage(R).free)
save(R/'START_RECHECK01.json',out)
assert not fail,fail
print(out['status'],len(rows),'protected files; both main heads match GitHub; ownership tool UNTRACKED_PRESERVED',flush=True)

