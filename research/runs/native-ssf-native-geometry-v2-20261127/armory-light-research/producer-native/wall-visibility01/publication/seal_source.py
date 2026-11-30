from pathlib import Path
import hashlib,json,shutil,subprocess,sys
W=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/producer-native/wall-visibility01/'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n',newline='\n')
def git(*a):return subprocess.check_output(['git',*a],cwd=F).decode().strip()
impl=sys.argv[1]
assert git('branch','--show-current')=='main'
assert git('rev-parse','HEAD')==git('ls-remote','origin','refs/heads/main').split()[0]==impl
assert not git('status','--porcelain','--untracked-files=no')
tree={}
for line in subprocess.check_output(['git','ls-tree','-rz',impl],cwd=F).split(b'\0'):
    if line:
        desc,name=line.split(b'\t',1);tree[name.decode()]=desc.split()[2].decode()
snapshots=[W/'baseline-02/SOURCES_BEFORE.json',W/'all-02/SOURCE_FILES.json',W/'scene-focused-build-02/BUILD.json']
measured={}
for p in snapshots:
    data=read(p);data=data.get('source_pins',data)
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
        assert n=='tools/research/prove_executed_library_ownership.py' or n.startswith(('build/','third_party/sdl2/include/SDL2/')),n
        row['status']='PRESERVED_UNTRACKED_TOOL' if n.startswith('tools/') else ('EXISTING_SDL_SDK_HEADER' if n.startswith('third_party/') else 'PRIVATE_GENERATED_BUILD_INPUT')
        private.append(row)
for row in read(F/(B+'INDEX.json'))['files']:assert sha(F/row['path'])==row['sha256'],row['path']
publication=F/(B+'publication');publication.mkdir()
for n in ('publish_checkpoint.py','seal_source.py','PUBLICATION_STAGING_FAILURE01.json','INDEX_BEFORE_AUTHENTIC_LOG_ENCODING.json'):
    shutil.copyfile(W/n,publication/n)
receipt=dict(schema='mkar.native-armory-visibility-queue.source-publication.v1',status='PASS_MEASURED_AUTHORED_SOURCES_EQUAL_PUBLISHED_BLOBS',
 implementation_commit=impl,branch='main',original_measurement_head='259ba10a674a488f27fd423e2a72f751a03941cd',
 measured_with_tracked_and_untracked_authored_changes=True,fresh_clean_checkout_rebuild=False,
 source_join='Each measured authored file SHA256 and Git blob identity equals the published implementation tree. Separately pinned private generated inputs, SDL SDK headers and preserved untracked tool are not claimed published. This is source identity, not a clean checkout rebuild or gameplay admission.',
 source_receipts=[pin(p)for p in snapshots],published_source_count=len(published),private_input_count=len(private),
 published_authored_sources=published,private_build_inputs=private,
 component=pin(F/(B+'NATIVE_VISIBILITY_QUEUE_COMPONENT.json')),closeout_gates=pin(F/(B+'final-gates02/RESULT.json')),
 baseline=pin(F/(B+'baseline-02/RESULT.json')),falsification=pin(F/(B+'falsifier-02/RESULT.json')),
 earlier_plan_failure=pin(F/(B+'falsifier-01/RESULT.json')),publication_staging_failure=pin(publication/'PUBLICATION_STAGING_FAILURE01.json'),
 oracle_runs=0,audio='NONE',frames='12 NativeMain diagnostic frames plus1 direct queue frame;2 first-draw depth readbacks are not extra frames.',
 actual_source_task_draw_admission='OPEN',whole_game_acceptance='OPEN',ledger=dict(verified_owners=20,transformed=2,native=236,new_credit=0),
 publication_tools=[pin(p)for p in sorted(publication.iterdir())],driver=pin(Path(__file__)))
out=F/(B+'SOURCE_PUBLICATION.json');save(out,receipt)
record=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';j=read(record)
j['retail_visibility_queue_20261130']['native_publication']=dict(implementation_commit=impl,source_tree_seal=dict(path=B+'SOURCE_PUBLICATION.json',sha256=sha(out)),branch='main',fresh_clean_checkout_rebuild=False,scope='Measured authored source identity; bounded diagnostic component, no actual source wall task/draw or gameplay admission.')
save(record,j)
print('SEALED_NATIVE_SOURCE',impl,len(published),len(private),flush=True)
