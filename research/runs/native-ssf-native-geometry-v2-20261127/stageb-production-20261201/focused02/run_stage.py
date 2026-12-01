import ctypes,hashlib,json,os,pathlib,subprocess,time,sys
R=pathlib.Path(r'D:\Codex\work\mkar-stageb-next-20261201\focused02');B=pathlib.Path(r'D:\Codex\work\mkar-pivot-20261201\build');P=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';E=P/'research/inputs/SLUS_214.10'
K=ctypes.windll.kernel32;K.GetCurrentProcess.restype=ctypes.c_void_p;K.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert K.SetProcessAffinityMask(K.GetCurrentProcess(),15)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy');env['PATH']=str(B)+os.pathsep+str(F/'third_party/sdl2/bin')+os.pathsep+env.get('PATH','')
cases={'unit':[str(B/'test_native_typed_v2.exe'),str(E),sha(E)],'e2':[str(B/'test_native_typed_v2_e2.exe'),str(E)],'retail':[str(B/'test_native_typed_v2_retail.exe')],'headless':[str(B/'test_native_headless_entry_run.exe')],'notifications':[str(B/'test_native_retail_renderer_notifications.exe')],'records':[str(B/'test_native_retail_game_records_main.exe'),str(P/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon')]}
cases['fog']=[str(B/'test_native_retail_scene_fog_reset.exe'),str(P/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon'),r'D:\Codex\work\mkar-retail-scene-reset-20261130\fog-reference01\cases.private.tsv']
cases['verifier']=[sys.executable,'-B',str(F/'tools/research/verify_native_typed_v2.py'),'--build-dir',str(B),'--write-receipts']
for name in sys.argv[1:]:
 argv=cases[name];start=time.monotonic()
 with (R/(name+'.stdout.log')).open('w') as out,(R/(name+'.stderr.log')).open('w') as err:r=subprocess.run(argv,cwd=F,env=env,stdout=out,stderr=err,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW)
 obj={'status':'PASS' if r.returncode==0 else 'FAIL','argv':argv,'exit_code':r.returncode,'seconds':time.monotonic()-start,'binary_sha256':sha(pathlib.Path(argv[0])),'stdout_sha256':sha(R/(name+'.stdout.log')),'stderr_sha256':sha(R/(name+'.stderr.log'))}
 (R/(name+'.RESULT.json')).write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj),flush=True)
 if r.returncode:sys.exit(r.returncode)




