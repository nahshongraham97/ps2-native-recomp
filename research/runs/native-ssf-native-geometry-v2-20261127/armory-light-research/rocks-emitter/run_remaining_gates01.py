from pathlib import Path
import os,subprocess,sys,json,time
E=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
env=dict(os.environ,MKA_CHECK_WORK_ROOT=str(E),MKA_CHECK_BUILD_DIR=str(E/'build'),TEMP=str(E/'temp'),TMP=str(E/'temp'),PYTHONDONTWRITEBYTECODE='1')
rows=[]
for name,args,cwd in [
 ('headless',[F/'tools/research/run_check.py',E/'headless-01','headless'],F),
 ('negative',[F/'tools/research/run_check.py',E/'negative-01','negative'],F),
 ('validation',[E/'run_validation02.py'],P)]:
 t=time.monotonic()
 with (E/(name+'-driver01.log')).open('wb')as log:r=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT)
 rows.append(dict(name=name,exit_code=r.returncode,seconds=time.monotonic()-t))
 (E/'GATE_DRIVER_PROGRESS01.json').write_text(json.dumps(rows,indent=2)+'\n')
 print(name,r.returncode,flush=True);assert r.returncode==0,name

