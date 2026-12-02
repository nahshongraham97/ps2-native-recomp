"""Fresh D-only baseline/client replay; source assertions inherited, all evidence retained."""
import ctypes,hashlib,json,os,re,shutil,subprocess,sys,time,traceback
from pathlib import Path
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
B=Path(r'D:\Codex\work\mkar-pivot-20261201\build');R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');OUT=R/'full-suite-services04'
Q=Path(r'D:\Codex\work\mkar-native-world-plugins-20261201/registry-publication01')
N=Path(r'C:\Users\nahsh\MKPORT~1\ARMAGE~1\DEPEND~1\ninja\ninja.exe');C=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin'
E=P/'research/inputs/SLUS_214.10';V=Path(r'D:\Codex\work\mkar-retail-scene-reset-20261130/fog-reference01/cases.private.tsv')
assert not OUT.exists(),'Preserve existing output; fresh attempt required'
assert shutil.disk_usage(OUT.anchor).free>=12*(1<<30)
OUT.mkdir();(OUT/'temp').mkdir();(OUT/'logs').mkdir()
K=ctypes.windll.kernel32;K.GetCurrentProcess.restype=ctypes.c_void_p;K.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t)
assert K.SetProcessAffinityMask(K.GetCurrentProcess(),15)
env={k:v for k,v in os.environ.items()if not k.startswith(('PS2_','MKA_','SDL_'))}
env.update(TEMP=str(OUT/'temp'),TMP=str(OUT/'temp'),TMPDIR=str(OUT/'temp'),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy',XDG_CACHE_HOME=str(OUT/'temp'),CLANG_MODULE_CACHE_PATH=str(OUT/'temp'))
env['PATH']=str(C)+os.pathsep+str(B)+os.pathsep+str(F/'third_party/sdl2/bin')+os.pathsep+env.get('PATH','')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):
 p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def snapshot():
 rows={str(p.relative_to(F)).replace('\\','/'):sha(p)for d in('runtime','tests','cmake','recomp','tools/research')for p in(F/d).rglob('*')if p.is_file()and p.suffix in('.hpp','.cpp','.h','.c','.cmake','.py')}
 for rel in('CMakeLists.txt','research/ledger/functions.csv'):rows[rel]=sha(F/rel)
 return rows
def active():
 names=set(re.findall(r'(native-typed-v2-[0-9a-f]{64})/native_typed_retail_v2\.cpp\b',(B/'build.ninja').read_text()));assert len(names)==1,names
 return B/next(iter(names))
def generated():return {n:pin(active()/n)for n in('native_typed_retail_v2.cpp','native_typed_retail_v2.hpp','e2_dispatch.inc')}
base_path=Q/'baseline-after01/RESULT.json';clients_path=Q/'all-02/RESULT.json'
base=json.loads(base_path.read_text());clients=json.loads(clients_path.read_text())
assert len(base['results'])==65 and len(clients['client_results'])==31
input_pins={str(E):pin(E),str(V):pin(V)}
assert sha(V)=='0e22cf5056153d03d06167fcede982ae829cd1191d5fcf968c80b8261c5f36bc'
def remap(argv,index):
 out=[str(B/Path(argv[0]).name)]
 for arg in argv[1:]:
  arg=str(arg);p=Path(arg)
  if('mkar-'in arg or'registry-publication01'in arg or'baseline'in arg or'all-02'in arg or'D:\\Codex'in arg)and not arg.endswith('.tsv'):
   dst=OUT/f'arg_{index}_{p.name}'
   if p.name=='empty':dst.mkdir(parents=True,exist_ok=True)
   else:dst.parent.mkdir(parents=True,exist_ok=True)
   out.append(str(dst))
  elif arg.endswith('.tsv')and p.is_file():
   input_pins[str(p)]=pin(p);dst=OUT/f'tsv_{index}_{p.name}';shutil.copyfile(p,dst);assert sha(dst)==input_pins[str(p)]['sha256'];out.append(str(dst))
  else:out.append(arg)
 return out
cases=[]
for i,row in enumerate(base['results']):
 cwd=OUT/f'cwd_{i}';cwd.mkdir()
 cases.append(dict(family='baseline',name=row['name'],argv=remap(row['argv'],f'b_{i}'),cwd=str(cwd if Path(row['cwd']).name!=F.name else F),expected_exit=row['expected_exit']))
for i,row in enumerate(clients['client_results']):cases.append(dict(family='clients31',name=row['target'],argv=remap(row['argv'],f'c_{i}'),cwd=str(F),expected_exit=0))
extra=[('test_native_typed_v2',[str(E),sha(E)]),('test_native_typed_v2_e2',[str(E)]),('test_native_typed_v2_retail',[]),('test_native_typed_codegen',[str(E),str(OUT/'typed-codegen-output')]),('test_native_typed_retail',[]),('test_native_retail_scene_fog_reset',[str(P/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon'),str(V)]),('test_native_retail_game_records_main',[str(P/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon')])]
for name in ('test_native_retail_world_object_services','test_native_retail_animation_types','test_native_retail_hanim','test_native_retail_skin_plugins'):
 extra.append((name,[str(F/'research/runs/parallel-renderer-engine-init-20261122')]))
for name,args in extra:cases.append(dict(family='additional',name=name,argv=[str(B/(name+'.exe')),*args],cwd=str(F),expected_exit=0))
targets=sorted({Path(row['argv'][0]).stem for row in cases})
result=dict(schema='mkar.stageb.full-suite.v1',status='RUNNING',incremental_retained_build=True,build_dir=str(B),target_count=len(targets),targets=targets,planned_cases=len(cases),baseline_denominator=65,clients_denominator=31,additional_denominator=len(extra),results=[],source_plan_receipts=[pin(base_path),pin(clients_path)],input_files=input_pins,controller=pin(__file__))
before=snapshot();(OUT/'SOURCE_BEFORE.json').write_text(json.dumps(before,indent=2)+'\n')
before_gen=generated();result['generated_before']=before_gen
(OUT/'PLAN.json').write_text(json.dumps(dict(targets=targets,cases=cases,input_files=input_pins),indent=2)+'\n')
def save():
 after=snapshot();(OUT/'SOURCE_AFTER.json').write_text(json.dumps(after,indent=2)+'\n')
 result['source_changed']=[k for k in sorted(set(before)|set(after))if before.get(k)!=after.get(k)]
 result['input_changed']=[p for p,row in input_pins.items()if sha(p)!=row['sha256']]
 result['source_before']=pin(OUT/'SOURCE_BEFORE.json');result['source_after']=pin(OUT/'SOURCE_AFTER.json')
 result['passed_by_family']={f:sum(r['family']==f and r['status']=='PASS'for r in result['results'])for f in('baseline','clients31','additional')}
 result['executed']=len(result['results']);result['not_run']=len(cases)-len(result['results'])
 (OUT/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
def run(name,argv,cwd,timeout):
 start=time.monotonic();out=OUT/'logs'/(name+'.stdout.log');err=OUT/'logs'/(name+'.stderr.log');timed_out=False;rc=None
 with out.open('w')as stdout,err.open('w')as stderr:
  try:rc=subprocess.run(argv,cwd=cwd,env=env,stdout=stdout,stderr=stderr,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW).returncode
  except subprocess.TimeoutExpired:timed_out=True
 return dict(argv=argv,cwd=str(cwd),exit_code=rc,timed_out=timed_out,seconds=time.monotonic()-start,stdout=pin(out),stderr=pin(err))
try:
 result['build']=run('BUILD',[str(N),'-C',str(B),'-j3','-v',*[t+'.exe'for t in targets]],F,1200)
 assert result['build']['exit_code']==0 and not result['build']['timed_out'],'Native build failed; retained BUILD logs'
 print(f'BUILD_ALL_{len(targets)}_TARGETS=PASS',flush=True)
 after_gen=generated();result['generated_after']=after_gen
 result['generated_bytes_identical']={n:before_gen[n]['sha256']==after_gen[n]['sha256']for n in before_gen}
 assert all(result['generated_bytes_identical'].values()),'Generated bytes changed; review before clients'
 for i,row in enumerate(cases):
  actual=run(f'{i:03d}_{row["name"]}',row['argv'],row['cwd'],180)
  actual.update(family=row['family'],name=row['name'],expected_exit=row['expected_exit'],binary=pin(row['argv'][0]))
  actual['status']='PASS'if actual['exit_code']==row['expected_exit']and not actual['timed_out']else'FAIL'
  result['results'].append(actual);save();print(f'{i+1}/{len(cases)} {row["family"]} {row["name"]} {actual["status"]}',flush=True)
  assert actual['status']=='PASS','Client failure retained; later clients not executed'
 result['status']='PASS';save();assert not result['source_changed']and not result['input_changed'],'Source/input drift'
except BaseException:
 result['status']='FAIL_PRESERVED';result['failure']=traceback.format_exc();save();raise
print(json.dumps(dict(status=result['status'],targets=len(targets),passed=result['passed_by_family'],result=str(OUT/'RESULT.json'))),flush=True)
