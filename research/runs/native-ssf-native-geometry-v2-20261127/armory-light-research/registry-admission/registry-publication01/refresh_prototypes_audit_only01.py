"""Prepared only: after new59/65 PASS, audit EXISTING transformed outputs.
No AOT/native-source generator, native build/link, game/oracle or fixture run.
The only compiler frontend use is existing --audit-native AST/syntax inspection.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,re,subprocess,sys,time
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp';O=R/'prototype-refresh01'
PRIOR_INVENTORY_SHA='fca2bb98e1d0389a977ae9e56faff9579bef1cf63d6e5cac6f902d541ab829f0'
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def verify(x):assert pin(x['path'])==x

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--execute-audits',action='store_true',required=True)
 parser.parse_args();assert not O.exists(),'Preserve previous measurement attempt'
 invpath=P/'research/ledger/aot_coverage_inventory.json';assert sha(invpath)==PRIOR_INVENTORY_SHA
 inventory=read(invpath);measurement=inventory['memory_abi_transform']['measurement']
 old_path=Path(measurement['receipt_path']);old=read(old_path);assert sha(old_path)==measurement['receipt_sha256']
 plan=read(R/'EXECUTED_PLAN01.json');B=Path(plan['build_dir']).resolve()
 assert Path(plan['source_root']).resolve()==F.resolve() and B.is_relative_to(Path(r'D:\Codex').resolve())
 baseline_path=R/'baseline-after01/RESULT.json';baseline=read(baseline_path)
 assert baseline['schema']=='mkar.registry-only.baseline.v1' and baseline['status']=='PASS'
 assert baseline['targets']==59 and baseline['variants']==baseline['variants_executed']==baseline['variants_passed']==65 and baseline['source_changes']==[]
 source_pin=baseline['source_manifest'];verify(source_pin);snapshot=read(source_pin['path'])
 assert snapshot==read(R/'baseline-after01/SOURCE_FILES_AFTER.json')
 assert 'research/ledger/aot_coverage_inventory.json' not in snapshot,'Refuse circular receipt/source manifest'
 for name,h in snapshot.items():
  p=F/name
  if h is None:assert not p.exists(),('Recorded absent input appeared',name)
  else:assert p.is_file() and sha(p)==h,('Baseline input changed',name)
 for row in baseline['results']:
  assert row['status']=='PASS' and row['exit_code']==row['expected_exit']
  for name in ('binary','stdout','stderr'):verify(row[name])
 build=read(R/'baseline-after01/BUILD.json');assert build['exit_code']==0
 buildlog=Path(build['stdout']['path']).read_text(errors='replace');verify(build['stdout']);verify(build['stderr'])
 assert not any(x in buildlog for x in ('hydrate_retail_inputs.py','reproduce_aot_pipeline.py','generate_ledgers.py','--native-startup','--replace-generated','--out-dir')),'Baseline executed forbidden generation'
 proofpath=B/'native-overlay-initializers/transform_proof.json';proof=read(proofpath)
 assert sha(proofpath)==measurement['proof_sha256']==old['proof_sha256'],'Existing native proof changed; this is not a generator'
 assert proof['native_audit']['status']==proof['self_tests']['status']=='PASS'
 native_functions=[dict(module=x['module'],address=x['source_entry'],native_name=x['native_name'])for x in proof['functions']]
 assert native_functions==old['functions']==inventory['memory_abi_transform']['functions'] and len(native_functions)==2
 # Full union, not the former runtime/tests-only projection: every old source
 # key is retained and every present new baseline source key is added.
 names=set(old['source_sha256'])|{name for name,h in snapshot.items()if h is not None}
 sources={};absent=[name for name,h in snapshot.items()if h is None]
 for name in sorted(names):
  if name.startswith('b/'):
   assert name.startswith('b/native-overlay-initializers/')
   path=B/Path(name).relative_to('b')
  else:path=F/name
  assert path.is_file(),('Prior measured input disappeared',name)
  sources[name]=sha(path)
 assert set(old['source_sha256'])<=set(sources),'No prior manifest narrowing'
 for name,h in proof['outputs'].items():
  alias='b/native-overlay-initializers/'+name;assert sources[alias]==h==sha(B/'native-overlay-initializers'/name)
 assert proof['tool_sha256']==sources['tools/research/transform_generated_units.py']
 for fn in proof['functions']:
  matches=[path for path in (F/'build/generated-aot/phase4-all').glob('*.cpp')if sha(path)==fn['source_unit_sha256']]
  assert len(matches)==1;source=matches[0];sources[source.relative_to(F).as_posix()]=sha(source)
 old_delta=[dict(path=n,old=h,current=sources[n])for n,h in old['source_sha256'].items()if sources[n]!=h]
 assert old_delta==[dict(path='runtime/src/native/retail_renderer_core.cpp',old='0e69278239c2a92a35a9dac0e18ceba23c6c40ec5ae00c55ab4ef704051eb473',current='064960926f2986a0af1d2e6ac400c1341b157506771d98dbf5ce38725044845b')],old_delta
 compiler=Path(plan['tools']['compiler']['path']);verify(plan['tools']['compiler'])
 checks=[dict(name='build',status='PASS',exit_code=0,measured_build=pin(R/'baseline-after01/BUILD.json'),source_snapshot=source_pin)]
 for name,expected in [('test_phase5_generated_transform-normal',0),('test_phase5_generated_transform-planted-mode',1)]:
  row=next(x for x in baseline['results']if x['name']==name)
  assert row['exit_code']==expected and row['binary']['sha256']==sha(B/'test_phase5_generated_transform.exe')
  check=dict(name='differential'if expected==0 else'planted-mode',status='PASS',exit_code=expected,baseline_row=row)
  if expected==0:
   stdout=Path(row['stdout']['path']).read_text();counts={k:int(v)for k,v in re.findall(r'(states|generated_typed_comparisons|synthetic_comparisons|full_RAM_bytes)=(\d+)',stdout)}
   assert counts==dict(states=61,generated_typed_comparisons=122,synthetic_comparisons=8,full_RAM_bytes=33554432);check.update(counts)
  checks.append(check)
 O.mkdir();temp=O/'temp';temp.mkdir()
 env=dict(os.environ,TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),XDG_CACHE_HOME=str(temp),CLANG_MODULE_CACHE_PATH=str(temp),MESA_SHADER_CACHE_DIR=str(temp),PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='3')
 env['PATH']=str(compiler.parent)+os.pathsep+env.get('PATH','')
 def run(name,argv,expected):
  argv=list(map(str,argv));start=time.monotonic()
  if name in('native-audit','renamed-accessor'):
   assert argv[:3]==[sys.executable,'-B',str(F/'tools/research/transform_generated_units.py')] and '--audit-native'in argv
   assert not any(x in argv for x in('--out-dir','--generated-dir','--replace-generated','--self-test'))
  else:assert name=='native-object' and Path(argv[0]).name=='llvm-nm.exe'
  x=subprocess.run(argv,cwd=O,env=env,capture_output=True,timeout=180)
  (O/(name+'.stdout.log')).write_bytes(x.stdout);(O/(name+'.stderr.log')).write_bytes(x.stderr)
  assert x.returncode==expected,(name,x.returncode,x.stderr[-1000:])
  checks.append(dict(name=name,argv=argv,status='PASS',exit_code=x.returncode,seconds=time.monotonic()-start,stdout=pin(O/(name+'.stdout.log')),stderr=pin(O/(name+'.stderr.log'))));return x
 run('native-audit',[sys.executable,'-B',F/'tools/research/transform_generated_units.py','--repo',F,'--compiler',compiler,'--audit-native',B/'native-overlay-initializers'],0)
 source=B/'native-overlay-initializers/native_overlay_initializers.cpp';text=source.read_text()
 assert text.count('#include "native_overlay_initializers.hpp"')==1 and 'namespace mka::retail::generated {\n'in text and ' noexcept {\n'in text
 text=text.replace('#include "native_overlay_initializers.hpp"','#include "'+(B/'native-overlay-initializers/native_overlay_initializers.hpp').as_posix()+'"',1)
 text=text.replace('namespace mka::retail::generated {\n','namespace mka::retail::generated {\nstatic unsigned char store[33554432];\nstatic void innocuous(unsigned v){store[v]=1;}\n',1).replace(' noexcept {\n',' noexcept {\n    innocuous(17);\n',1)
 plant=O/'renamed_accessor.cpp';plant.write_text(text,newline='\n')
 x=run('renamed-accessor',[sys.executable,'-B',F/'tools/research/transform_generated_units.py','--repo',F,'--compiler',compiler,'--audit-native',plant],1);assert b'FAIL'in x.stderr
 archive=B/'libmka_transformed_overlay_initializers.a';x=run('native-object',[compiler.parent/'llvm-nm.exe','--undefined-only',archive],0)
 assert not any(line.strip()and not line.rstrip().endswith(b':')for line in x.stdout.splitlines());checks[-1].update(undefined_symbols=0,archive_sha256=sha(archive))
 for name,h in sources.items():assert sha(B/Path(name).relative_to('b')if name.startswith('b/')else F/name)==h,('Input changed during audit',name)
 assert sha(invpath)==PRIOR_INVENTORY_SHA and sha(proofpath)==measurement['proof_sha256']
 result=dict(status='PASS',audit_only=True,native_source_generation=False,proof_sha256=sha(proofpath),functions=native_functions,binary_path='b/test_phase5_generated_transform.exe',binary_sha256=sha(B/'test_phase5_generated_transform.exe'),source_sha256=sources,checks=checks,input_manifest_sha256=sha(P/'launchers/oracle_original_manifest.json'),external_build_dir=str(B),scope='Fresh measurement of same two existing generated native prototypes against new passing59/65 baseline; audit-existing-output only. No generation, new credit, production adoption or whole-game acceptance.',prior_receipt=pin(old_path),prior_source_paths_retained=len(old['source_sha256']),new_source_manifest_union=True,prior_source_deltas=old_delta,baseline_absent_paths=absent,baseline=pin(baseline_path),baseline_source=source_pin,controller=pin(__file__),builds_invoked=0,test_executions_invoked=0,generations_invoked=0)
 (O/'VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print('PASS_EXISTING_PROTOTYPES_AUDIT_ONLY',sha(O/'VERIFICATION.json'))
if __name__=='__main__':main()
