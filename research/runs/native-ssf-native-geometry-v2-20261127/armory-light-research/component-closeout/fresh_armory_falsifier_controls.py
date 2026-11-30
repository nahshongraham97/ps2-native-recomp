"""Fresh receipt/CLI controls; private malformed inputs only, no compilation."""
from pathlib import Path
import copy
import hashlib
import json
import os
import subprocess
import sys
R=Path(r'D:\Codex\work\mkar-material-light-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
O=R/'armory-falsifier-pin-controls-01'
O.mkdir()
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')
receipt_path=R/'armory-focused-build-01/BUILD.json'
plan_path=Path(__file__).parent/'ARMORY_LIGHT_PLANT_PLAN_FINAL.json'
receipt=json.loads(receipt_path.read_bytes());plan=json.loads(plan_path.read_bytes())
receipt_hash=digest(receipt_path);plan_hash=digest(plan_path)
cases=[]
changed=copy.deepcopy(receipt)
key='runtime/src/native/retail_armory_lighting.cpp'
changed['source_pins']={key:'0'*64,**{k:v for k,v in changed['source_pins'].items() if k!=key}}
cases.append(('stale_runtime_source',changed,plan,'hash pin mismatch:',None))
changed=copy.deepcopy(receipt)
key=next(k for k in changed['artifact_pins'] if k.endswith('test_retail_ssf_native_geometry.cpp.obj'))
changed['artifact_pins']={key:'0'*64,**{k:v for k,v in changed['artifact_pins'].items() if k!=key}}
cases.append(('forged_fixture_object',changed,plan,'hash pin mismatch:',None))
changed=copy.deepcopy(plan)
changed['plants'][0]['source']='tests/test_retail_ssf_native_geometry.cpp'
cases.append(('fixture_mutation_forbidden',receipt,changed,'source plants must change pinned native runtime C++, never fixture code',None))
unsafe=F.parents[2]/'armory-falsifier-output-must-never-exist'
assert not unsafe.exists()
cases.append(('unsafe_c_output',receipt,plan,'all task-controlled outputs must be on D:',str(unsafe)))
changed=copy.deepcopy(plan)
changed['families']['armory_light_inputs']['argv'].append('--skip-validation')
cases.append(('forged_fixture_cli',receipt,changed,'only inspected animation/GPU fixture argv',None))
rows=[]
for name,rec,pl,expected,output in cases:
    directory=O/name;directory.mkdir();write(directory/'BUILD.json',rec);write(directory/'PLANTS.json',pl)
    generated=Path(output) if output else directory/'never-generated'
    assert not generated.exists()
    argv=[sys.executable,'-B',str(F/'tools/research/verify_native_ssf_animation.py'),'--source-root',str(F),
          '--build-dir',str(R/'build'),'--build-receipt',str(directory/'BUILD.json'),'--output',str(generated),
          '--original-volume',str(F.parents[2]/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon'),
          '--plant-plan',str(directory/'PLANTS.json'),'--preflight-only']
    env=dict(os.environ,TEMP=str(O),TMP=str(O),TMPDIR=str(O),PYTHONDONTWRITEBYTECODE='1')
    process=subprocess.run(argv,env=env,capture_output=True,timeout=120)
    (directory/'stdout.log').write_bytes(process.stdout);(directory/'stderr.log').write_bytes(process.stderr)
    assert process.returncode==1 and expected.encode() in process.stderr,(name,process.returncode,process.stderr[-500:])
    assert not generated.exists(),name+' generated output before refusal'
    rows.append(dict(name=name,status='PASS_EXPECTED_REFUSAL',exit_code=process.returncode,expected_error=expected,argv=argv,
                     stdout_sha256=hashlib.sha256(process.stdout).hexdigest(),stderr_sha256=hashlib.sha256(process.stderr).hexdigest(),
                     generated_output_path=str(generated),generated_test_outputs=0))
    print(name,'PASS_EXPECTED_REFUSAL',flush=True)
assert digest(receipt_path)==receipt_hash and digest(plan_path)==plan_hash
write(O/'RESULT.json',dict(status='PASS_FRESH_ARMORY_FOCUSED_RECEIPT_CONTROLS',build_receipt=dict(path=str(receipt_path),sha256=receipt_hash),
                          plant_plan=dict(path=str(plan_path),sha256=plan_hash),cases=rows,fixture_changes=0,oracle_runs=0,source_plant_runs=0))
print('PASS_FRESH_ARMORY_FOCUSED_RECEIPT_CONTROLS',len(rows))
