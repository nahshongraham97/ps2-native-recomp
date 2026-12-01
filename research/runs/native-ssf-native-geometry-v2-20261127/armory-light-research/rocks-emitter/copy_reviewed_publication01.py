from pathlib import Path
import gzip,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
S=R/'publication-final01/stage/package'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
index=read(S/'INDEX.json');B=index['destination_root_relative_to_fork'];dest=F/B
assert not dest.exists(),'preserve existing publication'
assert not index['source_content_changed'] and not index['reference_following_authorized']
for row in index['files']:
 src=S/row['package_relative'];assert sha(src)==row['sha256']
 raw=gzip.decompress(src.read_bytes())if row['encoding']=='gzip'else src.read_bytes()
 assert len(raw)==row['uncompressed_bytes'] and hashlib.sha256(raw).hexdigest()==row['uncompressed_sha256']
 target=F/row['path'];assert target.resolve().is_relative_to(dest.resolve())
 target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,target);assert sha(target)==row['sha256']
shutil.copyfile(S/'INDEX.json',dest/'INDEX.json')
q=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=read(q)
d['native_armory_rocks_emitter_20261130']['portable_evidence']=dict(path=B+'/INDEX.json',sha256=sha(dest/'INDEX.json'),authored_text_files=len(index['files']),stored_bytes=sum(r['bytes']for r in index['files']),raw_data_included=False,scope='Authored controllers, source range/hash/ABI projections and measured passing/failed receipts/logs only. Raw source listings, original assets, private vectors/AOT references, binaries, compiler and GPU captures remain private on existing paths.')
save(q,d)
# Root-reviewed exact path scope. Existing untracked ownership tool is deliberately excluded.
def git(root,*args):return subprocess.check_output(['git',*args],cwd=root,text=True).splitlines()
fork=set(git(F,'diff','--name-only'))
fork.update(git(F,'ls-files','--others','--exclude-standard','--','runtime','tests'))
fork.update(row['path']for row in index['files'])
fork.update({B+'/INDEX.json',B+'/SOURCE_PUBLICATION.json'})
allowed_extensions={'.cpp','.hpp','.cmake','.md','.json','.py','.gz','.svg','.csv'}
assert all(Path(n).suffix in allowed_extensions for n in fork),sorted(n for n in fork if Path(n).suffix not in allowed_extensions)
assert not any(n.startswith(('build/','b/','private-inputs/'))for n in fork)
assert 'tools/research/prove_executed_library_ownership.py'not in fork
parent=set(git(P,'diff','--name-only'))
assert parent<=set(['AGENTS.md','HANDOFF.md','NATIVE_PORT_EXECUTION_CONTRACT.md','PORT_STATUS.md','README.md','REPO_LAYOUT.md','ROADMAP.md','TASK_BOARD.md','research/ledger/aot_coverage_inventory.json','research/ledger/ported_function_evidence.json','research/runs/test_full_existence_validation.py','research/ledger/functions.csv','progress.svg']),parent
save(R/'APPROVED_FORK_PATHS.json',sorted(fork));save(R/'APPROVED_PARENT_PATHS.json',sorted(parent))
save(R/'PUBLICATION_COPY01.json',dict(status='PASS_EXPLICIT_PINNED_AUTHORED_PACKAGE_COPY',index_sha256=sha(dest/'INDEX.json'),authored_files=len(index['files']),stored_bytes=sum(r['bytes']for r in index['files']),fork_allowed_paths=len(fork),parent_allowed_paths=len(parent),source_content_changed=False,reference_following=False))
print('COPIED_AUTHORED_EVIDENCE',len(index['files']),len(fork),len(parent),flush=True)

