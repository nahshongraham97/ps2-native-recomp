# Prepared only. Execute only after the root's explicit baseline-start signal.
from pathlib import Path
import ctypes,hashlib,json,os,shutil,subprocess,time,traceback

R=Path(__file__).resolve().parent
S=Path(r'D:\Codex\work\mkar-native-reset-resources-20261201')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
B=S/'build';OLD=S/'baseline-after03';O=R/'baseline-before01'
PREP=R/'model-review/baseline-preparation01'
RESERVE=12*(1<<30)

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as stream:
  for block in iter(lambda:stream.read(1<<20),b''):h.update(block)
 return h.hexdigest()

def pin(path):p=Path(path);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def dump(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')
def source_snapshot(expected):
 names=set(expected)
 for directory in ('runtime','tests','tools','cmake'):
  names.update(p.relative_to(F).as_posix() for p in (F/directory).rglob('*')
               if p.is_file() and p.suffix in ('.cpp','.hpp','.h','.c','.inc','.py','.cmake'))
 return {name:sha(F/name) if (F/name).is_file() else None for name in sorted(names)}
def build_snapshot():return {p.relative_to(B).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(B.rglob('*')) if p.is_file()}
def reserve():assert shutil.disk_usage(R).free>=RESERVE,'12 GiB artifact reserve guard'

def short_path(path):
 buffer=ctypes.create_unicode_buffer(32768)
 assert ctypes.windll.kernel32.GetShortPathNameW(str(path),buffer,len(buffer)),str(path)
 return buffer.value

def output_relative(value):
 # Prefix boundaries prevent matching a sibling such as baseline-after030.
 for prefix in (str(OLD),short_path(OLD)):
  if value.lower()==prefix.lower():return Path('.')
  if value.lower().startswith(prefix.lower()+os.sep):return Path(value[len(prefix)+1:])
 return None

def mapped(value):
 rel=output_relative(value)
 return str(O/rel) if rel is not None else value

def validate_authority():
 old=json.loads((OLD/'RESULT.json').read_bytes())
 assert old['status']=='PASS' and old['targets']==59 and old['variants']==65 and old['variants_passed']==65
 assert len(old['results'])==65 and len({r['argv'][0] for r in old['results']})==59
 assert all(r['status']=='PASS' and r['exit_code']==r['expected_exit'] for r in old['results'])
 for row in old['results']:
  assert Path(row['argv'][0]).resolve().parent==B.resolve(),row['argv'][0]
  assert sha(row['argv'][0])==row['binary']['sha256'] and Path(row['argv'][0]).stat().st_size==row['binary']['bytes'],row['name']
 return old

def main():
 reserve();assert not O.exists(),'Preserve prior attempt; exclusive baseline output already exists'
 preparation=json.loads((PREP/'PREPARATION01.json').read_bytes())
 assert sha(__file__)==preparation['runner']['sha256'],'Prepared runner changed'
 for key in ('authority','source_snapshot','retained_build_snapshot'):
  record=preparation[key];assert sha(record['path'])==record['sha256'],key
 old=validate_authority()
 expected=json.loads((PREP/'SOURCE_PINNED01.json').read_bytes())
 retained=json.loads((PREP/'RETAINED_BUILD_PINNED01.json').read_bytes())
 assert source_snapshot(expected)==expected,'Source changed after prepared source freeze'
 assert build_snapshot()==retained,'Retained build changed after preparation; never rebuild it here'
 kernel=ctypes.windll.kernel32;kernel.GetCurrentProcess.restype=ctypes.c_void_p
 kernel.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t)
 assert kernel.SetProcessAffinityMask(kernel.GetCurrentProcess(),15)
 O.mkdir();temp=O/'temp';temp.mkdir()
 dump(O/'SOURCES_BEFORE.json',expected);dump(O/'RETAINED_BUILD_BEFORE.json',retained)
 env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','MKA_','SDL_'))}
 env.update(TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),XDG_CACHE_HOME=str(temp),CLANG_MODULE_CACHE_PATH=str(temp),MESA_SHADER_CACHE_DIR=str(temp),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy',GIT_OPTIONAL_LOCKS='0',OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='3')
 compiler=F.parents[3]/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
 env['PATH']=str(compiler.parent)+os.pathsep+str(B)+os.pathsep+str(F/'third_party/sdl2/bin')+os.pathsep+env['PATH']
 copied=[];plan=[]
 for row in old['results']:
  argv=[row['argv'][0],*[mapped(a) for a in row['argv'][1:]]];cwd=mapped(row['cwd'])
  for source,dest in zip(row['argv'][1:],argv[1:]):
   if source==dest:continue
   src,dst=Path(source),Path(dest);assert dst.resolve().is_relative_to(O.resolve())
   dst.parent.mkdir(parents=True,exist_ok=True)
   if src.suffix.lower()=='.tsv':
    assert src.is_file() and src.stat().st_size<=4*(1<<20),'Only bounded required TSV inputs may be copied'
    if not dst.exists():shutil.copyfile(src,dst)
    assert sha(src)==sha(dst);copied.append(dict(source=pin(src),destination=pin(dst)))
   elif dst.name=='empty':dst.mkdir(exist_ok=True)
  if output_relative(row['cwd']) is not None:Path(cwd).mkdir(parents=True,exist_ok=True)
  assert Path(cwd).is_dir()
  assert Path(cwd).resolve()==F.resolve() or Path(cwd).resolve().is_relative_to(O.resolve())
  plan.append(dict(name=row['name'],argv=argv,cwd=cwd,expected_exit=row['expected_exit'],original_argv=row['argv'],original_cwd=row['cwd'],binary=row['binary']))
 dump(O/'PLAN.json',dict(schema='mkar.read-only-retained-baseline.plan.v1',authority=pin(OLD/'RESULT.json'),targets=59,variants=65,invocations=plan,copied_required_tsv=copied,compiler=pin(compiler),affinity_mask=15,max_parallel_processes=1,builds=0,live_oracle_runs=0,scope='Exact retained59target65variant regression; static saved-state corpus component tests are inherited input reads, not a live oracle run.'))
 results=[];fatal=None
 try:
  for item in plan:
   reserve();assert sha(item['argv'][0])==item['binary']['sha256']
   started=time.monotonic();timed_out=False
   try:
    run=subprocess.run(item['argv'],cwd=item['cwd'],env=env,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW)
    code,out,err=run.returncode,run.stdout,run.stderr
   except subprocess.TimeoutExpired as failure:
    code,out,err=None,failure.stdout or b'',failure.stderr or b'';timed_out=True
   name=item['name'];(O/(name+'.stdout.log')).write_bytes(out);(O/(name+'.stderr.log')).write_bytes(err)
   okay=not timed_out and code==item['expected_exit']
   record=dict(name=name,argv=item['argv'],cwd=item['cwd'],expected_exit=item['expected_exit'],exit_code=code,timed_out=timed_out,status='PASS' if okay else 'TIMEOUT' if timed_out else 'FAIL',seconds=time.monotonic()-started,binary=pin(item['argv'][0]),stdout=pin(O/(name+'.stdout.log')),stderr=pin(O/(name+'.stderr.log')))
   results.append(record);dump(O/(name+'.json'),record);dump(O/'PROGRESS.json',results)
   print(name,record['status'],code,flush=True)
 except BaseException:
  fatal=traceback.format_exc();(O/'FATAL.txt').write_text(fatal,encoding='utf-8');print(fatal,flush=True)
 after_source=source_snapshot(expected);after_build=build_snapshot()
 dump(O/'SOURCES_AFTER.json',after_source);dump(O/'RETAINED_BUILD_AFTER.json',after_build)
 source_changes=[n for n in set(expected)|set(after_source) if expected.get(n)!=after_source.get(n)]
 build_changes=[n for n in set(retained)|set(after_build) if retained.get(n)!=after_build.get(n)]
 okay=fatal is None and len(results)==65 and all(r['status']=='PASS' for r in results) and not source_changes and not build_changes
 report=dict(schema='mkar.read-only-retained-baseline.result.v1',status='PASS' if okay else 'FAIL_PRESERVED',targets=59,variants=65,variants_passed=sum(r['status']=='PASS' for r in results),results=results,retained_build_unchanged=not build_changes,retained_build_changes=build_changes,source_changes=source_changes,authority=pin(OLD/'RESULT.json'),inherited_build_receipt=pin(OLD/'BUILD.json'),runner=pin(__file__),builds=0,live_oracle_runs=0,game_runs=0,ledger_delta=0,affinity_mask=15,max_parallel_processes=1,free_bytes=shutil.disk_usage(R).free,scope='Before-change retained compiled native component baseline only. No rebuild, gameplay/admission/credit, model inference or private original-input copies; only bounded required TSV copied. Historical source proof and original input locations remain unchanged.')
 dump(O/'RESULT.json',report);print('PASS_READONLY_BASELINE59_65' if okay else 'FAIL_RETAINED_BASELINE_PRESERVED',flush=True)
 raise SystemExit(0 if okay else 1)

if __name__=='__main__':main()
