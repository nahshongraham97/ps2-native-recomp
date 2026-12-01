from pathlib import Path
import hashlib,json,os,subprocess,ctypes,time
R=Path(__file__).resolve().parent;S=R/'proposal'
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
fixture=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\mko-source\armory_fx.mko')
def pin(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size)
assert pin(fixture)['sha256']=='0f458f4c92f275c997c8343385619afafc6d7686ec6163477b49653400128163'
files=[S/'runtime/include/mka/retail_armory_smoke_definition.hpp',S/'runtime/src/native/retail_armory_smoke_definition.cpp',S/'tests/test_retail_armory_smoke_definition.cpp']
before=[pin(p) for p in files];out=R/'verification01';out.mkdir(exist_ok=False);(out/'temp').mkdir()
env=os.environ.copy();env.update(TEMP=str(out/'temp'),TMP=str(out/'temp'),TMPDIR=str(out/'temp'),CLANG_MODULE_CACHE_PATH=str(out/'temp'),PYTHONDONTWRITEBYTECODE='1');env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','')
commands=[]
def run(argv,name):
 start=time.monotonic()
 with (out/(name+'.stdout.log')).open('wb') as so,(out/(name+'.stderr.log')).open('wb') as se:
  p=subprocess.Popen([str(x) for x in argv],cwd=out,env=env,stdout=so,stderr=se)
  assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0x10),'one-CPU affinity'
  code=p.wait(timeout=60)
 commands.append(dict(argv=[str(x) for x in argv],exit_code=code,seconds=time.monotonic()-start,affinity_mask='0x10',stdout=pin(out/(name+'.stdout.log')),stderr=pin(out/(name+'.stderr.log'))));return code
exe=out/'test_retail_armory_smoke_definition.exe'
args=[CC,'--target=x86_64-w64-windows-gnu','-std=c++20','-O0','-Wall','-Wextra','-Wpedantic','-I'+str(S/'runtime/include'),files[1],files[2],'-lbcrypt','-o',exe]
compile_code=run(args,'compile')
if compile_code:
 print((out/'compile.stderr.log').read_text());raise SystemExit(compile_code)
test_code=run([exe,fixture],'unit')
result=dict(status='PASS_PRIVATE_D_ONLY_PROPOSAL' if test_code==0 else 'FAILED_PRIVATE_D_ONLY_PROPOSAL',sources=before,source_pins_unchanged=before==[pin(p) for p in files],fixture=pin(fixture),fixture_authority=pin(R.parent/'SMOKE_ASSET_INGRESS06.json'),commands=commands,binary=pin(exe),canonical_edits=0,canonical_builds=0,private_compiles=1,oracle_runs=0,model_requests=0,claims='Fixed authenticated module decoder only; no script execution, smoke emission/lifetime/geometry implementation, whole-game acceptance or original VU/raster equivalence.')
(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
print((out/'unit.stdout.log').read_text());print((out/'unit.stderr.log').read_text());print(json.dumps(dict(status=result['status'],receipt=pin(out/'RESULT.json')),indent=2));raise SystemExit(test_code)
