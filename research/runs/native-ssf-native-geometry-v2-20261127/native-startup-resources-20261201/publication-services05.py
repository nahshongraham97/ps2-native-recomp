from pathlib import Path
import gzip, hashlib, importlib.util, json, os, re, shutil, subprocess, sys

R=Path(r'D:\Codex\work\mkar-stageb-next-20261201')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
PACKAGE='research/runs/native-ssf-native-geometry-v2-20261127/native-startup-resources-20261201'
WORK='research/runs/native-ssf-native-geometry-v2-20261127.json'
O=R/'publication-services04'
O.mkdir(exist_ok=True)

def load(p): return json.loads(Path(p).read_bytes())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8',newline='\n')
def pin(p):
 p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def git(root,*args,raw=False):
 data=subprocess.check_output(['git','-c','core.autocrlf=false','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol',*args],cwd=root)
 return data if raw else data.decode('utf-8').strip()

def preserve():
 assert shutil.disk_usage(R).free>=12*(1<<30)
 assert sha(P/'research/doc-audit-20261118/inventory.json')=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
 n='tools/research/prove_executed_library_ownership.py'
 assert sha(F/n)=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343' and not git(F,'ls-files','--',n)
 assert git(F,'rev-parse','refs/heads/r192-aot-closure-proof')=='31d087fa59274d15e35dba1e6c62fe1c53001563'
 for root in (P,F):assert git(root,'branch','--show-current')=='main'

def copy_receipts(paths):
 idx=F/PACKAGE/'INDEX.json';old=load(idx)['files'] if idx.exists() else []
 rows={r['original_path']:r for r in old}
 for p in paths:
  p=Path(p);assert p.is_relative_to(R) and p.is_file(),str(p)
  assert p.suffix in ('.json','.py','.log','.txt'),str(p)
  assert '.private.' not in p.name and p.name!='reference.cpp',str(p)
  data=p.read_bytes();compress=len(data)>180000
  dest=F/PACKAGE/(p.relative_to(R).as_posix()+('.gz' if compress else ''))
  dest.parent.mkdir(parents=True,exist_ok=True)
  content=gzip.compress(data,mtime=0) if compress else data
  if dest.exists():assert dest.read_bytes()==content,'Published receipt is immutable: '+str(dest)
  else:dest.write_bytes(content)
  rows[str(p)]=dict(path=dest.relative_to(F).as_posix(),bytes=len(content),sha256=sha(dest),encoding='gzip' if compress else 'identity',original_path=str(p),original_bytes=len(data),original_sha256=sha(p))
 save(idx,dict(schema='mkar.native-startup-resources.evidence-index.v1',files=sorted(rows.values(),key=lambda r:r['path']),scope='Authored receipts/controllers and bounded source contracts. No private assets, original full instruction dumps, binaries or compiler packages. Large receipts deterministically compressed; original hashes retained.'))
 return rows

def proof_metadata():
 preserve();delivery=load(R/'proof-refresh04/DELIVERY04.json')
 keys=('legacy','strict_proof','strict_receipt')
 for k in keys:assert sha(delivery[k]['path'])==delivery[k]['sha256']
 rows=copy_receipts([delivery[k]['path'] for k in keys]+[R/'proof-refresh04/DELIVERY04.json',R/'proof-refresh04/execution04/RESULT.json'])
 old=P/'research/ledger/aot_coverage_inventory.json'
 assert sha(old)=='2033ff81a7d520241721420486f5ddd3ea7a61b0efbd4339b79b1a878476347c'
 assert sha(F/'research/ledger/aot_coverage_inventory.json')==sha(old)
 original=load(old);d=load(old);m=d['memory_abi_transform']
 m['measurement']['receipt_path']=rows[delivery['legacy']['path']]['path']
 m['measurement']['receipt_sha256']=delivery['legacy']['sha256']
 m['additional_measurements'][0]['proof_path']=rows[delivery['strict_proof']['path']]['path']
 m['additional_measurements'][0]['receipt_path']=rows[delivery['strict_receipt']['path']]['path']
 m['additional_measurements'][0]['receipt_sha256']=delivery['strict_receipt']['sha256']
 changes=[]
 def compare(a,b,path=''):
  assert type(a)==type(b)
  if isinstance(a,dict):
   assert a.keys()==b.keys()
   for k in a:compare(a[k],b[k],path+'.'+k)
  elif isinstance(a,list):
   assert len(a)==len(b)
   for i,(x,y) in enumerate(zip(a,b)):compare(x,y,path+f'[{i}]')
  elif a!=b:changes.append(path)
 compare(original,d)
 assert sorted(changes)==sorted(delivery['exact_changed_json_paths'])
 shutil.copyfile(old,O/'inventory.before.json')
 save(old,d)
 save(O/'INVENTORY_APPLIED.json',dict(status='PASS_FIVE_AUTHENTICATED_RECEIPT_LEAVES_ONLY',changed_json_paths=changes,before_sha256=sha(O/'inventory.before.json'),after_sha256=sha(old),verified_counts={'ownership':20,'transformed':615,'native':236},source_rows_unchanged=True,receipt_bytes_unchanged=True,LF_normalized=True))
 print('PROOF_METADATA_APPLIED',sha(old),flush=True)

def proof05():
 preserve();p=R/'legacy-proof05/VERIFICATION.json';assert sha(p)=='1b94a2830e6697131d21acfdbfc63033bf8cc2888d4b1b806d0230b30da64025'
 receipt=load(p);assert receipt['status']=='PASS'
 rows=copy_receipts([p,R/'proof-refresh05/DELIVERY05.json',R/'anchor-correction05/METADATA_DELTA05.json'])
 inv=P/'research/ledger/aot_coverage_inventory.json';before=inv.read_bytes();d=load(inv);m=d['memory_abi_transform']['measurement']
 assert m['receipt_sha256']=='ae4ceb22906b4b517ad1db3bb7f6c7396ec6421338753b2356133ff81737f2f4'
 m['receipt_path']=rows[str(p)]['path'];m['receipt_sha256']=sha(p)
 (O/'inventory.pre05.json').write_bytes(before);save(inv,d)
 save(O/'INVENTORY_APPLIED05.json',dict(status='PASS_FRESH_EXECUTED_LEGACY05_RECEIPT_AFTER_FIVE_LOCATOR_METADATA_DELTA',before_sha256=hashlib.sha256(before).hexdigest(),after_sha256=sha(inv),receipt=pin(p),strict04_unchanged=True,transformed=615,native=236,ownership=20))
 print('FRESH05_METADATA_APPLIED',sha(inv),flush=True)

def strict05():
 preserve();proof=R/'strict-proof05/V2_STAGE_B_PROOF.json';receipt=R/'strict-proof05/V2_STAGE_B_RECEIPT.json'
 assert sha(proof)=='32bad5246d717d15a8bf6b65ab6c8ca26a46e84e74a391d011f44126fa7c59d8'
 assert sha(receipt)=='f5624babdad0609332fc268a635e9610a985f5b153f527b839922d0ef948ed66'
 rows=copy_receipts([proof,receipt,R/'proof-refresh05/STRICT_DELIVERY05.json'])
 inv=P/'research/ledger/aot_coverage_inventory.json';before=inv.read_bytes();d=load(inv);m=d['memory_abi_transform']['additional_measurements'][0]
 assert m['receipt_sha256']=='946fa698db7d59ea4200a6be56d5b44fc816a9f84bedd24dd49ad5a71dff155e'
 m['proof_path']=rows[str(proof)]['path'];m['proof_sha256']=sha(proof);m['receipt_path']=rows[str(receipt)]['path'];m['receipt_sha256']=sha(receipt)
 (O/'inventory.pre-strict05.json').write_bytes(before);save(inv,d)
 save(O/'INVENTORY_STRICT05_APPLIED.json',dict(status='PASS_FRESH_CURRENT_DIRECTORY_BINARY_RECEIPTS',before_sha256=hashlib.sha256(before).hexdigest(),after_sha256=sha(inv),proof=pin(proof),receipt=pin(receipt),only_proof_locator_and_receipt_changes=True,transformed=615,native=236,ownership=20))
 print('FRESH_STRICT05_METADATA_APPLIED',sha(inv),flush=True)

def ledger():
 preserve();temp=O/'temp';temp.mkdir(exist_ok=True)
 number=4
 while (O/f'ledger-attempt-{number:02d}').exists():number+=1
 attempt=O/f'ledger-attempt-{number:02d}';attempt.mkdir()
 env=os.environ.copy();env.update(TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),PYTHONDONTWRITEBYTECODE='1',MKA_CHECK_BUILD_DIR=r'D:\Codex\work\mkar-pivot-20261201\build')
 before=sha(P/'research/ledger/functions.csv')
 for name,args in [('generate',['generate_ledgers.py','--bounded']),('sync',['sync_verify.py','--sync']),('verify',['sync_verify.py'])]:
  cmd=[sys.executable,'-B',str(P/'tools/research'/args[0]),*args[1:]]
  result=subprocess.run(cmd,cwd=P,env=env,capture_output=True)
  (attempt/(name+'.stdout.log')).write_bytes(result.stdout);(attempt/(name+'.stderr.log')).write_bytes(result.stderr)
  save(attempt/(name+'.RESULT.json'),dict(status='PASS' if result.returncode==0 else 'FAIL',argv=cmd,exit_code=result.returncode,stdout=pin(attempt/(name+'.stdout.log')),stderr=pin(attempt/(name+'.stderr.log'))))
  assert result.returncode==0,result.stderr.decode(errors='replace')[-3000:]
 assert sha(P/'research/ledger/functions.csv')==before==sha(F/'research/ledger/functions.csv'),'functions.csv must remain byte-identical to the fresh1220-source receipt'
 save(O/'LEDGER_SYNC.json',dict(status='PASS',functions_csv_sha256=before,functions_csv_unchanged=True,credit_added=0))
 save(O/'CURRENT_LEDGER_ATTEMPT.json',dict(status='PASS',path=str(attempt)))
 print('BOUNDED_GENERATION_SYNC_PASS',before,flush=True)

def prepare_commit_lists():
 preserve();old=load(R/'publication-preflight01/PUBLICATION_ALLOWLIST01.json')
 for role,root in [('fork',F),('parent',P)]:
  paths={r['relative_destination'] for r in old[role]}
  paths.update(['research/ledger/aot_coverage_inventory.json','research/ledger/functions.csv','research/ledger/ported_function_evidence.json','progress.svg'])
  # Only named generated tracked ledger files, never unrelated untracked work.
  paths.update(git(root,'diff','--name-only','--','research/ledger').splitlines())
  if role=='fork':
   index=load(F/PACKAGE/'INDEX.json');evidence={r['path']for r in index['files']}
   assert all(n.startswith(PACKAGE+'/')for n in evidence)
   actual={p.relative_to(F).as_posix()for p in (F/PACKAGE).rglob('*')if p.is_file()}
   assert actual==evidence|{PACKAGE+'/INDEX.json'},actual.symmetric_difference(evidence|{PACKAGE+'/INDEX.json'})
   for row in index['files']:
    name=row['path'];assert sha(F/name)==row['sha256']
    assert (F/name).suffix in ('.json','.py','.log','.txt','.gz') and '.private.' not in name and 'reference.cpp' not in name,name
   paths.update(actual)
  changed=set(git(root,'diff','--name-only').splitlines());assert changed<=paths,changed-paths
  save(O/(role+'-ALLOWLIST.json'),sorted(paths))
 print('REVIEWED_EXPLICIT_ALLOWLISTS_READY')

def measured_join(revision=None):
 measured=load(R/'publication-preflight01/SOURCE_PUBLICATION_MAP01.json')
 current_suite=load(R/'full-suite-services04/RESULT.json')
 assert current_suite['status']=='PASS' and not current_suite['source_changed'] and not current_suite['input_changed']
 current_sources=load(R/'full-suite-services04/SOURCE_AFTER.json')
 assert len(current_sources)==1196
 delta=load(R/'anchor-correction05/METADATA_DELTA05.json')
 legacy=load(R/'legacy-proof05/VERIFICATION.json')
 assert sha(R/'legacy-proof05/VERIFICATION.json')=='1b94a2830e6697131d21acfdbfc63033bf8cc2888d4b1b806d0230b30da64025'
 indexed={}
 if revision=='index':
  raw=git(F,'ls-files','--stage','-z',raw=True)
  for row in raw.split(b'\0'):
   if row:
    meta,name=row.split(b'\t',1);mode,blob,stage=meta.split();assert stage==b'0';indexed[name.decode()]=blob.decode()
 elif revision:
  raw=git(F,'ls-tree','-r','-z',revision,raw=True)
  for row in raw.split(b'\0'):
   if row:
    meta,name=row.split(b'\t',1);mode,kind,blob=meta.split();assert kind==b'blob';indexed[name.decode()]=blob.decode()
 rows=[]
 for row in measured['source_map']:
  name=row['relative_destination'];data=(F/name).read_bytes();h=hashlib.sha256(data).hexdigest()
  expected=delta['fork_functions_sha256'] if name=='research/ledger/functions.csv'else row['measured_sha256']
  assert h==expected,'Unmeasured source cannot be staged/pushed: '+name
  assert h==current_sources[name],'Final1196-key suite epoch must match publication: '+name
  assert legacy['source_sha256'][name]==h,'Fresh1220 legacy source pin: '+name
  blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
  preserved_untracked=name=='tools/research/prove_executed_library_ownership.py'
  if preserved_untracked:
   assert h=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343'
   assert not git(F,'ls-files','--',name),'Preserved ownership script must stay untracked'
   if revision:assert name not in indexed
  elif revision:assert indexed.get(name)==blob,'Indexed/committed bytes differ from measured source: '+name
  rows.append(dict(path=name,sha256=h,git_blob=None if preserved_untracked else blob,bytes=len(data),publication_scope='preserved_untracked_input_not_published'if preserved_untracked else'published_source'))
 assert len(rows)==1196
 return rows

def commit(role,expected,message):
 preserve();root=F if role=='fork'else P
 assert load(R/'PROTECTION04.json')['status']=='PASS'
 assert git(root,'rev-parse','HEAD')==git(root,'rev-parse','origin/main')==git(root,'ls-remote','origin','refs/heads/main').split()[0]==expected
 assert not git(root,'diff','--cached','--name-only'),'An existing index must be reviewed separately'
 measured_join()
 allowed=set(load(O/(role+'-ALLOWLIST.json')))
 changed=set(git(root,'diff','--name-only').splitlines());assert changed<=allowed,changed-allowed
 assert not git(root,'diff','--name-only','--diff-filter=D'),'No deletion authorized'
 excluded={'tools/research/prove_executed_library_ownership.py','research/doc-audit-20261118/inventory.json'}
 assert not allowed.intersection(excluded)
 paths=sorted(n for n in allowed if(root/n).is_file())
 spec=O/(role+'-'+expected[:8]+'.nul');spec.write_bytes(b'\0'.join(n.encode()for n in paths)+b'\0')
 git(root,'add','--pathspec-from-file='+str(spec),'--pathspec-file-nul')
 staged=git(root,'diff','--cached','--name-only').splitlines();assert staged and set(staged)<=allowed
 helper=Path(r'D:\Codex\work\mkar-native-reset-resources-20261201/model-review/verify_git_index_batch01.py')
 assert sha(helper)=='a4cc569fc3e480eb4b19e2bab2bcf40364321b68d8d840d24ef48f471dcf2761'
 sp=importlib.util.spec_from_file_location('index_check',helper);mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
 rows=[dict(path=n,sha256=sha(root/n),bytes=(root/n).stat().st_size)for n in staged]
 save(O/(role+'-'+expected[:8]+'-INDEX.json'),mod.verify(root,rows,expected))
 if role=='fork':save(O/(role+'-'+expected[:8]+'-MEASURED_INDEX.json'),dict(status='PASS_1195_MEASURED_PLUS_APPROVED_CSV_DELTA',sources=measured_join('index')))
 git(root,'diff','--cached','--check')
 refs=git(root,'for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()
 git(root,'commit','-m',message);head=git(root,'rev-parse','HEAD')
 if role=='fork':measured_join(head)
 result=subprocess.run(['git','push','origin','main'],cwd=root,capture_output=True)
 (O/(role+'-'+head[:8]+'-push.log')).write_bytes(result.stdout+result.stderr);assert result.returncode==0,result.stderr.decode(errors='replace')
 assert head==git(root,'rev-parse','origin/main')==git(root,'ls-remote','origin','refs/heads/main').split()[0]
 assert not git(root,'status','--porcelain','-uno')
 assert [r for r in refs if not r.startswith('refs/heads/main ')]==[r for r in git(root,'for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()if not r.startswith('refs/heads/main ')]
 save(O/(role+'-'+head[:8]+'-PUBLISHED.json'),dict(role=role,status='PUSHED_MAIN_TRACKED_CLEAN',before=expected,after=head,files=rows))
 print(role,head,flush=True)
 return head

def seal(impl):
 preserve();assert git(F,'rev-parse','HEAD')==impl
 measured=load(R/'publication-preflight01/SOURCE_PUBLICATION_MAP01.json');all_joined=measured_join(impl);joined=[r for r in all_joined if r['publication_scope']=='published_source'];untracked=[r for r in all_joined if r['publication_scope']=='preserved_untracked_input_not_published'];metadata=[]
 assert len(joined)==1195 and len(untracked)==1
 for row in measured['source_map']:
  name=row['relative_destination'];current=sha(F/name)
  if name=='research/ledger/functions.csv':
   assert current==load(R/'anchor-correction05/METADATA_DELTA05.json')['fork_functions_sha256']
   metadata.append(dict(path=name,suite03_sha256=row['measured_sha256'],published_sha256=current,verified_metadata_delta=pin(R/'anchor-correction05/METADATA_DELTA05.json'),verification_scope='Only5 evidence_path locators changed; no executable behavior/ownership/credit/membership changes. Fresh actual legacy05 receipt authenticates final metadata.'))
  else:assert current==row['measured_sha256'],name
 receipt=dict(schema='mkar.native-startup-resources.source-publication.v1',status='PASS_1195_PUBLISHED_SOURCE_BLOBS_ONE_PRESERVED_UNTRACKED_INPUT',implementation_commit=impl,published_sources=joined,preserved_untracked_inputs=untracked,measured_snapshot_keys=1196,earlier_suite03_metadata_delta=metadata,current_suite=pin(R/'full-suite-services04/RESULT.json'),current_source_manifest=pin(R/'full-suite-services04/SOURCE_AFTER.json'),evidence_index=pin(F/PACKAGE/'INDEX.json'),fresh_clean_checkout_rebuild=False,build_scope='Retained native Windows build:86explicit targets/107executions, finalkey17unique source plants; canonical negative gate builds only.',actual_source_skin_GPU_branch='UNEXECUTED_REQUIRED_WORLD0507_PIPELINES_POSE_PRODUCTION',whole_game_acceptance='OPEN',ledger={'ownership':20,'transformed':615,'native':236})
 save(F/PACKAGE/'SOURCE_PUBLICATION.json',receipt)
 p=F/WORK;d=load(p);d['native_world_object_services_followup_20261201']['source_publication']=dict(path=PACKAGE+'/SOURCE_PUBLICATION.json',sha256=sha(F/PACKAGE/'SOURCE_PUBLICATION.json'),implementation_commit=impl);save(p,d)
 pattern=r'(\*\*Verified Fork Commit\*\*:\s*\[\x60)[0-9a-f]{8}(\x60\]\(https://github\.com/nahshongraham97/ps2-native-recomp/commit/)[0-9a-f]{40}(\))'
 for root in(P,F):
  for name in ('README.md','TASK_BOARD.md','PORT_STATUS.md'):
   p=root/name;t,c=re.subn(pattern,lambda match:match[1]+impl[:8]+match[2]+impl+match[3],p.read_text());assert c==1,(p,c);p.write_text(t,encoding='utf-8',newline='\n')
 save(O/'fork-ALLOWLIST.json',[WORK,PACKAGE+'/SOURCE_PUBLICATION.json','README.md','TASK_BOARD.md','PORT_STATUS.md'])
 print('SOURCE_SEAL_READY',impl,len(joined),flush=True)

if __name__=='__main__':
 if sys.argv[1]=='proof':proof_metadata()
 elif sys.argv[1]=='proof05':proof05()
 elif sys.argv[1]=='strict05':strict05()
 elif sys.argv[1]=='ledger':ledger()
 elif sys.argv[1]=='prepare':prepare_commit_lists()
 elif sys.argv[1]=='commit':commit(*sys.argv[2:])
 elif sys.argv[1]=='seal':seal(sys.argv[2])
 else:raise ValueError(sys.argv[1])
