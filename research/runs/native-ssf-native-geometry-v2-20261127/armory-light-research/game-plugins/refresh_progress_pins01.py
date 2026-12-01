from pathlib import Path
import json,re,hashlib,sys
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
sha,tag=sys.argv[1:3];assert re.fullmatch('[0-9a-f]{40}',sha)
pattern=r'(\*\*Verified Fork Commit\*\*: \[\x60)[0-9a-f]{8}(\x60\]\(https://github.com/nahshongraham97/ps2-native-recomp/commit/)[0-9a-f]{40}(\))'
rows=[]
for root in(P,F):
 for name in('README.md','PORT_STATUS.md','TASK_BOARD.md'):
  p=root/name;before=p.read_text();after,count=re.subn(pattern,lambda m:m[1]+sha[:8]+m[2]+sha+m[3],before)
  assert count==1,p;p.write_text(after,newline='\n');rows.append(dict(path=str(p),before_sha256=hashlib.sha256(before.encode()).hexdigest(),after_sha256=hashlib.sha256(after.encode()).hexdigest()))
(R/(tag+'-PROGRESS_PIN_REFRESH.json')).write_text(json.dumps(dict(source_and_evidence_commit=sha,rows=rows,scope='Pin-only field update; source/evidence commit can precede finalpin-only main head. No credit change.'),indent=2)+'\n',newline='\n')
