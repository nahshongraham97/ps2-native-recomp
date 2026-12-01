from pathlib import Path
import subprocess,os,json,hashlib
r=Path(r'D:\Codex\work\mkar-stageb-next-20261201');p=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');f=p/'external/forks/ps2-native-recomp';rel='research/ledger/functions.csv'
def snap(root):
 q=root/rel;return dict(sha256=hashlib.sha256(q.read_bytes()).hexdigest(),mtime_ns=q.stat().st_mtime_ns)
before={str(root):snap(root)for root in(p,f)}
env=dict(os.environ,TEMP=str(r/'verification03/temp'),TMP=str(r/'verification03/temp'),PYTHONDONTWRITEBYTECODE='1')
x=subprocess.run(['python','-B',str(p/'tools/research/generate_ledgers.py'),'--bounded'],env=env,capture_output=True)
(r/'pipeline01/bounded-ledger05.stdout.log').write_bytes(x.stdout);(r/'pipeline01/bounded-ledger05.stderr.log').write_bytes(x.stderr)
assert x.returncode==0,x.stderr.decode()
after={str(root):snap(root)for root in(p,f)};assert before==after
(r/'pipeline01/CATALOGUE_MTIME_IDEMPOTENCE02.json').write_text(json.dumps(dict(status='PASS',before=before,after=after,ledger_generator_sha256=hashlib.sha256((p/'tools/research/generate_ledgers.py').read_bytes()).hexdigest(),exit_code=x.returncode),indent=2)+'\n',newline='\n')
print('BOUNDED_LEDGER_PASS_IDENTICAL_CATALOGUE_BYTES_AND_MTIMES')
