from pathlib import Path
import ctypes,hashlib,json,os,re,shutil,subprocess,sys,time,traceback
sys.dont_write_bytecode=True
R=Path(r'D:\Codex\work\mkar-particle-scene-scalar-20261201');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp').resolve();B=R/'build';O=R/'particle-falsification02';assert O.resolve().is_relative_to(Path(r'D:\Codex').resolve());O.mkdir(exist_ok=False)
P=R/'falsification-prep01/PARTICLE_SOURCE_PLANT_PLAN02.json';REFERENCE=R/'input-source-review/reference01/REFERENCE_SCALAR_ROWS.tsv';V=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\gpu-content01')
CANONICAL_DRIVER=F/'tools/research/verify_native_ssf_animation.py';D=O/'STRICT_DRIVER.py';PROPOSED_DRIVER=R/'falsification-prep01/driver02/verify_native_ssf_animation.py';EXPECTED_DRIVER='54f70936949c05c9d6c493b97827361a9cc349cdf31aa17cbb2a61f363f83dee'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as stream:
  for q in iter(lambda:stream.read(4<<20),b''):h.update(q)
 return h.hexdigest()
def pin(p):p=Path(p).resolve();return {'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size}
def save(n,j):(O/n).write_bytes((json.dumps(j,indent=2)+'\n').encode())
def fresh(n,j):
 p=O/n
 with p.open('x',encoding='utf-8',newline='\n')as stream:stream.write(json.dumps(j,indent=2)+'\n')
def disk():assert shutil.disk_usage(R).free>=12*(1<<30),'D free space below12GiB'
def snapshot():
 result={}
 for prefix in ['runtime','tests','cmake','tools']:
  for p in (F/prefix).rglob('*'):
   if p.is_file()and p.suffix.lower() in {'.cpp','.hpp','.h','.inc','.cmake','.json','.txt','.py','.wgsl'}:result[p.relative_to(F).as_posix()]=sha(p)
 result['CMakeLists.txt']=sha(F/'CMakeLists.txt');return result
k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert k.SetProcessAffinityMask(k.GetCurrentProcess(),15)
for n in ['temp','cache','cwd']: (O/n).mkdir()
env={key:value for key,value in os.environ.items()if not key.startswith(('PS2_','MKA_','SDL_'))}
env.update(TEMP=str(O/'temp'),TMP=str(O/'temp'),TMPDIR=str(O/'temp'),XDG_CACHE_HOME=str(O/'cache'),CLANG_MODULE_CACHE_PATH=str(O/'cache'),MESA_SHADER_CACHE_DIR=str(O/'cache'),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy',GIT_OPTIONAL_LOCKS='0',OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='3')
commands=[];stage='initial';before={};locked={}
def phase(name):
 global stage
 stage=name;save('STATUS.json',{'stage':stage,'utc':time.time(),'commands':len(commands),'free_D_bytes':shutil.disk_usage(R).free});print('STAGE',name,flush=True)
def run(argv,name,timeout=1800,capture=False,cwd=None):
 disk();a=list(map(str,argv));out=O/(name+'.stdout.log');err=O/(name+'.stderr.log');start=time.monotonic()
 with out.open('xb')as so,err.open('xb')as se:
  try:p=subprocess.run(a,cwd=cwd or O,env=env,stdout=so,stderr=se,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW);code=p.returncode;timed_out=False
  except subprocess.TimeoutExpired:code=None;timed_out=True
 row={'argv':a,'cwd':str(cwd or O),'exit_code':code,'timed_out':timed_out,'seconds':time.monotonic()-start,'stdout':pin(out),'stderr':pin(err)};commands.append(row);save('COMMANDS.json',commands);print(name,'exit',code,flush=True)
 assert code==0 and not timed_out,(name,code)
 return out.read_text(errors='replace')if capture else row
def windows_argv(command):
 shell=ctypes.WinDLL('shell32',use_last_error=True);shell.CommandLineToArgvW.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_int)];shell.CommandLineToArgvW.restype=ctypes.POINTER(ctypes.c_wchar_p);n=ctypes.c_int();p=shell.CommandLineToArgvW(command,ctypes.byref(n));assert p
 try:return [p[i]for i in range(n.value)]
 finally:
  kernel=ctypes.WinDLL('kernel32');kernel.LocalFree.argtypes=[ctypes.c_void_p];kernel.LocalFree(p)
try:
 disk();assert sha(CANONICAL_DRIVER) in {'8e203cadd52507d50aff6444354b335ffe8d1ed2c51616ac27620ca3db78018d',EXPECTED_DRIVER},'canonical driver must be exact reviewed base or exact root-adopted proposal';assert sha(PROPOSED_DRIVER)==EXPECTED_DRIVER;shutil.copyfile(PROPOSED_DRIVER,D);assert sha(D)==EXPECTED_DRIVER;assert sha(P)=='0c1a13e8477e8062ba3a9e10119926f72ba3c495914e8d2bb91f0be7e0dc2dd8';plan=json.loads(P.read_bytes());assert len(plan['families'])==1 and len(plan['plants'])==13;assert all(sha(F/n)==h for n,h in plan['frozen_source_pins'].items());assert REFERENCE.resolve().is_relative_to(Path(r'D:\Codex').resolve()) and sha(REFERENCE)=='f4982ded6599800dbcd6324204531c3be4e240602f07063560d89248df1c20d0'
 fresh('PLAN_INPUT.json',{'plan':pin(P),'driver':pin(D),'base_canonical_driver':pin(CANONICAL_DRIVER),'reviewed_private_driver':pin(PROPOSED_DRIVER),'reference_vectors':pin(REFERENCE),'family_count':1,'plant_count':13,'max_jobs':3,'process_affinity_mask_decimal':15,'scope':'Complete selected210570 raw scalar publication in distinct native Session values and actual Main boundary. Scene writer gates and consumer/full-game admission remainOPEN; no oracle/ownership credit.'})
 phase('source_freeze_before_focused_build');before=snapshot();fresh('SOURCES_BEFORE.json',before)
 cache=(B/'CMakeCache.txt').read_text()
 def tool(name):return Path(re.search('^'+name+r':[^=]+=(.*)$',cache,re.M)[1]).resolve()
 compiler=tool('CMAKE_CXX_COMPILER');ninja=tool('CMAKE_MAKE_PROGRAM');cmake=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\cmake\cmake-4.4.5-windows-x86_64\bin\cmake.exe')
 env['PATH']=str(B)+os.pathsep+str(compiler.parent)+os.pathsep+env.get('PATH','')
 phase('focused_build_one_target');targets=[x['target']for x in plan['families'].values()]
 run([cmake,'--build',B,'--target',*targets,'--parallel','3'],'focused_build')
 after=snapshot();fresh('SOURCES_AFTER_BUILD.json',after);assert before==after,'source changed during focused build'
 phase('canonical_one_positive_client');positives=[]
 for name,family in plan['families'].items():
  exe=B/(family['target']+'.exe');initial=pin(exe);argv=[exe,*[x.format(original_volume=str(V),output=str(O/('positive_'+name+'_fixtures')),reference_vectors=str(REFERENCE))for x in family['argv']]]
  row=run(argv,'positive_'+name,300,cwd=O/'cwd');assert pin(exe)==initial,'positive executable changed'
  text=Path(row['stdout']['path']).read_text(errors='replace');assert family['ready_marker']in text and family['positive_assertion']in text,(name,'missing immutable readiness/positive output')
  positives.append({'family':name,'target':family['target'],'binary':initial,'run':row,'stdout_verbatim':text})
 fresh('POSITIVE_RESULT.json',{'status':'PASS_ONE_FOCUSED_PARTICLE_SCALAR_CLIENT','positive_count':len(positives),'clients':positives,'source_changes':[]})
 assert snapshot()==before,'source changed during focused positive execution';assert sha(REFERENCE)=='f4982ded6599800dbcd6324204531c3be4e240602f07063560d89248df1c20d0','reference TSV changed during focused build/positive'
 phase('collect_focused_source_artifact_sdk_receipt');sources=dict(before);artifacts={}
 def artifact(p):
  p=Path(p).resolve()
  if p.is_file():artifacts[str(p)]=sha(p)
 # Pin all present build products as a conservative superset; the driver still
 # independently checks the exact selected recipes/dependency and link closure.
 for p in B.rglob('*'):
  if p.is_file()and p.suffix.lower()in{'.a','.obj','.o','.exe','.dll','.hpp','.h','.cpp','.json'}:artifact(p)
 for p in [B/'CMakeCache.txt',B/'build.ninja',B/'compile_commands.json',ninja,cmake,D,CANONICAL_DRIVER,PROPOSED_DRIVER,REFERENCE]:artifact(p)
 for name in ['clang++.exe','clang.exe','clang-23.exe','lld.exe','ld.lld.exe','llvm-ar.exe','llvm-ranlib.exe']:artifact(compiler.parent/name)
 # The actual llvm-mingw SDK/import/startup archive superset remains private:
 # publish hashes, never toolchain binaries or original assets.
 sdk_roots=[compiler.parent.parent/'x86_64-w64-mingw32/lib',compiler.parent.parent/'lib/clang',compiler.parent]
 sdk_files=set()
 for root in sdk_roots:
  if root.is_dir():
   for p in root.rglob('*'):
    if p.is_file()and p.suffix.lower()in{'.a','.o','.dll'}:artifact(p);sdk_files.add(str(p.resolve()))
 deptext=run([ninja,'-C',B,'-t','deps'],'ninja_deps_all',capture=True);paths={(B/l.strip()).resolve()for l in deptext.splitlines()if l.startswith('    ')and l.strip()};missing=[]
 for p in sorted(paths):
  if not p.is_file():missing.append(str(p));continue
  if p.is_relative_to(F):sources[p.relative_to(F).as_posix()]=sha(p)
  else:artifact(p)
 compdb=json.loads(run([ninja,'-C',B,'-t','compdb'],'ninja_compdb',capture=True));fresh('COMPDB.json',compdb)
 selected_sources={str((F/x['fixture']).resolve())for x in plan['families'].values()}|{str((F/x['source']).resolve())for x in plan['plants']}
 recipes=[]
 for source in sorted(selected_sources):
  rows=[x for x in compdb if (B/x['file']).resolve()==Path(source)];assert len(rows)==1,('recipe',source,len(rows));row=rows[0];artifact(B/row['output']);recipes.append(row)
 fresh('SELECTED_COMPILE_RECIPES.json',recipes)
 linkrows=[]
 for name,family in plan['families'].items():
  target=family['target']+'.exe';t=run([ninja,'-C',B,'-t','commands',target],'link_recipe_'+name,capture=True);lines=[l for l in t.splitlines()if ' -o '+target+' 'in l];assert len(lines)==1,(name,'actual link command')
  line=lines[0];at=line.replace('\\','/').lower().index(str(compiler).replace('\\','/').lower());start=at-1 if at and line[at-1]=='"'else at;end=line.find(' && ',at);assert end>=0;argv=windows_argv(line[start:end]);assert Path(argv[0]).resolve()==compiler
  inputs=[]
  for arg in argv[1:]:
   if not arg.startswith('-')and Path(arg).suffix.lower()in{'.a','.obj','.o','.dll'}:p=(B/arg).resolve();assert p.is_file();artifact(p);inputs.append(pin(p))
  artifact(B/target);linkrows.append({'family':name,'argv':argv,'inputs':inputs})
 fresh('SELECTED_LINK_RECIPES.json',linkrows);assert (B/'SDL2.dll').is_file();artifact(B/'SDL2.dll')
 artifact(P);artifact(O/'POSITIVE_RESULT.json');artifact(O/'COMMANDS.json')
 # COMMANDS is still growing: exclude mutable controller bookkeeping from the
 # locked receipt, while preserving its final independent pin in results.
 artifacts.pop(str((O/'COMMANDS.json').resolve()),None)
 receipt={'schema':'mkar.native-ssf-animation.focused-build.v1','source_root':str(F),'build_dir':str(B),'exit_code':0,'source_changes':[],'source_pins':sources,'artifact_pins':artifacts,'measured_builds':[{'commands':pin(O/'focused_build.stdout.log'),'sources_before':pin(O/'SOURCES_BEFORE.json'),'sources_after':pin(O/'SOURCES_AFTER_BUILD.json'),'positives':pin(O/'POSITIVE_RESULT.json')}],'actual_ninja_dependency_files':len(paths),'present_dependency_files':len(paths)-len(missing),'missing_historical_dependency_files':missing,'selected_compile_recipe_count':len(recipes),'selected_link_recipes':pin(O/'SELECTED_LINK_RECIPES.json'),'compiler':str(compiler),'ninja':str(ninja),'sdk_superset_file_count':len(sdk_files),'limits':'Passing focused selected210570 scalar-publication client and current source/artifact/SDK/dependency hashes. Full baseline, physical EE/VU/raster/global FX/Main and whole-game acceptance remain OPEN.'}
 fresh('FOCUSED_BUILD_RECEIPT.json',receipt);locked={str((F/x).resolve()):h for x,h in sources.items()}|artifacts
 changes=[p for p,h in locked.items()if not Path(p).is_file()or sha(p)!=h];fresh('LOCKED_BEFORE_DRIVER.json',{'paths':len(locked),'changes':changes});assert not changes
 phase('strict_driver_preflight')
 base=[sys.executable,D,'--source-root',F,'--build-dir',B,'--build-receipt',O/'FOCUSED_BUILD_RECEIPT.json','--original-volume',V,'--reference-vectors',REFERENCE,'--plant-plan',P]
 run([*base,'--output',O/'preflight','--preflight-only'],'driver_preflight',600)
 phase('strict_private_one_positive_and13_runtime_plants')
 run([*base,'--output',O/'plants'],'driver_falsification',7200)
 phase('verify_all_locked_inputs_after_private_runs')
 changes=[p for p,h in locked.items()if not Path(p).is_file()or sha(p)!=h];after=snapshot();fresh('SOURCES_AFTER_ALL.json',after);fresh('LOCKED_AFTER_DRIVER.json',{'paths':len(locked),'changes':changes});assert before==after and not changes,'locked input changed during private falsification'
 result=json.loads((O/'plants/RESULT.json').read_bytes());assert result['status']=='PASS_NAMED_NATIVE_CAPABILITIES_ONLY'and result['positive_count']==1 and result['source_plant_count']==13 and not result['source_changes']
 fresh('RESULT.json',{'status':'PASS_FOCUSED_PARTICLE_SCALAR13_FALSIFICATION','focused_positive_count':len(positives),'private_positive_count':result['positive_count'],'source_plant_count':result['source_plant_count'],'driver_result':pin(O/'plants/RESULT.json'),'focused_receipt':pin(O/'FOCUSED_BUILD_RECEIPT.json'),'source_changes':[],'locked_input_count':len(locked),'locked_input_changes':[],'sources_before':pin(O/'SOURCES_BEFORE.json'),'sources_after':pin(O/'SOURCES_AFTER_ALL.json'),'commands':pin(O/'COMMANDS.json'),'fixture_mutations':0,'canonical_edits':0,'oracle_runs':0,'native_credit_added':0,'whole_game_acceptance':'OPEN','publish_exclusions':'Original assets, compiler/SDK binaries, objects/archives/executables/DLLs and private run clones remain private; publish authored plan/controllers and selected receipts/logs only.'})
 phase('complete');print('PASS_FOCUSED_PARTICLE_SCALAR13_FALSIFICATION',flush=True)
except BaseException as error:
 failure={'status':'FAIL_PRESERVED','stage':stage,'error':str(error),'traceback':traceback.format_exc(),'commands':commands,'canonical_edits':0,'oracle_runs':0}
 if before:
  after=snapshot();save('SOURCES_AFTER_FAILURE.json',after);failure['source_changes']=[x for x in set(before)|set(after)if before.get(x)!=after.get(x)]
 if locked:failure['locked_input_changes']=[p for p,h in locked.items()if not Path(p).is_file()or sha(p)!=h]
 fresh('FAILURE.json',failure);print('FAIL_PRESERVED',stage,error,flush=True);raise
