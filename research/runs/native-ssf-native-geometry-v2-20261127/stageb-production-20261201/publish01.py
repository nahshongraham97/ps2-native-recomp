from pathlib import Path
import gzip,hashlib,importlib.util,json,re,shutil,subprocess,sys
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';O=R/'publication01';O.mkdir(exist_ok=True)
PACKAGE='research/runs/native-ssf-native-geometry-v2-20261127/stageb-production-20261201'
WORK='research/runs/native-ssf-native-geometry-v2-20261127.json'
BASE={'fork':'d2cd9289e2b3fc04c0ef372fd6b09f11d301d384','parent':'34383e9add0bab3a203b23ce7a80f2f78d715a14'}
def load(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8',newline='\n')
def pin(p):p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def git(root,*args,raw=False):
 data=subprocess.check_output(['git','-c','core.autocrlf=false',*args],cwd=root)
 return data if raw else data.decode('utf-8').strip()
def check_preserved():
 assert load(R/'PROTECTION01.json')['status']=='PASS'
 assert sha(P/'research/doc-audit-20261118/inventory.json')=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
 t='tools/research/prove_executed_library_ownership.py';assert not git(F,'ls-files','--',t)
 assert sha(F/t)=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343'
 assert git(F,'rev-parse','refs/heads/r192-aot-closure-proof')=='31d087fa59274d15e35dba1e6c62fe1c53001563'
 assert shutil.disk_usage(R).free>=12*(1<<30)
def publish_files(paths):
 rows=[]
 for p in sorted(set(map(Path,paths))):
  assert p.is_relative_to(R)and p.is_file();assert p.suffix in('.json','.py','.log','.txt','.gz')
  assert not any(x in p.parts for x in('temp','proposal','canonical-wip-freeze01','typed-codegen-output'))
  data=p.read_bytes();rel=p.relative_to(R).as_posix();compressed=len(data)>180000 and p.suffix!='.gz'
  dest=F/PACKAGE/(rel+('.gz'if compressed else''));dest.parent.mkdir(parents=True,exist_ok=True)
  encoded=gzip.compress(data,mtime=0)if compressed else data
  if dest.exists():assert dest.read_bytes()==encoded,'Existing publication evidence must be immutable'
  else:dest.write_bytes(encoded)
  rows.append(dict(path=dest.relative_to(F).as_posix(),bytes=len(encoded),sha256=sha(dest),encoding='gzip'if compressed else'identity',original_path=str(p),original_bytes=len(data),original_sha256=hashlib.sha256(data).hexdigest()))
 save(F/PACKAGE/'INDEX.json',dict(schema='mkar.stageb.production.evidence-index.v1',files=rows,scope='Authored source contracts, controllers, measured receipts and logs. Private assets, original instruction dumps, binaries and compiler packages excluded.'))
 return rows

def commit(role,expected,message):
 root=F if role=='fork'else P;check_preserved()
 assert git(root,'branch','--show-current')=='main'
 assert git(root,'rev-parse','HEAD')==git(root,'rev-parse','origin/main')==git(root,'ls-remote','origin','refs/heads/main').split()[0]==expected
 assert not git(root,'diff','--cached','--name-only'),'Unexpected existing index; do not include it'
 allowed=set(load(O/(role+'-ALLOWLIST.json')))
 changed=set(git(root,'diff','--name-only').splitlines());assert changed<=allowed,changed-allowed
 assert not git(root,'diff','--name-only','--diff-filter=D'),'No source deletions authorized by this batch'
 paths=sorted(n for n in allowed if(root/n).is_file())
 spec=O/(role+'-'+expected[:8]+'.nul');spec.write_bytes(b'\0'.join(n.encode()for n in paths)+b'\0')
 git(root,'add','--pathspec-from-file='+str(spec),'--pathspec-file-nul')
 staged=git(root,'diff','--cached','--name-only').splitlines();assert staged and set(staged)<=allowed
 forbidden={'runtime/include/mka/retail_skin_plugins.hpp','runtime/include/mka/retail_skin_resources.hpp','runtime/src/native/retail_skin_plugins.cpp','tests/test_retail_skin_plugins.cpp','tools/research/prove_executed_library_ownership.py'}
 assert not forbidden.intersection(staged)
 helper=Path(r'D:\Codex\work\mkar-native-reset-resources-20261201/model-review/verify_git_index_batch01.py')
 assert sha(helper)=='a4cc569fc3e480eb4b19e2bab2bcf40364321b68d8d840d24ef48f471dcf2761'
 specobj=importlib.util.spec_from_file_location('index_check',helper);m=importlib.util.module_from_spec(specobj);specobj.loader.exec_module(m)
 rows=[dict(path=n,sha256=sha(root/n),bytes=(root/n).stat().st_size)for n in staged]
 save(O/(role+'-'+expected[:8]+'-INDEX.json'),m.verify(root,rows,expected))
 git(root,'-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--cached','--check')
 refs=git(root,'for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()
 git(root,'commit','-m',message);head=git(root,'rev-parse','HEAD')
 result=subprocess.run(['git','push','origin','main'],cwd=root,capture_output=True)
 (O/(role+'-'+head[:8]+'-push.log')).write_bytes(result.stdout+result.stderr);assert result.returncode==0,result.stderr.decode()
 assert head==git(root,'rev-parse','origin/main')==git(root,'ls-remote','origin','refs/heads/main').split()[0]
 assert not git(root,'status','--porcelain','-uno')
 assert [r for r in refs if not r.startswith('refs/heads/main ')]==[r for r in git(root,'for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()if not r.startswith('refs/heads/main ')]
 save(O/(role+'-'+head[:8]+'-PUBLISHED.json'),dict(role=role,status='PUSHED_MAIN_TRACKED_CLEAN',before=expected,after=head,files=rows));print(role,head,flush=True)
 return head

def seal(impl):
 assert git(F,'rev-parse','HEAD')==impl
 sources=load(O/'MEASURED_PUBLIC_SOURCE_FILES.json');joined=[]
 for n,h in sources.items():
  data=git(F,'show',impl+':'+n,raw=True);assert hashlib.sha256(data).hexdigest()==h,n
  joined.append(dict(path=n,sha256=h,git_blob=git(F,'rev-parse',impl+':'+n),bytes=len(data)))
 receipt=dict(schema='mkar.stageb.production.source-publication.v1',status='PASS_MEASURED_AUTHORED_SOURCES_EQUAL_PUBLISHED_BLOBS',implementation_commit=impl,published_sources=joined,evidence_index=pin(F/PACKAGE/'INDEX.json'),fresh_clean_checkout_rebuild=False,build_scope='Retained native Windows build with explicit82targets, measured differential/component clients; private inputs stay external.',whole_game_acceptance='OPEN')
 save(F/PACKAGE/'SOURCE_PUBLICATION.json',receipt)
 p=F/WORK;d=load(p);d['strict_stageb_production_followup_20261201']['source_publication']=dict(path=PACKAGE+'/SOURCE_PUBLICATION.json',sha256=sha(F/PACKAGE/'SOURCE_PUBLICATION.json'),implementation_commit=impl);save(p,d)
 pattern=r'(\*\*Verified Fork Commit\*\*:\s*\[\x60)[0-9a-f]{8}(\x60\]\(https://github\.com/nahshongraham97/ps2-native-recomp/commit/)[0-9a-f]{40}(\))'
 for root in(P,F):
  for n in('README.md','TASK_BOARD.md','PORT_STATUS.md'):
   p=root/n;t,c=re.subn(pattern,lambda m:m[1]+impl[:8]+m[2]+impl+m[3],p.read_text());assert c==1;p.write_text(t,encoding='utf-8',newline='\n')
 save(O/'fork-ALLOWLIST.json',[WORK,PACKAGE+'/SOURCE_PUBLICATION.json','README.md','TASK_BOARD.md','PORT_STATUS.md'])
 print('SOURCE_SEAL_READY',impl,len(joined))
if __name__=='__main__':
 if sys.argv[1]=='commit':commit(*sys.argv[2:])
 elif sys.argv[1]=='seal':seal(sys.argv[2])
 else:raise ValueError(sys.argv[1])
