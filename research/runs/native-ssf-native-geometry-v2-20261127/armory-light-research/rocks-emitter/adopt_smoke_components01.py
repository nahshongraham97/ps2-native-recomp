from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;F=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/external/forks/ps2-native-recomp')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
groups=[('model01/definition08',{
 'runtime/include/mka/retail_armory_smoke_definition.hpp':'d3a2e663be2c963f3c779d80cc92dd4e6fdc34d76e7b84633ed29cf5f8e15d23',
 'runtime/src/native/retail_armory_smoke_definition.cpp':'db5f7fe058bb812ef8230cb16822ead7c640b452a30034abf718cd47c820e3a7',
 'tests/test_retail_armory_smoke_definition.cpp':'d02255ab564ae863c912396d867e0d54c023d234667237581d8ca88edeb990b1'},'verification01/RESULT.json'),('smoke-program01',{
 'runtime/include/mka/retail_armory_smoke_program.hpp':'559298207b82191eebe82ae5e6a8a3b30b4591664e8d04f5f96b2e949cf18e41',
 'runtime/src/native/retail_armory_smoke_program.cpp':'57ab2069e9cb9c06b4fe1e05db2cf319a4017fc8a274bbe66d926063ff4cdea0',
 'tests/test_retail_armory_smoke_program.cpp':'558ee59b15c5bbb1c84cfd295d2cb9d22b6c8935322c168fa58fa00324a61596'},'SMOKE_COMPARISON_RESULT.json'),('smoke-program01/rotation01',{
 'runtime/include/mka/retail_armory_smoke_rotation.hpp':'29d6cdf4c7b341798500bf76b0664528a473670bfbf0052c8e7d573b9b2b8d0c',
 'runtime/src/native/retail_armory_smoke_rotation.cpp':'3af60442c84b0eb52f8610a7c0e3aac48af740d59d607999407067d143638605',
 'tests/test_retail_armory_smoke_rotation.cpp':'cb2f88dfc69cecab968c203562891f694f97c9e23d4c3b128c8c61c7aa521f02'},'ROTATION_COMPARISON_RESULT.json')]
for base,files,receipt in groups:
 result=json.loads((R/base/receipt).read_bytes());assert result['status']in('PASS','PASS_PRIVATE_D_ONLY_PROPOSAL')
 for rel,wanted in files.items():
  source=R/base/'proposal'/rel;assert sha(source)==wanted and not(F/rel).exists(),rel
  assert b'\r\r\n'not in source.read_bytes()
for base,files,receipt in groups:
 for rel in files:(F/rel).write_bytes((R/base/'proposal'/rel).read_bytes())
out=dict(status='ADOPTED_EXACT_BYTES_CONNECTED_BUILD_PENDING',groups=[dict(proposal=base,source_files=[pin(F/r)for r in files],private_result=pin(R/base/receipt))for base,files,receipt in groups],scope='Definition/ranges/progress/particle/rotation components only; actual smoke pool/resource/task/render integration and fresh closeout still required. No credit.')
(R/'SMOKE_COMPONENTS_ADOPTION01.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n')
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes());d['native_armory_rocks_emitter_20261130']['smoke_components_adoption']=out;p.write_text(json.dumps(d,indent=2)+'\n',newline='\n');print(out['status'])
