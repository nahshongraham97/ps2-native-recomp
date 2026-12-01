# Prepared only. Await explicit source-freeze signal; no work on import.
from pathlib import Path
import ctypes,hashlib,json,os,re,shutil,subprocess,time,traceback
R=Path(__file__).resolve().parent;B=R/'build';O=R/'baseline-after03'
Q=Path(r'D:\Codex\work\mkar-native-reset-resources-20261201')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
RESERVE=12*(1<<30)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as stream:
  for block in iter(lambda:stream.read(1<<20),b''):h.update(block)
 return h.hexdigest()
def pin(p):p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def dump(p,value):Path(p).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')
def reserve():assert shutil.disk_usage(R).free>=RESERVE,'12 GiB artifact reserve guard'
def git(*args):return subprocess.check_output(['git','-C',str(F),*args],text=True).strip()
def source_snapshot(before):
 names=set(before)
 for directory in ('runtime','tests','tools','cmake'):
  names.update(p.relative_to(F).as_posix() for p in (F/directory).rglob('*') if p.is_file() and p.suffix in ('.cpp','.hpp','.h','.c','.inc','.py','.cmake'))
 return {n:sha(F/n) if (F/n).is_file() else None for n in sorted(names)}
def build_snapshot(root):return {p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(root.rglob('*')) if p.is_file()}
def short_path(path):
 result=ctypes.create_unicode_buffer(32768)
 assert ctypes.windll.kernel32.GetShortPathNameW(str(path),result,len(result));return result.value
def remapped(value,oldroot):
 for prefix in (str(oldroot),short_path(oldroot)):
  if value.lower()==prefix.lower():return O,True
  if value.lower().startswith(prefix.lower()+os.sep):return O/Path(value[len(prefix)+1:]),True
 return Path(value),False
def main():
 reserve();assert not O.exists(),'Preserve earlier after-change attempt'
 assert git('branch','--show-current')=='main','Owner requires main only'
 copied=json.loads((R/'BUILD_COPY_PROVENANCE01.json').read_bytes());assert copied['status']=='PASS_PRIVATE_COPY_Q_UNCHANGED'
 assert Path(copied['destination']).resolve()==B.resolve() and Path(copied['source']).resolve()==(Q/'build').resolve()
 before_result=json.loads((R/'baseline-before01/RESULT.json').read_bytes())
 assert before_result['status']=='PASS' and before_result['targets']==59 and before_result['variants_passed']==65
 oldroot=R/'baseline-before01';old=before_result['results']
 targets=sorted({Path(row['argv'][0]).stem for row in old});assert len(targets)==59 and len(old)==65
 beforeB=json.loads((oldroot/'SOURCES_BEFORE.json').read_bytes())
 expectedQ=json.loads((oldroot/'RETAINED_BUILD_AFTER.json').read_bytes())
 assert build_snapshot(Q/'build')==expectedQ,'Original Q/build must remain untouched'
 initial_copy=build_snapshot(B)
 prior_failed_build=json.loads((R/'baseline-after02/PRIVATE_BUILD_AFTER.json').read_bytes())
 assert initial_copy==prior_failed_build,'Private build changed after preserved failed attempt'
 prior_configure=None
 post_configure_source_delta=[]
 if (R/'CONFIGURE_PRIVATE01.json').exists():
  prior_configure=json.loads((R/'CONFIGURE_PRIVATE01.json').read_bytes())
  assert prior_configure['status']=='PASS' and prior_configure['compiled_sources_unchanged']
  assert sha(B/'CMakeCache.txt')==prior_configure['cache']['sha256']
  configured_sources=json.loads(Path(prior_configure['compiled_sources']['path']).read_bytes())
  post_configure_source_delta=[n for n,h in configured_sources.items() if not (F/n).is_file() or sha(F/n)!=h]
  assert all(n in ('tests/test_retail_first_scene_pipeline.cpp','runtime/src/native/retail_first_scene_game_plugins_required.cpp','tests/test_native_headless_entry_run.cpp') for n in post_configure_source_delta),'Unexpected source change after configure'
  # Root explicitly authorized comment/include and strict126420 fixture fixes
  # before any compilation/test. Preserve old configure hashes; the real
  # full source freeze below records current bytes and Ninja rebuilds it.
 else:
  assert initial_copy=={name:value for name,value in expectedQ.items() if name!='CMakeCache.txt'},'Fresh private copy must be unchanged before configure'
 cache=(R/'COPIED_PRIOR_CMAKE_CACHE.txt').read_text()
 def cached(key):
  match=re.search(r'^'+re.escape(key)+r':[^=]+=(.*)$',cache,re.M);assert match,key;return Path(match[1])
 cmake=cached('CMAKE_COMMAND');ninja=cached('CMAKE_MAKE_PROGRAM');compiler=cached('CMAKE_CXX_COMPILER')
 for p in (cmake,ninja,compiler):assert p.is_file(),str(p)
 O.mkdir();T=O/'temp';T.mkdir()
 kernel=ctypes.windll.kernel32;kernel.GetCurrentProcess.restype=ctypes.c_void_p;kernel.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t)
 assert kernel.SetProcessAffinityMask(kernel.GetCurrentProcess(),15)
 env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','MKA_','SDL_'))}
 env.update(TEMP=str(T),TMP=str(T),TMPDIR=str(T),XDG_CACHE_HOME=str(T),CLANG_MODULE_CACHE_PATH=str(T),MESA_SHADER_CACHE_DIR=str(T),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy',GIT_OPTIONAL_LOCKS='0',OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='3')
 env['PATH']=str(compiler.parent)+os.pathsep+str(B)+os.pathsep+str(F/'third_party/sdl2/bin')+os.pathsep+env['PATH']
 frozen=source_snapshot(beforeB);dump(O/'SOURCES_BEFORE.json',frozen)
 delta=[n for n in sorted(set(beforeB)|set(frozen)) if beforeB.get(n)!=frozen.get(n)]
 dump(O/'SOURCE_DELTA_FROM_BEFORE_BASELINE.json',dict(status='RECORDED_INTENTIONAL_AFTER_CHANGE_SOURCE_DELTA',paths=delta,before_manifest=pin(oldroot/'SOURCES_BEFORE.json'),frozen_manifest=pin(O/'SOURCES_BEFORE.json')))
 dump(O/'PRIVATE_BUILD_BEFORE_RETRY.json',initial_copy)
 plan=[];tsv_copies=[]
 for row in old:
  argv=[str(B/Path(row['argv'][0]).name)]
  for value in row['argv'][1:]:
   dest,changed=remapped(value,oldroot)
   if changed:
    assert dest.resolve().is_relative_to(O.resolve());dest.parent.mkdir(parents=True,exist_ok=True)
    original=Path(value)
    if original.suffix.lower()=='.tsv':
     assert original.is_file() and original.stat().st_size<=4*(1<<20)
     if not dest.exists():shutil.copyfile(original,dest)
     assert sha(original)==sha(dest);tsv_copies.append(dict(source=pin(original),destination=pin(dest)))
    elif dest.name=='empty':dest.mkdir(exist_ok=True)
   argv.append(str(dest) if changed else value)
  cwd,changed=remapped(row['cwd'],oldroot)
  if changed:cwd.mkdir(parents=True,exist_ok=True)
  assert cwd.is_dir() and (cwd.resolve()==F.resolve() or cwd.resolve().is_relative_to(O.resolve()))
  plan.append(dict(name=row['name'],argv=argv,cwd=str(cwd),expected_exit=row['expected_exit'],inherited_binary=row['binary']))
 configure=[str(cmake),'-S',str(F),'-B',str(B),'-G','Ninja','-DCMAKE_CXX_COMPILER='+str(compiler),'-DCMAKE_MAKE_PROGRAM='+str(ninja),'-DCMAKE_BUILD_TYPE=Release']
 build=[str(ninja),'-C',str(B),'-j3','-k1','-v',*[t+'.exe' for t in targets]]
 dump(O/'PLAN.json',dict(schema='mkar.native-after-baseline.plan.v1',invocations=plan,configure_argv=configure,build_argv=build,targets=59,variants=65,copied_tsv=tsv_copies,compiler=pin(compiler),ninja=pin(ninja),cmake=pin(cmake),copy_provenance=pin(R/'BUILD_COPY_PROVENANCE01.json'),source_delta=delta,root_authorized_postconfigure_comment_include_and_strict_frontier_changes=post_configure_source_delta,prior_failed_attempt=pin(R/'baseline-after02/RESULT.json'),retry_admission=pin(R/'AFTER03_RETRY_ADMISSION01.json'),head=git('rev-parse','HEAD'),affinity_mask=15,max_jobs=3,scope='Existing59target65variant regression only. New notification helper client must be separate focused coverage. Actual affected-object rebuild from copied Q objects; no fresh-all-object claim.'))
 def command(label,argv,timeout):
  reserve();started=time.monotonic()
  with (O/(label+'.stdout.log')).open('wb') as out,(O/(label+'.stderr.log')).open('wb') as err:
   process=subprocess.run(argv,cwd=F,env=env,stdout=out,stderr=err,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
  record=dict(argv=argv,exit_code=process.returncode,seconds=time.monotonic()-started,stdout=pin(O/(label+'.stdout.log')),stderr=pin(O/(label+'.stderr.log')))
  dump(O/(label+'.json'),record);print(label,process.returncode,flush=True);return record
 results=[];configured=None;built=None;fatal=None
 try:
  configured=prior_configure if prior_configure is not None else command('CONFIGURE',configure,300)
  if prior_configure is not None:dump(O/'CONFIGURE.json',dict(configured,original_receipt=pin(R/'CONFIGURE_PRIVATE01.json')))
  if configured['exit_code']==0:
   recipes=command('NINJA_RECIPES',[str(ninja),'-C',str(B),'-t','commands',*[t+'.exe' for t in targets]],120)
   assert recipes['exit_code']==0
   built=command('BUILD',build,1200)
   if built['exit_code']==0:
    for row in plan:
     reserve();started=time.monotonic();x=subprocess.run(row['argv'],cwd=row['cwd'],env=env,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW)
     name=row['name'];(O/(name+'.stdout.log')).write_bytes(x.stdout);(O/(name+'.stderr.log')).write_bytes(x.stderr)
     record=dict(row,exit_code=x.returncode,seconds=time.monotonic()-started,binary=pin(row['argv'][0]),stdout=pin(O/(name+'.stdout.log')),stderr=pin(O/(name+'.stderr.log')),status='PASS' if x.returncode==row['expected_exit'] else 'FAIL')
     results.append(record);dump(O/(name+'.json'),record);dump(O/'PROGRESS.json',results);print(name,record['status'],x.returncode,flush=True)
     if record['status']!='PASS':
      print((x.stdout+x.stderr).decode(errors='replace')[-5000:],flush=True)
      break # Root requires first-error report before any later execution.
 except BaseException:
  fatal=traceback.format_exc();(O/'FATAL.txt').write_text(fatal,encoding='utf-8');print(fatal,flush=True)
 after=source_snapshot(frozen);dump(O/'SOURCES_AFTER.json',after)
 current_build=build_snapshot(B);dump(O/'PRIVATE_BUILD_AFTER.json',current_build)
 retained_after=build_snapshot(Q/'build');dump(O/'RETAINED_Q_BUILD_AFTER.json',retained_after)
 source_changes=[n for n in sorted(set(frozen)|set(after)) if frozen.get(n)!=after.get(n)]
 generated_changes=[n for n in sorted(set(initial_copy)|set(current_build)) if initial_copy.get(n)!=current_build.get(n)]
 okay=fatal is None and configured and configured['exit_code']==0 and built and built['exit_code']==0 and len(results)==65 and all(x['status']=='PASS' for x in results) and not source_changes and retained_after==expectedQ
 receipt=dict(schema='mkar.native-after-baseline.result.v1',status='PASS' if okay else 'FAIL_PRESERVED',targets=59,variants=65,variants_passed=sum(x['status']=='PASS' for x in results),configure=configured,build=built,results=results,source_delta_from_before_baseline=delta,source_changes_during_build_and_run=source_changes,private_build_changes=generated_changes,retained_Q_build_unchanged=retained_after==expectedQ,runner=pin(__file__),head=git('rev-parse','HEAD'),affinity_mask=15,max_jobs=3,live_oracle_runs=0,game_runs=0,ledger_delta=0,free_bytes=shutil.disk_usage(R).free,fresh_compilation_scope='Actual configure/Ninja recipes and verbose BUILD logs govern which objects recompiled. Other objects inherited from byte-verified Q copy; no fresh-all59 compilation claim.',scope='59inherited targets/65variants only; new notification-helper focused client is separate. No full game/native acceptance or physical EE proof.')
 dump(O/'RESULT.json',receipt);print('AFTER_BASELINE',receipt['status'],flush=True);raise SystemExit(0 if okay else 1)
if __name__=='__main__':main()
