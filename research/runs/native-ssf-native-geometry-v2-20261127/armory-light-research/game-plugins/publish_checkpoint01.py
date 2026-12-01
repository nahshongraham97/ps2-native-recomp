from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/game-plugins/'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
def main():
 role,expected,message,tag=sys.argv[1:5];assert role in('fork','parent')
 root=F if role=='fork'else P
 def git(*args,raw=False):
  x=subprocess.check_output(['git','-c','core.autocrlf=false',*args],cwd=root)
  return x if raw else x.decode().strip()
 assert git('branch','--show-current')=='main'
 assert git('rev-parse','HEAD')==git('rev-parse','origin/main')==git('ls-remote','origin','refs/heads/main').split()[0]==expected
 allowed=set(read(R/('APPROVED_'+role.upper()+'_PATHS.json')))
 changes=set(git('diff','--name-only').splitlines())|set(git('diff','--cached','--name-only').splitlines())
 assert changes<=allowed,changes-allowed
 assert read(R/'final-gates01/RESULT.json')['status']=='PASS_NATIVE_GAME_PLUGIN_METADATA_PREFIX_CLOSEOUT'
 assert read(R/'final-gates01/PROTECTION.json')['protected_files']==4730
 assert shutil.disk_usage(R).free>=12*(1<<30)
 assert sha(P/'research/doc-audit-20261118/inventory.json')=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
 tool='tools/research/prove_executed_library_ownership.py'
 assert sha(F/tool)=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343'
 assert not subprocess.check_output(['git','ls-files','--',tool],cwd=F)
 assert subprocess.check_output(['git','rev-parse','refs/heads/r192-aot-closure-proof'],cwd=F,text=True).strip()=='31d087fa59274d15e35dba1e6c62fe1c53001563'
 for snapshot in('CURRENT_VERIFIED_SOURCE_MAP01.json',):
  assert all(sha(F/n)==h for n,h in read(R/snapshot).items()),snapshot
 for row in read(F/(B+'INDEX.json'))['files']:assert sha(F/row['path'])==row['sha256'],row['path']
 refs_before=git('for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()
 paths={n for n in allowed if(root/n).is_file()}
 spec=R/(tag+'-pathspec.nul');spec.write_bytes(b'\0'.join(n.encode()for n in sorted(paths))+b'\0')
 git('add','--pathspec-from-file='+str(spec),'--pathspec-file-nul')
 staged=set(git('diff','--cached','--name-only').splitlines())
 assert staged and staged<=allowed and tool not in staged
 import importlib.util
 helper=Path('D:\\Codex\\work\\mkar-native-reset-resources-20261201\\model-review\\verify_git_index_batch01.py')
 assert sha(helper)=='a4cc569fc3e480eb4b19e2bab2bcf40364321b68d8d840d24ef48f471dcf2761'
 spec=importlib.util.spec_from_file_location('batch_index',helper);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 rows=[dict(path=n,sha256=sha(root/n),bytes=(root/n).stat().st_size)for n in sorted(staged)]
 verification=mod.verify(root,rows,expected);save(R/(tag+'-INDEX_BYTE_JOIN.json'),verification)
 # Reject deletions, unmerged entries and gitlinks; no staged path outside the exact approved set.
 entries=mod.index_entries(git('ls-files','--stage','-z',raw=True))
 assert all(entries[n][0]in('100644','100755')for n in staged)
 assert not git('diff','--cached','--name-only','--diff-filter=D')

 git('-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--cached','--check')
 env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1')
 x=subprocess.run([sys.executable,'-B',str(P/'tools/research/sync_verify.py')],cwd=P,env=env,capture_output=True,check=True)
 sys.path.insert(0,str(P/'tools/research'))
 from generate_ledgers import validate_current_docs
 validate_current_docs(P)
 result=dict(role=role,before=expected,branch='main',staged_paths=sorted(staged),staged_sha256={n:sha(root/n)for n in staged},sync=x.stdout.decode(),force_push=False,driver_sha256=sha(Path(__file__)))
 save(R/(tag+'-STAGING.json'),result)
 git('commit','--quiet','-m',message)
 head=git('rev-parse','HEAD');x=subprocess.run(['git','push','origin','main'],cwd=root,capture_output=True)
 (R/(tag+'-push.log')).write_bytes(x.stdout+x.stderr);assert x.returncode==0,x.stderr.decode()
 assert head==git('rev-parse','origin/main')==git('ls-remote','origin','refs/heads/main').split()[0]
 assert not git('status','--porcelain','--untracked-files=no')
 refs_after=git('for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()
 assert [x for x in refs_before if not x.startswith('refs/heads/main ')]==[x for x in refs_after if not x.startswith('refs/heads/main ')]
 result.update(after=head,remote_main=head,tracked_clean=True);save(R/(tag+'-PUBLICATION.json'),result)
 print('PUSHED_MAIN',role,head,flush=True)
if __name__=='__main__':main()

