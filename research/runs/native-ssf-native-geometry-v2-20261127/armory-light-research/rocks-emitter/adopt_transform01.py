from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;F=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/external/forks/ps2-native-recomp');B=R/'motion01/basis01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
expected={
 'runtime/include/mka/retail_armory_rocks_transform.hpp':'16388ec5b14728f6f105af6c22ce470a5933a9724841df95496f8efd933bc12a',
 'runtime/src/native/retail_armory_rocks_transform.cpp':'24d54e8623791f240f2d6af0a3d7b854c11e112132f692c97dec216428f1fbf9',
 'tests/test_retail_armory_rocks_transform.cpp':'ca4b3b1fc51f39c2391dd027552ad43bca8dadf223483667ecc94be828728bcf'}
receipt=json.loads((B/'TRANSFORM_COMPARISON_RESULT.json').read_bytes());assert receipt['status']=='PASS'
for rel,wanted in expected.items():
 source=B/'proposal'/rel;dest=F/rel;assert sha(source)==wanted and not dest.exists(),rel
 assert b'\r\r\n'not in source.read_bytes()
for rel in expected:(F/rel).write_bytes((B/'proposal'/rel).read_bytes())
out=dict(status='ADOPTED_EXACT_BYTES_CONNECTED_CMAKE_BUILD_PENDING',files=[pin(F/rel)for rel in expected],private_comparison=pin(B/'TRANSFORM_COMPARISON_RESULT.json'),reference_freeze=pin(B/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),scope='Full157F40/158050 native mathematical affine/low2properties against retainedAOT policy;5547referencecases in3hostroundingmodes. No sourcepadding/cachebits or physicalEE/wholefunction/nativeadmission/credit. Formal all-entropy particle-lifetime bound separate from measured40trajectories.')
(R/'TRANSFORM_ADOPTION01.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n')
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes());d['native_armory_rocks_emitter_20261130']['transform_adoption']=out;p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
print(out['status'])
