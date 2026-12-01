import ctypes,hashlib,json,os,pathlib,shutil,subprocess,sys,time
R=pathlib.Path(r'D:\Codex\work\mkar-stageb-next-20261201');O=R/'pipeline01';B=pathlib.Path(r'D:\Codex\work\mkar-pivot-20261201/build');F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation/external/forks/ps2-native-recomp')
K=ctypes.windll.kernel32;K.GetCurrentProcess.restype=ctypes.c_void_p;K.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert K.SetProcessAffinityMask(K.GetCurrentProcess(),15)
env=dict(os.environ,TEMP=str(R/'full-suite01/temp'),TMP=str(R/'full-suite01/temp'),TMPDIR=str(R/'full-suite01/temp'),PYTHONDONTWRITEBYTECODE='1')
argv=[sys.executable,'-B',str(F/'tools/research/verify_native_typed_v2.py'),'--build-dir',str(B),'--write-receipts'];start=time.monotonic()
with(O/'strict-refresh03.stdout.log').open('w')as out,(O/'strict-refresh03.stderr.log').open('w')as err:r=subprocess.run(argv,cwd=F,env=env,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
row={'status':'PASS'if r.returncode==0 else'FAIL','argv':argv,'exit_code':r.returncode,'seconds':time.monotonic()-start,'stdout_sha256':sha(O/'strict-refresh03.stdout.log'),'stderr_sha256':sha(O/'strict-refresh03.stderr.log')}
assert r.returncode==0,row
dest=R/'strict-proof03';dest.mkdir()
for leaf in('V2_STAGE_B_PROOF.json','V2_STAGE_B_RECEIPT.json'):shutil.copyfile(B.parent/'verification'/leaf,dest/leaf)
row['preserved']=[{'path':str(p),'sha256':sha(p)}for p in dest.iterdir()];(O/'STRICT_REFRESH03.json').write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(row))

