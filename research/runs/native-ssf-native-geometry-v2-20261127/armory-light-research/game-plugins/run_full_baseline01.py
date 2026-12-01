# Prepared only. Await root go after all31 completes and final verifier is copied.
from pathlib import Path
import argparse,collections,ctypes,hashlib,json,os,re,shutil,subprocess,time,traceback
R=Path(__file__).resolve().parent;B=R/'build';O=R/'baseline-after01'
Q=Path(r'D:\Codex\work\mkar-native-queue-completion-20261201')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
OLD=Q/'baseline-after03';RESERVE=12*(1<<30)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
def pin(p):p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def load(p):return json.loads(Path(p).read_bytes())
def dump(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def reserve():assert shutil.disk_usage(R).free>=RESERVE,'12 GiB artifact reserve guard'
def snapshot(root):return {p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(root.rglob('*')) if p.is_file()}
def git(*args):return subprocess.check_output(['git','-C',str(F),*args],text=True).strip()
def authority():
 plan=load(OLD/'PLAN.json');result=load(OLD/'RESULT.json')
 assert plan['schema']=='mkar.native-after-baseline.plan.v1'
 assert plan['targets']==result['targets']==59 and plan['variants']==result['variants']==result['variants_passed']==65 and result['status']=='PASS'
 rows=plan['invocations'];measured={x['name']:x for x in result['results']}
 assert len(rows)==len(measured)==65 and len({Path(x['argv'][0]).name for x in rows})==59
 for row in rows:
  prior=measured[row['name']]
  assert prior['argv']==row['argv'] and prior['cwd']==row['cwd'] and prior['expected_exit']==row['expected_exit']
  assert prior['status']=='PASS' and prior['exit_code']==row['expected_exit']
 return rows,result
def short(path):
 out=ctypes.create_unicode_buffer(32768);assert ctypes.windll.kernel32.GetShortPathNameW(str(path),out,len(out));return out.value
def relative_output(value):
 for prefix in (str(OLD),short(OLD)):
  if value.casefold()==prefix.casefold():return Path('.')
  if value.casefold().startswith(prefix.casefold()+os.sep):return Path(value[len(prefix)+1:])
 return None
def mapped(value):
 rel=relative_output(value);return str(O/rel) if rel is not None else value
def mapped_plan():
 rows,result=authority();measured={x['name']:x for x in result['results']}
 return [dict(name=x['name'],argv=[str(B/Path(x['argv'][0]).name),*[mapped(a) for a in x['argv'][1:]]],cwd=mapped(x['cwd']),expected_exit=x['expected_exit'],previous_measured_binary=measured[x['name']]['binary'],original_argv=x['argv'],original_cwd=x['cwd']) for x in rows]
def source_snapshot(prior):
 names=set(prior)
 names.update(git('ls-files','runtime','tests','tools','cmake','recomp','CMakeLists.txt').splitlines())
 for directory in ('runtime','tests','tools','cmake','recomp'):
  names.update(p.relative_to(F).as_posix() for p in (F/directory).rglob('*') if p.is_file() and p.suffix in ('.cpp','.hpp','.h','.c','.inc','.ipp','.py','.cmake','.json','.txt','.def'))
 return {n:sha(F/n) if (F/n).is_file() else None for n in sorted(names)}
def config_inputs():
 names={'CMakeLists.txt'};names.update(p.relative_to(F).as_posix() for p in (F/'cmake').rglob('*') if p.is_file())
 return {n:sha(F/n) for n in sorted(names)}
def main():
 p=argparse.ArgumentParser(description='Exact inherited59/65 after-baseline; no concurrent all/plant run')
 p.add_argument('--all-receipt',type=Path,default=R/'all-01/RESULT.json')
 p.add_argument('--verifier',type=Path,required=True,help='Actual final copied F/tools verifier, supplied by root handoff')
 p.add_argument('--verifier-sha256',help='Optional expected exact root handoff SHA; actual verifier always pinned')
 args=p.parse_args();reserve();assert not O.exists(),'Preserve prior full-baseline attempt'
 assert git('branch','--show-current')=='main'
 verifier=(args.verifier if args.verifier.is_absolute() else F/args.verifier).resolve()
 assert verifier.is_file() and verifier.is_relative_to((F/'tools').resolve()),'Final verifier must be copied into actual checkout tools before execution'
 if args.verifier_sha256:assert sha(verifier)==args.verifier_sha256,'Final verifier differs from root handoff'
 focused=load(R/'focused-01/RESULT.json');assert focused['status']=='PASS' and focused['targets_passed']==4
 all_path=args.all_receipt.resolve();all31=load(all_path)
 assert all31['status']=='PASS' and all31['clients_passed']==all31['clients_total']==31 and len(all31['client_results'])==31,'Wait for completed passing all31 receipt'
 all_source_path=all_path.parent/'SOURCE_FILES.json';assert sha(all_source_path)==all31['source_manifest_sha256']
 all_sources=load(all_source_path);all31_tool_delta=[]
 for n,h in all_sources.items():
  current=sha(F/n) if (F/n).is_file() else None
  if current==h:continue
  # Exact root-authorized unused verifier fix only; never a native/test escape.
  fix_path=R/'falsifier-quote-search-fix01/FIX_RECEIPT01.json'
  assert sha(fix_path)=='db148b2c0da09dbe83999ce8ba37151d4ac6ee8ce731b3033465e59921adc9c9'
  fix=load(fix_path)
  assert n=='tools/research/verify_native_render_definitions.py' and Path(fix['after']['path']).resolve()==(F/n).resolve(),'Unapproved source change since all31'
  assert h==fix['before']['sha256']=='6d116e61e36668ec34104eb4983d832c230299f72ceae09f2f2da876aacd751e'
  assert current==fix['after']['sha256']=='eb22fcb417d3ef93eb518551f6de85ff1e05f8607e5f1cad84637dc296fabd1b'
  all31_tool_delta.append(dict(path=n,all31_measured_sha256=h,current_sha256=current,review_receipt=pin(fix_path),scope='Exact source-only -iquote original-dir checker fix; native/test inputs unchanged'))
 for row in all31['client_results']:assert row['status']=='PASS' and row['exit']==0 and sha(row['argv'][0])==row['executable_sha256'],'Post-all31 artifact changed'
 expectedQ=load(R/'ORIGINAL_Q_BUILD_BEFORE01.json');assert snapshot(Q/'build')==expectedQ,'Original Q/build changed'
 rows,previous=authority();targets=sorted({Path(x['argv'][0]).stem for x in rows});plan=mapped_plan()
 config=load(R/'CONFIGURE_RESULT01.json');assert config['status']=='PASS'
 compiler=Path(config['compiler']['path']);ninja=Path(config['ninja']['path']);cmake=Path(config['cmake']['path'])
 for name in ('compiler','ninja','cmake'):assert sha(config[name]['path'])==config[name]['sha256'],'SDK changed'
 k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert k.SetProcessAffinityMask(k.GetCurrentProcess(),15)
 O.mkdir();T=O/'temp';T.mkdir()
 env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','MKA_','SDL_'))};env.pop('MK_LMSTUDIO_API_TOKEN',None)
 env.update(TEMP=str(T),TMP=str(T),TMPDIR=str(T),XDG_CACHE_HOME=str(T),CLANG_MODULE_CACHE_PATH=str(T),MESA_SHADER_CACHE_DIR=str(T),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy',GIT_OPTIONAL_LOCKS='0',CMAKE_BUILD_PARALLEL_LEVEL='3',OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='3')
 env['PATH']=str(compiler.parent)+os.pathsep+str(B)+os.pathsep+str(F/'third_party/sdl2/bin')+os.pathsep+env['PATH']
 prior_sources=load(OLD/'SOURCES_AFTER.json');frozen=source_snapshot(prior_sources);assert verifier.relative_to(F).as_posix() in frozen
 dump(O/'SOURCES_BEFORE.json',frozen)
 comparison=dict(previous_manifest=pin(OLD/'SOURCES_AFTER.json'),measured_paths_changed=[n for n,h in prior_sources.items() if frozen.get(n)!=h],current_extra_unmeasured_paths=[n for n in frozen if n not in prior_sources],note='Extra paths are inventory expansion/new files, not automatically claimed newly created. Old receipt/source hashes remain unchanged.')
 dump(O/'SOURCE_COMPARISON_TO_PRIOR.json',comparison)
 before_build=snapshot(B);dump(O/'ARTIFACTS_BEFORE.json',before_build)
 copied=[]
 for row in plan:
  for old,new in zip(row['original_argv'][1:],row['argv'][1:]):
   if old==new:continue
   src,dst=Path(old),Path(new);assert dst.resolve().is_relative_to(O.resolve());dst.parent.mkdir(parents=True,exist_ok=True)
   if src.suffix.lower()=='.tsv':
    assert src.is_file() and src.stat().st_size<=4*(1<<20)
    if not dst.exists():shutil.copyfile(src,dst)
    assert sha(src)==sha(dst);copied.append(dict(source=pin(src),destination=pin(dst)))
   elif dst.name=='empty':dst.mkdir(exist_ok=True)
  cwd=Path(row['cwd'])
  if relative_output(row['original_cwd']) is not None:cwd.mkdir(parents=True,exist_ok=True)
  assert cwd.is_dir() and (cwd.resolve()==F.resolve() or cwd.resolve().is_relative_to(O.resolve()))
 build_argv=[str(ninja),'-C',str(B),'-j3','-k1','-v',*[x+'.exe' for x in targets]]
 dump(O/'PLAN.json',dict(schema='mkar.native-after-baseline.plan.v2',targets=59,variants=65,invocations=plan,target_names=targets,expected_exit_counts=dict(collections.Counter(str(x['expected_exit']) for x in plan)),previous_measured_plan=pin(OLD/'PLAN.json'),previous_measured_result=pin(OLD/'RESULT.json'),copy_provenance=pin(R/'BUILD_COPY_PROVENANCE01.json'),focused4=pin(R/'focused-01/RESULT.json'),completed_all31=pin(all_path),explicit_reviewed_unused_tool_delta=all31_tool_delta,final_verifier=pin(verifier),copied_required_tsv=copied,build_argv=build_argv,head=git('rev-parse','HEAD'),runner=pin(__file__),affinity_mask=15,max_jobs=3,scope='Same measured59basenames/65argv+expected-exit variants. Prior disposable roots/cwd remapped. Readonly F cwd kept only to preserve measured relative/default source discovery. Current private R objects inherit copy+focused4+completedall31; no clean/fresh-all-object claim.'))
 def command(label,argv,timeout):
  reserve();start=time.monotonic()
  with (O/(label+'.stdout.log')).open('wb') as out,(O/(label+'.stderr.log')).open('wb') as err:x=subprocess.run(argv,cwd=F,env=env,stdout=out,stderr=err,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
  row=dict(argv=argv,exit_code=x.returncode,seconds=time.monotonic()-start,stdout=pin(O/(label+'.stdout.log')),stderr=pin(O/(label+'.stderr.log')));dump(O/(label+'.json'),row);print(label,x.returncode,flush=True);return row
 results=[];built=None;fatal=None;regen=None
 try:
  focused_config_path=R/'configure-01/CONFIG_INPUTS_AFTER.json'
  if config_inputs()!=load(focused_config_path):
   regen=command('RECONFIGURE',[str(cmake),'-S',str(F),'-B',str(B),'-G','Ninja','-DCMAKE_CXX_COMPILER='+str(compiler),'-DCMAKE_MAKE_PROGRAM='+str(ninja),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_FLAGS_RELEASE=-O3 -DNDEBUG'],300);assert regen['exit_code']==0
  recipes=command('NINJA_RECIPES',[str(ninja),'-C',str(B),'-t','commands',*[x+'.exe' for x in targets]],120);assert recipes['exit_code']==0
  assert verifier.name not in (O/'NINJA_RECIPES.stdout.log').read_text(errors='replace'),'Reviewed checker must be unused by native build recipes'
  built=command('BUILD',build_argv,1200);assert built['exit_code']==0,'Stop first actual build error;0tests executed'
  for item in plan:
   reserve();start=time.monotonic();x=subprocess.run(item['argv'],cwd=item['cwd'],env=env,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW)
   name=item['name'];(O/(name+'.stdout.log')).write_bytes(x.stdout);(O/(name+'.stderr.log')).write_bytes(x.stderr)
   row=dict(name=name,argv=item['argv'],cwd=item['cwd'],expected_exit=item['expected_exit'],exit_code=x.returncode,status='PASS' if x.returncode==item['expected_exit'] else 'FAIL',seconds=time.monotonic()-start,binary=pin(item['argv'][0]),stdout=pin(O/(name+'.stdout.log')),stderr=pin(O/(name+'.stderr.log')))
   results.append(row);dump(O/(name+'.json'),row);dump(O/'PROGRESS.json',results);print(name,row['status'],x.returncode,flush=True)
   if row['status']!='PASS':print((x.stdout+x.stderr).decode(errors='replace')[-5000:],flush=True);break
 except BaseException:
  fatal=traceback.format_exc();(O/'FATAL.txt').write_text(fatal,encoding='utf-8');print(fatal,flush=True)
 after=source_snapshot(frozen);dump(O/'SOURCES_AFTER.json',after)
 after_build=snapshot(B);dump(O/'ARTIFACTS_AFTER.json',after_build)
 original_after=snapshot(Q/'build');dump(O/'ORIGINAL_Q_AFTER.json',original_after)
 source_changes=[n for n in sorted(set(frozen)|set(after)) if frozen.get(n)!=after.get(n)]
 okay=fatal is None and built and built['exit_code']==0 and len(results)==65 and all(x['status']=='PASS' for x in results) and not source_changes and original_after==expectedQ
 report=dict(schema='mkar.native-game-plugins.after-baseline.v1',status='PASS' if okay else 'FAIL_PRESERVED',targets=59,variants=65,variants_executed=len(results),variants_passed=sum(x['status']=='PASS' for x in results),results=results,build=built,reconfigure=regen,source_changes_during_build_and_run=source_changes,original_Q_unchanged=original_after==expectedQ,original_Q_file_count=len(expectedQ),source_manifest=pin(O/'SOURCES_BEFORE.json'),final_verifier=pin(verifier),prior_passed_plan=pin(OLD/'PLAN.json'),preceding_all31=pin(all_path),runner=pin(__file__),affinity_mask=15,max_jobs=3,game_runs=0,live_oracle_runs=0,ledger_delta=0,free_bytes=shutil.disk_usage(R).free,fresh_compilation_scope='Actual verbose Ninja recipes/build logs govern recompilation. Objects inherited from copiedQ,focused4 andall31; no full-clean claim.',scope='59inherited native targets/65exact variants only. No concurrent all31/legacyplants, verifier execution, gameplay/whole-game/native credit or physical EE claim.')
 dump(O/'RESULT.json',report);print('FULL_BASELINE59_65',report['status'],flush=True);raise SystemExit(0 if okay else 1)
if __name__=='__main__':main()
