from pathlib import Path
import json,hashlib
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
p=R/'optimized-reference01/proposal/tests/test_retail_armory_background_topology.cpp';assert hashlib.sha256(p.read_bytes()).hexdigest()=='fc2d73ea4c7ba28b80c342d1fecb3f5f07a15c11037f3a7801d8c227f028593a'
q=F/'tests'/p.name;assert not q.exists();q.write_bytes(p.read_bytes())
(R/'OPTIMIZED_TOPOLOGY_TEST_ADOPTION01.json').write_text(json.dumps({'status':'ADOPTED_ORIGINAL_ONLY_REFERENCE_FIXTURE_UNBUILT','path':str(q),'sha256':hashlib.sha256(q.read_bytes()).hexdigest(),'reference':'optimized-reference01/PORTABLE_EXPECTED_ATTRIBUTES01.json','scope':'Input mapping/count reference predates candidate; rawattribute reference extension authored after unbuilt candidate without reading it. Not physicalVU/raster.'},indent=2)+'\n',newline='\n')
print('Adopted independent authentic Background attribute/topology fixture')

