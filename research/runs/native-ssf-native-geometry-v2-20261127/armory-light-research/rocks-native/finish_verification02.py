from pathlib import Path
import hashlib,json,os,subprocess,sys,time
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
T=R/'verification-temp02';T.mkdir()
env=dict(os.environ,TEMP=str(T),TMP=str(T),TMPDIR=str(T),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy')
compiler=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin'
env['PATH']=str(compiler)+os.pathsep+str(R/'build')+os.pathsep+env['PATH']
cmake=P.parent/'dependencies/cmake/cmake-4.4.5-windows-x86_64/bin/cmake.exe'
targets=['test_native_retail_scene_lighting','test_native_retail_source_raster','test_native_retail_light_producers_gpu','test_native_retail_directional_light_frame','test_native_retail_renderer_world']
volume=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\gpu-content01')
gpu=R/'gpu-regression01';gpu.mkdir()
validation=R/'run_validation02.py';assert not validation.exists();validation.write_text((R/'run_validation01.py').read_text().replace("O=R/'validation-01'","O=R/'validation-02'"),newline='\n')
base=[sys.executable,'-B',str(F/'tools/research/verify_native_ssf_animation.py'),'--source-root',str(F),'--build-dir',str(R/'build'),'--build-receipt',str(R/'dependency-build-01/BUILD.json'),'--original-volume',str(volume),'--plant-plan',str(R/'SOURCE_PLANTS41.json')]
steps=[('validation-driver02.log',[sys.executable,'-B',str(validation)]),
       ('gpu-regression-build01.log',[str(cmake),'--build',str(R/'build'),'--target',*targets,'--parallel','4']),
       ('gpu-regression01.log',[str(R/'build/test_native_retail_light_producers_gpu.exe'),str(volume),str(gpu/'captures')]),
       ('dependency-receipt-driver01.log',[sys.executable,'-B',str(R/'collect_dependency_receipt01.py')]),
       ('falsifier-preflight-driver01.log',base+['--output',str(R/'falsifier-preflight01'),'--preflight-only']),
       ('falsifier-driver01.log',base+['--output',str(R/'falsifier-01')])]
rows=[]
for name,argv in steps:
    start=time.monotonic()
    exe=Path(argv[0]);before=hashlib.sha256(exe.read_bytes()).hexdigest()
    with (R/name).open('xb')as out:
        x=subprocess.run(argv,cwd=P,env=env,stdout=out,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    after=hashlib.sha256(exe.read_bytes()).hexdigest();assert before==after
    rows.append(dict(argv=argv,exit_code=x.returncode,log=str(R/name),seconds=time.monotonic()-start,executable_sha256_before=before,executable_sha256_after=after))
    (R/'VERIFICATION_PROGRESS02.json').write_text(json.dumps(rows,indent=2)+'\n',newline='\n')
    assert x.returncode==0,(name,x.returncode)
    print('PASS',name,flush=True)
print('PASS_NATIVE_DEPENDENCY_VALIDATION_GPU_AND_FALSIFICATION',flush=True)
