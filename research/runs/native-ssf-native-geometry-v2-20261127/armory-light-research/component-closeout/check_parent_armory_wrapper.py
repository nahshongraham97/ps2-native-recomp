"""Exercise frozen parent wrapper boundaries without compiling or running a game."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
R=Path(r'D:\Codex\work\mkar-material-light-20261130')
O=R/'armory-parent-wrapper-controls-01'
O.mkdir()
wrapper=P/'tools/research/run_check.py'
underlying=F/'tools/research/run_check.py'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
before={str(p):sha(p) for p in (wrapper,underlying)}
env=dict(os.environ,TEMP=str(O),TMP=str(O),TMPDIR=str(O),PYTHONDONTWRITEBYTECODE='1',
         MKA_CHECK_WORK_ROOT=str(R),MKA_CHECK_BUILD_DIR=str(R/'build'))
rows=[]
def command(name,args,code,marker,never=None):
    if never:assert not never.exists()
    process=subprocess.run([sys.executable,'-B',str(wrapper),*map(str,args)],cwd=O,env=env,capture_output=True,timeout=60)
    (O/(name+'.stdout.log')).write_bytes(process.stdout);(O/(name+'.stderr.log')).write_bytes(process.stderr)
    assert process.returncode==code and marker.encode() in process.stdout+process.stderr,(name,process.returncode,process.stderr[-800:])
    if never:assert not never.exists(),name+' generated forbidden C output'
    rows.append(dict(name=name,argv=[sys.executable,'-B',str(wrapper),*map(str,args)],exit_code=process.returncode,
                     expected_marker=marker,stdout_sha256=hashlib.sha256(process.stdout).hexdigest(),
                     stderr_sha256=hashlib.sha256(process.stderr).hexdigest(),forbidden_output=str(never) if never else None,
                     forbidden_output_created=False))
command('help',['--help'],0,'Usage: run_check.py')
inside=F/'armory-wrapper-c-output-must-never-exist'
outside=P/'armory-wrapper-c-output-must-never-exist'
for name,path in [('inside_checkout_c_output',inside),('outside_checkout_c_output',outside)]:
    command(name,[path,'all'],1,'Task-controlled verification outputs must be under D:\\Codex',path)
safe=O/'safe-d-forwarded-unsupported-phase'
assert not safe.exists()
command('safe_d_forwarding',[safe,'armory_guard_unsupported_phase'],1,'build/client/negative/symbols required')
assert (safe/'SOURCE_FILES.json').is_file() and not (safe/'RESULT.json').exists()
assert all(sha(p)==digest for p,digest in before.items())
result=dict(status='PASS_FROZEN_PARENT_WRAPPER_BOUNDARIES',source_pins=before,cases=rows,
            safe_d_forwarding='reached unchanged underlying unsupported-phase refusal afterDsource manifest; no build/client/game launched',
            oracle_runs=0,fixture_changes=0,source_plant_runs=0,
            historical_limit='Underlying fork runner still permits in-checkoutC outputs when called directly; the parent wrapper now rejects those before delegation.')
(O/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(result['status'],len(rows),'controls')
print('PARENT_WRAPPER_SHA256',before[str(wrapper)])
