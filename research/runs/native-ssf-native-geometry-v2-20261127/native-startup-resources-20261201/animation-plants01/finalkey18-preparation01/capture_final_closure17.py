"""Read-only recipe/object/SDK closure snapshot; not a retroactive measured build."""
from pathlib import Path
import ctypes,hashlib,importlib.util,json,os,re,subprocess,sys
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');P=Path(__file__).parent;O=Path(sys.argv[1]).resolve()
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation/external/forks/ps2-native-recomp');B=Path(r'D:\Codex\work\mkar-pivot-20261201/build')
F=Path(sys.argv[2]).resolve();B=Path(sys.argv[3]).resolve()
assert not O.exists();O.mkdir();(O/'temp').mkdir()
env=dict(os.environ,TEMP=str(O/'temp'),TMP=str(O/'temp'),TMPDIR=str(O/'temp'),XDG_CACHE_HOME=str(O/'temp'),CLANG_MODULE_CACHE_PATH=str(O/'temp'),PYTHONDONTWRITEBYTECODE='1');env.pop('MK_LMSTUDIO_API_TOKEN',None)
spec=importlib.util.spec_from_file_location('driver',P/'verify_native_animation_services17.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def save(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
cache=(B/'CMakeCache.txt').read_text()
def tool(n):return Path(re.search('^'+n+r':[^=]+=(.*)$',cache,re.M)[1]).resolve()
compiler=tool('CMAKE_CXX_COMPILER');ninja=tool('CMAKE_MAKE_PROGRAM');locked={}
def lock(p):
 p=Path(p).resolve();assert p.is_file(),p;row=pin(p);old=locked.setdefault(str(p),row);assert old==row
def run(args,name):
 r=subprocess.run(list(map(str,args)),cwd=B,env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
 (O/(name+'.stdout.log')).write_bytes(r.stdout);(O/(name+'.stderr.log')).write_bytes(r.stderr);assert r.returncode==0,(name,r.stderr[-1000:]);return r.stdout.decode('utf-8','replace'),r.stderr.decode('utf-8','replace')
for p in[compiler,ninja,B/'build.ninja',B/'CMakeCache.txt',B/'CMakeFiles/rules.ninja',B/'.ninja_log',B/'.ninja_deps',P/'verify_native_animation_services17.py',Path(sys.argv[4]),Path(sys.argv[5])]:lock(p)
plan=json.loads(Path(sys.argv[4]).read_text());db=json.loads(run([ninja,'-C',B,'-t','compdb'],'compdb')[0]);recipes={};families={}
capture_families=dict(plan['families']);capture_families.update(plan.get('closure_observation_families',{}))
for family,data in capture_families.items():
 for relative in dict.fromkeys([data['fixture'],data['positive_source']]+plan.get('closure_extra_sources',[])+[r['source']for r in plan['plants']if r['family']==family]+[s for r in plan['positive_controls']if r['family']==family for s in r['sources']]):
  if relative in recipes:continue
  candidates=[r for r in db if(B/r['file']).resolve()==(F/relative).resolve()];assert len(candidates)==1
  row=candidates[0];lock(F/relative);lock(B/row['output']);command=m.argv(row['command'])
  text=run([ninja,'-C',B,'-t','deps',row['output']],family+'_'+Path(relative).stem+'_deps')[0];assert '(VALID)'in text.splitlines()[0]
  deps=[(B/x.strip()).resolve()for x in text.splitlines()[1:]if x.startswith('    ')]
  for p in deps:lock(p)
  recipes[relative]=dict(row=row,argv=command,source=pin(F/relative),object=pin(B/row['output']),dependencies=list(map(str,deps)))
 raw=run([ninja,'-C',B,'-t','commands',data['target']],family+'_commands')[0]
 lines=[x for x in raw.splitlines()if' -o '+data['target']+' 'in x];assert len(lines)==1
 line=lines[0];i=line.replace('\\','/').lower().index(str(compiler).replace('\\','/').lower());start=i-1 if i and line[i-1]=='"'else i;end=line.find(' && ',i);assert end>=0
 link=m.argv(line[start:end]);lock(B/data['target'])
 for token in link[1:]:
  if not token.startswith('-')and Path(token).suffix.lower()in('.a','.lib','.o','.obj','.dll'):lock(B/token)
 _,dry=run([*link,'-###'],family+'_selected_sdk')
 ldlines=[x.strip()for x in dry.splitlines()if x.strip().startswith('"')and('ld.lld'in x or'ld.exe'in x)];assert len(ldlines)==1
 ld=m.argv(ldlines[0]);lp=Path(ld[0]);lp=lp if lp.is_file()else Path(str(lp)+'.exe');lock(lp)
 outindices=set();search=[]
 for i,token in enumerate(ld):
  if token in('-o','--output','--out-implib'):outindices.add(i+1)
  if token.startswith('-L')and len(token)>2:search.append((B/token[2:]).resolve())
  elif token=='-L':search.append((B/ld[i+1]).resolve())
 for i,token in enumerate(ld):
  if i not in outindices and not token.startswith('-')and Path(token).suffix.lower()in('.a','.lib','.obj','.o'):lock(B/token)
 static=False;sdk=[]
 for token in ld:
  if token in('-Bstatic','--Bstatic','-static'):static=True
  elif token in('-Bdynamic','--Bdynamic'):static=False
  if token.startswith('-l'):
   name=token[2:];names=[name[1:]]if name.startswith(':')else['lib'+name+'.a']if static else['lib'+name+'.dll.a','lib'+name+'.a']
   found=next((d/n for d in search for n in names if(d/n).is_file()),None);assert found is not None,token
   lock(found);sdk.append(dict(argument=token,input=pin(found)))
 families[family]=dict(target=data['target'],binary=pin(B/data['target']),fixture_object=recipes[data['fixture']]['object'],link_argv=link,selected_linker_argv=ld,sdk_libraries=sdk)
for folder in(B,compiler.parent):
 for p in folder.glob('*.dll'):lock(p)
for relative in plan.get('closure_extra_binaries',[]):lock(B/relative)
changed=[p for p,row in locked.items()if not Path(p).is_file()or sha(Path(p))!=row['sha256']]
artifacts={Path(p).relative_to(B).as_posix():dict(bytes=row['bytes'],sha256=row['sha256'])for p,row in locked.items()if Path(p).is_relative_to(B)}
save('ARTIFACTS.json',artifacts);save('RECIPES.json',recipes);save('FAMILIES.json',families);save('LOCKED.json',locked)
result=dict(schema='mkar.animation-services.readonly-current-closure.v1',status='READ_ONLY_CAPTURE_ONLY_FINAL_MEASURED_JOIN_PENDING'if not changed else'FAIL_CHANGED_DURING_CAPTURE',changed=changed,locked_count=len(locked),build_inputs=len(artifacts),families=families,compiler=pin(compiler),ninja=pin(ninja),raw_measured_result=pin(Path(sys.argv[5])),historical_measured_binary_join=False,builds=0,compiles=0,tests=0,mutations=0)
save('RESULT.json',result);print(json.dumps({'status':result['status'],'locked':len(locked),'build_inputs':len(artifacts),'families':{k:{'binary':v['binary']['path'],'fixture_object':v['fixture_object']['path']}for k,v in families.items()}},indent=2));assert not changed

