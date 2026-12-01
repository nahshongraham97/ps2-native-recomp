import hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
F=Path(r"C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp")
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
files=["runtime/include/mka/retail_scene_archive.hpp","runtime/src/native/retail_scene_archive.cpp","tests/test_retail_scene_archive.cpp"]
out=dict(schema="mkar.shared-ssf-frame-graph.freeze.v1",status="FROZEN_FOR_PARENT_CONNECTED_BUILD_UNTESTED_HERE",files=[dict(**pin(F/x),relative_path=x)for x in files],
 before=[pin(p)for p in sorted(D.glob("*.before"))],source_alias=pin(D.parent/"BACKGROUND_SELECTOR10_FRAME_ALIAS.json"),
 important_correction="Actual edge is Frame14->Frame16, not15. Atomics103/104.",
 defaults="One full shared graph for all selected unskinned atomics in one clump; no optional correctness switch. Existing skinned palette route separate, no witness; mixed selected skin/unskin refuses named.",
 witness="Private loader construction; shared per-native-load clump identity, source ordinals/atomic words, actual Frames/World opaque object identities. CPU decode returns no witness.",
 tests=["optional actual-volume client loads103+104, texture records66..70,123 actual shared frames,5 World material objects",
 "real Frame14->16 parent mutation affects child world, child model unchanged","topology drift refuses witness","stale generation/crossload witnesses refuse","real post-publication allocation failure rolls back full graph without witness escape"],
 argv=["FRESH_FIXTURE_DIRECTORY","ORIGINAL_CONTENT_VOLUME"],
 limits=["No builds or test/oracle runs by this agent.","No shader/pixel/hardware equivalence from this topology fix.","Other source profiles/owners remain named until their own proof."])
(D/"CANONICAL_SHARED_LOADER_FREEZE01.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(out["files"],indent=2))

