from pathlib import Path
import ctypes,json,os,subprocess,sys,time
W=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
kernel=ctypes.windll.kernel32;kernel.GetCurrentProcess.restype=ctypes.c_void_p;kernel.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert kernel.SetProcessAffinityMask(kernel.GetCurrentProcess(),15)
T=W/'regression-temp02';T.mkdir()
env={k:v for k,v in os.environ.items()if not k.startswith(('PS2_','MKA_','SDL_'))}
env.update(TEMP=str(T),TMP=str(T),TMPDIR=str(T),XDG_CACHE_HOME=str(T),PYTHONDONTWRITEBYTECODE='1',MKA_CHECK_BUILD_DIR=str(W/'build'),MKA_CHECK_WORK_ROOT=str(W),SDL_AUDIODRIVER='dummy',OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='4')
steps=[('baseline-driver02.log',[sys.executable,'-B',str(W/'baseline-02/run_baseline.py')])]
steps += [(phase+'-driver02.log',[sys.executable,'-B',str(P/'tools/research/run_check.py'),str(W/(phase+'-02')),phase])for phase in ('all','headless','negative')]
steps += [('prototype-driver02.log',[sys.executable,'-B',str(W/'refresh_prototypes02.py')])]
records=[]
for log,argv in steps:
 start=time.monotonic()
 with (W/log).open('xb')as out:
  x=subprocess.run(argv,cwd=P,env=env,stdout=out,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 row=dict(argv=argv,exit=x.returncode,seconds=time.monotonic()-start,log=str(W/log));records.append(row)
 (W/'REGRESSION_PROGRESS02.json').write_text(json.dumps(records,indent=2)+'\n',newline='\n')
 assert x.returncode==0,(log,x.returncode)
 print('PASS',log,flush=True)
print('PASS_CURRENT_NATIVE_REGRESSION_AND_PROTOTYPES',flush=True)
