import ctypes,hashlib,json,os,pathlib,subprocess,sys,time
R=pathlib.Path(r'D:\Codex\work\mkar-stageb-next-20261201');O=R/'services-gates04';P=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';B=pathlib.Path(r'D:\Codex\work\mkar-pivot-20261201\build')
K=ctypes.windll.kernel32;K.GetCurrentProcess.restype=ctypes.c_void_p;K.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert K.SetProcessAffinityMask(K.GetCurrentProcess(),15)
env={k:v for k,v in os.environ.items()if not k.startswith(('PS2_','MKA_','SDL_'))}
temp=O/'post-temp';temp.mkdir(exist_ok=True);env.update(TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),PYTHONDONTWRITEBYTECODE='1',MKA_CHECK_WORK_ROOT=r'D:\Codex\work',MKA_CHECK_BUILD_DIR=str(B),XDG_CACHE_HOME=str(temp),CLANG_MODULE_CACHE_PATH=str(temp))
# Per-process Windows EOL recognition only; no persistent Git settings.
config_index=int(env.get('GIT_CONFIG_COUNT','0'));env['GIT_CONFIG_COUNT']=str(config_index+1);env[f'GIT_CONFIG_KEY_{config_index}']='core.whitespace';env[f'GIT_CONFIG_VALUE_{config_index}']='blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for name in sys.argv[1:]:
 if name in ('all','headless','negative'):
  output=R/(name+'-services04');assert not output.exists()
  argv=[sys.executable,'-B',str(F/'tools/research/run_check.py'),str(output),name]
 elif name=='lighting':
  output=R/'lighting01';output.mkdir();argv=[sys.executable,'-B',str(O/'verify_armory_lighting.py')]
 elif name=='validation':
  output=R/'validation-01';assert not output.exists();argv=[sys.executable,'-B',str(O/'run_validation01.py')]
 else:raise AssertionError(name)
 out=O/(name+'01.stdout.log');err=O/(name+'01.stderr.log');receipt=O/(name+'01.RESULT.json');assert not receipt.exists();start=time.monotonic()
 with out.open('w')as stdout,err.open('w')as stderr:
  p=subprocess.Popen(argv,cwd=F,env=env,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
  (O/(name+'01.STATUS.json')).write_text(json.dumps({'status':'RUNNING','pid':p.pid,'argv':argv},indent=2)+'\n')
  rc=p.wait()
 row={'status':'PASS'if rc==0 else'FAIL','argv':argv,'cwd':str(F),'exit_code':rc,'seconds':time.monotonic()-start,'stdout_sha256':sha(out),'stderr_sha256':sha(err),'output':str(output),'controller_sha256':sha(pathlib.Path(argv[2])),'environment':{'MKA_CHECK_WORK_ROOT':env['MKA_CHECK_WORK_ROOT'],'MKA_CHECK_BUILD_DIR':str(B),'TEMP':str(temp),'GIT_WHITESPACE_POLICY':env[f'GIT_CONFIG_VALUE_{config_index}']}}
 receipt.write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(row),flush=True)
 if rc:sys.exit(rc)


