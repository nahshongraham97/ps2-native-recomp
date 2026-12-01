from pathlib import Path
import json,os,sys,subprocess,time,hashlib,shutil
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
assert json.loads((R/'baseline-after03/RESULT.json').read_bytes())['status']=='PASS'
assert json.loads((R/'notifications-focused01/RESULT.json').read_bytes())['status']=='PASS'
assert shutil.disk_usage(R).free>=12*(1<<30)
for name in ('refresh_prototypes02.py','update_prototype_measurement02.py'):
 p=R/name;t=p.read_text()
 if name=='refresh_prototypes02.py':
  assert 'baseline-after01' in t or 'baseline-after03' in t
  t=t.replace('baseline-after01','baseline-after03')
 else: assert name=='update_prototype_measurement02.py'
 p.write_text(t,newline='\n')
temp=R/'temp';temp.mkdir(exist_ok=True)
env=dict(os.environ,TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),PYTHONDONTWRITEBYTECODE='1',MKA_CHECK_WORK_ROOT=str(R),MKA_CHECK_BUILD_DIR=str(R/'build'),SDL_AUDIODRIVER='dummy',OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='3')
compiler=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
steps=[
 ('notifications-falsification',[F/'tools/research/verify_native_renderer_notifications.py','--build-dir',R/'build','--work-dir',R/'notifications-falsification03','--compiler',compiler]),
 ('auxiliary-falsification',[R/'run_auxiliary_falsification01.py']),
 ('auxiliary-independent-recheck',[R/'independent_falsification_recheck01.py']),
 ('prototype-refresh',[R/'refresh_prototypes02.py']),('prototype-measurement',[R/'update_prototype_measurement02.py']),
 ('preserved-evidence-lines',[R/'relocate_preserved_evidence01.py','--apply']),
 ('ledger-generation',[P/'tools/research/generate_ledgers.py','--bounded']),
 ('sync-before-gates',[P/'tools/research/sync_verify.py','--sync-to-fork']),
 ('all',[F/'tools/research/run_check.py',R/'all-01','all']),
 ('headless',[F/'tools/research/run_check.py',R/'headless-01','headless']),
 ('negative',[F/'tools/research/run_check.py',R/'negative-01','negative']),
 ('validation',[R/'run_validation01.py']),('source-audit',[R/'source_audit01.py'])]
rows=[]
for name,args in steps:
 assert shutil.disk_usage(R).free>=12*(1<<30)
 if name=='validation':
  script=P/'research/runs/test_full_existence_validation.py';h=hashlib.sha256(script.read_bytes()).hexdigest()
  t=(R/'run_validation01.py').read_text();assert h in t,'Reference-only relocation changed checker pin; review before adapting'
 argv=list(map(str,[sys.executable,'-B',*args]));log=R/(name+'-driver02.log');started=time.monotonic()
 with log.open('xb') as stream: run=subprocess.run(argv,cwd=P,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=2400,creationflags=subprocess.CREATE_NO_WINDOW)
 rows.append(dict(name=name,argv=argv,exit_code=run.returncode,log=str(log),seconds=time.monotonic()-started))
 (R/'FOLLOWUP_PROGRESS02.json').write_text(json.dumps(rows,indent=2)+'\n',newline='\n')
 print(name,run.returncode,flush=True)
 if run.returncode: print(log.read_text(errors='replace')[-3000:],flush=True);raise SystemExit(1)
print('PASS_FOLLOWUP_CHECKS',len(rows),flush=True)
