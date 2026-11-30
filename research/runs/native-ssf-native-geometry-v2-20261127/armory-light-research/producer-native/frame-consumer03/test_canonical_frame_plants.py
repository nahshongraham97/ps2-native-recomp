"""Compile the three canonical authored files and immutable saved-vector client.

All mutations live on D:, fixture source stays pinned. Only the authored
native unit executes; no original game/runtime or instructions are executed.
"""
from pathlib import Path
import hashlib,json,os,subprocess
D=Path(__file__).parent;O=D/'canonical-source-plants02';assert not O.exists();O.mkdir();(O/'temp').mkdir()
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
cpp=F/'runtime/src/native/retail_directional_light_frame.cpp';header=F/'runtime/include/mka/retail_directional_light_frame.hpp';fixture=F/'tests/test_retail_directional_light_frame.cpp'
C=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
pins={str(p):sha(p) for p in [cpp,header,fixture,F/'runtime/include/mka/retail_scene_light_owners.hpp',C]}
source=cpp.read_text();env=os.environ.copy();env.update(TEMP=str(O/'temp'),TMP=str(O/'temp'),CLANG_MODULE_CACHE_PATH=str(O/'temp'))
env['PATH']=str(C.parent)+os.pathsep+env.get('PATH','')
jobs=[('baseline',None,None,None),
 ('normalization-step','n[i]=mul(0x36c90fdau,','n[i]=mul(0x36c90fdbu,','source fixed Armory Euler normalization matches saved exact bits'),
 ('AT-Y-sign','value(x.sine^sign_bit)','value(x.sine)','saved Armory fixed directional AT matches exact refreshed model bits'),
 ('multiply-rounding','if(m>>47){m>>=24;++e;}else m>>=23;','if(m>>47){m+=1ull<<23;m>>=24;++e;}else{m+=1ull<<22;m>>=23;}','saved Armory fixed directional AT matches exact refreshed model bits'),
 ('yaw-reassociation','return value(add(relative,offset));','return value(opposed?add(add(yaw,offset),0xc0490fdbu):add(yaw,offset));','player yaw composition preserves source integer arithmetic and operation order'),
 ('yaw-host-add','return value(add(relative,offset));','return value(bits(value(relative)+value(offset)));','player yaw composition preserves source integer arithmetic and operation order')]
runs=[]
for name,before,after,assertion in jobs:
    text=source
    if before:assert text.count(before)==1;text=text.replace(before,after)
    path=O/(name+'.cpp');path.write_text(text);exe=O/(name+'.exe')
    args=[str(C),'-std=c++20','-O2','-ffp-contract=off','-static-libgcc','-static-libstdc++','-I'+str(F/'runtime/include'),str(path),str(fixture),'-o',str(exe)]
    r=subprocess.run(args,capture_output=True,env=env,timeout=60);(O/(name+'.compile.log')).write_bytes(r.stdout+r.stderr);assert r.returncode==0
    r=subprocess.run([str(exe)],capture_output=True,env=env,timeout=20);log=r.stdout+r.stderr;(O/(name+'.run.log')).write_bytes(log)
    if name=='baseline':assert r.returncode==0 and b'RETAIL_DIRECTIONAL_FRAME_PASS checks=362' in log
    else:
        assert r.returncode==1 and b'RETAIL_DIRECTIONAL_FRAME_READY' in log and b'RETAIL_DIRECTIONAL_FRAME_PASS' not in log
        assert log.count(b'DIRECTIONAL_FRAME_ASSERTION:')==1 and ('DIRECTIONAL_FRAME_ASSERTION: '+assertion).encode() in log
    runs.append(dict(name=name,compile_argv=args,compile_exit=0,run_exit=r.returncode,binary_sha256=sha(exe),source_sha256=sha(path),fixture_sha256=sha(fixture),run_log_sha256=sha(O/(name+'.run.log')),
                     mutation_before=before,mutation_after=after,expected_assertion=assertion,status='PASS' if name=='baseline' else 'PASS_EXPECTED_ASSERTION'))
assert all(sha(p)==h for p,h in pins.items()),'canonical source or fixture changed during test'
result=dict(status='PASS_CANONICAL_TYPED_FRAME_AND_FIVE_SOURCE_PLANTS',source_pins=pins,runs=runs,authored_checks=362,saved_AT_observations=18,fixed_initial_Euler_observations=12,
    expected_unique_measured_input_counts=dict(normalized_Euler=6,authored_fixed_Euler=2),general_hardware_equivalence='OPEN',original_executions=0,canonical_mutations_by_driver=0,
    controller_sha256=sha(Path(__file__)))
(D/'CANONICAL_FRAME_TEST_RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],baseline_checks=362,source_plants=5,source_pins=pins)))
