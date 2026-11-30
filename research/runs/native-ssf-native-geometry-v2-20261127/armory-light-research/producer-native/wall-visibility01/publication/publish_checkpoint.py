from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
W=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/producer-native/wall-visibility01/'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n',newline='\n')

def approved(role):
    docs={'AGENTS.md','HANDOFF.md','NATIVE_PORT_EXECUTION_CONTRACT.md','PORT_STATUS.md','README.md','ROADMAP.md','TASK_BOARD.md'}
    if role=='parent':return docs|{'research/ledger/aot_coverage_inventory.json','progress.svg'}
    sources={'cmake/native_game.cmake','research/ledger/aot_coverage_inventory.json','research/runs/native-ssf-native-geometry-v2-20261127.json',
      'runtime/include/mka/retail_renderer_world.hpp','runtime/include/mka/retail_scene_archive.hpp','runtime/include/mka/retail_scene_queue.hpp','runtime/include/mka/retail_scene_visibility.hpp',
      'runtime/src/native/retail_initial_movie_path.cpp','runtime/src/native/retail_renderer_cameras.cpp','runtime/src/native/retail_renderer_world.cpp','runtime/src/native/retail_scene_archive.cpp','runtime/src/native/retail_scene_submission.cpp',
      'tests/test_retail_light_producers_gpu.cpp','tests/test_retail_renderer_world.cpp','tools/research/verify_native_ssf_animation.py','progress.svg'}
    publication={B+'SOURCE_PUBLICATION.json',B+'publication/publish_checkpoint.py',B+'publication/seal_source.py',B+'publication/PUBLICATION_STAGING_FAILURE01.json',B+'publication/INDEX_BEFORE_AUTHENTIC_LOG_ENCODING.json'}
    return docs|sources|{r['path']for r in read(F/(B+'INDEX.json'))['files']}|{B+'INDEX.json'}|publication

def main():
    role,expected,message,tag=sys.argv[1:5];assert role in ('fork','parent')
    root=F if role=='fork' else P
    def git(*args,raw=False):
        out=subprocess.check_output(['git','-c','core.autocrlf=false',*args],cwd=root)
        return out if raw else out.decode().strip()
    assert git('branch','--show-current')=='main'
    assert git('rev-parse','HEAD')==git('rev-parse','origin/main')==git('ls-remote','origin','refs/heads/main').split()[0]==expected
    allowed=approved(role)
    changed=set(git('diff','--name-only').splitlines())|set(git('diff','--cached','--name-only').splitlines())
    assert changed<=allowed,changed-allowed
    assert read(W/'final-gates02/RESULT.json')['status']=='PASS_BOUNDED_COMPONENT_CLOSEOUT_GATES'
    assert read(W/'CURRENT_RECEIPTS_AND_PROTECTION.json')['protection']['protected_files']==4730
    assert shutil.disk_usage(W).free>=12*(1<<30)
    frozen='31d087fa59274d15e35dba1e6c62fe1c53001563'
    assert subprocess.check_output(['git','rev-parse','refs/heads/r192-aot-closure-proof'],cwd=F,text=True).strip()==frozen
    assert sha(P/'research/doc-audit-20261118/inventory.json')=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
    tool='tools/research/prove_executed_library_ownership.py'
    assert sha(F/tool)=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343'
    assert not subprocess.check_output(['git','ls-files','--',tool],cwd=F)
    for snapshot in ('baseline-02/SOURCES_BEFORE.json','all-02/SOURCE_FILES.json'):
        assert all(sha(F/n)==h for n,h in read(W/snapshot).items()),snapshot
    assert all(sha(F/n)==h for n,h in read(W/'scene-focused-build-02/BUILD.json')['source_pins'].items())
    for row in read(F/(B+'INDEX.json'))['files']:assert sha(F/row['path'])==row['sha256'],row['path']
    refs_before=git('for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()
    # Explicitly approved files only; never stage unrelated untracked research or assets.
    existing={n for n in allowed if (root/n).is_file()}
    spec=W/(tag+'-pathspec.nul');spec.write_bytes(b'\0'.join(n.encode()for n in sorted(existing))+b'\0')
    git('add','--pathspec-from-file='+str(spec),'--pathspec-file-nul')
    staged=set(git('diff','--cached','--name-only').splitlines());assert staged and staged<=allowed
    assert tool not in staged
    for n in staged:
        data=(root/n).read_bytes();assert hashlib.sha256(git('show',':'+n,raw=True)).hexdigest()==hashlib.sha256(data).hexdigest(),n
        assert b'\r\r\n' not in data,n
    git('-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--cached','--check')
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TEMP=str(W/'regression-temp02'),TMP=str(W/'regression-temp02'))
    sync=subprocess.run([sys.executable,'-B',str(P/'tools/research/sync_verify.py')],cwd=P,env=env,capture_output=True,check=True)
    sys.path.insert(0,str(P/'tools/research'))
    from generate_ledgers import validate_current_docs
    validate_current_docs(P)
    receipt=dict(role=role,before=expected,branch='main',staged_paths=sorted(staged),staged_sha256={n:sha(root/n)for n in staged},sync_stdout=sync.stdout.decode(),force_push=False,driver_sha256=sha(Path(__file__)))
    save(W/(tag+'-STAGING.json'),receipt)
    print(git('commit','--quiet','-m',message),flush=True)
    head=git('rev-parse','HEAD')
    pushed=subprocess.run(['git','push','origin','main'],cwd=root,capture_output=True)
    (W/(tag+'-push.log')).write_bytes(pushed.stdout+pushed.stderr);assert pushed.returncode==0,pushed.stderr.decode()
    assert git('ls-remote','origin','refs/heads/main').split()[0]==git('rev-parse','origin/main')==head
    assert not git('status','--porcelain','--untracked-files=no')
    refs_after=git('for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()
    assert [x for x in refs_before if not x.startswith('refs/heads/main ')]==[x for x in refs_after if not x.startswith('refs/heads/main ')]
    receipt.update(after=head,remote_main=head,tracked_tree_clean=True)
    save(W/(tag+'-PUBLICATION.json'),receipt);print('PUSHED_MAIN',role,head,flush=True)

if __name__=='__main__':main()
