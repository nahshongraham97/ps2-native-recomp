"""Source-bound private component experiment. Original inputs and proposal stay on D:."""
from pathlib import Path
import argparse,ctypes,hashlib,json,os,shutil,subprocess,time
parser=argparse.ArgumentParser(description='Falsify the private, unintegrated Armory floor proposal against the frozen retained-AOT rows; no native admission.')
parser.add_argument('--private-root',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args();R=args.private_root.resolve();O=args.output.resolve()
F=Path(__file__).resolve().parents[2]
assert R.is_relative_to(Path(r'D:\Codex').resolve()) and O.is_relative_to(R) and O!=R
assert not O.exists(),'Preserve previous attempt; choose a fresh output directory'
O.mkdir()
K=R/'kernel-proposal01'
C=F.parents[3]/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
S=K/'runtime/src/native/retail_armory_debris_floor.cpp';H=K/'runtime/include/mka/retail_armory_debris_floor.hpp';T=K/'compare01/compare.private.cpp';V=R/'particle-consumer-review/bounce-reference01/REFERENCE_BOUNCE_ROWS.tsv'
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
expected=[(F/'runtime/include/mka/material_translation.hpp','aa02ed26a30c9f341ccca9c6bd08e4a4c6d6ef11386386c34545f2991de4cf1c'),(F/'runtime/include/mka/retail_renderer_math.hpp','c88e4e9041d522cb258b3260ceda4365b52ad07be2b30ff660e68b8f5c1cb55e'),(S,'b3c19597543f0726b909db630f3282a039520e40522de3a2520f64e0ed7cc136'),(H,'63b42b4ece25057c6d8d2f3308f9c8ca5fbe72bf364ed20cc16020d4a7030647'),(T,'1ac5b399b535c7bf515ac854eb42d9a21c328d02ae0102b355663da601cdf413'),(V,'93e84ca98e8c01b20fe6ea7e644b95c5ea636aafb57b38d778bde2283999f61e'),(C,'ee85bef2c733e24a26c22be3df94bd631cf9528a048fce91241c182a936737fe')]
assert all(pin(p)['sha256']==h for p,h in expected)
assert shutil.disk_usage(O).free>=12*(1<<30)
k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert k.SetProcessAffinityMask(k.GetCurrentProcess(),1)
env=dict(os.environ,TEMP=str(O),TMP=str(O),TMPDIR=str(O),PYTHONDONTWRITEBYTECODE='1');env['PATH']=str(C.parent)+os.pathsep+env['PATH']
common=[C,'--target=x86_64-w64-windows-gnu','-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(K/'runtime/include'),'-I'+str(F/'runtime/include')]
commands=[]
def run(name,argv):
 a=list(map(str,argv));t=time.monotonic();x=subprocess.run(a,cwd=O,env=env,capture_output=True,timeout=120,creationflags=subprocess.CREATE_NO_WINDOW)
 for n in('stdout','stderr'):(O/(name+'.'+n+'.log')).write_bytes(getattr(x,n))
 row=dict(name=name,argv=a,exit_code=x.returncode,seconds=time.monotonic()-t,stdout=pin(O/(name+'.stdout.log')),stderr=pin(O/(name+'.stderr.log')));commands.append(row);save(O/'COMMANDS.json',commands);return x,row
fixture=O/'fixture.obj';x,_=run('fixture',common+['-c',T,'-o',fixture]);assert x.returncode==0
fixture_pin=pin(fixture);base=S.read_text();cases=[('canonical',None,None),('equivalent-comment',None,None),
 ('inverted-floor-comparison','!(py_order<floor_order)','!(py_order>floor_order)'),
 ('terminal-x-velocity','output.velocity.x=value(0);','output.velocity.x=value(0x3f800000u);'),
 ('terminal-floor-write','output.position.y=value(floor);','output.position.y=value(0);'),
 ('counter-direction','output.remaining=input.remaining-1u;','output.remaining=input.remaining+1u;'),
 ('lost-negative-y-coefficient','coefficient=0xBE99999Au','coefficient=0x3E99999Au'),
 ('lost-x-damping','output.velocity.x=value(damped_x);','output.velocity.x=value(vx);'),
 ('lost-z-displacement','output.position.z=value(sum_z);','output.position.z=value(pz);'),
 ('lost-floor-maximum','output.position.y=value(choose_candidate?sum_y:floor);','output.position.y=value(sum_y);'),
 ('signed-counter-zero-branch','if(input.remaining==0)','if(std::bit_cast<std::int32_t>(input.remaining)<=0)'),
 ('stale-floor-zero','const auto floor=published_floor.bits;','const auto floor=0u;')]
results=[]
for name,old,new in cases:
 assert all(pin(p)['sha256']==h for p,h in expected) and pin(fixture)==fixture_pin
 directory=O/name;directory.mkdir();src=directory/'candidate.cpp';text=base
 if old:assert text.count(old)==1,(name,text.count(old));text=text.replace(old,new,1)
 if name=='equivalent-comment':text+='\n// Private semantics-preserving positive control.\n'
 src.write_text(text,newline='\n');obj=directory/'candidate.obj';exe=directory/'candidate.exe'
 x,cr=run(name+'-compile',common+['-c',src,'-o',obj]);assert x.returncode==0,(name,'compile',x.stderr[-500:])
 x,lr=run(name+'-link',[C,fixture,obj,'-o',exe]);assert x.returncode==0,(name,'link',x.stderr[-500:])
 ep=pin(exe);x,rr=run(name+'-run',[exe,V,directory/'comparison.json']);comparison=json.loads((directory/'comparison.json').read_bytes())
 positive=old is None;assert x.returncode==(0 if positive else 1) and comparison['rows']==8064 and comparison['compared_output_words']==71232
 assert comparison['failures']==0 if positive else comparison['failures']>0
 if not positive:assert b'output-word' in x.stderr+x.stdout or b'invalid-domain-refusal' in x.stderr+x.stdout
 assert pin(exe)==ep and pin(fixture)==fixture_pin
 row=dict(name=name,status='PASS_EXPECTED_RESULT',positive=positive,source=pin(src),candidate_object=pin(obj),fixture_object=fixture_pin,executable=ep,compile=cr,link=lr,run=rr,comparison=pin(directory/'comparison.json'),mismatched_words=comparison['failures']);results.append(row);save(O/'PROGRESS.json',results);print(name,'PASS',comparison['failures'],flush=True)
assert all(pin(p)['sha256']==h for p,h in expected)
save(O/'RESULT.json',dict(status='PASS_PRIVATE_FLOOR_KERNEL10_SOURCE_PLANTS_2_POSITIVES',source_plants=10,positive_controls=2,cases=results,fixture_object=fixture_pin,locked_inputs=[pin(p) for p,h in expected],locked_inputs_changed=[],driver=pin(Path(__file__)),scope='Private unintegrated fixed-coefficient finite-domain numeric proposal only. No particle-owner/cadence/store-journal/physicalEE/wholefunction/nativecredit claim.',canonical_changes=0,oracle_runs=0,ledger_delta=0))
