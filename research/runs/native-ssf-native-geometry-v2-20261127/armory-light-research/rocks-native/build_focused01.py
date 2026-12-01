from pathlib import Path
import ctypes,hashlib,json,os,shutil,subprocess,time
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp';B=R/'build';OLD=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\wall-visibility01\build');D=P.parent/'dependencies'
O=R/'focused-01';O.mkdir();T=O/'temp';T.mkdir()
assert not B.exists();B.mkdir()
assert shutil.disk_usage(R).free>=12*(1<<30)
kernel=ctypes.windll.kernel32;kernel.GetCurrentProcess.restype=ctypes.c_void_p
kernel.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t)
assert kernel.SetProcessAffinityMask(kernel.GetCurrentProcess(),15)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as s:
  for block in iter(lambda:s.read(4<<20),b''):h.update(block)
 return h.hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
def save(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n',newline='\n')
sources={p.relative_to(F).as_posix():sha(p)for prefix in ['runtime','tests','recomp','cmake']for p in(F/prefix).rglob('*')if p.is_file()and p.suffix in{'.cpp','.hpp','.h','.cmake','.json','.txt','.wgsl'}}
sources['CMakeLists.txt']=sha(F/'CMakeLists.txt')
sources['tools/research/verify_native_ssf_animation.py']=sha(F/'tools/research/verify_native_ssf_animation.py')
save('SOURCES_BEFORE.json',sources)
copied=[]
# Reuse measured, byte-identical object files only. No hard links, cache file
# relocation, or overwrite of any previous measured artifact is permitted.
for p in (OLD/'CMakeFiles').rglob('*.obj'):
 relative=p.relative_to(OLD);q=B/relative;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
 assert sha(p)==sha(q);copied.append(dict(path=relative.as_posix(),sha256=sha(q),bytes=q.stat().st_size))
for name in ['.ninja_log','.ninja_deps']:
 p=OLD/name
 if p.is_file():shutil.copy2(p,B/name)
save('INHERITED_OBJECTS.json',dict(source=str(OLD),files=copied,limits='Only unchanged recipe/dependency entries may be reused by Ninja. Actual compile log determines fresh scope. Old build artifacts remain untouched.'))
C=D/'compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe';cmake=D/'cmake/cmake-4.4.5-windows-x86_64/bin/cmake.exe';ninja=D/'ninja/ninja.exe'
env={k:v for k,v in os.environ.items()if not k.startswith(('PS2_','MKA_','SDL_'))}
env.update(TEMP=str(T),TMP=str(T),TMPDIR=str(T),XDG_CACHE_HOME=str(T),CLANG_MODULE_CACHE_PATH=str(T),MESA_SHADER_CACHE_DIR=str(T),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy',GIT_OPTIONAL_LOCKS='0',OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='4')
env['PATH']=str(C.parent)+os.pathsep+str(B)+os.pathsep+env['PATH']
commands=[]
def run(argv,name,timeout=1800):
 start=time.monotonic()
 with (O/(name+'.stdout.log')).open('wb')as out,(O/(name+'.stderr.log')).open('wb')as err:
  x=subprocess.run(list(map(str,argv)),cwd=O,env=env,stdout=out,stderr=err,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
 row=dict(argv=list(map(str,argv)),exit_code=x.returncode,seconds=time.monotonic()-start,stdout=pin(O/(name+'.stdout.log')),stderr=pin(O/(name+'.stderr.log')));commands.append(row);save('COMMANDS.json',commands)
 assert x.returncode==0,(name,x.returncode)
 print(name,'PASS',flush=True)
run([cmake,'-S',F,'-B',B,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_COMPILER='+str(C),'-DCMAKE_MAKE_PROGRAM='+str(ninja),'-DMKA_NATIVE_MEDIA_HEADERS='+str(D/'native-media/ffmpeg-7.1.4'),'-DMKA_NATIVE_TYPED_ELF='+str(P/'research/inputs/SLUS_214.10'),'-DPS2_STACK_REFERENCE_MANIFEST='+str(F/'build/oracle-telemetry/stack-frame-analysis-current/SLICES.json')],'configure',120)
targets=['test_native_retail_main_settings','test_native_retail_scene_bootstrap_prefix','test_native_retail_task_registry','test_native_retail_task_execution','test_native_retail_stock_task_execution','test_native_retail_task_dispatch_main','test_native_material_maintenance','test_native_retail_random','test_native_retail_armory_rocks_random']
run([cmake,'--build',B,'--target',*targets,'--parallel','3'],'build')
after={n:sha(F/n)for n in sources};save('SOURCES_AFTER.json',after);assert sources==after
save('BUILD.json',dict(status='PASS_FOCUSED_BUILD',commands=commands,targets=targets,source_changes=[],inherited_objects=len(copied),source_snapshot_sha256=sha(O/'SOURCES_BEFORE.json'),compiler=pin(C),cmake=pin(cmake),ninja=pin(ninja),configuration=pin(B/'CMakeCache.txt'),max_jobs=3,affinity_mask=15,scope='Native component build only; fresh object commands are in build stdout; unchanged inherited objects are not claimed freshly compiled. Previous producer build and all oracle/protected data untouched.'))
volume=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\gpu-content01')
for target in targets:
    argv=[B/(target+'.exe')]
    if target in {'test_native_retail_scene_bootstrap_prefix','test_native_retail_task_dispatch_main'}:argv.append(volume)
    exe=argv[0];before=pin(exe)
    run(argv,target,120)
    after_binary=pin(exe);assert before==after_binary
    commands[-1].update(binary_before_run=before,binary_after_run=after_binary);save('COMMANDS.json',commands)
save('RESULT.json',dict(status='PASS_NATIVE_ARMORY_DEPENDENCIES_ONLY',commands=commands,source_changes=[],source_snapshot_sha256=sha(O/'SOURCES_BEFORE.json'),game_run=False,whole_game_acceptance='OPEN',audio='NONE',original_runs=0))
print('PASS_NATIVE_ARMORY_DEPENDENCIES',flush=True)
