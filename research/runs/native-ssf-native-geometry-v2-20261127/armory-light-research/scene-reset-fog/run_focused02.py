from pathlib import Path
import ctypes,hashlib,json,os,shutil,subprocess,time
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';B=R/'build';O=R/'focused02';O.mkdir();(O/'cwd').mkdir();(O/'temp').mkdir()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
names=subprocess.check_output(['git','ls-files','-co','--exclude-standard','--','runtime','tests','tools','cmake','CMakeLists.txt'],cwd=F,text=True).splitlines()
sources={n:sha(F/n)for n in sorted(set(names))if(F/n).is_file()}
save(O/'SOURCES_BEFORE.json',sources)
assert shutil.disk_usage(R).free>=12*(1<<30)
ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p;ctypes.windll.kernel32.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t)
assert ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(),15)
D=P.parent/'dependencies';cmake=D/'cmake/cmake-4.4.5-windows-x86_64/bin/cmake.exe';compiler=D/'compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
env=dict(os.environ,TEMP=str(O/'temp'),TMP=str(O/'temp'),TMPDIR=str(O/'temp'),XDG_CACHE_HOME=str(O/'temp'),MESA_SHADER_CACHE_DIR=str(O/'temp'),CLANG_MODULE_CACHE_PATH=str(O/'temp'),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy')
env['PATH']=str(compiler.parent)+os.pathsep+str(F/'third_party/sdl2/bin')+os.pathsep+env['PATH']
invocations=[
 ('fog_reset',[B/'test_native_retail_scene_fog_reset.exe',F,R/'fog-reference01/cases.private.tsv']),
 ('camera_bootstrap',[B/'test_native_retail_camera_bootstrap.exe',F]),
 ('scene_bootstrap_prefix',[B/'test_native_retail_scene_bootstrap_prefix.exe',F]),
 ('game_records_main',[B/'test_native_retail_game_records_main.exe',P/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon']),
 ('first_scene_pipeline',[B/'test_native_retail_first_scene_pipeline.exe',O/'gpu-output'])]
rows=[]
def run(name,argv,cwd):
 t=time.monotonic();x=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,capture_output=True,timeout=180)
 out=O/(name+'.stdout.log');err=O/(name+'.stderr.log');out.write_bytes(x.stdout);err.write_bytes(x.stderr)
 row=dict(name=name,argv=list(map(str,argv)),cwd=str(cwd),exit_code=x.returncode,seconds=time.monotonic()-t,stdout=pin(out),stderr=pin(err));rows.append(row)
 save(O/'PROGRESS.json',rows);print(name,x.returncode,flush=True);assert x.returncode==0,(name,x.stderr.decode(errors='replace')[-1000:])
 return row
run('build',[cmake,'--build',B,'--target',*[Path(argv[0]).stem for name,argv in invocations],'-j3'],F)
for name,argv in invocations:
 row=run(name,argv,O/'cwd');row['binary']=pin(Path(argv[0]));save(O/(name+'.json'),row)
after={n:sha(F/n)for n in sources};save(O/'SOURCES_AFTER.json',after);assert after==sources
save(O/'RESULT.json',dict(status='PASS_NATIVE_SCENE_FOG_COMPONENT_PREFIX',component_clients=len(invocations),commands=rows,source_changes=[],reference=pin(R/'fog-reference01/REFERENCE_RECEIPT.json'),source_snapshot=pin(O/'SOURCES_BEFORE.json'),gameplay='OPEN',ledger_delta=0))
print('PASS_CURRENT_NATIVE_SCENE_FOG_PREFIX',len(invocations),flush=True)

