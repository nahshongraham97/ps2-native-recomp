import pathlib,subprocess,os,ctypes,time,hashlib,json
b=pathlib.Path(__file__).resolve().parent;run=b/'private-run03';exe=run/'test.exe'
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(),16)
env=dict(os.environ);env.update(TEMP=str(b/'temp'),TMP=str(b/'temp'),SDL_AUDIODRIVER='dummy',PYTHONDONTWRITEBYTECODE='1');env['PATH']=str(b.parent/'build')+os.pathsep+str(pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64\bin'))+os.pathsep+env['PATH']
args=[str(exe),r'D:\Codex\work\mkar-retail-light-producers-20261130\gpu-content01'];before=pin(exe);start=time.time()
with (run/'run.stdout.log').open('w') as out,(run/'run.stderr.log').open('w') as err:p=subprocess.run(args,cwd=run,env=env,stdout=out,stderr=err,timeout=120)
r={'scope':'Native fixed smoke resource component; retained-AOT numeric policy; diagnostic camera-facing geometry only. No original execution, GPU or whole-game claim.','argv':args,'cwd':str(run),'exit_code':p.returncode,'seconds':time.time()-start,'affinity_mask':16,'binary_before':before,'binary_after':pin(exe),'stdout':pin(run/'run.stdout.log'),'stderr':pin(run/'run.stderr.log'),'original_runs':0,'oracle_runs':0,'model_calls':0}
(run/'RUN_RESULT.json').write_text(json.dumps(r,indent=2)+'\n');print((run/'run.stdout.log').read_text(),(run/'run.stderr.log').read_text());raise SystemExit(p.returncode)
