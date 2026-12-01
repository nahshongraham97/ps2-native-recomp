# Prepared only. Run after the final-source baseline-01 passes; no ledger update is performed.
from pathlib import Path
import hashlib,json,os,re,subprocess,sys,time
R=Path(r'D:\Codex\work\mkar-native-game-plugins-20261201');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp');B=R/'build';O=R/'prototype-refresh-02';O.mkdir()
import ctypes,shutil
k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert k.SetProcessAffinityMask(k.GetCurrentProcess(),15)
assert shutil.disk_usage(R).free>=12*(1<<30)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p))
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
baseline=json.loads((R/'baseline-after01/RESULT.json').read_text());assert baseline['status']=='PASS' and baseline['variants_passed']==65
sources=json.loads((R/'baseline-after01/SOURCES_BEFORE.json').read_text());assert sources==json.loads((R/'baseline-after01/SOURCES_AFTER.json').read_text())
sources={p:h for p,h in sources.items() if p.startswith(('runtime/','tests/','recomp/')) or p in ('tools/research/transform_generated_units.py','tools/research/native_build_paths.py')}
assert all(sha(F/p)==h for p,h in sources.items())
proof=B/'native-overlay-initializers/transform_proof.json';p=json.loads(proof.read_text());assert p['native_audit']['status']==p['self_tests']['status']=='PASS'
assert p['tool_sha256']==sources['tools/research/transform_generated_units.py']
for n,h in p['outputs'].items():assert sha(B/'native-overlay-initializers'/n)==h;sources['b/native-overlay-initializers/'+n]=h
for fn in p['functions']:
 for file in (F/'build/generated-aot/phase4-all').glob('*.cpp'):
  if sha(file)==fn['source_unit_sha256']:sources[file.relative_to(F).as_posix()]=sha(file);break
 else:raise AssertionError('missing generated input')
cache=(B/'CMakeCache.txt').read_text();compiler=Path(re.search('^CMAKE_CXX_COMPILER:[^=]+=(.*)$',cache,re.M)[1]);env=dict(os.environ,TEMP=str(O),TMP=str(O),TMPDIR=str(O),XDG_CACHE_HOME=str(O),CLANG_MODULE_CACHE_PATH=str(O),MESA_SHADER_CACHE_DIR=str(O),PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='3')
checks=[dict(name='build',status='PASS',exit_code=0,measured_build=pin(R/'baseline-after01/BUILD.json'),source_snapshot=pin(R/'baseline-after01/SOURCES_BEFORE.json'))]
for name,expected in [('test_phase5_generated_transform-normal',0),('test_phase5_generated_transform-planted-mode',1)]:
 row=next(x for x in baseline['results'] if x['name']==name);assert row['exit_code']==expected and row['status']=='PASS' and row['binary']['sha256']==sha(B/'test_phase5_generated_transform.exe')
 stdout=Path(row['stdout']['path']).read_text();assert sha(row['stdout']['path'])==row['stdout']['sha256']
 check=dict(name='differential' if expected==0 else 'planted-mode',status='PASS',exit_code=expected,baseline_row=row)
 if expected==0:
  counts={k:int(v) for k,v in re.findall(r'(states|generated_typed_comparisons|synthetic_comparisons|full_RAM_bytes)=(\d+)',stdout)};assert counts==dict(states=61,generated_typed_comparisons=122,synthetic_comparisons=8,full_RAM_bytes=33554432);check.update(counts)
 checks.append(check)
def run(name,argv,expected):
 started=time.monotonic();x=subprocess.run(list(map(str,argv)),cwd=F,env=env,capture_output=True,timeout=180);(O/(name+'.stdout.log')).write_bytes(x.stdout);(O/(name+'.stderr.log')).write_bytes(x.stderr)
 assert x.returncode==expected,(name,x.returncode,x.stderr.decode(errors='replace')[-1000:])
 row=dict(name=name,argv=list(map(str,argv)),status='PASS',exit_code=x.returncode,seconds=time.monotonic()-started,stdout=pin(O/(name+'.stdout.log')),stderr=pin(O/(name+'.stderr.log')));checks.append(row);return x
run('native-audit',[sys.executable,'-B',F/'tools/research/transform_generated_units.py','--repo',F,'--compiler',compiler,'--audit-native',B/'native-overlay-initializers'],0)
plant=O/'renamed_accessor.cpp';text=(B/'native-overlay-initializers/native_overlay_initializers.cpp').read_text();text=text.replace('#include "native_overlay_initializers.hpp"','#include "'+(B/'native-overlay-initializers/native_overlay_initializers.hpp').as_posix()+'"');text=text.replace('namespace mka::retail::generated {\n','namespace mka::retail::generated {\nstatic unsigned char store[33554432];\nstatic void innocuous(unsigned v){store[v]=1;}\n',1);text=text.replace(' noexcept {\n',' noexcept {\n    innocuous(17);\n',1);plant.write_text(text,newline='\n')
x=run('renamed-accessor',[sys.executable,'-B',F/'tools/research/transform_generated_units.py','--repo',F,'--compiler',compiler,'--audit-native',plant],1);assert b'FAIL' in x.stderr
archive=B/'libmka_transformed_overlay_initializers.a';x=run('native-object',[compiler.parent/'llvm-nm.exe','--undefined-only',archive],0)
assert not any(line.strip() and not line.rstrip().endswith(b':') for line in x.stdout.splitlines());checks[-1].update(undefined_symbols=0,archive_sha256=sha(archive))
d=dict(status='PASS',proof_sha256=sha(proof),functions=[dict(module=x['module'],address=x['source_entry'],native_name=x['native_name']) for x in p['functions']],binary_path='b/test_phase5_generated_transform.exe',binary_sha256=sha(B/'test_phase5_generated_transform.exe'),source_sha256=sources,checks=checks,input_manifest_sha256=sha(F.parents[2]/'launchers/oracle_original_manifest.json'),scope='Fresh existing two-prototype regression only; source-bound D evidence relocation. No new credit, production adoption or whole-game acceptance.',external_build_dir=str(B))
save(O/'VERIFICATION.json',d);print('PASS_PROTOTYPES',sha(O/'VERIFICATION.json'))



