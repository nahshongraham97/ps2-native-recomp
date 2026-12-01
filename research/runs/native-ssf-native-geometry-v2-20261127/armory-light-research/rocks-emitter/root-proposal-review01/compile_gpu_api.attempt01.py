import pathlib,subprocess,json,os,hashlib,ctypes,time
E=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');O=E/'root-proposal-review01';F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp');C=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64\bin\clang++.exe')
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(),16)
inc=[E/'root-proposal/runtime/include',E/'emitter01/proposal/runtime/include',F/'runtime/include',F/'runtime/src/native',F/'third_party/sdl2/include/SDL2']
for pat in ('native-retail-startup-*','native-typed-retail-*'):
 dirs=[p for p in (E/'build').glob(pat) if p.is_dir()];assert len(dirs)==1;inc+=dirs
sources=[E/'root-proposal/tests/test_retail_armory_rocks_gpu.cpp',E/'root-proposal/runtime/src/native/retail_first_scene_continuations.cpp'];headers=[E/'root-proposal/runtime/include/mka/retail_scene_owners.hpp',E/'emitter01/proposal/runtime/include/mka/retail_armory_rocks_emitter.hpp']
args=[str(C),'-std=c++20','-O2','-fsyntax-only',*['-I'+str(p)for p in inc],*map(str,sources)]
env=dict(os.environ);tmp=O/'temp';tmp.mkdir(exist_ok=True);env.update(TEMP=str(tmp),TMP=str(tmp));before=[pin(p)for p in sources+headers];start=time.time()
with (O/'static-compile01.stdout.log').open('w')as out,(O/'static-compile01.stderr.log').open('w')as err:r=subprocess.run(args,cwd=O,env=env,stdout=out,stderr=err)
receipt={'scope':'D-only GPU client plus exact required Scene integration static API compile; NO link/run/GL context execution','argv':args,'cwd':str(O),'exit_code':r.returncode,'seconds':time.time()-start,'affinity_mask':16,'compiler':pin(C),'before':before,'after':[pin(p)for p in sources+headers],'canonical_edits':0,'original_runs':0,'model_calls':0,'gpu_runs':0}
(O/'STATIC_COMPILE01.json').write_text(json.dumps(receipt,indent=2)+'\n');print('EXIT',r.returncode);print((O/'static-compile01.stderr.log').read_text()[:6000])
