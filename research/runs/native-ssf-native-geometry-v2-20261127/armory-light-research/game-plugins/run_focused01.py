# Prepared only. Execute solely after root's explicit final source-freeze signal.
from pathlib import Path
import ctypes,hashlib,json,os,re,subprocess,time,shutil,traceback
R=Path(__file__).resolve().parent;B=R/'build';O=R/'focused-01'
Q=Path(r'D:\Codex\work\mkar-native-queue-completion-20261201/build')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
CONTENT=F/'research/runs/parallel-renderer-engine-init-20261122'
TARGETS=[
 ('test_native_retail_render_definitions',[str(CONTENT)],'NATIVE_RENDER_DEFINITIONS_READY','PASS_NATIVE_RENDER_DEFINITIONS'),
 ('test_native_retail_renderer_profiles',[str(CONTENT)],'NATIVE_RENDERER_PROFILES_READY','PASS_NATIVE_RENDERER_PROFILES'),
 ('test_native_retail_renderer_core',[str(CONTENT)],None,'PASS_NATIVE_RENDERER_REGISTRY_ERROR_DOMAIN_SOURCE'),
 ('test_native_headless_entry_run',[],None,'PASS_REQUIRED_1CDBE0_STOP')]
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
def pin(p):p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def dump(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def load(p):return json.loads(Path(p).read_bytes())
def reserve():assert shutil.disk_usage(R).free>=12*(1<<30),'12 GiB artifact reserve guard'
def files(root):return {p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(root.rglob('*')) if p.is_file()}
def compiled_sources():
 names={'CMakeLists.txt'}
 for d in ('runtime','tests','cmake','recomp','tools'):
  names.update(p.relative_to(F).as_posix() for p in (F/d).rglob('*') if p.is_file() and p.suffix in ('.cpp','.hpp','.h','.c','.inc','.cmake'))
 return {n:sha(F/n) for n in sorted(names)}
def config_sources():
 names={'CMakeLists.txt'};names.update(p.relative_to(F).as_posix() for p in (F/'cmake').rglob('*') if p.is_file())
 return {n:sha(F/n) for n in sorted(names)}
def main():
 assert not O.exists(),'Preserve earlier focused attempt'
 assert CONTENT.is_dir()
 configure=load(R/'CONFIGURE_RESULT01.json');assert configure['status']=='PASS' and configure['original_Q_unchanged']
 expectedQ=load(R/'ORIGINAL_Q_BUILD_BEFORE01.json');assert files(Q)==expectedQ
 for n in ('compiler','ninja','cmake'):assert sha(configure[n]['path'])==configure[n]['sha256'],'Configured SDK changed'
 compiler=Path(configure['compiler']['path']);ninja=Path(configure['ninja']['path']);cmake=Path(configure['cmake']['path'])
 reserve();O.mkdir();T=O/'temp';T.mkdir()
 k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert k.SetProcessAffinityMask(k.GetCurrentProcess(),15)
 env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','MKA_','SDL_'))};env.pop('MK_LMSTUDIO_API_TOKEN',None)
 env.update(TEMP=str(T),TMP=str(T),TMPDIR=str(T),XDG_CACHE_HOME=str(T),CLANG_MODULE_CACHE_PATH=str(T),MESA_SHADER_CACHE_DIR=str(T),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy',GIT_OPTIONAL_LOCKS='0',CMAKE_BUILD_PARALLEL_LEVEL='3')
 env['PATH']=str(compiler.parent)+os.pathsep+str(B)+os.pathsep+str(F/'third_party/sdl2/bin')+os.pathsep+env['PATH']
 before=compiled_sources();dump(O/'SOURCE_FILES.json',before)
 prechange=load(R/'model-review/CURRENT_MEASURED_SOURCE_JOIN01.json')['all29_source_current']
 cpp_names={n for n in set(prechange)|set(before) if (n=='CMakeLists.txt' or n.startswith(('runtime/','tests/','cmake/','recomp/'))) and Path(n).suffix in ('.cpp','.hpp','.h','.c','.inc','.cmake','.txt')}
 delta=[dict(path=n,prechange_sha256=prechange.get(n),frozen_sha256=before.get(n)) for n in sorted(cpp_names) if prechange.get(n)!=before.get(n)]
 dump(O/'PRECONFIGURE_CPP_DELTA01.json',dict(reference=pin(R/'model-review/CURRENT_MEASURED_SOURCE_JOIN01.json'),changes=delta,scope='Delta from retained pre-change measurement at Fd641, not an invented oldconfigure-time CPP snapshot. Earlier configure recorded configuration inputs only and did not claim a CPP freeze.'))
 before_artifacts=files(B);dump(O/'ARTIFACTS_BEFORE.json',before_artifacts)
 def command(label,argv,timeout):
  reserve();started=time.monotonic()
  with (O/(label+'.stdout.log')).open('wb') as out,(O/(label+'.stderr.log')).open('wb') as err:
   p=subprocess.run(argv,cwd=F,env=env,stdout=out,stderr=err,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
  record=dict(argv=argv,exit_code=p.returncode,seconds=time.monotonic()-started,stdout=pin(O/(label+'.stdout.log')),stderr=pin(O/(label+'.stderr.log')))
  dump(O/(label+'.json'),record);print(label,p.returncode,flush=True);return record
 results=[];build=None;fatal=None;reconfigure=None
 try:
  # Root explicitly requires fresh configuration after the final freeze.
  # Preserve configure-01 and CONFIGURE_RESULT01; this attempt has new logs.
  reconfigure=command('RECONFIGURE_FROZEN',[str(cmake),'-S',str(F),'-B',str(B),'-G','Ninja','-DCMAKE_CXX_COMPILER='+str(compiler),'-DCMAKE_MAKE_PROGRAM='+str(ninja),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_FLAGS_RELEASE=-O3 -DNDEBUG'],300)
  assert reconfigure['exit_code']==0,'Final frozen CMake regeneration failed'
  recipes=command('RECIPES',[str(ninja),'-C',str(B),'-t','commands',*[name+'.exe' for name,_,_,_ in TARGETS]],120);assert recipes['exit_code']==0
  build=command('BUILD',[str(ninja),'-C',str(B),'-j3','-k1','-v',*[name+'.exe' for name,_,_,_ in TARGETS]],1200)
  assert build['exit_code']==0,'Native focused build failed; no tests run'
  for target,args,ready,marker in TARGETS:
   argv=[str(B/(target+'.exe')),*args];row=command(target,argv,180)
   out=(O/(target+'.stdout.log')).read_text(errors='replace');err=(O/(target+'.stderr.log')).read_text(errors='replace')
   good=row['exit_code']==0 and marker in out and (ready is None or ready in out) and '[headless-gate] SKIP:' not in out
   row.update(target=target,status='PASS' if good else 'FAIL',binary=pin(argv[0]),ready_marker=ready,pass_marker=marker,actual_summary=[s for s in out.splitlines() if marker in s])
   dump(O/(target+'.json'),row);results.append(row);dump(O/'PROGRESS.json',results)
   print(target,row['status'],flush=True)
   if not good:print((out+'\n'+err)[-5000:],flush=True);break
 except BaseException:
  fatal=traceback.format_exc();(O/'FATAL.txt').write_text(fatal,encoding='utf-8');print(fatal,flush=True)
 after=compiled_sources();dump(O/'SOURCE_FILES_AFTER.json',after)
 changed=[n for n in sorted(set(before)|set(after)) if before.get(n)!=after.get(n)]
 after_artifacts=files(B);dump(O/'ARTIFACTS_AFTER.json',after_artifacts)
 finalQ=files(Q);dump(O/'ORIGINAL_Q_AFTER.json',finalQ)
 okay=fatal is None and build and build['exit_code']==0 and len(results)==4 and all(x['status']=='PASS' for x in results) and not changed and finalQ==expectedQ
 report=dict(schema='mkar.game-plugins.focused-four.v1',status='PASS' if okay else 'FAIL_PRESERVED',targets=4,targets_executed=len(results),targets_passed=sum(x['status']=='PASS' for x in results),results=results,build=build,reconfigure=reconfigure,source_manifest=pin(O/'SOURCE_FILES.json'),preconfigure_cpp_delta=pin(O/'PRECONFIGURE_CPP_DELTA01.json'),source_changes=changed,original_Q_unchanged=finalQ==expectedQ,copy_provenance=pin(R/'BUILD_COPY_PROVENANCE01.json'),configure=pin(R/'CONFIGURE_RESULT01.json'),compiler=pin(compiler),ninja=pin(ninja),cache=pin(B/'CMakeCache.txt'),build_ninja=pin(B/'build.ninja'),runner=pin(__file__),affinity_mask=15,max_jobs=3,live_oracle_runs=0,game_runs=0,source_test_modifiers=False,scope='Four immutable actual native client targets only. Exact argv/root/no-flags headless preserved. Actual verbose Ninja commands govern incremental compilation from copied Q; no full59/65 or31-client run, no rights/activation/GPU/gameplay/native-credit claim. Source/tool manifest captured after explicit final freeze.')
 dump(O/'RESULT.json',report);print('FOCUSED_FOUR',report['status'],flush=True);raise SystemExit(0 if okay else 1)
if __name__=='__main__':main()
