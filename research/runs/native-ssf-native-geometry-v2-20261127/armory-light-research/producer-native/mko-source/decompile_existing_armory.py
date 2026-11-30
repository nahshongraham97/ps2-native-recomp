"""Inspect bytecode through the unchanged tool; never execute script functions."""
from pathlib import Path
import hashlib,json,os,re,subprocess
D=Path(__file__).parent
C=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64')
exe=D/'build-mkoasm-01/mkoasm-x86.exe'
O=D/'decomp-01';O.mkdir();(O/'data').mkdir()
meta=json.loads((D/'MKO_PARSER_METADATA.json').read_text())
assert all(re.fullmatch('[A-Za-z0-9_]+',v['name']) for v in meta['variables']+meta['functions'])
defs=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\forks\mkoasm/data/mka_def.txt')
(O/'data/mka_def.txt').write_bytes(defs.read_bytes())
env=dict(os.environ,TEMP=str(O),TMP=str(O),TMPDIR=str(O),PYTHONDONTWRITEBYTECODE='1')
env['PATH']=str(C/'i686-w64-mingw32/bin')+os.pathsep+str(C/'bin')+os.pathsep+env.get('PATH','')
argv=[str(exe),'-m','mka','-d',str(D/'armory.mko')]
p=subprocess.run(argv,cwd=O,env=env,capture_output=True,timeout=60)
(O/'stdout.log').write_bytes(p.stdout);(O/'stderr.log').write_bytes(p.stderr)
logs=p.stdout+p.stderr
result=dict(argv=argv,exit_code=p.returncode,executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
            input_sha256=hashlib.sha256((D/'armory.mko').read_bytes()).hexdigest(),errors=logs.count(b'ERROR'),warnings=logs.count(b'WARNING'),
            decompiled_functions=len(list((O/'armory/decompiled').glob('*'))),script_execution=False,oracle_runs=0,
            authority='Decompiler output is orientation, original bytecode and native function-table consumers must support any behavioral claim.')
(O/'RUN.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
