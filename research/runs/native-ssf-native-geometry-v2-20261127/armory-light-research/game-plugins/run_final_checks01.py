from pathlib import Path
import hashlib,json,os,subprocess,sys,time,shutil
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
read=lambda p:json.loads(Path(p).read_bytes())
assert read(R/'baseline-after01/RESULT.json')['status']=='PASS'
assert read(R/'auxiliary-falsification01/RESULT.json')['status']=='PASS_FOCUSED_AUXILIARY_TEXTURE20_FALSIFICATION'
assert read(R/'prototype-refresh-02/VERIFICATION.json')['status']=='PASS'
env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1',MKA_CHECK_WORK_ROOT=str(R),MKA_CHECK_BUILD_DIR=str(R/'build'),SDL_AUDIODRIVER='dummy',OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='3')
steps=[('ledger-generation',[P/'tools/research/generate_ledgers.py','--bounded']),('sync-before-gates',[P/'tools/research/sync_verify.py','--sync-to-fork']),('headless',[F/'tools/research/run_check.py',R/'headless-01','headless']),('negative',[F/'tools/research/run_check.py',R/'negative-01','negative']),('validation',[R/'run_validation01.py'])]
rows=[]
for name,args in steps:
 assert shutil.disk_usage(R).free>=12*(1<<30)
 if name=='validation':
  checker=P/'research/runs/test_full_existence_validation.py';h=hashlib.sha256(checker.read_bytes()).hexdigest();assert h in (R/'run_validation01.py').read_text(),'Reviewed validator changed; explicitly refresh path-adapter pin after review'
 argv=list(map(str,[sys.executable,'-B',*args]));out=R/(name+'-driver01.log');start=time.monotonic()
 with out.open('xb') as stream:x=subprocess.run(argv,cwd=P,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=1800,creationflags=subprocess.CREATE_NO_WINDOW)
 rows.append(dict(name=name,argv=argv,exit_code=x.returncode,seconds=time.monotonic()-start,log=str(out),sha256=hashlib.sha256(out.read_bytes()).hexdigest()))
 (R/'FINAL_CHECK_PROGRESS01.json').write_text(json.dumps(rows,indent=2)+'\n',newline='\n');print(name,x.returncode,flush=True)
 if x.returncode:print(out.read_text(errors='replace')[-4000:],flush=True);raise SystemExit(1)
print('PASS_FINAL_CHECK_SEQUENCE',len(rows),flush=True)
