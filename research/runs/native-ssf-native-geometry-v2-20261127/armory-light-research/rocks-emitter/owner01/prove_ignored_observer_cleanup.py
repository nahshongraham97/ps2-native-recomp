import pathlib,json,subprocess,hashlib,os,ctypes
b=pathlib.Path(__file__).resolve().parent;r=b/'observer-ignored-refusal-plant01';r.mkdir(exist_ok=False)
ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(),16)
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
receipt=json.loads((b/'private-run03/BUILD_RESULT.json').read_text());cmd=receipt['commands'][-1]['argv'];cmd=[v.replace(str(b/'private-run03/owner.obj'),str(b/'private-run02/owner.obj')).replace(str(b/'private-run03/test.exe'),str(r/'old-ignored-cleanup.exe')) for v in cmd]
for p in receipt['libraries_after']:assert pin(pathlib.Path(p['path']))==p
with (r/'link.stdout.log').open('w') as out,(r/'link.stderr.log').open('w') as err:p=subprocess.run(cmd,cwd=b.parent/'build',stdout=out,stderr=err)
assert p.returncode==0
exe=r/'old-ignored-cleanup.exe';env=dict(os.environ);env.update(TEMP=str(b/'temp'),TMP=str(b/'temp'));env['PATH']=str(b.parent/'build')+os.pathsep+str(pathlib.Path(cmd[0]).parent)+os.pathsep+env['PATH']
args=[str(exe),r'D:\Codex\work\mkar-retail-light-producers-20261130\gpu-content01']
with (r/'run.stdout.log').open('w') as out,(r/'run.stderr.log').open('w') as err:p=subprocess.run(args,cwd=r,env=env,stdout=out,stderr=err,timeout=120)
result={'scope':'Previous actual private-run02 owner object (ignored observer cleanup refusal) linked to NEW private-run03 portable test. No source mutation or canonical build.','expected':'nonzero exit at exact actual-observer-cleanup refusal assertion','link_argv':cmd,'run_argv':args,'run_exit':p.returncode,'old_owner_source':pin(b/'private-run02/owner.measured.cpp'),'new_test_source':pin(b/'proposal/tests/test_retail_armory_rocks_smoke.cpp'),'binary':pin(exe),'stdout':pin(r/'run.stdout.log'),'stderr':pin(r/'run.stderr.log'),'library_pins_unchanged':all(pin(pathlib.Path(x['path']))==x for x in receipt['libraries_after'])}
(r/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print('PLANT_EXIT',p.returncode);print((r/'run.stderr.log').read_text());assert p.returncode==1 and 'smoke observer cleanup refusal must propagate named failure instead of reporting success' in (r/'run.stderr.log').read_text();assert result['library_pins_unchanged']
