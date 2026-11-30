"""Build unchanged upstream32-bit parser privately; no product target changes."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
S=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\forks\mkoasm/mkoasm')
C=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64')
D=Path(__file__).parent
O=D/'build-mkoasm-01';O.mkdir();(O/'temp').mkdir()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
pins=json.loads((D/'TOOL_SOURCE_PINS.json').read_text())
assert all(sha(p)==h for p,h in pins.items())
compiler=C/'bin/i686-w64-mingw32-clang++.exe'
sources=['mkoasm.cpp','MKOReader.cpp','INIReader.cpp','code/FileFunctions.cpp','code/misc.cpp','code/MKODict.cpp','compiler/MKOCompiler.cpp','ini.c']
argv=[str(compiler),'-std=c++17','-O0','-include','cstring','-include','cstdio','-Wno-ignored-pragmas',
      *[str(S/p) for p in sources],'-o',str(O/'mkoasm-x86.exe')]
env=dict(os.environ,TEMP=str(O/'temp'),TMP=str(O/'temp'),TMPDIR=str(O/'temp'),CLANG_MODULE_CACHE_PATH=str(O/'temp'))
env['PATH']=str(C/'bin')+os.pathsep+env.get('PATH','')
p=subprocess.run(argv,cwd=O,env=env,capture_output=True,timeout=120)
(O/'stdout.log').write_bytes(p.stdout);(O/'stderr.log').write_bytes(p.stderr)
result=dict(status='PASS' if p.returncode==0 else 'FAILED_PRESERVED',argv=argv,exit_code=p.returncode,compiler=dict(path=str(compiler),sha256=sha(compiler)),
            source_pins=pins,source_changes=[name for name,h in pins.items() if sha(name)!=h],
            executable=dict(path=str(O/'mkoasm-x86.exe'),sha256=sha(O/'mkoasm-x86.exe')) if p.returncode==0 else None,
            rationale='Existing inspected parentbuild_mko recipe,32-bit mode omitsLZ4 source because unchanged_M_X64-guarded parser excludesLZ4 support; no sourcepatches.',
            oracle_runs=0,product_link_changes=0)
(O/'BUILD.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(result['status'],p.returncode,p.stderr.decode(errors='replace')[-1600:])
