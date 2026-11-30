from pathlib import Path
import hashlib,json,shutil
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\wall-visibility01')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
receipt=R/'prototype-refresh-02/VERIFICATION.json'
proof=R/'build/native-overlay-initializers/transform_proof.json'
data=json.loads(receipt.read_bytes())
assert data['status']=='PASS' and data['proof_sha256']==sha(proof)
assert len(data['functions'])==2
O=R/'ledger-measurement-before-01';O.mkdir()
name='research/ledger/aot_coverage_inventory.json'
assert sha(P/name)==sha(F/name)
shutil.copyfile(P/name,O/'aot_coverage_inventory.json')
d=json.loads((P/name).read_bytes())
assert d['memory_abi_transform']['transformed_count']==2
assert d['memory_abi_transform']['functions']==data['functions']
d['memory_abi_transform']['measurement']=dict(proof_path=str(proof),proof_sha256=sha(proof),
    receipt_path=str(receipt),receipt_sha256=sha(receipt),external_build_dir=str(R/'build'))
for base in [P,F]:(base/name).write_text(json.dumps(d,indent=2)+'\n',newline='\n')
print('UPDATED_SAME_TWO_PROTOTYPE_MEASUREMENT_NO_CREDIT_CHANGE')
