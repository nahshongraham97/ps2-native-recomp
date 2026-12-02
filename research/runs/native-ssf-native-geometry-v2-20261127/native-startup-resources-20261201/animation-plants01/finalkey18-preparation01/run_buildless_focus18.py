"""Root-authorized buildless four-client measurement with before/after locks."""
from pathlib import Path
import ctypes,hashlib,json,os,re,shutil,subprocess,sys,time,traceback
HERE=Path(__file__).parent;F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp');B=Path(r'D:\Codex\work\mkar-pivot-20261201\build')
O=HERE.parent/'focus18-01';PLAN=HERE/'SOURCE_PLANT_PLAN18_PREPARED.json';PARENT=HERE.parent.parent/'full-suite-services04/RESULT.json';VOLUME=F/'research/runs/parallel-renderer-engine-init-20261122'
assert not O.exists()and shutil.disk_usage(O.anchor).free>=12*(1<<30);O.mkdir();(O/'temp').mkdir();(O/'cache').mkdir()
K=ctypes.windll.kernel32;K.GetCurrentProcess.restype=ctypes.c_void_p;K.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert K.SetProcessAffinityMask(K.GetCurrentProcess(),15)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p))
def save(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
def sources():
 names={p.relative_to(F).as_posix()for directory in('runtime','tests','cmake','recomp','tools')for p in(F/directory).rglob('*')if p.is_file()and p.suffix.lower()in('.cpp','.hpp','.h','.c','.inc','.cmake','.py')};names.add('CMakeLists.txt');return{n:sha(F/n)for n in sorted(names)}
def artifacts():return{p.relative_to(B).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p))for p in B.rglob('*')if p.is_file()}
cache=(B/'CMakeCache.txt').read_text()
def tool(n):return Path(re.search('^'+n+r':[^=]+=(.*)$',cache,re.M)[1])
compiler=tool('CMAKE_CXX_COMPILER');ninja=tool('CMAKE_MAKE_PROGRAM');env={k:v for k,v in os.environ.items()if not k.startswith(('PS2_','MKA_','SDL_'))};env.pop('MK_LMSTUDIO_API_TOKEN',None)
env.update(TEMP=str(O/'temp'),TMP=str(O/'temp'),TMPDIR=str(O/'temp'),XDG_CACHE_HOME=str(O/'cache'),CLANG_MODULE_CACHE_PATH=str(O/'cache'),PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0');env['PATH']=str(B)+os.pathsep+str(compiler.parent)+os.pathsep+env.get('PATH','')
clients=[('test_native_retail_world_object_services','NATIVE_WORLD_OBJECT_SERVICES_READY','PASS_NATIVE_WORLD_OBJECT_SERVICES'),('test_native_retail_animation_types','NATIVE_ANIMATION_TYPES_READY','PASS_NATIVE_ANIMATION_TYPES'),('test_native_retail_hanim','NATIVE_HANIM_READY','PASS_NATIVE_HANIM'),('test_native_retail_skin_plugins','NATIVE_SKIN_PLUGIN_RESOURCES_READY','PASS_NATIVE_SKIN_PLUGIN_RESOURCES')]
results=[];commands=[];fatal=None;source_before=sources();artifact_before=artifacts();save('SOURCE_FILES.json',source_before);save('ARTIFACTS_BEFORE.json',artifact_before)
save('PRE_EXECUTION_INPUTS.json',dict(status='READ_ONLY_SNAPSHOT_BEFORE_CLIENTS_NOT_EXECUTED',source_manifest=pin(O/'SOURCE_FILES.json'),artifact_manifest=pin(O/'ARTIFACTS_BEFORE.json'),parent_full_suite=pin(PARENT),plan=pin(PLAN)))
def run(name,args,timeout=300):
 out=O/(name+'.stdout.log');err=O/(name+'.stderr.log');started=time.monotonic()
 with out.open('xb')as stdout,err.open('xb')as stderr:r=subprocess.run(list(map(str,args)),cwd=F,env=env,stdout=stdout,stderr=stderr,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
 row=dict(argv=list(map(str,args)),cwd=str(F),exit_code=r.returncode,seconds=time.monotonic()-started,stdout=pin(out),stderr=pin(err));commands.append(row);return row
try:
 parent=json.loads(PARENT.read_text());assert parent['schema']=='mkar.stageb.full-suite.v1'and parent['status']=='PASS'and parent['source_changed']==[]and parent['input_changed']==[]
 parent_sources_path=Path(parent['source_after']['path']);assert sha(parent_sources_path)==parent['source_after']['sha256'];parent_sources=json.loads(parent_sources_path.read_text())
 for rel,digest in source_before.items():
  if rel in parent_sources:assert parent_sources[rel]==digest,('Source differs from actual full-suite build epoch',rel)
 binary_lists=[v for v in parent.values()if isinstance(v,list)and v and isinstance(v[0],dict)and'binary'in v[0]];assert len(binary_lists)==1
 for name,_,_ in clients:
  rows=[r for r in binary_lists[0]if Path(r['binary']['path']).name==name+'.exe'];assert rows
  assert all(r['binary']['sha256']==sha(B/(name+'.exe'))for r in rows),'Full-suite binary provenance mismatch'
 closure_before=run('CLOSURE_BEFORE',[sys.executable,'-B',HERE/'capture_final_closure17.py',O/'closure-before',F,B,PLAN,O/'PRE_EXECUTION_INPUTS.json']);assert closure_before['exit_code']==0
 for name,ready,passed in clients:
  row=run(name,[B/(name+'.exe'),VOLUME],90);body=Path(row['stdout']['path']).read_text(errors='replace');okay=row['exit_code']==0 and ready in body and passed in body
  row.update(target=name,status='PASS'if okay else'FAIL',binary=pin(B/(name+'.exe')),ready_marker=ready,pass_marker=passed);results.append(row);save(name+'.RESULT.json',row);assert okay,'First client failure preserved'
 closure_after=run('CLOSURE_AFTER',[sys.executable,'-B',HERE/'capture_final_closure17.py',O/'closure-after',F,B,PLAN,O/'PRE_EXECUTION_INPUTS.json']);assert closure_after['exit_code']==0
except BaseException:fatal=traceback.format_exc();(O/'ERROR.txt').write_text(fatal)
source_after=sources();artifact_after=artifacts();save('SOURCE_FILES_AFTER.json',source_after);save('ARTIFACTS_AFTER.json',artifact_after)
source_changes=[n for n in sorted(set(source_before)|set(source_after))if source_before.get(n)!=source_after.get(n)];artifact_changes=[n for n in sorted(set(artifact_before)|set(artifact_after))if artifact_before.get(n)!=artifact_after.get(n)]
before_lock=O/'closure-before/LOCKED.json';after_lock=O/'closure-after/LOCKED.json';sdk_changes=None
if before_lock.is_file()and after_lock.is_file():
 x=json.loads(before_lock.read_text());y=json.loads(after_lock.read_text());sdk_changes=[n for n in sorted(set(x)|set(y))if x.get(n)!=y.get(n)]
okay=fatal is None and len(results)==4 and all(r['status']=='PASS'for r in results)and not source_changes and not artifact_changes and sdk_changes==[]
save('RESULT.json',dict(schema='mkar.animation-services.buildless-focus.v2',status='PASS'if okay else'FAIL_PRESERVED',build_performed=False,build=dict(status='NOT_RUN_BUILDLESS_REPLAY',exit_code=None),build_targets=4,targets_executed=len(results),targets_passed=sum(r['status']=='PASS'for r in results),results=results,commands=commands,parent_full_suite=pin(PARENT),source_changes=source_changes,artifact_changes=artifact_changes,sdk_dependency_changes=sdk_changes,source_manifest=pin(O/'SOURCE_FILES.json'),artifact_before_manifest=pin(O/'ARTIFACTS_BEFORE.json'),artifact_manifest=pin(O/'ARTIFACTS_AFTER.json'),dependency_manifest=pin(before_lock)if before_lock.is_file()else None,dependency_after_manifest=pin(after_lock)if after_lock.is_file()else None,authored_plan=pin(PLAN),compiler=pin(compiler),ninja=pin(ninja),actual_native_generation_events=[],native_compiles=0,new_credit=0,fatal=fatal))
print('BUILDLESS_FOCUSED17',okay,flush=True);raise SystemExit(0 if okay else 1)
