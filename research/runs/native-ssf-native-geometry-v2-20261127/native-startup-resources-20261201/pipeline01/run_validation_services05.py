from pathlib import Path
import json,ast,hashlib,sys,os,tempfile,traceback,ctypes,shutil
assert shutil.disk_usage('D:/').free>=12*(1<<30)
K=ctypes.windll.kernel32;K.GetCurrentProcess.restype=ctypes.c_void_p;K.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert K.SetProcessAffinityMask(K.GetCurrentProcess(),15)
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');O=R/'validation-services05';O.mkdir();T=O/'temp';T.mkdir()
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';script=P/'research/runs/test_full_existence_validation.py'
os.environ.update(TEMP=str(T),TMP=str(T),TMPDIR=str(T),PYTHONDONTWRITEBYTECODE='1',MKA_CHECK_WORK_ROOT=str(O),MKA_CHECK_BUILD_DIR=r'D:\Codex\work\mkar-pivot-20261201\build');tempfile.tempdir=str(T)
assert hashlib.sha256(script.read_bytes()).hexdigest()=='2eff935fdeb0d5137f456bd01be1b2989642cccf28a204a5b541b37d2b3b6ce2','Canonical validation checker changed since D-only preparation; refresh controller explicitly'
text=script.read_text();changes=[]
def replace(before,after):
 global text
 assert text.count(before)==1,(before,text.count(before));start=text.index(before);text=text.replace(before,after);changes.append(dict(before=before,after=after,start=start))
for name in ('empty','placeholder','bad_vec'):
 replace('REPO / "research" / "test_vectors" / "_temp_'+name+'.json"','Path('+repr(str(T/('_temp_'+name+'.json')))+')')
replace('scratch = FORK_ROOT / "build/oracle-telemetry"','scratch = Path('+repr(str(T))+')')
replace('temp_root = (FORK_ROOT / "b/check-temp").resolve()','temp_root = Path('+repr(str(T))+').resolve()')
replace('temp_root.is_relative_to(FORK_ROOT.resolve()) and temp_root != FORK_ROOT.resolve()','temp_root.is_relative_to(Path('+repr(str(O))+')) and temp_root != Path('+repr(str(O))+')')
replace('dir=FORK_ROOT / "build/oracle-telemetry"','dir=Path('+repr(str(T))+')')
replace('dir=REPO / "external/forks/ps2-native-recomp/build/oracle-telemetry"','dir=Path('+repr(str(T))+')')
restored=text
for change in reversed(changes):
 start=change['start'];assert restored[start:start+len(change['after'])]==change['after'];restored=restored[:start]+change['before']+restored[start+len(change['after']):]
assert ast.dump(ast.parse(restored))==ast.dump(ast.parse(script.read_text()))
(O/'ADAPTED.py').write_text(text,newline='\n');(O/'ADAPTER.json').write_text(json.dumps(dict(original=str(script),original_sha256=hashlib.sha256(script.read_bytes()).hexdigest(),changes=changes,AST_reversed_exact=True,scope='Only disposable path expressions and their matching containment boundary use D; all semantic checks/assertions unchanged.'),indent=2)+'\n',newline='\n')
before={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(event,args):
 if event!='open':return
 path,mode,flags=args
 if not isinstance(path,(str,bytes,os.PathLike)) or not ((isinstance(mode,str) and any(x in mode for x in 'wax+')) or flags&(os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_RDWR)):return
 if os.fsdecode(path).lower() in ('nul','\\\\.\\nul'):return
 path=Path(path).resolve()
 if path.is_relative_to(O):return
 assert path.is_relative_to(P) and path.is_file() and not any(x in path.parts for x in ('r192-hooks','private-inputs','states')),'Validation new/protected C: write refused: '+str(path)
 if str(path) not in before:before[str(path)]=sha(path)
sys.addaudithook(audit);sys.argv=[str(script)];status='PASS'

try:exec(compile(text,str(script),'exec'),{'__file__':str(script),'__name__':'__main__'})
except BaseException:status='FAIL_PRESERVED';traceback.print_exc()
after={p:sha(Path(p))for p in before};unchanged=before==after
(O/'RESULT.json').write_text(json.dumps(dict(status=status if unchanged else 'FAIL_RESTORE',existing_c_files_before=before,existing_c_files_after=after,all_temporary_c_writes_restored=unchanged,original_checker_sha256=sha(script),adapted_sha256=sha(O/'ADAPTED.py'),scope='Canonical assertions unchanged. Only temporary path expressions relocated via reversible AST-checked adapter; no obsolete generation prohibition.'),indent=2)+'\n',newline='\n')
assert status=='PASS'and unchanged
