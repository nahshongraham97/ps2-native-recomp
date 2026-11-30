"""Private typed C++ candidate: actual saved expectations, refusals and source plants.

No original code/instructions, machine state, registers, device, or oracle is
executed. Saved expected bits are independently retained measurement inputs.
"""
from pathlib import Path
import hashlib,json,os,subprocess
D=Path(__file__).parent;BASE=D.parent;O=D/'native-integer-candidate01'
assert not O.exists();O.mkdir();(O/'temp').mkdir()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
measured=json.loads((D/'SAVED_ROOT_FRAME_COMPARISON.json').read_bytes())
typed=json.loads((BASE/'mko-source/ARMORY_TYPED_MKO_DATA.json').read_bytes());defs={x['variable']:x for x in typed['lights']}
cases=[]
for row in measured['records']:
    cases.append(dict(name=row['state']+':'+row['definition']+':produced',stage=1,topology=0,
        input=row['saved_produced_euler_bits'],expected=row['saved_produced_euler_bits']+row['fresh_world_at_bits'],
        authority='Actual authenticated saved Euler/modelAT, root-copy source projection; no original execution'))
    if row['definition']!='armory_char_light2':
        cases.append(dict(name=row['state']+':'+row['definition']+':initial',stage=0,topology=0,
            input=[x['bits'] for x in defs[row['definition']]['euler_xyz']],
            expected=row['saved_produced_euler_bits']+row['fresh_world_at_bits'],
            authority='Original fixed MKO Euler -> actual authenticated saved producedEuler/modelAT'))
for name,xyz in [('zero',['00000000']*3),('signed-zero',['80000000','00000000','80000000']),
                 ('normal-minimum',['00800000','00000000','00000000']),('negative-normal-minimum',['80800000','00000000','00000000'])]:
    cases.append(dict(name=name,stage=0,topology=0,input=xyz,expected=['00000000']*4+['80000000','3f800000'],authority='Constructed source-integer-policy zero-phase case'))
for name,word in [('NaN','7fc00000'),('positive-infinity','7f800000'),('negative-infinity','ff800000'),
    ('positive-subnormal','00000001'),('negative-subnormal','80000001'),('large-positive','4f000000'),
    ('large-negative','cf000000'),('largest-finite','7f7fffff')]:
    for stage in (0,1):cases.append(dict(name=name+':stage'+str(stage),stage=stage,topology=0,input=[word,'00000000','00000000'],expected=None,authority='Named bounded-domain refusal'))
for name,word in [('negative-produced','bdcccccd'),('negative-zero-produced','80000000'),('out-of-range-produced','42c80000')]:
    cases.append(dict(name=name,stage=1,topology=0,input=[word,'00000000','00000000'],expected=None,authority='Produced-domain refusal'))
cases.append(dict(name='unsupported-topology',stage=0,topology=1,input=['00000000']*3,expected=None,authority='Topology refusal'))
cases.append(dict(name='unknown-input-stage',stage=99,topology=0,input=['00000000']*3,expected=None,authority='Stage refusal'))
(D/'NATIVE_INTEGER_CANDIDATE_CASES.json').write_text(json.dumps(dict(saved_case_count=30,constructed_zero_cases=4,refusal_cases=21,cases=cases),indent=2)+'\n')
rows=',\n'.join('{'+','.join('0x'+b+'u' for b in c['input'])+','+str(c['stage'])+','+str(c['topology'])+'}' for c in cases)
driver=D/'integer_candidate_driver.cpp'
driver.write_text('#include "directional_root_frame_integer.hpp"\n#include <bit>\n#include <cfenv>\n#include <cstdint>\n#include <cstdio>\nusing namespace mka::retail::research;\n'
 'int main(){const struct {std::uint32_t x,y,z;unsigned stage,topology;} cases[]={'+rows+'};\n'
 'for(int mode:{FE_TONEAREST,FE_DOWNWARD}){if(std::fesetround(mode))return 9;for(auto c:cases){IntegerPolicyFrameFailure fail;auto r=eval_directional_root_frame_integer_policy({std::bit_cast<float>(c.x),std::bit_cast<float>(c.y),std::bit_cast<float>(c.z)},static_cast<EulerInputStage>(c.stage),static_cast<RootFrameTopology>(c.topology),fail);if(!r){std::printf("REFUSED %s\\n",fail.operation);continue;}for(auto x:r->normalized_euler)std::printf("%08x ",std::bit_cast<std::uint32_t>(x));for(auto x:r->world_at)std::printf("%08x ",std::bit_cast<std::uint32_t>(x));std::puts("");}}}\n')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');C=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
env=os.environ.copy();env.update(TEMP=str(O/'temp'),TMP=str(O/'temp'),CLANG_MODULE_CACHE_PATH=str(O/'temp'))
env['PATH']=str(C.parent)+os.pathsep+env.get('PATH','')
source=(D/'directional_root_frame_integer.cpp').read_text()
plants=[('baseline',None,None),('wrong-normalization-step','n[i]=mul(0x36c90fdau,','n[i]=mul(0x36c90fdbu,'),
        ('wrong-AT-Y-sign','value(x.sine^sign_bit)','value(x.sine)'),
        ('wrong-multiply-rounding','if(m>>47){m>>=24;++e;}else m>>=23;','if(m>>47){m+=1ull<<23;m>>=24;++e;}else{m+=1ull<<22;m>>=23;}')]
runs=[]
for name,before,after in plants:
    text=source
    if before:assert text.count(before)==1;text=text.replace(before,after)
    variant=O/(name+'.cpp');variant.write_text(text);exe=O/(name+'.exe')
    args=[str(C),'-std=c++20','-O2','-ffp-contract=off','-static-libgcc','-static-libstdc++','-I'+str(D),str(variant),str(driver),'-o',str(exe)]
    r=subprocess.run(args,capture_output=True,env=env,timeout=60);(O/(name+'.compile.log')).write_bytes(r.stdout+r.stderr)
    assert r.returncode==0,(name,r.stderr.decode(errors='replace'))
    r=subprocess.run([str(exe)],capture_output=True,env=env,timeout=15);(O/(name+'.run.log')).write_bytes(r.stdout+r.stderr)
    assert r.returncode==0
    lines=r.stdout.decode().splitlines();assert len(lines)==2*len(cases)
    mismatches=[]
    for repeat in range(2):
        for c,line in zip(cases,lines[repeat*len(cases):(repeat+1)*len(cases)]):
            actual=None if line.startswith('REFUSED FrameBinding ') else line.split()
            if actual!=c['expected']:mismatches.append(dict(rounding='nearest' if repeat==0 else 'downward',case=c['name'],expected=c['expected'],actual=line))
    runs.append(dict(name=name,compile_argv=args,compile_exit=0,run_exit=0,source_sha256=sha(variant),binary_sha256=sha(exe),
                     run_log_sha256=sha(O/(name+'.run.log')),mismatch_count=len(mismatches),first_mismatches=mismatches[:4],
                     mutation_before=before,mutation_after=after,status='PASS' if not mismatches else 'FALSIFIED_BY_SAVED_EXPECTATIONS'))
assert runs[0]['mismatch_count']==0 and all(r['mismatch_count']>0 for r in runs[1:])
receipt=dict(status='PASS_PRIVATE_TYPED_INTEGER_FRAME_CANDIDATE_AND_THREE_SOURCE_PLANTS',saved_cases=30,constructed_zero_cases=4,
    refusal_cases=21,total_cases=len(cases),host_rounding_modes=['nearest','downward'],original_executions=0,hardware_equivalence_claim=False,
    saved_AT_matches=18,saved_fixed_initial_Euler_matches=12,runs=runs,
    source_pins={str(p):sha(p) for p in [Path(__file__),D/'directional_root_frame_integer.hpp',D/'directional_root_frame_integer.cpp',driver,D/'SAVED_ROOT_FRAME_COMPARISON.json',D/'NATIVE_INTEGER_CANDIDATE_CASES.json',C]},
    retained_host_failures='SAVED_ROOT_FRAME_COMPARISON.json retains both host binary32 policy failures,0/18AT,6/12fixedEuler each.',
    limit='Finite source-integer policy agrees with retained component observations. No general original hardware authority, scheduler reconstruction, parent composition, register model or shipping fallback.')
(D/'NATIVE_INTEGER_CANDIDATE_RESULT.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(dict(status=receipt['status'],saved_cases=30,constructed_zero_cases=4,refusals=21,total=len(cases),source_plants_falsified=3)))
