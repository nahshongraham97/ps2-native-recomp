import pathlib,re,subprocess,os,hashlib,json,time,shlex,ctypes
B=pathlib.Path(__file__).resolve().parent;E=B.parent;F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp');build=E/'build';C=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64\bin\clang++.exe');O=B/'component01';O.mkdir(exist_ok=False);tmp=O/'temp';tmp.mkdir()
ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(),16);os.environ.update(TEMP=str(tmp),TMP=str(tmp));os.environ['PATH']=str(build)+os.pathsep+str(C.parent)+os.pathsep+os.environ['PATH']
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
r={'scope':'D-only modified task services and expanded existing direct native component clients. No canonical build, game, oracle or GPU.','compiler':pin(C),'commands':[],'sources':[]};ninja=(build/'build.ninja').read_text()
def save(): (O/'RESULT.json').write_text(json.dumps(r,indent=2)+'\n')
def call(label,args,cwd=O):
 with (O/(label+'.stdout.log')).open('w')as out,(O/(label+'.stderr.log')).open('w')as err:
  start=time.time();p=subprocess.run(args,cwd=cwd,stdout=out,stderr=err,timeout=120)
 r['commands'].append({'label':label,'argv':list(map(str,args)),'cwd':str(cwd),'exit':p.returncode,'seconds':time.time()-start,'stdout':pin(O/(label+'.stdout.log')),'stderr':pin(O/(label+'.stderr.log'))});save();print(label,p.returncode,flush=True)
 if p.returncode:raise RuntimeError(label+' failed')
inc=['-I'+str(B/'proposal/runtime/include'),'-I'+str(F/'runtime/include'),'-I'+str(F/'runtime/src/native'),'-I'+str(F/'tests')]
for pattern in ('native-retail-startup-*','native-typed-retail-*'):
 dirs=[p for p in build.glob(pattern)if p.is_dir()];assert len(dirs)==1;inc+=['-I'+str(dirs[0])]
objects=[]
for name in ['retail_initial_game_tasks','retail_task_registry']:
 source=B/('proposal/runtime/src/native/'+name+'.cpp');obj=O/(name+'.obj');r['sources'].append(pin(source));call('compile-'+name,[str(C),'-std=c++20','-O2',*inc,'-c',str(source),'-o',str(obj)]);objects.append(str(obj))
for name in ['retail_initial_game_tasks','retail_task_registry']:
 source=B/('proposal/tests/test_'+name+'.cpp');obj=O/('test_'+name+'.obj');r['sources'].append(pin(source));call('compile-test-'+name,[str(C),'-std=c++20','-O2',*inc,'-c',str(source),'-o',str(obj)])
 target='test_native_'+name+'.exe';m=re.search(r'^build '+re.escape(target)+r':.*?\n(?P<vars>(?:  .*\n)+)',ninja,re.M);assert m
 v=dict(re.findall(r'^  (\w+) = (.*)$',m['vars'],re.M));libs=shlex.split(v['LINK_LIBRARIES']);paths=list(dict.fromkeys((pathlib.Path(x) if pathlib.Path(x).is_absolute() else build/x)for x in libs if x.endswith('.a')));before=[pin(p)for p in paths]
 exe=O/target;call('link-'+name,[str(C),'-O2','-static-libgcc','-static-libstdc++',*objects,str(obj),'-o',str(exe),*libs],build);assert before==[pin(p)for p in paths];r.setdefault('libraries',{})[name]=before
 call('run-'+name,[str(exe)]);r.setdefault('binaries',{})[name]=pin(exe);save()
r['status']='PASS_DIRECT_NATIVE_TASK_HELPER_COMPONENTS';r['max_compiler_jobs']=1;r['affinity_mask']=16;r['canonical_edits']=0;r['original_runs']=0;r['gpu_runs']=0;r['model_calls']=0;save()
