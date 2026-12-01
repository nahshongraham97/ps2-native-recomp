import pathlib,re,subprocess,os,hashlib,json,time,shlex
b=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\owner01'); build=b.parent/'build'
fork=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
compiler=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64\bin\clang++.exe')
os.environ['TEMP']=str(b/'temp');os.environ['TMP']=str(b/'temp')
import ctypes
ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(),16)
ninja=(build/'build.ninja').read_text()
name='test_native_retail_armory_rocks_render.exe'
match=re.search(r'^build '+re.escape(name)+r':.*?\n(?P<vars>(?:  .*\n)+)',ninja,re.M)
if not match:raise RuntimeError('actual current Ninja target absent')
vars=dict(re.findall(r'^  (\w+) = (.*)$',match['vars'],re.M))
libs=shlex.split(vars['LINK_LIBRARIES'])
libpaths=[build/x for x in libs if x.endswith('.a') and not pathlib.Path(x).is_absolute()]+[pathlib.Path(x) for x in libs if x.endswith('.a') and pathlib.Path(x).is_absolute()]
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
receipt={'scope':'D-only smoke resource-owner integration probe; native service fixtures; no original runtime or GPU run','compiler':pin(compiler),'libraries_before':[pin(p) for p in dict.fromkeys(libpaths)],'commands':[]}
incs=['-I'+str(b/'proposal/runtime/include'),'-I'+str(fork/'runtime/include')]
for pattern in ('native-retail-startup-*','native-typed-retail-*'):
 dirs=[p for p in build.glob(pattern) if p.is_dir()];assert len(dirs)==1
 incs+=['-I'+str(dirs[0])]
incs+=['-I'+str(fork/'third_party/sdl2/include/SDL2')]
run=b/'private-run03';run.mkdir(exist_ok=False)
def call(label,args,cwd=build):
 with (run/(label+'.stdout.log')).open('w') as out,(run/(label+'.stderr.log')).open('w') as err:
  start=time.time();p=subprocess.run([str(compiler),*args],cwd=cwd,stdout=out,stderr=err)
 receipt['commands'].append({'label':label,'argv':[str(compiler),*args],'cwd':str(cwd),'exit':p.returncode,'seconds':time.time()-start})
 (run/'BUILD_RESULT.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(label,p.returncode,flush=True)
 if p.returncode:raise RuntimeError(label+' refused; see private-run03')
objects=[]
for name,source in [('owner',b/'proposal/runtime/src/native/retail_armory_rocks_smoke.cpp'),('test',b/'proposal/tests/test_retail_armory_rocks_smoke.cpp')]:
 obj=run/(name+'.obj');call(name,['-std=c++20','-O2',*incs,'-c',str(source),'-o',str(obj)]);objects.append(str(obj));receipt[name+'_source']=pin(source)
call('link',['-O2','-static-libgcc','-static-libstdc++',*objects,'-o',str(run/'test.exe'),*libs])
receipt['libraries_after']=[pin(p) for p in dict.fromkeys(libpaths)]
receipt['libraries_stable']=receipt['libraries_before']==receipt['libraries_after'];assert receipt['libraries_stable']
receipt['binary']=pin(run/'test.exe');(run/'BUILD_RESULT.json').write_text(json.dumps(receipt,indent=2)+'\n')
