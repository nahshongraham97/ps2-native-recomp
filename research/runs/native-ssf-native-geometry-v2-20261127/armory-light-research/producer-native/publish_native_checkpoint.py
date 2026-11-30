from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys

R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n',newline='\n')

def main():
    role,expected,message=sys.argv[1:4]
    root=P if role=='parent' else F
    allowed=set(read(R/'NATIVE_APPROVED_PATHS.json')[role])
    def git(*args,raw=False):
        x=subprocess.run(['git','-c','core.autocrlf=false',*args],cwd=root,capture_output=True,check=True)
        return x.stdout if raw else x.stdout.decode().strip()
    assert git('branch','--show-current')=='main'
    assert git('rev-parse','HEAD')==git('ls-remote','origin','refs/heads/main').split()[0]==expected
    assert set(git('diff','--name-only').splitlines())<=allowed,'Unapproved tracked change'
    assert set(git('diff','--cached','--name-only').splitlines())<=allowed,'Foreign staged path'
    assert read(R/'native-final-gates02/RESULT.json')['status']=='PASS_DIAGNOSTIC_COMPONENT_CLOSEOUT_GATES'
    assert read(R/'native-final-gates02/PROTECTION.json')['protected_files']==4730
    assert shutil.disk_usage(R).free>=12*(1<<30)
    frozen='31d087fa59274d15e35dba1e6c62fe1c53001563'
    assert subprocess.check_output(['git','rev-parse','refs/heads/r192-aot-closure-proof'],cwd=F,text=True).strip()==frozen
    assert sha(P/'research/doc-audit-20261118/inventory.json')=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
    assert sha(F/'tools/research/prove_executed_library_ownership.py')=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343'
    # Reuse valid executed checks only when every measured source hash still agrees.
    for path in (R/'baseline-03/SOURCES_BEFORE.json',R/'all-01/SOURCE_FILES.json'):
        assert all(sha(F/n)==h for n,h in read(path).items()),str(path)
    focused=read(R/'producer-focused-build-03/BUILD.json')
    assert all(sha(F/n)==h for n,h in focused['source_pins'].items())
    index=F/'research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/producer-native/FINAL_INDEX.json'
    for row in read(index)['files']:assert sha(F/row['path'])==row['sha256']
    refs_before=git('for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()
    pathspec=R/(role+'-native-pathspec.nul')
    pathspec.write_bytes(b'\0'.join(n.encode() for n in sorted(allowed))+b'\0')
    git('add','--pathspec-from-file='+str(pathspec),'--pathspec-file-nul')
    staged=set(git('diff','--cached','--name-only').splitlines())
    assert staged and staged<=allowed
    assert 'tools/research/prove_executed_library_ownership.py' not in staged
    for n in staged:
        data=(root/n).read_bytes()
        assert hashlib.sha256(git('show',':'+n,raw=True)).hexdigest()==hashlib.sha256(data).hexdigest(),n
        assert b'\r\r\n' not in data,('Doubled CR',n)
    git('-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--cached','--check')
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TEMP=str(R/'temp'),TMP=str(R/'temp'))
    sync=subprocess.run([sys.executable,'-B',str(P/'tools/research/sync_verify.py')],cwd=P,env=env,capture_output=True,check=True)
    sys.path.insert(0,str(P/'tools/research'))
    from generate_ledgers import validate_current_docs
    validate_current_docs(P)
    receipt=dict(role=role,before=expected,branch='main',staged_paths=sorted(staged),staged_sha256={n:sha(root/n)for n in staged},sync_stdout=sync.stdout.decode(),force_push=False,driver_sha256=sha(Path(__file__)))
    dump(R/('native-'+role+'-STAGING.json'),receipt)
    print(git('commit','-m',message),flush=True)
    head=git('rev-parse','HEAD')
    push=subprocess.run(['git','push','origin','main'],cwd=root,capture_output=True)
    (R/('native-'+role+'-push.log')).write_bytes(push.stdout+push.stderr)
    assert push.returncode==0,(push.returncode,push.stderr.decode())
    assert git('ls-remote','origin','refs/heads/main').split()[0]==git('rev-parse','origin/main')==head
    assert not git('status','--porcelain','--untracked-files=no')
    refs_after=git('for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()
    assert [x for x in refs_before if not x.startswith('refs/heads/main ')]==[x for x in refs_after if not x.startswith('refs/heads/main ')]
    receipt.update(after=head,remote_main=head,tracked_tree_clean=True)
    dump(R/('native-'+role+'-PUBLICATION.json'),receipt)
    print('PUSHED_MAIN',role,head,flush=True)

if __name__=='__main__':main()
