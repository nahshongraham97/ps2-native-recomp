from pathlib import Path
import json,hashlib,shutil,re
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
O=F/'research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/producer-trace'
O.mkdir()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
files=[]
def add(src,dest):
 target=O/dest;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,target)
 files.append(dict(path=target.relative_to(F).as_posix(),sha256=sha(target),bytes=target.stat().st_size,private_source=pin(src)))
for part in ('light-source','raster-source'):
 for src in sorted((R/part).iterdir()):
  if not src.is_file():continue
  if src.suffix not in ('.json','.py','.txt'):continue
  if src.name.startswith('dec_') or '.private.' in src.name:continue
  add(src,part+'/'+src.name)
for name in ('START.json','TOOL_AND_UNPUBLISHED_INVENTORY.json','inventory_existing_tools.py','INDEPENDENT_LIGHT_SOURCE_REVIEW.json','INDEPENDENT_RASTER_SOURCE_REVIEW.json','verify_frozen_light_source.py','verify_frozen_raster_source.py','PROTECTION_RESULT.json'):
 add(R/name,name)
for name in ('LIGHT_MUTABILITY_RECEIPT.json','STATUS-20261130T185930Z.json'):add(R/'local-model'/name,'local-model/'+name)
index=dict(status='VERIFIED_SOURCE_IDENTITY_CHECKPOINT_NOT_NATIVE_IMPLEMENTATION',files=files,excluded='All compiler objects, original input/span binary files, private matching C and orientation decompiler bodies remain on D:. Original Ghidra listings, metadata and bounded xrefs are retained as research.',source_semantics='No whole-function equivalence, recovered retail first-scene defaults or native binding claim.')
(O/'INDEX.json').write_text(json.dumps(index,indent=2)+'\n',newline='\n')
record_path=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';record=json.loads(record_path.read_bytes())
attachment=Path(r'C:\Users\nahsh\.codex\attachments\15bbd06b-dd02-4362-8b4e-282a91d0d140\Pasted text.txt')
pilot=next(p for p in (P/'AGENTS.md').read_text().split('\n\n')if 'owner-authorized bounded' in p and 'matching-source/native-data pilot' in p)
record['retail_light_producer_20261130']=dict(status='SOURCE_IDENTITY_CHECKPOINT_VERIFIED; NATIVE_PRODUCER_NOT_IMPLEMENTED',owner_request=pin(attachment),start=pin(R/'START.json'),published_index=dict(path=(O/'INDEX.json').relative_to(F).as_posix(),sha256=sha(O/'INDEX.json')),
 light=dict(bodies=44,listed_words=4085,omitted_span_words=11,missing_listed_delay_slots=0,independent_review=pin(R/'INDEPENDENT_LIGHT_SOURCE_REVIEW.json')),
 raster=dict(metadata_bodies=10,listed_words=1905,complete_contiguous_listings=8,partial_listings=2,direct_transfer_targets=124,data_ranges=6,independent_review=pin(R/'INDEPENDENT_RASTER_SOURCE_REVIEW.json')),
 findings=['Creation clears low two light flags; draw mask activation is separate.','World ambient/directional attachment prepends, group wrapper registration appends; keep these orders separate.','Ambient creation may succeed with zero dispatcher return; preserve typed outcome rather than zero-is-failure.','Armory sceneindex2 armory.mko filename is file-backed; actual light values are runtime resource-owned, never BSS-as-constants.','Raster state is pass/object/material dependent, not determined by pipelineID alone. Split body and queue/descriptor gaps remain explicit.','Source depth equality semantics and native comparator/depth mapping require proof; existing TEST GL_LESS is not relabelled as retail.'],
 matching=dict(status='NOT_STARTED_FOR_NEW_PRODUCERS',earlier='12 helper placement refusals and0/6 uploader matches retained in preceding component evidence; diagnose before new comparisons.'),
 provenance=dict(owner_amendments=pin(F/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json'),matching_source_pilot_sha256=hashlib.sha256(pilot.encode()).hexdigest(),matching_source_pilot_text=pilot),
 baseline=dict(status='REUSED_VALID_COMPONENT_EVIDENCE_SOURCE_IDENTICAL',receipt=pin(Path(r'D:\Codex\work\mkar-material-light-20261130\baseline-03/RESULT.json')),components=pin(Path(r'D:\Codex\work\mkar-material-light-20261130\all-02/RESULT.json')),new_runtime_or_test_source_changes=0,scope='No new compiler/native/GPU execution at this source-only checkpoint. Fresh full baseline/gates required after producer implementation.'),
 protection=pin(R/'PROTECTION_RESULT.json'),untracked_ownership_script=dict(path='tools/research/prove_executed_library_ownership.py',sha256=sha(F/'tools/research/prove_executed_library_ownership.py'),status='PRESERVED_UNTRACKED_UNCHANGED'),ledger=dict(owners=20,transformed=2,native=236,delta=0),
 limits=['Actual ArmoryMKO lights/camera/object bytes and numeric values not yet recovered.','Producer matching, native owner journal, real-light GPU and requested8+ source plants remain not implemented.','Four omitted light-body words are real ADDIU immediate loads, not NOP padding; surrounding source/control identities retained independently.','Skinned lighting, point lights,ID138,activeUV,originalVUequivalence and whole-game acceptance remain open.'],
 next='Verify this source checkpoint on main in both repos before dependent work. Then use existing MKO tooling and original loader to recover actual scene/light records, prove raster state and bind native owners.')
record_path.write_text(json.dumps(record,indent=2)+'\n',newline='\n')
resume=('Source identity for retail light/raster producers is verified as research:44light bodies/4,085words and10raster metadata bodies/1,905words, with explicit gaps. Verify this checkpoint published on both main branches before dependent work; then recover actual ArmoryMKO values using existing tools and prove producers before native binding. No new credit; ledger20/2/236 and whole-game OPEN.')
status=('**Current lighting dependency (2026-11-30):** The unskinned Armory component remains verified with TEST lights. Its producer trace now has independently checked source identity, activation/ordering and bounded raster findings; actual ArmoryMKO light values, native producer binding, real-light GPU and new falsification remain unimplemented. See the existing SSF native-geometry v2 record. Ledger20/2/236 unchanged; whole-game acceptance OPEN.')
for root in (P,F):
 for name in ('AGENTS.md','TASK_BOARD.md'):
  p=root/name;s=p.read_text();s,n=re.subn(r'^\*\*Exact resume:\*\*[^\n]*',lambda _:'**Exact resume:** '+resume,s,flags=re.M);assert n==1;p.write_text(s,newline='\n')
 for name,pattern,prefix in [('PORT_STATUS.md',r'^\*\*Current lighting dependency[^\n]*',''),('ROADMAP.md',r'^\*\*Current material/light slice[^\n]*','**Current material/light slice (2026-11-30):** '),('HANDOFF.md',r'^\*\*Current component task:\*\*[^\n]*','**Current component task:** ')]:
  p=root/name;s=p.read_text();s,n=re.subn(pattern,lambda _:status if name=='PORT_STATUS.md' else prefix+resume,s,flags=re.M);assert n==1;p.write_text(s,newline='\n')
print('PACKAGED_SOURCE_RESEARCH',len(files),'files',sum(x['bytes']for x in files),'bytes')
