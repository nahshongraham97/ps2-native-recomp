from pathlib import Path
import hashlib,json,shutil,subprocess,sys
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/rocks-native/'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n',newline='\n')
def git(*args):return subprocess.check_output(['git',*args],cwd=F).decode().strip()
implementation=sys.argv[1]
assert git('branch','--show-current')=='main'
assert git('rev-parse','HEAD')==git('rev-parse','origin/main')==git('ls-remote','origin','refs/heads/main').split()[0]==implementation
assert not git('status','--porcelain','--untracked-files=no')
tree={}
for item in subprocess.check_output(['git','ls-tree','-rz',implementation],cwd=F).split(b'\0'):
    if item:
        descriptor,name=item.split(b'\t',1);tree[name.decode()]=descriptor.split()[2].decode()
snapshots=[R/'baseline-01/SOURCES_BEFORE.json',R/'all-01/SOURCE_FILES.json',R/'dependency-build-03/BUILD.json']
measured={}
for path in snapshots:
    data=read(path);data=data.get('source_pins',data)
    for n,h in data.items():
        if n in measured:assert measured[n]==h,n
        measured[n]=h
published=[];private=[]
for n,h in sorted(measured.items()):
    data=(F/n).read_bytes();assert hashlib.sha256(data).hexdigest()==h,n
    row=dict(path=n,sha256=h,bytes=len(data))
    if n in tree:
        blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest();assert tree[n]==blob,n
        row['git_blob']=blob;published.append(row)
    else:
        assert n=='tools/research/prove_executed_library_ownership.py'or n.startswith(('build/','third_party/sdl2/include/SDL2/')),n
        row['status']='PRESERVED_UNTRACKED_TOOL'if n.startswith('tools/')else('EXISTING_SDL_SDK_HEADER'if n.startswith('third_party/')else'PRIVATE_GENERATED_BUILD_INPUT')
        private.append(row)
for row in read(F/(B+'INDEX.json'))['files']:assert sha(F/row['path'])==row['sha256'],row['path']
publication=F/(B+'publication');publication.mkdir()
for name in('publish_checkpoint.py','seal_source.py'):shutil.copyfile(R/name,publication/name)
receipt=dict(schema='mkar.native-armory-rocks.source-publication.v1',status='PASS_MEASURED_AUTHORED_SOURCES_EQUAL_PUBLISHED_BLOBS',
 implementation_commit=implementation,branch='main',original_measurement_head='d9fc989d7df7d3630c69522ea856aac3fe820348',
 measured_with_tracked_and_untracked_authored_changes=True,fresh_clean_checkout_rebuild=False,
 source_join='Measured authored SHA256 and actual Git blob identities equal the published implementation tree. Generated inputs, existing SDL SDK headers and preserved untracked research tool remain private/separately pinned. No clean checkout rebuild or whole-game equivalence claim.',
 source_receipts=[pin(p)for p in snapshots],published_source_count=len(published),private_input_count=len(private),
 published_authored_sources=published,private_build_inputs=private,
 component=pin(F/(B+'NATIVE_ARMORY_DEPENDENCIES_COMPONENT.json')),closeout_gates=pin(F/(B+'final-gates01/RESULT.json')),
 evidence_index=pin(F/(B+'INDEX.json')),diagnostic_frames='12Main+1direct queue GPU frames; asset-less60-frame prefix separate; no accepted-game frames.',audio='NONE',original_game_runs=0,
 actual_ARMORY_ROCKS_emitter_and_gameplay_admission='OPEN',whole_game_acceptance='OPEN',
 ledger=dict(verified_owners=20,transformed=2,native=236,delta=0),publication_tools=[pin(p)for p in sorted(publication.iterdir())],driver=pin(Path(__file__)))
out=F/(B+'SOURCE_PUBLICATION.json');save(out,receipt)
record=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';data=read(record)
data['retail_armory_rocks_20261130']['native_publication']=dict(implementation_commit=implementation,source_tree_seal=dict(path=B+'SOURCE_PUBLICATION.json',sha256=sha(out)),branch='main',fresh_clean_checkout_rebuild=False,scope='Measured source identity; tested native dependencies only. Actual emitter/gameplay admission remains OPEN.')
save(record,data);print('SEALED_NATIVE_ARMORY_SOURCE',implementation,len(published),len(private),flush=True)
