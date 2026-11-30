"""Read-only -v mode, whose source has been inspected; no extractor invocation."""
from pathlib import Path
import hashlib,json,os,subprocess
D=Path(__file__).parent
C=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64')
exe=D/'build-mkoasm-01/mkoasm-x86.exe'
O=D/'mkoasm-view-01';O.mkdir();(O/'data').mkdir()
defs=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\forks\mkoasm/data/mka_def.txt')
(O/'data/mka_def.txt').write_bytes(defs.read_bytes())
env=dict(os.environ,TEMP=str(O),TMP=str(O),TMPDIR=str(O),PYTHONDONTWRITEBYTECODE='1')
env['PATH']=str(C/'i686-w64-mingw32/bin')+os.pathsep+str(C/'bin')+os.pathsep+env.get('PATH','')
argv=[str(exe),'-m','mka','-v',str(D/'armory.mko')]
p=subprocess.run(argv,cwd=O,env=env,capture_output=True,timeout=30)
(O/'stdout.log').write_bytes(p.stdout);(O/'stderr.log').write_bytes(p.stderr)
result=dict(argv=argv,exit_code=p.returncode,executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
            input_sha256=hashlib.sha256((D/'armory.mko').read_bytes()).hexdigest(),expected_view_mode='no extracted variables or source mutations')
(O/'RUN.json').write_text(json.dumps(result,indent=2)+'\n')
print('EXIT',p.returncode)
print(p.stdout.decode(errors='replace'))
