from pathlib import Path
import os,sys,subprocess,json,time
R=Path(r'D:\Codex\work\mkar-native-reset-resources-20261201');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1',MKA_CHECK_WORK_ROOT=str(R),MKA_CHECK_BUILD_DIR=str(R/'build'));rows=[]
steps=[('auxiliary-falsification-final',[R/'run_auxiliary_falsification04.py']),('independent-falsification-final',[R/'independent_falsification_recheck03.py']),('prototype-refresh-final',[R/'refresh_prototypes02.py']),('prototype-measurement-final',[R/'update_prototype_measurement02.py']),('ledger-generation-final',[P/'tools/research/generate_ledgers.py','--bounded']),('sync-final',[P/'tools/research/sync_verify.py','--sync-to-fork']),('headless',[F/'tools/research/run_check.py',R/'headless-01','headless']),('negative',[F/'tools/research/run_check.py',R/'negative-01','negative']),('validation',[R/'run_validation02.py'])]
for name,args in steps:
 t=time.monotonic();argv=list(map(str,[sys.executable,'-B',*args]));log=R/(name+'-final-driver.log')
 with log.open('xb')as stream:x=subprocess.run(argv,cwd=P,env=env,stdout=stream,stderr=subprocess.STDOUT)
 row=dict(name=name,argv=argv,exit_code=x.returncode,seconds=time.monotonic()-t,log=str(log));rows.append(row);(R/'FINAL_CHECK_PROGRESS01.json').write_text(json.dumps(rows,indent=2)+'\n',newline='\n');print(name,x.returncode,flush=True);assert x.returncode==0,(name,str(log))
