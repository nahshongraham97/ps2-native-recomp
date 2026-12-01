from pathlib import Path
import hashlib,json,os,subprocess,time
R=Path(__file__).resolve().parent;P=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';D=P.parent/'dependencies';B=R/'build';O=R/'fx-raw01';O.mkdir();tmp=O/'temp';tmp.mkdir()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n',newline='\n')
files=['runtime/include/mka/retail_fx_random.hpp','runtime/src/native/retail_fx_random.cpp','runtime/include/mka/retail_game_session.hpp','runtime/src/native/retail_game_session.cpp','tests/test_retail_fx_random.cpp','cmake/native_game.cmake'];before=[pin(F/r)for r in files]
C=D/'compiler/llvm-mingw-20261006-ucrt-x86_64/bin';cmake=D/'cmake/cmake-4.4.5-windows-x86_64/bin/cmake.exe';env=dict(os.environ,TEMP=str(tmp),TMP=str(tmp),TMPDIR=str(tmp),PYTHONDONTWRITEBYTECODE='1');env['PATH']=str(C)+os.pathsep+str(B)+os.pathsep+env['PATH']
commands=[]
for name,argv in [('build',[cmake,'--build',B,'--target','test_native_retail_fx_random','--parallel','3']),('test',[B/'test_native_retail_fx_random.exe'])]:
 t=time.monotonic();run=subprocess.run(list(map(str,argv)),cwd=O,env=env,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW);out=O/(name+'.stdout.log');err=O/(name+'.stderr.log');out.write_bytes(run.stdout);err.write_bytes(run.stderr);commands.append(dict(argv=list(map(str,argv)),exit_code=run.returncode,seconds=time.monotonic()-t,stdout=pin(out),stderr=pin(err)));save(O/'COMMANDS.json',commands);print(name,run.returncode,run.stdout.decode(errors='replace')[-450:],flush=True);assert run.returncode==0
assert before==[pin(F/r)for r in files]
save(O/'RESULT.json',dict(status='PASS_NATIVE_SHARED_FX_INTEGER_STREAM_ONLY',sources=before,binary=pin(B/'test_native_retail_fx_random.exe'),commands=commands,expected=pin(R/'FX_RAW_TEST_EXPECTATION01.json'),scope='Original4096word stream,Session sharing,separate rock stream and foreign-thread refusal. Floating mappings,otherFXconsumers,liveArmoryentrystate,smokecreation/update/render remain separate. No credit; no oracle run/window/audio.'))
