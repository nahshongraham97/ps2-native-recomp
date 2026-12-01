from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/game-plugins/'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
def git(*args):return subprocess.check_output(['git',*args],cwd=F).decode().strip()
def main():
 implementation=sys.argv[1]
 assert git('branch','--show-current')=='main'
 assert git('rev-parse','HEAD')==git('rev-parse','origin/main')==git('ls-remote','origin','refs/heads/main').split()[0]==implementation
 assert not git('status','--porcelain','--untracked-files=no')
 tree={}
 for item in subprocess.check_output(['git','ls-tree','-rz',implementation],cwd=F).split(b'\0'):
  if item:
   descriptor,name=item.split(b'\t',1);tree[name.decode()]=descriptor.split()[2].decode()
 snapshots=[R/'CURRENT_VERIFIED_SOURCE_MAP01.json']
 measured={}
 for path in snapshots:
  for n,h in read(path).items():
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
   row['status']='PRESERVED_UNTRACKED_TOOL'if n.startswith('tools/')else'PRIVATE_BUILD_INPUT_OR_EXISTING_SDK'
   private.append(row)
 for row in read(F/(B+'INDEX.json'))['files']:assert sha(F/row['path'])==row['sha256'],row['path']
 receipt=dict(schema='mkar.native-game-plugins.source-publication.v1',status='PASS_MEASURED_AUTHORED_SOURCES_EQUAL_PUBLISHED_BLOBS',
 implementation_commit=implementation,branch='main',original_measurement_head='d6416852e108d78f0257a15604771e79b74f5ddf',
 measured_with_tracked_and_untracked_authored_changes=True,fresh_clean_checkout_rebuild=False,
 source_join='Measured authored SHA256 and actual Git blob identities equal published implementation tree. No fresh clean-checkout build or whole-game equivalence claimed.',
 source_receipts=[pin(p)for p in snapshots],published_source_count=len(published),private_input_count=len(private),
 published_authored_sources=published,private_build_inputs=private,evidence_index=pin(F/(B+'INDEX.json')),
 final_gates=pin(R/'final-gates01/RESULT.json'),notification9_falsification=pin(R/'notifications-falsification01/RESULT.json'),source20_falsification=pin(R/'auxiliary-falsification01/RESULT.json'),new14_falsification=pin(R/'falsification02/RESULT.json'),unused_tool_delta=pin(R/'falsifier-quote-search-fix01/FIX_RECEIPT01.json'),
 numeric_scope='No arithmetic convention changed; existing retainedAOT policy preserved. Native size_t resource counts replace console capacity/overflow. Source/fullcallee and gameplay admission OPEN',
 gpu_scope='Current headless reaches required1CDBE0 BEFORE1861B0 withzero game/movieframes. Direct reset component retains required126F90 refusal; separate authenticGPU components pass; gameplay/completion/EngineOpenStart remainOPEN',
 original_game_runs=0,audio='NONE',whole_game_acceptance='OPEN',ledger=dict(verified_owners=20,transformed=2,native=236,delta=0),driver=pin(Path(__file__)))
 out=F/(B+'SOURCE_PUBLICATION.json');save(out,receipt)
 q=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=read(q)
 d['native_game_plugins_20261201']['native_publication']=dict(implementation_commit=implementation,source_tree_seal=dict(path=B+'SOURCE_PUBLICATION.json',sha256=sha(out)),branch='main',fresh_clean_checkout_rebuild=False,scope='Measured native component source identity; admission/gameplay OPEN.')
 save(q,d);print('SEALED_NATIVE_GAME_PLUGIN_PREFIX_SOURCE',implementation,len(published),len(private),flush=True)
if __name__=='__main__':main()

