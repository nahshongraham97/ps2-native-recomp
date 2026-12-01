"""Preserve preliminary metadata; correct its two non-CPP text-scope entries."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;O=R/'focused-01'
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
old=json.loads((O/'PRECONFIGURE_CPP_DELTA01.json').read_bytes())
excluded=[x for x in old['changes'] if x['path']!='CMakeLists.txt' and Path(x['path']).suffix=='.txt']
assert {x['path'] for x in excluded}=={'recomp/mkarmageddon_all_entries.txt','recomp/mkarmageddon_entries.txt'}
verified=[]
for row in excluded:
 current=pin(F/row['path']);assert current['sha256']==row['prechange_sha256']
 verified.append(dict(path=row['path'],current=current,actual_unchanged=True))
new=dict(reference=old['reference'],changes=[x for x in old['changes'] if x not in excluded],supersedes=pin(O/'PRECONFIGURE_CPP_DELTA01.json'),correction='Preliminary CPP-only delta accidentally treated two non-CPP seed .txt files, absent from that CPP snapshot by design, as removed. Both actual files still exist and hash-match prechange. This is a metadata scope correction, no source/input/build/test mutation.',excluded_non_cpp_inputs_verified_unchanged=verified,scope=old['scope'])
(O/'PRECONFIGURE_CPP_DELTA02.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(corrected=pin(O/'PRECONFIGURE_CPP_DELTA02.json'),correct_cpp_delta_rows=len(new['changes']),source_input_changes=0),indent=2))
