from pathlib import Path
import hashlib,json
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
p=F/'tests/test_retail_armory_rocks_gpu.cpp';before=p.read_bytes();O=R/'gpu-camera-strengthening01';O.mkdir();(O/'positive-camera01.cpp').write_bytes(before)
text=before.decode()
for old,new in [('{{{1,0,0},{0,1,0},{0,0,1},{0,3,-40}},0}','{{{1,0,0},{0,1,0},{0,0,1},{0,1,-25}},0}'),
 ('check(rock_depth_pixels>0,"effects actual rock mesh GPU depth contribution")','check(rock_depth_pixels>=4,"effects actual rock mesh GPU depth contribution")'),
 ('check(smoke_color_pixels>0,"effects actual smoke GPU color contribution")','check(smoke_color_pixels>=16,"effects actual smoke GPU color contribution")')]:
 assert text.count(old)==1,(old,text.count(old));text=text.replace(old,new)
p.write_text(text,newline='\n')
(O/'CHANGE.json').write_text(json.dumps({'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':'First positive GPU camera yielded only one rock-depth pixel. Explicitly diagnostic camera moved closer without changing source particle positions/transforms/visibility, textures or native behavior; strengthen rock>=4 and smoke>=16 pixel thresholds, retaining all old assertions.','previous_passing_result':'effects-connected04/RESULT.json','runtime_changes':0,'new_run':'PENDING'},indent=2)+'\n',newline='\n')
s=(R/'effects_connected04.py').read_text().replace("R/'effects-connected04'","R/'effects-gpu-camera02'")
s=s.replace("targets=['test_native_retail_armory_rocks_emitter','test_native_retail_armory_rocks_gpu']","targets=['test_native_retail_armory_rocks_gpu']")
(R/'effects_gpu_camera02.py').write_text(s,newline='\n')
print('Strengthened diagnostic camera only; source particle behavior unchanged')

