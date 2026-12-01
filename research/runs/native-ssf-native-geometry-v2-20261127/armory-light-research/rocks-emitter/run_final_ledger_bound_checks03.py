from pathlib import Path
import os,subprocess,sys
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
O=R/'baseline-03';O.mkdir();(O/'run_baseline.py').write_bytes((R/'baseline-02/run_baseline.py').read_bytes())
for src,dst,changes in [
 ('refresh_prototypes02.py','refresh_prototypes03.py',[('baseline-02','baseline-03'),('prototype-refresh-02','prototype-refresh-03')]),
 ('update_prototype_measurement02.py','update_prototype_measurement03.py',[('prototype-refresh-02','prototype-refresh-03'),('ledger-measurement-before-01','ledger-measurement-before-03')]),
 ('run_validation04.py','run_validation05.py',[('validation-03','validation-04')]),
 ('final_gates01.py','final_gates02.py',[('baseline-02','baseline-03'),('prototype-refresh-02','prototype-refresh-03'),('validation-03','validation-04'),("R/'final-gates01'","R/'final-gates02'")]),
 ('publish_checkpoint.py','publish_checkpoint03.py',[('baseline-02','baseline-03'),('final-gates01','final-gates02')]),
 ('seal_source.py','seal_source03.py',[('baseline-02','baseline-03'),('final-gates01','final-gates02')])]:
 text=(R/src).read_text()
 for a,b in changes:text=text.replace(a,b)
 (R/dst).write_text(text,newline='\n')
env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1')
for name,args,cwd in [
 ('sync-final',[P/'tools/research/sync_verify.py','--sync-to-fork'],P),
 ('baseline03',[O/'run_baseline.py'],P),
 ('prototypes03',[R/'refresh_prototypes03.py'],P),
 ('prototype-measurement03',[R/'update_prototype_measurement03.py'],P),
 ('validation04',[R/'run_validation05.py'],P),
 ('gates02',[R/'final_gates02.py'],P)]:
 with (R/(name+'-driver.log')).open('wb')as log:x=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT)
 print(name,x.returncode,flush=True);assert x.returncode==0,name

