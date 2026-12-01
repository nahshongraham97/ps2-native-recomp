from pathlib import Path
import ctypes,hashlib,json,os,shutil,subprocess,time
R=Path(__file__).resolve().parent;P=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';D=P.parent/'dependencies';B=R/'build';O=R/'connected04-remainder02';O.mkdir();tmp=O/'temp';tmp.mkdir()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=Path(p).stat().st_size,sha256=sha(p))
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n',newline='\n')
assert shutil.disk_usage(R).free>=12*(1<<30)
k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert k.SetProcessAffinityMask(k.GetCurrentProcess(),15)
sources={p.relative_to(F).as_posix():sha(p)for prefix in ['runtime','tests','recomp','cmake']for p in(F/prefix).rglob('*')if p.is_file()and p.suffix in{'.cpp','.hpp','.h','.cmake','.json','.txt','.wgsl'}};sources['CMakeLists.txt']=sha(F/'CMakeLists.txt');save(O/'SOURCES_BEFORE.json',sources)
C=D/'compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe';cmake=D/'cmake/cmake-4.4.5-windows-x86_64/bin/cmake.exe'
env={k:v for k,v in os.environ.items()if not k.startswith(('PS2_','MKA_','SDL_'))};env.update(TEMP=str(tmp),TMP=str(tmp),TMPDIR=str(tmp),XDG_CACHE_HOME=str(tmp),CLANG_MODULE_CACHE_PATH=str(tmp),MESA_SHADER_CACHE_DIR=str(tmp),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy',GIT_OPTIONAL_LOCKS='0',OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='3');env['PATH']=str(C.parent)+os.pathsep+str(B)+os.pathsep+env['PATH']
commands=[]
def run(argv,name,timeout=1800):
 assert shutil.disk_usage(R).free>=12*(1<<30)
 a=list(map(str,argv));t=time.monotonic()
 with (O/(name+'.stdout.log')).open('wb')as out,(O/(name+'.stderr.log')).open('wb')as err:r=subprocess.run(a,cwd=O,env=env,stdout=out,stderr=err,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
 row=dict(argv=a,exit_code=r.returncode,seconds=time.monotonic()-t,stdout=pin(O/(name+'.stdout.log')),stderr=pin(O/(name+'.stderr.log')));commands.append(row);save(O/'COMMANDS.json',commands)
 print(name,'exit',r.returncode,flush=True);assert r.returncode==0,(name,r.returncode)
targets=['test_native_retail_armory_rocks_motion', 'test_native_retail_armory_rocks_transform', 'test_native_retail_armory_rocks_render', 'test_native_retail_renderer_frames', 'test_native_retail_renderer_world', 'test_native_retail_scene_archive', 'test_native_retail_ssf_native_geometry', 'test_native_retail_renderer_cameras', 'test_native_retail_fx_random', 'test_native_retail_armory_smoke_program', 'test_native_retail_armory_smoke_rotation', 'test_native_retail_armory_smoke_definition', 'test_native_retail_armory_smoke_assets', 'test_native_retail_ssf_texture', 'test_native_retail_ssf_bundle']
# Existing connected04 binaries; do not rebuild during agent link.
after={n:sha(F/n)for n in sources};save(O/'SOURCES_AFTER.json',after);assert sources==after,'sources changed during build'
save(O/'BUILD.json',dict(status='PASS_CONNECTED_BUILD_ONLY',targets=targets,commands=commands,compiler=pin(C),cmake=pin(cmake),max_jobs=3,affinity_mask=15,sources=pin(O/'SOURCES_BEFORE.json'),source_changes=[],previous_attempt=pin(R/'connected01/COMMANDS.json'),schema_preflight='RendererFrames requires content root; SceneArchive requires fresh fixture directory plus optional original volume. First build stopped before tests; corrected runner argv without editing successful measurements.'))
volume=Path('D:/Codex/work/mkar-retail-light-producers-20261130/gpu-content01')
for target in targets:
 if target in {'test_native_retail_ssf_native_geometry','test_native_retail_armory_rocks_motion','test_native_retail_armory_rocks_transform','test_native_retail_armory_rocks_render','test_native_retail_renderer_frames','test_native_retail_renderer_world','test_native_retail_scene_archive'}:continue
 args=[B/(target+'.exe')]
 if target in {'test_native_retail_armory_rocks_render','test_native_retail_renderer_frames','test_native_retail_armory_smoke_assets'}:args.append(volume)
 if target=='test_native_retail_scene_archive':args.extend([O/'archive-fixture',volume])
 if target=='test_native_retail_renderer_cameras':args.extend([F,F/'research/runs/native-xbox-renderer-0405-20261122/depth-expected.tsv'])
 if target=='test_native_retail_ssf_texture':args.append(volume/'mkda.pak')
 if target=='test_native_retail_ssf_bundle':args.append(volume)
 if target=='test_native_retail_armory_smoke_definition':args.append(Path('D:/Codex/work/mkar-retail-light-producers-20261130/mko-source/armory_fx.mko'))
 before=pin(args[0]);run(args,target,300);assert pin(args[0])==before
 commands[-1]['binary']=before;save(O/'COMMANDS.json',commands)
save(O/'RESULT.json',dict(status='PASS_CONNECTED_MOTION_RENDER_DEPENDENCIES',commands=commands,sources=pin(O/'SOURCES_BEFORE.json'),source_changes=[],game_run=False,audio='NONE',oracle_runs=0,whole_game_acceptance='OPEN'))
print('PASS_CONNECTED_MOTION_RENDER_DEPENDENCIES',flush=True)
