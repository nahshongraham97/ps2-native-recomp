"""Authorized single-compiler static object compile only, no link/run."""
from pathlib import Path
import ctypes,hashlib,json,os,subprocess,time,shutil
E=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
O=E/'emitter01/static-compile01';O.mkdir()
C=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64\bin\clang++.exe')
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(),16)
P=E/'emitter01/proposal'
relative=['runtime/include/mka/retail_armory_rocks_emitter.hpp','runtime/src/native/retail_armory_rocks_emitter.cpp',
          'runtime/src/native/retail_armory_rocks_emitter_state.hpp','tests/test_retail_armory_rocks_emitter.cpp']
sources=[P/relative[1],P/relative[3]]
files=[P/x for x in relative]
for p,r in zip(files,relative):
 target=O/'source'/r;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
bases=[F/'runtime/include/mka'/x for x in ['retail_initial_game_tasks.hpp','retail_task_registry.hpp','retail_scene_archive.hpp','retail_ssf_geometry.hpp']]
proofs=[E/'EMITTER_CONTROL_CONTRACT01.json',E/'emitter01/BACKGROUND_5001_SOURCE_CONTRACT.json',E/'emitter01/BACKGROUND_5001_WORD_JOIN.json',
 E/'emitter01/vif10301/OPTIMIZED_TOPOLOGY_SOURCE_CONTRACT.json',E/'task-helpers01/TASK_HELPERS_DELIVERY01.json',
 E/'motion01/basis01/TRANSFORM_NATIVE_DERIVATION.json']
freeze=dict(schema='mkar.emitter-d-only-freeze.v1',files=[pin(p)for p in files],canonical_base=[pin(p)for p in bases],proofs=[pin(p)for p in proofs],
 controller=pin(Path(__file__)),status='D_ONLY_PROPOSAL_UNBUILT_BEFORE_STATIC_COMPILE',canonical_edits=0)
(O/'SOURCE_FREEZE01.json').write_text(json.dumps(freeze,indent=2)+'\n')
incs=[P/'runtime/include',F/'runtime/include',F/'runtime/src/native',P/'runtime/src/native',F/'third_party/sdl2/include/SDL2']
for pattern in ['native-retail-startup-*','native-typed-retail-*']:
 hits=list((E/'build').glob(pattern));assert len(hits)==1;incs+=hits
temp=O/'temp';temp.mkdir();env=dict(os.environ);env.update(TMP=str(temp),TEMP=str(temp))
results=[]
for source in sources:
 output=O/(source.stem+'.obj');args=[str(C),'-std=c++20','-O2','-c',str(source),'-o',str(output),*['-I'+str(p)for p in incs]]
 start=time.time()
 with (O/(source.stem+'.stdout.log')).open('w')as out,(O/(source.stem+'.stderr.log')).open('w')as err:
  result=subprocess.run(args,cwd=O,env=env,stdout=out,stderr=err)
 results.append(dict(source=pin(source),argv=args,exit_code=result.returncode,seconds=time.time()-start,
  object=pin(output)if output.exists()else None,stderr=pin(O/(source.stem+'.stderr.log'))))
 print(source.name,'EXIT',result.returncode)
 print((O/(source.stem+'.stderr.log')).read_text()[:7000])
receipt=dict(schema='mkar.emitter-object-compile.v1',scope='Native D-only object compile; no link/test/oracle run',compiler=pin(C),affinity_mask=16,
 source_freeze=pin(O/'SOURCE_FREEZE01.json'),results=results,after=[pin(p)for p in files],canonical_after=[pin(p)for p in bases],
 canonical_edits=0,links=0,runs=0,oracle_runs=0,model_calls=0)
assert receipt['after']==freeze['files'] and receipt['canonical_after']==freeze['canonical_base']
(O/'STATIC_COMPILE01.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(pin(O/'STATIC_COMPILE01.json')))
