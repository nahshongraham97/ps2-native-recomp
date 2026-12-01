from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;F=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/external/forks/ps2-native-recomp')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
proposal=R/'motion01/proposal';expected={
 'runtime/include/mka/retail_armory_rocks_motion.hpp':'8535ad0db1f1a056f6dfbebbbf3b916bbf5456719d1202a9e142ca49b3ee3ec1',
 'runtime/src/native/retail_armory_rocks_motion.cpp':'9d795bf4885ae1bde8c03df13fc0d093ea12e5e426f259c5e9cef3ee454a114a',
 'tests/test_retail_armory_rocks_motion.cpp':'8f7c3c56b42bf6a2f3c80bd29b8bfa9ca3ca59b0f0a934ff76883fc878410e7f'}
receipt=json.loads((R/'motion01/MOTION_COMPARISON_RESULT.json').read_bytes());assert receipt['status']=='PASS'
for rel,wanted in expected.items():
 source=proposal/rel;dest=F/rel;assert sha(source)==wanted and not dest.exists(),rel
 assert b'\r\r\n'not in source.read_bytes()
for rel in expected:(F/rel).write_bytes((proposal/rel).read_bytes())
out=dict(status='ADOPTED_EXACT_BYTES_CONNECTED_CMAKE_BUILD_PENDING',files=[pin(F/rel)for rel in expected],prior_private_comparison=pin(R/'motion01/MOTION_COMPARISON_RESULT.json'),scope='Typed closed particle programs and source position projection. Full transform basis, emitter control, smoke and actual scene/GPU integration remain required. No native admission/credit.')
(R/'MOTION_ADOPTION01.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n')
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes());d['native_armory_rocks_emitter_20261130']['motion_adoption']=out;p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
print(out['status'])
