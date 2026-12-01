"""Execute canonical run_check source; clamp only its build -j4 to approved -j3."""
from pathlib import Path
import hashlib,json,subprocess,sys
S=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp\tools\research\run_check.py')
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201/pipeline01');original=subprocess.Popen;changes=[];code=S.read_bytes()
def bounded(args,*a,**kw):
 mapped=args
 if isinstance(args,(list,tuple))and '--build'in args and Path(str(args[0])).name.casefold()in('cmake.exe','cmake'):
  mapped=[('-j3'if str(x)=='-j4'else x)for x in args]
  if list(mapped)!=list(args):changes.append({'original':list(map(str,args)),'actual':list(map(str,mapped)),'scope':'Only build parallelism; original canonical semantic assertions unchanged.'})
 return original(mapped,*a,**kw)
subprocess.Popen=bounded
phase=sys.argv[-1];sys.argv=[str(S),*sys.argv[1:]];sys.path.insert(0,str(S.parent))
try:exec(compile(code,str(S),'exec'),{'__file__':str(S),'__name__':'__main__'})
finally:
 subprocess.Popen=original
 (R/(phase+'01.RESOURCE_ADAPTER.json')).write_text(json.dumps({'canonical_script':str(S),'canonical_sha256':hashlib.sha256(code).hexdigest(),'source_bytes_unchanged':S.read_bytes()==code,'process_resource_changes':changes},indent=2)+'\n')
