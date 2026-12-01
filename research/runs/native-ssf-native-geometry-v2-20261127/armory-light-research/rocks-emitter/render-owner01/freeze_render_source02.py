import hashlib,json
from pathlib import Path
ROOT=Path(r"D:\\Codex\\work\\mkar-armory-rocks-emitter-20261130\\render-owner01")
F=Path(r"C:\\Users\\nahsh\\mk port\\Armageddon-backup\\armageddon-reimplementation\\external\\forks\\ps2-native-recomp")
paths=["runtime/include/mka/retail_armory_rocks_render.hpp","runtime/src/native/retail_armory_rocks_render.cpp","runtime/include/mka/retail_renderer_frames.hpp","runtime/src/native/retail_renderer_frames.cpp","runtime/include/mka/retail_renderer_world.hpp","runtime/src/native/retail_renderer_world.cpp","tests/test_retail_armory_rocks_render.cpp","tests/test_retail_renderer_frames.cpp","tests/test_retail_renderer_world.cpp","runtime/include/mka/retail_scene_archive.hpp","runtime/src/native/retail_scene_archive.cpp"]
rows=[]
for rel in paths:
 p=F/rel;b=p.read_bytes();rows.append(dict(path=str(p),relative_path=rel,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
out=dict(schema="mkar.armory-rock-render.canonical-freeze.v1",status="FROZEN_FOR_PARENT_FIRST_CONNECTED_BUILD_NOT_TESTED_HERE",files=rows,argv=dict(test_native_retail_armory_rocks_render=["ORIGINAL_CONTENT_VOLUME"]),scope="Eleven assigned canonical files after direct loader seam approval only; other agent/root working-tree changes are outside this freeze.",limits=["No local builds or oracle runs.","Explicit diagnostic native VIF raw RGBA8 only; retail83 shader parity unbound."])
(ROOT/"CANONICAL_FREEZE_02.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
print(json.dumps(rows,indent=2))

