from pathlib import Path
import json,os,subprocess,sys,time
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
T=R/'falsification-temp02';T.mkdir()
env=dict(os.environ,TEMP=str(T),TMP=str(T),TMPDIR=str(T),PYTHONDONTWRITEBYTECODE='1')
base=[sys.executable,'-B',str(F/'tools/research/verify_native_ssf_animation.py'),'--source-root',str(F),'--build-dir',str(R/'build'),'--build-receipt',str(R/'dependency-build-03/BUILD.json'),'--original-volume',r'D:\Codex\work\mkar-retail-light-producers-20261130\gpu-content01','--plant-plan',str(R/'SOURCE_PLANTS41.json')]
steps=[('dependency-receipt-driver03.log',[sys.executable,'-B',str(R/'collect_dependency_receipt03.py')]),
       ('falsifier-preflight-driver02.log',base+['--output',str(R/'falsifier-preflight02'),'--preflight-only']),
       ('falsifier-driver01.log',base+['--output',str(R/'falsifier-01')]),
       ('receipt-protection-driver01.log',[sys.executable,'-B',str(R/'verify_phase_receipts01.py')])]
rows=[]
for name,argv in steps:
    start=time.monotonic()
    with (R/name).open('xb')as out:
        x=subprocess.run(argv,cwd=P,env=env,stdout=out,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    rows.append(dict(argv=argv,exit_code=x.returncode,log=str(R/name),seconds=time.monotonic()-start))
    (R/'FALSIFICATION_PROGRESS02.json').write_text(json.dumps(rows,indent=2)+'\n',newline='\n')
    assert x.returncode==0,(name,x.returncode)
    print('PASS',name,flush=True)
print('PASS_NATIVE_DEPENDENCY_FALSIFICATION_AND_PROTECTION',flush=True)
