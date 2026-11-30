"""Reflect existing parser fields; does not implement an alternate MKO parser."""
from pathlib import Path
import hashlib,json,os,subprocess
D=Path(__file__).parent
S=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\forks\mkoasm/mkoasm')
C=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64')
O=D/'mko-reflection-01';O.mkdir();(O/'temp').mkdir()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
pins=json.loads((D/'TOOL_SOURCE_PINS.json').read_text());assert all(sha(p)==h for p,h in pins.items())
compiler=C/'bin/i686-w64-mingw32-clang++.exe'
sources=['MKOReader.cpp','INIReader.cpp','code/FileFunctions.cpp','code/misc.cpp','code/MKODict.cpp','compiler/MKOCompiler.cpp','ini.c']
exe=O/'reflect_mko.exe'
argv=[str(compiler),'-std=c++17','-O0','-include','cstring','-include','cstdio','-Wno-ignored-pragmas','-I'+str(S),
      str(D/'reflect_mko.cpp'),*[str(S/p) for p in sources],'-o',str(exe)]
env=dict(os.environ,TEMP=str(O/'temp'),TMP=str(O/'temp'),TMPDIR=str(O/'temp'),CLANG_MODULE_CACHE_PATH=str(O/'temp'))
env['PATH']=str(C/'i686-w64-mingw32/bin')+os.pathsep+str(C/'bin')+os.pathsep+env.get('PATH','')
commands=[]
def command(argv,name):
    p=subprocess.run(argv,cwd=O,env=env,capture_output=True,timeout=120)
    (O/(name+'.stdout.log')).write_bytes(p.stdout);(O/(name+'.stderr.log')).write_bytes(p.stderr)
    commands.append(dict(argv=argv,exit_code=p.returncode,stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),stderr_sha256=hashlib.sha256(p.stderr).hexdigest()))
    assert p.returncode==0,(name,p.stderr.decode(errors='replace')[-1200:])
    return p
command(argv,'build')
p=command([str(exe),str(D/'armory.mko')],'run')
metadata=json.loads(p.stdout)
assert len(metadata['variables'])==59 and len(metadata['functions'])==44
(D/'MKO_PARSER_METADATA.json').write_text(json.dumps(metadata,indent=2)+'\n')
assert all(sha(p)==h for p,h in pins.items())
(O/'RESULT.json').write_text(json.dumps(dict(status='EXISTING_UNCHANGED_MKO_READER_REFLECTED',commands=commands,source_pins=pins,
    harness_sha256=sha(D/'reflect_mko.cpp'),binary_sha256=sha(exe),mko_sha256=sha(D/'armory.mko'),parser_core_mutations=0,oracle_runs=0),indent=2)+'\n')
print('EXISTING_UNCHANGED_MKO_READER_REFLECTED',metadata['data_base'],metadata['functions_base'])
print([(v['index'],v['name'],v['offset_bytes'],v['size'],v['links']) for v in metadata['variables'][:14]+metadata['variables'][27:29]])
