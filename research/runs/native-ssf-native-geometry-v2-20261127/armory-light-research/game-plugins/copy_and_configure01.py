"""Authorized copy/configure only. Never builds a native target or runs a client."""
from pathlib import Path
import hashlib,json,shutil,subprocess,os,re,time,ctypes
R=Path(__file__).resolve().parent;B=R/'build';O=R/'configure-01'
Q=Path(r'D:\Codex\work\mkar-native-queue-completion-20261201')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
RESERVE=12*(1<<30)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
def pin(p):p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def dump(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def snapshot(root):return {p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(root.rglob('*')) if p.is_file()}
def configure_sources():
 names={'CMakeLists.txt'};names.update(p.relative_to(F).as_posix() for p in (F/'cmake').rglob('*') if p.is_file())
 return {n:sha(F/n) for n in sorted(names)}
def main():
 assert R.resolve().drive.lower()=='d:' and R.resolve().is_relative_to(Path(r'D:\Codex').resolve())
 assert not B.exists() and not O.exists(),'Never overwrite an existing copy/configure attempt'
 k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert k.SetProcessAffinityMask(k.GetCurrentProcess(),15)
 before=snapshot(Q/'build')
 for p in (Q/'build').rglob('*'):
  assert not p.is_symlink() and not (hasattr(p,'is_junction') and p.is_junction()),'No shared link targets in task copy'
 needed=sum(x['bytes'] for x in before.values());assert shutil.disk_usage(R).free-needed>=RESERVE
 dump(R/'ORIGINAL_Q_BUILD_BEFORE01.json',before)
 legacy=json.loads((Q/'baseline-after03/RESULT.json').read_bytes());all29=json.loads((Q/'all-01/RESULT.json').read_bytes())
 assert legacy['status']=='PASS' and legacy['variants_passed']==65 and all29['status']=='PASS' and all29['clients_passed']==29
 for row in legacy['results']:assert sha(row['argv'][0])==row['binary']['sha256']
 for row in all29['client_results']:assert sha(row['argv'][0])==row['executable_sha256']
 started=time.monotonic();shutil.copytree(Q/'build',B,copy_function=shutil.copy2)
 assert snapshot(B)==before and snapshot(Q/'build')==before
 cache=B/'CMakeCache.txt';assert cache.resolve()==R.resolve()/'build/CMakeCache.txt'
 saved=R/'COPIED_PRIOR_CMAKE_CACHE.txt';assert not saved.exists();shutil.copyfile(cache,saved);removed=pin(cache);cache.unlink()
 dump(R/'BUILD_COPY_PROVENANCE01.json',dict(status='PASS_PRIVATE_COPY_ORIGINAL_UNCHANGED',source=str(Q/'build'),destination=str(B),files=len(before),bytes=needed,original_manifest=pin(R/'ORIGINAL_Q_BUILD_BEFORE01.json'),copied_cache=pin(saved),only_removed_task_created_file=removed,seconds=time.monotonic()-started,inherited_baseline=pin(Q/'baseline-after03/RESULT.json'),inherited_all29=pin(Q/'all-01/RESULT.json'),fresh_all_object_compilation=False))
 O.mkdir();T=O/'temp';T.mkdir();contents=saved.read_text()
 def cached(n):m=re.search(r'^'+re.escape(n)+r':[^=]+=(.*)$',contents,re.M);assert m,n;return Path(m[1])
 cmake=cached('CMAKE_COMMAND');compiler=cached('CMAKE_CXX_COMPILER');ninja=cached('CMAKE_MAKE_PROGRAM')
 env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','MKA_','SDL_'))};env.pop('MK_LMSTUDIO_API_TOKEN',None)
 env.update(TEMP=str(T),TMP=str(T),TMPDIR=str(T),XDG_CACHE_HOME=str(T),CLANG_MODULE_CACHE_PATH=str(T),MESA_SHADER_CACHE_DIR=str(T),PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0',CMAKE_BUILD_PARALLEL_LEVEL='3')
 env['PATH']=str(compiler.parent)+os.pathsep+str(B)+os.pathsep+str(F/'third_party/sdl2/bin')+os.pathsep+env['PATH']
 configuration_before=configure_sources();dump(O/'CONFIG_INPUTS_BEFORE.json',configuration_before)
 argv=[str(cmake),'-S',str(F),'-B',str(B),'-G','Ninja','-DCMAKE_CXX_COMPILER='+str(compiler),'-DCMAKE_MAKE_PROGRAM='+str(ninja),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_FLAGS_RELEASE=-O3 -DNDEBUG']
 started=time.monotonic()
 with (O/'stdout.log').open('wb') as out,(O/'stderr.log').open('wb') as err:
  result=subprocess.run(argv,cwd=F,env=env,stdout=out,stderr=err,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW)
 configuration_after=configure_sources();dump(O/'CONFIG_INPUTS_AFTER.json',configuration_after)
 retained_after=snapshot(Q/'build');dump(R/'ORIGINAL_Q_BUILD_AFTER_CONFIGURE01.json',retained_after)
 okay=result.returncode==0 and before==retained_after and configuration_before==configuration_after
 report=dict(schema='mkar.game-plugins.private-configure.v1',status='PASS' if okay else 'FAIL_PRESERVED',argv=argv,exit_code=result.returncode,seconds=time.monotonic()-started,stdout=pin(O/'stdout.log'),stderr=pin(O/'stderr.log'),compiler=pin(compiler),ninja=pin(ninja),cmake=pin(cmake),cache=pin(B/'CMakeCache.txt') if (B/'CMakeCache.txt').exists() else None,build_ninja=pin(B/'build.ninja') if (B/'build.ninja').exists() else None,configuration_inputs_unchanged=configuration_before==configuration_after,configuration_inputs=pin(O/'CONFIG_INPUTS_AFTER.json'),original_Q_unchanged=before==retained_after,original_Q_files=len(before),targets_built=0,clients_run=0,live_oracle_runs=0,affinity_mask=15,max_jobs=3,source_freeze_not_claimed=True,scope='Copy and configure only. Compiler configure probes are recorded CMake operations in private D build; no native target build/client/oracle. Final runtime/tests snapshot waits explicit root freeze.')
 dump(R/'CONFIGURE_RESULT01.json',report);print('COPY_CONFIGURE',report['status'],'exit',result.returncode,'original_Q_unchanged',before==retained_after,flush=True)
 if result.returncode:print((O/'stderr.log').read_text(errors='replace')[-5000:],flush=True)
 raise SystemExit(0 if okay else 1)
if __name__=='__main__':main()
