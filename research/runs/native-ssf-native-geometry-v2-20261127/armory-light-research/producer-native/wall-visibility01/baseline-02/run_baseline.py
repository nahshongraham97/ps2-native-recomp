# Prepared only. Await the coordinator's final source-freeze signal before execution.
from pathlib import Path
import ctypes,hashlib,json,os,re,shutil,subprocess,time,sys
O=Path(__file__).resolve().parent;F=Path('C:\\Users\\nahsh\\mk port\\Armageddon-backup\\armageddon-reimplementation\\external\\forks\\ps2-native-recomp');P=F.parents[2];B=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\wall-visibility01\build')
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1<<20),b''):h.update(block)
    return h.hexdigest()
def pin(path):return dict(path=str(path),sha256=sha(path),bytes=Path(path).stat().st_size)
def dump(name,value):(O/name).write_text(json.dumps(value,indent=2)+'\n',newline='\n')
def git(*args):return subprocess.check_output(['git','-C',str(F),*args],text=True).strip()
ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
ctypes.windll.kernel32.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t)
assert ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(),15)
assert not (O/'PLAN.json').exists(),'preserve previous attempt'
assert shutil.disk_usage(O).free>=12*(1<<30)
cache=(B/'CMakeCache.txt').read_text()
def cached(key):return re.search(r'^'+key+r':[^=]+=(.*)$',cache,re.M)[1]
ninja=Path(cached('CMAKE_MAKE_PROGRAM'));compiler=Path(cached('CMAKE_CXX_COMPILER'))
env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','MKA_','SDL_'))}
(O/'temp').mkdir(exist_ok=True)
env.update(TEMP=str(O/'temp'),TMP=str(O/'temp'),TMPDIR=str(O/'temp'),XDG_CACHE_HOME=str(O/'temp'),CLANG_MODULE_CACHE_PATH=str(O/'temp'),MESA_SHADER_CACHE_DIR=str(O/'temp'),SDL_AUDIODRIVER='dummy',PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0',OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='4')
env['PATH']=str(compiler.parent)+os.pathsep+str(B)+os.pathsep+env['PATH']
baseline=json.loads((F/'build/oracle-telemetry/compiler-feasibility-01/refinement-15/native-baseline/PLAN.json').read_text())
targets=sorted({Path(row['argv'][0]).stem for row in baseline['invocations']})
assert len(targets)==59 and len(baseline['invocations'])==65
(O/'cwd').mkdir(exist_ok=True)
short=ctypes.create_unicode_buffer(32768);assert ctypes.windll.kernel32.GetShortPathNameW(str(O),short,len(short));S=Path(short.value)
oldshort=str(Path(baseline['invocations'][0]['cwd']).parent)
oldlong=str(F/'build/oracle-telemetry/compiler-feasibility-01/refinement-15/native-baseline')
def remap(arg):
    for prefix in (oldshort,oldlong):
        if arg.lower().startswith(prefix.lower()):
            target=S/arg[len(prefix):].lstrip('\\/')
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.suffix=='.tsv':shutil.copyfile(arg,target)
            elif target.name=='empty':target.mkdir(exist_ok=True)
            return str(target)
    return arg
invocations=[dict(name=row['name'],argv=[str(B/Path(row['argv'][0]).name),*[remap(arg) for arg in row['argv'][1:]]],cwd=remap(row['cwd']),expected_exit=row['expected_exit']) for row in baseline['invocations']]
sources=json.loads((F/'b/phase7-capture-run/track_b_baseline01/SOURCE_JOIN.json').read_text())['unchanged']
source_paths=set(sources)
source_paths.update(git('ls-files','tools','cmake','CMakeLists.txt').splitlines())
source_paths.update(path.relative_to(F).as_posix() for directory in ('runtime','tests','tools','cmake')
                    for path in (F/directory).rglob('*')
                    if path.is_file() and path.suffix in ('.cpp','.hpp','.h','.c','.inc','.py','.cmake'))
def source_snapshot():return {rel:sha(F/rel) for rel in sorted(source_paths) if (F/rel).is_file()}
def generated_snapshot():
    roots=[B/'generated',F/'build/generated-aot/phase4-all',F/'build/generated-aot/vu1',B/'native-retail-startup-a7041584fde09bf753e3417736f39876f30bd9de6aa1d61c6651f2382c9092e0',B/'native-typed-retail-0ecedd02076d69600b5d7a21210ea6ebfa9eebab69559492e88942ce9b37cb77']
    return {str(path):sha(path) for root in roots if root.exists() for path in sorted(root.rglob('*')) if path.is_file() and path.suffix in ('.hpp','.h','.cpp','.json')}
def protected():
    base=F/'build/r192-hooks';files={p for p in (base/'game').rglob('*') if p.is_file() and 'logs' not in p.relative_to(base/'game').parts}
    files.update(p for p in (base/'out').glob('*') if p.is_file() and (p.suffix in ('.exe','.dll','.bat','.ini') or p.name=='.source-sha256'))
    files.update(p for p in (P/'launchers').glob('*') if p.is_file() and p.suffix in ('.bat','.json'))
    return dict(files={str(p):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(files)},frozen_branch=git('rev-parse','refs/heads/r192-aot-closure-proof'))
manifest=P/'launchers/oracle_original_manifest.json'
manifest_rows=json.loads(manifest.read_text());state_root=P.parent.parent/'milestone_work_verified_playable_20261110'
input_pins=[]
for rel,value in manifest_rows.items():
    if '/disc/states/' not in rel:continue
    path=state_root/rel
    assert path.stat().st_size==value['size'] and sha(path)==value['sha256']
    input_pins.append(pin(path))
dump('SNAPSHOT_INPUT_JOIN.json',dict(status='PASS_ORIGINAL_MANIFEST_JOIN',manifest=pin(manifest),files=input_pins))
before_source=source_snapshot();dump('SOURCES_BEFORE.json',before_source)
before_generated=generated_snapshot();dump('GENERATED_BEFORE.json',before_generated)
before_protected=protected();dump('PROTECTED_BEFORE.json',before_protected)
old=[]
for target in targets:
    executable=B/(target+'.exe')
    if executable.is_file():
        old.append(pin(executable));shutil.copyfile(executable,O/('before-'+executable.name))
    else:
        old.append(dict(path=str(executable),missing_before=True,reason='Prior failed actual linker removed output; all59target build still mandatory'))
build_argv=[str(ninja),'-C',str(B),'-j4','-k0','-v',*[target+'.exe' for target in targets]]
recipe_argv=[str(ninja),'-C',str(B),'-t','commands',*[target+'.exe' for target in targets]]
recipes=subprocess.run(recipe_argv,capture_output=True,env=env,cwd=F,creationflags=subprocess.CREATE_NO_WINDOW)
(O/'ninja-recipes.stdout.log').write_bytes(recipes.stdout);(O/'ninja-recipes.stderr.log').write_bytes(recipes.stderr)
assert recipes.returncode==0
plan=dict(compiler=pin(compiler),ninja=pin(ninja),cache=pin(B/'CMakeCache.txt'),build_ninja=pin(B/'build.ninja'),build_argv=build_argv,recipe_argv=recipe_argv,invocations=invocations,before_binaries=old,source_join=pin(O/'SOURCES_BEFORE.json'),generated=pin(O/'GENERATED_BEFORE.json'),protected=pin(O/'PROTECTED_BEFORE.json'),affinity_mask=15,max_jobs=4,head=git('rev-parse','HEAD'),branch=git('branch','--show-current'),runner=pin(__file__),scope='All59existing native component targets/65variants; actualNinja graph rebuilds affected dependencies. Native component regression only, no oracle/game.')
dump('PLAN.json',plan);print('BUILD_START',json.dumps(build_argv),flush=True)
started=time.monotonic()
build=subprocess.run(build_argv,cwd=F,env=env,capture_output=True,timeout=1200,creationflags=subprocess.CREATE_NO_WINDOW)
(O/'build.stdout.log').write_bytes(build.stdout);(O/'build.stderr.log').write_bytes(build.stderr)
build_receipt=dict(argv=build_argv,exit_code=build.returncode,seconds=time.monotonic()-started,stdout=pin(O/'build.stdout.log'),stderr=pin(O/'build.stderr.log'))
dump('BUILD.json',build_receipt);print('BUILD_EXIT',build.returncode,flush=True)
if build.returncode:print((build.stdout+build.stderr).decode(errors='replace')[-7000:],flush=True)
results=[]
if build.returncode==0:
    for item in invocations:
        assert shutil.disk_usage(O).free>=12*(1<<30)
        started=time.monotonic();run=subprocess.run(item['argv'],cwd=item['cwd'],env=env,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW)
        name=item['name'];(O/(name+'.stdout.log')).write_bytes(run.stdout);(O/(name+'.stderr.log')).write_bytes(run.stderr)
        row=dict(item,exit_code=run.returncode,seconds=time.monotonic()-started,binary=pin(item['argv'][0]),stdout=pin(O/(name+'.stdout.log')),stderr=pin(O/(name+'.stderr.log')),status='PASS' if run.returncode==item['expected_exit'] else 'FAIL')
        results.append(row);dump(name+'.json',row);print(name,row['status'],run.returncode,flush=True)
        if run.returncode!=item['expected_exit']:print((run.stdout+run.stderr).decode(errors='replace')[-4000:],flush=True)
after_source=source_snapshot();dump('SOURCES_AFTER.json',after_source)
after_generated=generated_snapshot();dump('GENERATED_AFTER.json',after_generated)
after_protected=protected();dump('PROTECTED_AFTER.json',after_protected)
source_changes=[rel for rel in set(before_source)|set(after_source) if before_source.get(rel)!=after_source.get(rel)]
generated_changes=[rel for rel in set(before_generated)|set(after_generated) if before_generated.get(rel)!=after_generated.get(rel)]
okay=build.returncode==0 and len(results)==65 and all(row['status']=='PASS' for row in results) and not source_changes and before_protected==after_protected
report=dict(schema='mkar.native-ssf-animation-baseline.v1',targets=59,variants=65,variants_passed=sum(row['status']=='PASS' for row in results),status='PASS' if okay else 'FAIL_PRESERVED',build=build_receipt,results=results,source_changes_during_build_and_run=source_changes,generated_changes_during_build_and_run=generated_changes,protected_unchanged=before_protected==after_protected,head=git('rev-parse','HEAD'),affinity_mask=15,max_jobs=4,runner=pin(__file__),fresh_compilation_scope='Actual commands in build.stdout.log; unrelated existing objects are inherited, not claimed freshly compiled.',frontier='Exact inherited59target65variant regression; separate currentrun_check includes existing and new SSF clients. No game/native acceptance or credit.',free_bytes=shutil.disk_usage(O).free)
dump('RESULT.json',report);print('RESULT',report['status'],sha(O/'RESULT.json'),flush=True)
raise SystemExit(0 if okay else 1)
