from pathlib import Path
import hashlib,json
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((R/'task-helpers01/BASE.json').read_bytes())
for row in base['files']:assert sha(Path(row['path']))==row['sha256'],row['path']
snapshot=json.loads((R/'model01/falsification19/SOURCES_AFTER_ALL.json').read_bytes())
delivery=json.loads((R/'task-helpers01/TASK_HELPERS_DELIVERY01.json').read_bytes())
rows=[]
for row in delivery['files']:
 p=Path(row['path']);assert sha(p)==row['sha256'];rel=p.relative_to(R/'task-helpers01/proposal');q=F/rel
 assert sha(q)==snapshot[rel.as_posix()],str(q)+' changed since passing focused checkpoint'
 dst=R/'task-helpers01/canonical-before-adoption'/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(q.read_bytes());q.write_bytes(p.read_bytes());rows.append({'path':rel.as_posix(),'sha256':sha(q)})
(R/'TASK_HELPERS_ADOPTION01.json').write_text(json.dumps({'status':'ADOPTED_EXACT_REVIEWED_SOURCE_CONNECTED_RUN_PENDING','files':rows},indent=2)+'\n',newline='\n')
d=json.loads((R/'optimized-decoder01/DRAFT01.json').read_bytes())
rows=[]
for row in d['files']:
 q=F/row['relative'];assert sha(q)==row['base_sha256'],str(q)+' decoder base changed'
 p=Path(row['path']);before=R/'optimized-decoder01/canonical-before-adoption'/row['relative'];before.parent.mkdir(parents=True,exist_ok=True);before.write_bytes(q.read_bytes())
 q.write_bytes(p.read_bytes());rows.append({'path':row['relative'],'sha256':sha(q)})
(R/'OPTIMIZED_DECODER_ADOPTION01.json').write_text(json.dumps({'status':'SOURCE_PROVED_STATIC_PASS_CONNECTED_UNTESTED','files':rows,'source_contract':'fe8a164753412851a01e8a98cfa47e20126dce648f80d3a409e62780e7f39ba1','scope':'Bounded BG103/104 explicit topology profile only. Source word/microprogram, clip/cull/lighting/raster equivalence not admitted.'},indent=2)+'\n',newline='\n')
test=F/'tests/test_retail_scene_archive.cpp';raw=test.read_text();old='  shared.diagnostic_initial_visibility=false;';assert raw.count(old)==1
(R/'optimized-decoder01/archive-before-profile.cpp').write_bytes(test.read_bytes())
test.write_text(raw.replace(old,old+'\n  shared.native_topology=RetailSsfNativeTopologyProfile::armory_background_single_dual_copy;'),newline='\n')
print('Adopted reviewed six task helpers and four bounded decoder/profile files; archive typed source profile selected')

