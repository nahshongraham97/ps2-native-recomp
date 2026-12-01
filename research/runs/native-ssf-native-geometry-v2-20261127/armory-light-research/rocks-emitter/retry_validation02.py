from pathlib import Path
import os,subprocess,sys
E=Path(__file__).resolve().parent
text=(E/'run_validation02.py').read_text().replace("validation-01","validation-02")
(E/'run_validation03.py').write_text(text,newline='\n')
env=dict(os.environ,TEMP=str(E/'temp'),TMP=str(E/'temp'),PYTHONDONTWRITEBYTECODE='1')
with (E/'validation-driver02.log').open('wb')as log:
 r=subprocess.run([sys.executable,'-B',str(E/'run_validation03.py')],env=env,stdout=log,stderr=subprocess.STDOUT)
print('validation',r.returncode,flush=True);assert r.returncode==0

