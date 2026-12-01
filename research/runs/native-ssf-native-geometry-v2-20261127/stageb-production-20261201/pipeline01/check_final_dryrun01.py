import ctypes,hashlib,json,pathlib,subprocess,time
R=pathlib.Path(r'D:\Codex\work\mkar-stageb-next-20261201');B=pathlib.Path(r'D:\Codex\work\mkar-pivot-20261201/build');N=pathlib.Path(r'C:\Users\nahsh\MKPORT~1\ARMAGE~1\DEPEND~1\ninja/ninja.exe')
K=ctypes.windll.kernel32;K.GetCurrentProcess.restype=ctypes.c_void_p;K.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert K.SetProcessAffinityMask(K.GetCurrentProcess(),15)
targets=json.loads((R/'full-suite01/RESULT.json').read_text())['targets'];argv=[str(N),'-C',str(B),'-n','-v',*targets,'test_native_startup_missing_bindings']
p=R/'pipeline01';start=time.monotonic();out=p/'final-dryrun01.stdout.log';err=p/'final-dryrun01.stderr.log'
with out.open('w')as a,err.open('w')as b:q=subprocess.run(argv,stdout=a,stderr=b,creationflags=subprocess.CREATE_NO_WINDOW)
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
receipt=json.loads((R/'strict-proof02/V2_STAGE_B_RECEIPT.json').read_text());rows=[]
for item in receipt['checks']:
 k=item['name'];file={'v2-unit':'test_native_typed_v2.exe','v2-e2':'test_native_typed_v2_e2.exe','v2-retail':'test_native_typed_v2_retail.exe','native-object':'libmka_native_typed_v2_retail.a'}[k];old=item.get('binary_sha256',item.get('archive_sha256'));now=sha(B/file);rows.append(dict(name=k,old=old,current=now,matches=old==now))
obj={'status':'PASS'if q.returncode==0 else'FAIL','exit_code':q.returncode,'argv':argv,'seconds':time.monotonic()-start,'stdout_sha256':sha(out),'stderr_sha256':sha(err),'strict02_current_pin_comparison':rows,'all_strict02_pins_match':all(x['matches']for x in rows)}
(p/'FINAL_DRYRUN01.json').write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj));print(out.read_text()[-6000:])
