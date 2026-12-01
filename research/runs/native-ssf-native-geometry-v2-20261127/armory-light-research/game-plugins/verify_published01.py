from pathlib import Path
import hashlib,json,subprocess,shutil,time
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/game-plugins/'
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for block in iter(lambda:f.read(4<<20),b''):h.update(block)
 return h.hexdigest()
def git(root,*a):return subprocess.check_output(['git',*a],cwd=root,text=True).strip()
assert shutil.disk_usage(R).free>=12*(1<<30)
expectedF=read(R/'fork-pin-PUBLICATION.json')['after'];expectedP=read(R/'parent-main-PUBLICATION.json')['after'];repos=[]
for root,expected in((F,expectedF),(P,expectedP)):
 assert git(root,'branch','--show-current')=='main'
 assert git(root,'rev-parse','HEAD')==git(root,'rev-parse','origin/main')==git(root,'ls-remote','origin','refs/heads/main').split()[0]==expected
 assert not git(root,'status','--short','--untracked-files=no')
 repos.append(dict(path=str(root),branch='main',head=expected,remote_main=expected,tracked_clean=True,branches=git(root,'for-each-ref','--format=%(refname:short) %(objectname)','refs/heads')))
rows=read(Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\PROTECTED_BEFORE.json'));assert len(rows)==4730
fail=[];started=time.monotonic()
for name,row in rows.items():
 p=Path(name)
 if not p.is_file() or p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:fail.append(name)
assert not fail,fail
tool=F/'tools/research/prove_executed_library_ownership.py';assert sha(tool)=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343' and not git(F,'ls-files','--',tool.relative_to(F).as_posix())
assert sha(P/'research/doc-audit-20261118/inventory.json')=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
assert git(F,'rev-parse','refs/heads/r192-aot-closure-proof')=='31d087fa59274d15e35dba1e6c62fe1c53001563'
index=read(F/B/'INDEX.json');assert not index['pending_gates'] and index['ledger']==dict(verified_owners=20,transformed=2,native=236)
for row in index['files']:assert sha(F/row['path'])==row['sha256'],row['path']
seal=read(F/B/'SOURCE_PUBLICATION.json');impl=read(R/'fork-impl-PUBLICATION.json')['after'];assert seal['implementation_commit']==impl and seal['status']=='PASS_MEASURED_AUTHORED_SOURCES_EQUAL_PUBLISHED_BLOBS'
for row in seal['published_authored_sources']:
 p=F/row['path'];assert sha(p)==row['sha256']
 blob=hashlib.sha1(b'blob '+str(p.stat().st_size).encode()+b'\0'+p.read_bytes()).hexdigest();assert row['git_blob']==blob==git(F,'rev-parse',impl+':'+row['path'])
for row in seal['private_build_inputs']:assert sha(F/row['path'])==row['sha256']
x=subprocess.run(['python','-B',str(P/'tools/research/sync_verify.py')],cwd=P,capture_output=True,check=True);assert b'All 14 ledger artifacts and 3 synced docs match' in x.stdout
out=dict(status='PASS_PUBLISHED_NATIVE_GAME_PLUGIN_METADATA_CHECKPOINT',repositories=repos,implementation_commit=impl,source_seal_commit=read(R/'fork-seal-PUBLICATION.json')['after'],protected_files=len(rows),protected_bytes=sum(row['bytes'] for row in rows.values()),protected_changes=fail,seconds=time.monotonic()-started,source_blob_join_count=seal['published_source_count'],private_build_inputs=seal['private_input_count'],evidence_files=len(index['files']),untracked_tool='UNTRACKED_PRESERVED',sync=x.stdout.decode(),frozen_branch_unchanged=True,ledger=dict(verified_owners=20,transformed=2,native=236,delta=0),game_frames=0,movie_frames=0,audio='NONE',whole_game_acceptance='OPEN',free_bytes=shutil.disk_usage(R).free)
(R/'PUBLISHED_FINAL_CHECK01.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n');print(out['status'],expectedF,expectedP,flush=True)
