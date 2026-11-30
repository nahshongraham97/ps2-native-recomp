from pathlib import Path
import hashlib,json,subprocess,sys

R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/producer-native/'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
def git(*args):return subprocess.check_output(['git',*args],cwd=F).decode().strip()
impl=sys.argv[1]
assert git('branch','--show-current')=='main'
assert git('rev-parse','HEAD')==git('ls-remote','origin','refs/heads/main').split()[0]==impl
assert not git('status','--porcelain','--untracked-files=no')
tree={}
for line in subprocess.check_output(['git','ls-tree','-rz',impl],cwd=F).split(b'\0'):
 if not line:continue
 desc,name=line.split(b'\t',1);tree[name.decode()]=desc.split()[2].decode()
snapshots=[R/'baseline-03/SOURCES_BEFORE.json',R/'all-01/SOURCE_FILES.json',R/'producer-focused-build-03/BUILD.json']
measured={}
for p in snapshots:
 data=read(p);data=data.get('source_pins',data)
 for n,h in data.items():
  if n in measured:assert measured[n]==h,n
  measured[n]=h
published=[];private=[]
for n,h in sorted(measured.items()):
 p=F/n;data=p.read_bytes();assert hashlib.sha256(data).hexdigest()==h,n
 row=dict(path=n,sha256=h,bytes=len(data))
 if n in tree:
  blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
  assert tree[n]==blob,('Measured source differs from committed Git blob',n)
  row['git_blob']=blob;published.append(row)
 else:
  assert n=='tools/research/prove_executed_library_ownership.py' or n.startswith(('build/','third_party/sdl2/include/SDL2/')),('Unexpected unpublished source',n)
  row['status']='PRESERVED_UNTRACKED_TOOL' if n.startswith('tools/') else ('EXISTING_SDL_SDK_HEADER' if n.startswith('third_party/') else 'PRIVATE_GENERATED_BUILD_INPUT')
  private.append(row)
for row in read(F/(B+'FINAL_INDEX.json'))['files']:
 assert sha(F/row['path'])==row['sha256'],row['path']
receipt=dict(schema='mkar.native-light-producer.source-publication.v1',status='PASS_MEASURED_AUTHORED_SOURCES_EQUAL_PUBLISHED_BLOBS',implementation_commit=impl,branch='main',original_measurement_head='c794e29091276449458964bfb93f65203f980ed8',measured_with_tracked_and_untracked_authored_changes=True,fresh_clean_checkout_rebuild=False,source_join='Each measured authored file SHA256 and Git blob identity joins to the published implementation commit. Generated inputs and preserved untracked research tool remain separately pinned; no clean rebuild is claimed.',source_receipts=[pin(p) for p in snapshots],published_source_count=len(published),private_input_count=len(private),published_authored_sources=published,private_build_inputs=private,preserved_reporting_failure=pin(R/'PUBLICATION_SEAL_FAILURE01.json'),component=pin(F/(B+'NATIVE_PRODUCER_COMPONENT_CORRECTED.json')),closeout_gates=pin(F/(B+'native-final-gates02/RESULT.json')),baseline=pin(F/(B+'baseline-03/RESULT.json')),falsification=pin(F/(B+'producer-falsifier-02/RESULT.json')),protected_files=4730,oracle_runs=0,retail_draw_admission='OPEN_DIAGNOSTIC_FORCED_VISIBILITY_ONLY',whole_game_acceptance='OPEN',ledger=dict(verified_owners=20,transformed=2,native=236,new_credit=0),driver=pin(Path(__file__)))
out=F/(B+'SOURCE_PUBLICATION.json');out.write_text(json.dumps(receipt,indent=2)+'\n',newline='\n')
record=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';data=read(record);u=data['retail_light_producer_20261130']
u['native_publication']=dict(implementation_commit=impl,source_tree_seal=pin(out),branch='main',fresh_clean_checkout_rebuild=False,scope='Measured authored source identity against published Git blobs; diagnostic component only. Current source corresponds to the passing receipts. No whole-game or actual-retail-draw admission.')
record.write_text(json.dumps(data,indent=2)+'\n',newline='\n')
print('SEALED_NATIVE_PUBLISHED_SOURCE',impl,len(published),len(private),flush=True)
