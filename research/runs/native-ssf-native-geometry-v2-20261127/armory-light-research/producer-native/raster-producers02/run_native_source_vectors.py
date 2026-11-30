from pathlib import Path
import hashlib,json,os,subprocess,time
R=Path(__file__).resolve().parent
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
B=R.parent/'build';C=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64\bin\clang++.exe')
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 out=R/'native-factory-vectors01';out.mkdir(exist_ok=False);source=R/'native_source_raster_vectors.cpp';lib=B/'libmka_native_retail_ssf.a'
 before=pin(lib);env=os.environ.copy();env['TMP']=env['TEMP']=str(out)
 argv=[str(C),'-std=gnu++20','-O3','-DNDEBUG','-static-libgcc','-static-libstdc++','-I'+str(F/'runtime/include'),str(source),str(lib),'-o',str(out/'vectors.exe')]
 run=subprocess.run(argv,capture_output=True,env=env,timeout=90);(out/'compile.log').write_bytes(run.stdout+run.stderr)
 result=dict(schema='mkar.armory.source-raster.native-factory-vectors.v1',compiler=pin(C),controller=pin(__file__),source=pin(source),library_before=before,argv=argv,compile_exit=run.returncode,compile_log=pin(out/'compile.log'),original_program_comparisons=0,scope='Typed native raster factory only; separate source equation vectors, no original VU/GS execution and no GPU pixel claim')
 if run.returncode==0:
  run=subprocess.run([str(out/'vectors.exe')],capture_output=True,env=env,timeout=30);(out/'run.log').write_bytes(run.stdout+run.stderr);result.update(binary=pin(out/'vectors.exe'),run_exit=run.returncode,run_log=pin(out/'run.log'),result=json.loads(run.stdout))
 result['library_after']=pin(lib);result['library_unchanged']=result['library_after']==before
 (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));assert result['compile_exit']==0 and result['run_exit']==0 and result['library_unchanged']
if __name__=='__main__':main()
