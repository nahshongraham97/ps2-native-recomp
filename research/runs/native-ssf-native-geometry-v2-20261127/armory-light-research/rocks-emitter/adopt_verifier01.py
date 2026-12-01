from pathlib import Path
import hashlib,json,ast
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
m=json.loads((R/'model01/verifier16/EXTENSION_RECEIPT16.json').read_bytes());src=Path(m['driver']['path'])
assert hashlib.sha256(src.read_bytes()).hexdigest()==m['driver']['sha256'];ast.parse(src.read_bytes())
dst=F/'tools/research/verify_native_ssf_animation.py';before=dst.read_bytes()
(R/'model01/verifier16/canonical-before-adoption.py').write_bytes(before)
dst.write_bytes(src.read_bytes())
(R/'FALSIFIER_EXTENSION_ADOPTION01.json').write_text(json.dumps({'status':'REVIEWED_STRICT_ALLOWLIST_EXTENSION_ADOPTED','before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':m['driver']['sha256'],'scope':'No schema/object/fixture guard weakened. GPU still fails absent canonical fixture/receipt. Numeric/Owner execution pending.'},indent=2)+'\n',newline='\n')
print('Adopted strict exact-client falsifier extension')

