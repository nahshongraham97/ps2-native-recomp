"""Same authenticatedSSF catalogue, read-only existing parser view for common-light trace."""
from pathlib import Path
import hashlib,json,os,subprocess
D=Path(__file__).parent
directory=json.loads((D/'SSF_DIRECTORY.json').read_bytes());catalogue=json.loads((D/'ELF_SSF_NAME_JOINS.json').read_bytes())
row=next(r for r in directory['sections'] if r['name']=='armory_fx.mko')
named=next(r for r in catalogue['entries'] if r['filename']=='armory_fx.mko')
assert row['type']==2 and row['offset']==named['offset'] and row['size']==named['size']
pak=Path(directory['pak']['path']);absolute=directory['member']['offset']+row['offset']
with pak.open('rb') as stream:stream.seek(absolute);raw=stream.read(row['size'])
assert hashlib.sha256(raw).hexdigest()==row['sha256']
path=D/'armory_fx.mko';assert not path.exists();path.write_bytes(raw)
C=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64')
O=D/'armory-fx-view-01';O.mkdir();(O/'data').mkdir()
defs=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\forks\mkoasm/data/mka_def.txt')
(O/'data/mka_def.txt').write_bytes(defs.read_bytes())
env=dict(os.environ,TEMP=str(O),TMP=str(O),TMPDIR=str(O),PYTHONDONTWRITEBYTECODE='1')
env['PATH']=str(C/'i686-w64-mingw32/bin')+os.pathsep+str(C/'bin')+os.pathsep+env.get('PATH','')
exe=D/'build-mkoasm-01/mkoasm-x86.exe';argv=[str(exe),'-m','mka','-v',str(path)]
p=subprocess.run(argv,cwd=O,env=env,capture_output=True,timeout=30)
(O/'stdout.log').write_bytes(p.stdout);(O/'stderr.log').write_bytes(p.stderr)
result=dict(status='AUTHENTIC_ARMORY_FX_VIEW_ONLY',argv=argv,exit_code=p.returncode,input_sha256=hashlib.sha256(raw).hexdigest(),
    offset_in_pak=absolute,bytes=len(raw),catalogue=named,script_execution=False,oracle_runs=0)
(O/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['status'],p.returncode,len(raw),result['input_sha256'])
for line in p.stdout.decode(errors='replace').splitlines():
    if any(word in line.lower() for word in ('light','ambient','fire','furnace','torch','lava')):print(line)
