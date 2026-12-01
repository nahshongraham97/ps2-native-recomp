import hashlib,json,pathlib,subprocess,sys,time
R=pathlib.Path(r'D:\Codex\work\mkar-stageb-next-20261201\pipeline01')
argv=[sys.executable,'-B',str(R/'refresh_verification03.py')];start=time.monotonic()
with (R/'legacy-refresh03.stdout.log').open('w') as out,(R/'legacy-refresh03.stderr.log').open('w') as err:r=subprocess.run(argv,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
row={'status':'PASS' if r.returncode==0 else 'FAIL','argv':argv,'exit_code':r.returncode,'seconds':time.monotonic()-start,'controller_sha256':sha(R/'refresh_verification03.py'),'stdout_sha256':sha(R/'legacy-refresh03.stdout.log'),'stderr_sha256':sha(R/'legacy-refresh03.stderr.log')}
(R/'LEGACY_REFRESH03.json').write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(row));sys.exit(r.returncode)


