import ctypes,datetime,hashlib,json,os,pathlib,shutil,subprocess,sys,time
R=pathlib.Path(r'D:\Codex\work\mkar-stageb-next-20261201\focused02')
F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
B=pathlib.Path(r'D:\Codex\work\mkar-pivot-20261201\build')
N=pathlib.Path(r'C:\Users\nahsh\MKPORT~1\ARMAGE~1\DEPEND~1\ninja\ninja.exe')
K=ctypes.windll.kernel32;K.GetCurrentProcess.restype=ctypes.c_void_p;K.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert K.SetProcessAffinityMask(K.GetCurrentProcess(),15)
assert shutil.disk_usage('D:/').free>=12*(1<<30)
(R/'temp').mkdir(exist_ok=True)
env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1',XDG_CACHE_HOME=str(R/'temp'),CLANG_MODULE_CACHE_PATH=str(R/'temp'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot():
 return {str(p.relative_to(F)).replace('\\','/'):sha(p) for d in ('runtime','tests','cmake','recomp','tools/research') for p in (F/d).rglob('*') if p.is_file() and p.suffix in ('.hpp','.cpp','.h','.c','.cmake','.py')}
if not (R/'SOURCE_BEFORE.json').exists():(R/'SOURCE_BEFORE.json').write_text(json.dumps(snapshot(),indent=2)+'\n')
targets=sys.argv[2:]
argv=[str(N),'-C',str(B),'-j3','-v',*targets]
name=sys.argv[1];start=time.monotonic()
with (R/(name+'.stdout.log')).open('w') as out,(R/(name+'.stderr.log')).open('w') as err:
 p=subprocess.Popen(argv,cwd=F,env=env,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
 (R/(name+'.STATUS.json')).write_text(json.dumps({'status':'RUNNING','pid':p.pid,'argv':argv,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\n')
 rc=p.wait()
res={'schema':'mkar.stageb.focused-build.v1','status':'PASS' if rc==0 else 'FAIL','exit_code':rc,'argv':argv,'seconds':time.monotonic()-start,'build_dir':str(B),'incremental_retained_build':True,'stdout_sha256':sha(R/(name+'.stdout.log')),'stderr_sha256':sha(R/(name+'.stderr.log'))}
(R/(name+'.RESULT.json')).write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps(res),flush=True);sys.exit(rc)

