from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/rocks-native/'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n',newline='\n')
def approved(role):
    common={'AGENTS.md','HANDOFF.md','NATIVE_PORT_EXECUTION_CONTRACT.md','PORT_STATUS.md','README.md','ROADMAP.md','TASK_BOARD.md','research/ledger/aot_coverage_inventory.json','research/ledger/ported_function_evidence.json','research/ledger/functions.csv','progress.svg'}
    if role=='parent':return common
    native={'cmake/native_game.cmake','research/runs/native-ssf-native-geometry-v2-20261127.json',
      'runtime/include/mka/material_maintenance.hpp','runtime/include/mka/retail_game_session.hpp','runtime/include/mka/retail_main.hpp','runtime/include/mka/retail_task_registry.hpp','runtime/include/mka/retail_armory_rocks_random.hpp',
      'runtime/src/native/material_maintenance.cpp','runtime/src/native/retail_game_session.cpp','runtime/src/native/retail_scene_bootstrap_prefix.cpp','runtime/src/native/retail_task_dispatch_main.cpp','runtime/src/native/retail_task_registry.cpp','runtime/src/native/retail_armory_rocks_random.cpp',
      'tests/test_retail_main_settings.cpp','tests/test_retail_scene_bootstrap_prefix.cpp','tests/test_retail_task_registry.cpp','tests/test_retail_armory_rocks_random.cpp','tools/research/verify_native_ssf_animation.py'}
    return common|native|{x['path']for x in read(F/(B+'INDEX.json'))['files']}|{B+'INDEX.json',B+'SOURCE_PUBLICATION.json',B+'publication/publish_checkpoint.py',B+'publication/seal_source.py'}
def main():
    role,expected,message,tag=sys.argv[1:5];assert role in('parent','fork')
    root=P if role=='parent'else F
    def git(*args,raw=False):
        result=subprocess.check_output(['git','-c','core.autocrlf=false',*args],cwd=root)
        return result if raw else result.decode().strip()
    assert git('branch','--show-current')=='main'
    assert git('rev-parse','HEAD')==git('rev-parse','origin/main')==git('ls-remote','origin','refs/heads/main').split()[0]==expected
    allowed=approved(role)
    changes=set(git('diff','--name-only').splitlines())|set(git('diff','--cached','--name-only').splitlines())
    assert changes<=allowed,changes-allowed
    assert read(R/'final-gates01/RESULT.json')['status']=='PASS_NATIVE_ARMORY_DEPENDENCIES_CLOSEOUT_GATES'
    assert read(R/'RECEIPTS_AND_PROTECTION01.json')['protection']['protected_files']==4730
    assert shutil.disk_usage(R).free>=12*(1<<30)
    assert sha(P/'research/doc-audit-20261118/inventory.json')=='d9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
    tool='tools/research/prove_executed_library_ownership.py'
    assert sha(F/tool)=='95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343'
    assert not subprocess.check_output(['git','ls-files','--',tool],cwd=F)
    assert subprocess.check_output(['git','rev-parse','refs/heads/r192-aot-closure-proof'],cwd=F,text=True).strip()=='31d087fa59274d15e35dba1e6c62fe1c53001563'
    for snapshot in('baseline-01/SOURCES_BEFORE.json','all-01/SOURCE_FILES.json'):
        assert all(sha(F/n)==h for n,h in read(R/snapshot).items()),snapshot
    assert all(sha(F/n)==h for n,h in read(R/'dependency-build-03/BUILD.json')['source_pins'].items())
    for row in read(F/(B+'INDEX.json'))['files']:assert sha(F/row['path'])==row['sha256'],row['path']
    refs_before=git('for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()
    existing={n for n in allowed if(root/n).is_file()}
    spec=R/(tag+'-pathspec.nul');spec.write_bytes(b'\0'.join(n.encode()for n in sorted(existing))+b'\0')
    git('add','--pathspec-from-file='+str(spec),'--pathspec-file-nul')
    staged=set(git('diff','--cached','--name-only').splitlines());assert staged and staged<=allowed and tool not in staged
    for n in staged:
        data=(root/n).read_bytes();assert hashlib.sha256(git('show',':'+n,raw=True)).hexdigest()==hashlib.sha256(data).hexdigest(),n
        if not n.endswith('.gz'):assert b'\r\r\n'not in data,n
    git('-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--cached','--check')
    env=dict(os.environ,TEMP=str(R/'verification-temp02'),TMP=str(R/'verification-temp02'),PYTHONDONTWRITEBYTECODE='1')
    synced=subprocess.run([sys.executable,'-B',str(P/'tools/research/sync_verify.py')],cwd=P,env=env,capture_output=True,check=True)
    sys.path.insert(0,str(P/'tools/research'))
    from generate_ledgers import validate_current_docs
    validate_current_docs(P)
    result=dict(role=role,before=expected,branch='main',staged_paths=sorted(staged),staged_sha256={n:sha(root/n)for n in staged},sync=synced.stdout.decode(),force_push=False,driver_sha256=sha(Path(__file__)))
    save(R/(tag+'-STAGING.json'),result)
    git('commit','--quiet','-m',message)
    head=git('rev-parse','HEAD');pushed=subprocess.run(['git','push','origin','main'],cwd=root,capture_output=True)
    (R/(tag+'-push.log')).write_bytes(pushed.stdout+pushed.stderr);assert pushed.returncode==0,pushed.stderr.decode()
    assert head==git('rev-parse','origin/main')==git('ls-remote','origin','refs/heads/main').split()[0]
    assert not git('status','--porcelain','--untracked-files=no')
    refs_after=git('for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines()
    assert [x for x in refs_before if not x.startswith('refs/heads/main ')]==[x for x in refs_after if not x.startswith('refs/heads/main ')]
    result.update(after=head,remote_main=head,tracked_clean=True);save(R/(tag+'-PUBLICATION.json'),result)
    print('PUSHED_MAIN',role,head,flush=True)
if __name__=='__main__':main()
