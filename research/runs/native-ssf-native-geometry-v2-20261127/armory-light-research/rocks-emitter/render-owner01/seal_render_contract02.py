"""Seal the bounded authored source/native contract; no raw listings exported."""
import hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
R=Path(r"D:\Codex\work\mkar-retail-light-producers-20261130")
F=Path(r"C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp")
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
join=read(D/"WORD_JOIN_RECEIPT.json");assert join["total_functions"]==32 and join["total_listed_words"]==4380
assert all(not r["omitted_nonzero_pcs"] for r in join["inputs"])
metadata=read(D/"AUTHENTIC_ROCK_METADATA.json")
freeze=read(D/"CANONICAL_FREEZE_02.json")
for p in freeze["files"]:
 assert pin(Path(p["path"]))["sha256"]==p["sha256"],p["path"]
contract={
 "schema":"mkar.armory-rock-render.source-native-contract.v1",
 "status":"SOURCE_BOUND_DIAGNOSTIC_NATIVE_RESOURCE_OWNER_FIRST_CONNECTED_BUILD_PENDING",
 "authority":{"word_join":pin(D/"WORD_JOIN_RECEIPT.json"),"asset_metadata":pin(D/"AUTHENTIC_ROCK_METADATA.json"),
   "canonical_freeze":pin(D/"CANONICAL_FREEZE_02.json"),
   "original_prior_boundary":pin(R/"wall-visibility01/invocation/rocks-boundary/ROCKS_BOUNDARY_CONTRACT.json")},
 "source_counts":{"new_complete_bodies":20,"reused_bodies":12,"original_listed_words":4380,
   "new_original_listed_words":2877,"nonzero_unlisted_body_words":0,
   "note":"19 permitted factory/pipeline/resource bodies plus separately requested13B180 background consumer; not a broad source census."},
 "authentic_resource":{
   "archive_resource_key":"mkda.pak","member_index":0,"section_index":0,"clump_name":"ARMORY_ROCKS","resource_index":2,
   "record":metadata["pak_range"],"texture_wrapper_words":[42,42],
   "rw_root_offset_in_resource":8,"rw_header_words":metadata["rw_header_words"],"rw_extent":metadata["rw_extent"],
   "atomic_count":6,"geometry_count":6,"frame_count":8,
   "asset_geometry_order":[0,1,2,3,4,5],"asset_frame_order":[2,3,4,5,6,7],
   "texture_selection":{"resource_index":73,"directory_name":"ARMORY_SMALL_PEBBLES_000","body_name":"A_rocks",
      "bytes":5888,"sha256":"67ed4910da284034b1aef8456f157016ab9658eabd6fcbf2b1595b741733784c"},
   "wrapper_correction":pin(D/"RETAINED_WRAPPER_INTERPRETATION_FAILURE.json"),
   "profile":"Native VIF atomic83, material v5 tail85, six serialized atomics; all8 asset frame affines identity, parents[-1,0,1,1,1,1,1,1]. Source metadata is not VU numerical proof."},
 "actual_primary_order":{
   "status":"CLOSED_FOR_ACTUAL_SELECTED_FRESH_STREAM_FACTORY_NOT_CALLER_CHOICE",
   "chain":[
    {"body":"00291C00","effect":"calls300050(ARMORY_ROCKS,A019,0)"},
    {"body":"00300050","effect":"152660(current level) then301700(...,key,tag,0,0); selected path is fresh loader, no cache/clone"},
    {"body":"00301700","effect":"301A00 returns actual fresh clump;13F440 wraps incoming clump;13F6C0 auxiliary resource-owner prepend does not reorder clump atomics"},
    {"body":"00301A00","effect":"temporary texture dictionary and stream then22B350"},
    {"body":"0022B350","effect":"temporary stream then22B460"},
    {"body":"0022B460","effect":"reads clump atomic count then22B6B0"},
    {"body":"0022B6B0","effect":"file-order chunk14 loop:22B7B0 atomic reader then1CA110"},
    {"body":"001CA110","effect":"prepends each atomic+40 to clump+8 list"},
    {"body":"001C9910","effect":"forward clump list traversal therefore serialized atomic5..0"},
    {"body":"0013BAC0","effect":"calls1C9910 with13BB60 per actual clump"},
    {"body":"0013BB60","effect":"constructor13BD00 as needed;12FEE0 prepends each descriptor into owner94"},
    {"body":"0012FEE0","effect":"second reversal gives actual source primary list serialized atomic0..5"},
    {"body":"0013B670","effect":"finds descriptor+0C &0FFF ==selector; secondary1 is serialized atomic0"}
   ],
   "primary_selectors":[1,2,3,4,5,6],"primary_geometry_indices":[0,1,2,3,4,5],"secondary_selector":1,"secondary_geometry_index":0,
   "native_policy":"No caller-provided order parameter. Fixed source-joined profile and actual geometry validation."},
 "instance_consumer":{
   "component_birth":"212C60 allocates36B component, matrices(+8),activecount(+C),capacity(+10),savedcallbacks(+14),atomic(+18),56B motionarray(+1C),4B instanceflags(+20).",
   "wrapper":"212F50 validates generation and invokes saved draw callback once; descriptor byte9 bit0x10 bypasses213050 per-instance culling.",
   "actual_birth_flags":"291C00 applies descriptor byte9 0x08|0x10 and212C60 applies0x40; active counts0; instance flagbit0 born1.",
   "selected_pipeline":"333190 atomic83 -> GP-A8D0/0064E9C0. Original2764CC stores created83 pipeline there; materialtail85 clears custom material pipeline to0, using actual atomic path.",
   "factory":"276360 installs atomic node274600 and material factory274220;274220 selects275110. Atomic84/GP-A8CC/274C80/275960 is recorded supporting alternate path only.",
   "execution":"1C9210 chooses atomic pipeline then1C5050 executes node.275110 selected consumer copies actual atomic LTM and selects original program587F40.",
   "selected_program_pcs":["0027557C..00275628"],
   "flags_count_pcs":["0027562C..00275678"],
   "matrix_packet_pcs":["002756D0..002756EC","002757F0..00275860"],
   "matrix_policy":"Actual callback counts activeprefix instanceflags bit0, sends enabled 64B matrices in packet batches min(remaining,16). Packet padding writes are not native affine properties.",
   "limits":["16 is an original packet grouping, not native hardware capacity.","7 primary slots per geometry and85 secondary slots are exact supported game-authored birth data, not PS2/native limits.",
    "Full587F40 arithmetic, atomic83 retail raster/lighting/filter/clip/pass parity remains OPEN. No GPU instancing claim."]},
 "background_local_position":{
   "notation_correction":pin(D/"BACKGROUND_SELECTOR_NOTATION_CORRECTION.json"),
   "selection":{"source_call_pc":"00291FC4","selector_hex":"0x10","selector_decimal":16},
   "constructor":{"body":"0013BD00","caller":"0013BB60","meaning":"13BB60 passes actual atomic Frame to13BD00; descriptor+18 retains that source Frame reference.13BDC4..13BDDC loads Frame modelling translation+40/+44/+48 into descriptor cached+30/+34/+38."},
   "impact":{"body":"002923E0","meaning":"For secondary impact, generation-valid captured descriptor receives byte8 bit0x02 and cached localY=captured_localY+random_nonnegative(floatbits3E4CCCCD). Sound/effects remain separate required behaviors."},
   "restore":{"body":"00292090","meaning":"Pre-update primary active sum0 restores captured localY, preserving source conditional ordering."},
   "consumer":{"body":"0013B180","complete_original_words":218,
    "position_input_pcs":"0013B198..0013B230","position_copy_pcs":"0013B234..0013B264",
    "dirty_pcs":"0013B4B0..0013B4CC",
    "effect":"Byte8 bit1 (or initial bit0 or velocitybit2) selects cached XYZ->actual Frame modelling translation. Consumer clears descriptorbit0, clears model property0x20000, then calls1A7510(actual Frame).1A7510 links dirty root only if needed and marks root/frame private flags.",
    "native_binding":"Retain actual BACKGROUND selected0x10 frame handle and captured localY. Native position update copies current model, changes local translationY, clears only identity shortcut0x20000 and calls actual Frames::set_modelling to mark dirty. No guessed shader scalar.",
    "limits":["This proves the direct position consumer and dirty publication, not traversal cadence or complete13B180 behavior.",
       "13B180 additionally handles velocity/rotation/scale paths; source-record flags must establish their obligations before claiming complete object update.",
       "An existing dirty world matrix is not treated as fresh. Existing renderer frame synchronization/root behavior controls observation."]}},
 "native_implementation":{
  "files":freeze["files"],
  "owner":"NativeRetailArmoryRockRenderOwner",
  "creation":"New diagnostic_initial_visibility is separate from armory_source_submission; retail-lit policy explicitly rejects this override. Explicit diagnostic policy only; actual existing SSF loader and actual shared Rasters/Textures/Materials/Frames/World. Six hidden decoded templates create127 distinct native root-frame World objects:6x7 primary in source order plus85 selector1 secondaries. Template World objects are removed; real resources stay journal-owned.",
  "transaction":"World checks actual Session/Core/module membership, live opaque object identities, exact corresponding actual frame handles, duplicates and active submission/mutation. Frames validates every actual live isolated root/no attached object, finite affine and property policy before first write. No allocations/external callouts follow complete validation; frame dirty/model commit then visibility/key commit retains strong module and Session leases.",
  "finite_property_admission":"Only finite12 affine floats; properties0 OR3 with exact identity basis/finite translation OR20003 with exact identity affine. Unknown properties, attached topology, stale identities and module/session retirement refuse by name.",
  "cleanup":"One-way retirement; actual World objects removed before frames/materials/textures/rasters. Failed creation requires initially empty failed_cleanup_owner and transfers failed journal there; caller retains/retries after real submission borrow releases, before module retirement.",
  "destructor_limit":"No terminate/exit, global pending registry, locks, self-cycle or hidden retention. Destructor only emits named diagnostic on refused cleanup. Dropped last owner while cleanup remains refused is unsupported caller misuse/open limit, not a recoverable zero-leak guarantee.",
  "source_native_divergences":["Stable native64 generational handles replace source pointer/observed generation fields; no guest RAM or script VM.",
      "Ordinary native World object draws replace PS2 packet instancing under named diagnostic policy; no renderer retail83 equivalence.",
      "Native isolated roots are actual validated ownership/topology properties, not a caller promise.",
      "A1/A8/source-matching of compiled native bodies is not claimed by this source/resource contract."],
  "tests_authored_not_run_here":["actual decoded six-geometry order and secondary selector1;127 hidden births",
      "no-allocation frame+visibility transaction; later nonfinite/property/topology/stale identity cannot partially publish",
      "active real World submission borrow rejects all writes",
      "actual allocation callout takes real borrow after hidden objects exist; failed creation preserves mandatory journal and retry succeeds after release",
      "one-way retirement after cleanup refusal; foreign thread, World retirement and Session expiry refuse",
      "Frame root batch remains private to World combined admission"]
 },
 "explicit_limits":["No build, tests, GPU or original oracle execution performed by this agent; parent owns connected validation.",
   "Emitter control/motion/clock/random/FX integration belongs to coordinated owners, not this resource contract.",
   "Actual source resource/header unchanged. Original assets/listings stay private; authored summaries do not replace full original-word evidence.",
   "This is bounded component/source evidence, not general numerical equivalence or credit."],
 "fix02":pin(D/"FIX02_CORRECTION_RECEIPT.json"),"controller":pin(Path(__file__))
}
(D/"SOURCE_RENDER_OWNER_CONTRACT_02.json").write_text(json.dumps(contract,indent=2)+"\n",encoding="utf-8")
files=["SOURCE_RENDER_OWNER_CONTRACT_02.json","WORD_JOIN_RECEIPT.json","join_render_source.py","seal_render_contract02.py","CANONICAL_FREEZE_02.json","freeze_render_source02.py","refresh_fix02.py","seal_fix02.py","FIX02_CORRECTION_RECEIPT.json","CANONICAL_FREEZE_01.json","SOURCE_RENDER_OWNER_CONTRACT.json","AUTHENTIC_ROCK_METADATA.json","inspect_rock_metadata.py","RETAINED_WRAPPER_INTERPRETATION_FAILURE.json","BACKGROUND_SELECTOR_NOTATION_CORRECTION.json","PIPELINE_SLOT_STORES.json","scan_pipeline_slots.py","CANONICAL_BEFORE.json","CORE_TRANSACTION_API_PROPOSAL.json"]
manifest=dict(schema="mkar.armory-rock-render.authored-selection.v1",status="EXPLICIT_AUTHOR_ONLY_SELECTION_NOT_AUTOMATIC_ADMISSION",
 files=[dict(**pin(D/f),destination_suffix="render-owner01/"+f) for f in files],
 excludes=["raw decompile/listing/meta and original instruction bytes","original binaries/asset/state payloads","exe,obj,dll,a,binary vectors,captures"],
 note="Source contract references private raw paths with hashes. No recursive reference following. Earlier proposal retained as history, canonical freeze/current source contract authoritative.")
(D/"AUTHORED_EVIDENCE_MANIFEST_02.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
print(json.dumps(dict(contract=pin(D/"SOURCE_RENDER_OWNER_CONTRACT_02.json"),word_join=pin(D/"WORD_JOIN_RECEIPT.json"),manifest=pin(D/"AUTHORED_EVIDENCE_MANIFEST_02.json"),freeze=pin(D/"CANONICAL_FREEZE_02.json")),indent=2))

