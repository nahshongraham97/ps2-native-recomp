import pathlib,json,hashlib,subprocess,re,shutil,sys
f=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp').resolve()
r=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-native-20261130');b=r/'build';out=r/'dependency-build-03';out.mkdir()
assert shutil.disk_usage(r).free>=12*(1<<30)
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb') as s:
  for block in iter(lambda:s.read(4<<20),b''):h.update(block)
 return h.hexdigest()
cache=(b/'CMakeCache.txt').read_text()

measured=[]
for run in ('all-01','baseline-01'):
 result=json.loads((r/run/'RESULT.json').read_text())
 assert result['status']=='PASS',(run,result['status'])
 snapshot_name='SOURCE_FILES.json' if run=='all-01' else 'SOURCES_BEFORE.json'
 snapshot=json.loads((r/run/snapshot_name).read_text())
 assert all(sha(f/rel)==digest for rel,digest in snapshot.items()),run+' source changed after measured build'
 if run=='baseline-01':
  assert snapshot==json.loads((r/run/'SOURCES_AFTER.json').read_text())
  assert result['targets']==59 and result['variants']==65 and result['variants_passed']==65
 else:
  assert result['clients_passed']==result['clients_total']==28
  assert json.loads((r/run/'BUILD.json').read_text())['exit']==0
  for row in result['client_results']:
   assert sha(row['argv'][0])==row['executable_sha256'],row['target']+' binary changed'
 measured.append(dict(result=dict(path=str(r/run/'RESULT.json'),sha256=sha(r/run/'RESULT.json')),
                      build=dict(path=str(r/run/'BUILD.json'),sha256=sha(r/run/'BUILD.json')),
                      sources=dict(path=str(r/run/snapshot_name),sha256=sha(r/run/snapshot_name)),
                      source_join='all current hashes identical to the measured pre-build source snapshot'))
def c(k):return pathlib.Path(re.search('^'+k+r':[^=]+=(.*)$',cache,re.M)[1]).resolve()
ninja=c('CMAKE_MAKE_PROGRAM');compiler=c('CMAKE_CXX_COMPILER')
sources={}
for name in ('runtime','tests','recomp','cmake'):
 for p in (f/name).rglob('*'):
  if p.is_file() and p.suffix.lower() in {'.hpp','.cpp','.h','.inc','.py','.cmake','.json'}:sources[p.relative_to(f).as_posix()]=sha(p)
for p in [f/'CMakeLists.txt',*(f/'tools/research').glob('*.py')]:sources[p.relative_to(f).as_posix()]=sha(p)
artifacts={}
def artifact(p):
 p=pathlib.Path(p).resolve()
 if p.is_file():artifacts[str(p)]=sha(p)
for p in b.rglob('*'):
 if p.is_file() and p.suffix in {'.a','.obj','.exe','.dll','.hpp','.h','.cpp','.json'}:artifact(p)
for p in [b/'CMakeCache.txt',b/'build.ninja',b/'compile_commands.json',ninja]:artifact(p)
lighting_asset=pathlib.Path('D:/Codex/work/mkar-retail-light-producers-20261130/gpu-content01/armory.lit')
assert sha(lighting_asset)=='c8365d1faed8cacd86ca0ee92f810e2bff348e65bc452af2ae958d259ae7cf0c'
artifact(lighting_asset)

for name in ['clang++.exe','clang.exe','clang-23.exe','lld.exe','ld.lld.exe','llvm-ar.exe','llvm-ranlib.exe']:artifact(compiler.parent/name)
deps=subprocess.run([str(ninja),'-C',str(b),'-t','deps'],capture_output=True,text=True,check=True)
(out/'ninja-deps.txt').write_text(deps.stdout,newline='\n')
paths=set()
for line in deps.stdout.splitlines():
 if line.startswith('    ') and line.strip():paths.add((b/line.strip()).resolve())
for p in paths:
 if p.is_file():
  if p.is_relative_to(f):sources[p.relative_to(f).as_posix()]=sha(p)
  else:artifact(p)
shutil.copyfile(f/'third_party/sdl2/bin/SDL2.dll',b/'SDL2.dll');artifact(b/'SDL2.dll')
# Explicit import archives in the actual Ninja link commands.
sys.path.insert(0,str(f/'tools/research'))
from verify_native_ssf_animation import windows_argv
plan=json.loads((r/'SOURCE_PLANTS41.json').read_text())
for family in plan['families'].values():
 canonical=b/(family['target']+'.exe');assert canonical.is_file(),family['target']+' canonical binary required';artifact(canonical)
 result=subprocess.run([str(ninja),'-C',str(b),'-t','commands',family['target']+'.exe'],capture_output=True,text=True,check=True)
 for line in result.stdout.splitlines():
  if ' -o '+family['target']+'.exe ' not in line:continue
  at=line.replace('\\','/').lower().index(str(compiler).replace('\\','/').lower());start=at-1 if at and line[at-1]=='"' else at;end=line.find(' && ',at)
  argv=windows_argv(line[start:end])
  for arg in argv:
   if not arg.startswith('-') and pathlib.Path(arg).suffix.lower() in {'.a','.obj','.o','.dll'}:artifact(b/arg)
d={'schema':'mkar.native-ssf-animation.focused-build.v1','source_root':str(f),'build_dir':str(b),'exit_code':0,'source_changes':[],
   'source_pins':sources,'artifact_pins':artifacts,'measured_builds':measured,
   'actual_ninja_dependency_files':len(paths),'compiler':str(compiler),'ninja':str(ninja),'limits':'Actual current source/object/library/binary/dependency hashes after the passing builds; component evidence, not native admission.'}
(out/'BUILD.json').write_text(json.dumps(d,indent=2)+'\n',newline='\n');print('BUILD_RECEIPT',len(sources),'source',len(artifacts),'artifact','deps',len(paths),sha(out/'BUILD.json'))
