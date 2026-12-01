"""Exact authored-only closeout selection. Inspect/pin only; never execute referenced experiments."""
from pathlib import Path
import hashlib,json,collections
R=Path(__file__).parent;W=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\wall-visibility01')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
# Literal file list, not a directory/manifest/reference traversal.
groups=[
(R/'task-boundary01','task-boundary01',{
 'IMPLEMENTATION_RECEIPT.json':'Historical assigned-source implementation handoff, explicitly unbuilt at creation; its pins are not a claim about current canonical source.',
 'REQUIRED_DATA_SOURCE_JOIN.json':'Authored130700 body/range/hash/delay summary and typed consumer mapping.',
 'SOURCE_BEFORE.json':'Authored pre-change source size/hash metadata only.',
 'MANIFEST.json':'Historical file-pin metadata; no referenced private file is authorized for copying.',
 'seal_task_boundary.py':'Exact authored original-word/source-diff handoff controller; reference inputs remain private; do not rerun for packaging.'}),
(W/'next-clock01','next-clock01',{
 'CLOCK_AND_A010_SOURCE_CONTRACT.json':'Full authored clock writer/cadence/pause/rounding/task contract; original unresolved limits preserved.',
 'WORD_JOIN_RECEIPT.json':'Ten-body authored ranges/hashes/delay/count summary, not raw disassembly.',
 'NATIVE_BOUNDARY_INVENTORY.json':'Authored existing native API pins/capabilities and correspondence limits.',
 'MANIFEST.json':'Historical metadata-only source-evidence manifest, no recursive publication authority.',
 'scan_direct_step_references.py':'Authored exact-step reference scanner; raw per-instruction output remains private.',
 'join_clock_source.py':'Authored original body/selected-span verifier controller; no original code payload embedded.',
 'seal_clock_contract.py':'Authored original contract/native-boundary inventory sealer.'}),
(W/'next-random01','next-random01',{
 'RANDOM_ADAPTER_SOURCE_CONTRACT.json':'Full authored adapter operation graph/ABI/draw-count/caller/amplitude contract with numeric admission limits.',
 'WORD_JOINS.json':'Eight-body authored complete-body/range/hash/direct-call summary; no raw listing rows.',
 'UNROUNDED_EXPECTATIONS.json':'Explicitly unrounded rational expectations, historical analytical aid only; NOT final binary32 expected outputs.',
 'MANIFEST.json':'Historical authored/private input metadata; PROGRAM_INFO/raw listings referenced here remain excluded.',
 'seal_random_adapters.py':'Authored source graph/word-join/rational-expectation verifier.'}),
(R/'random-numeric01','random-numeric01',{
 'FINAL_FREEZE.json':'Final three-proposal freeze/current derivation/reference expectation pins and explicit historical measured-file mapping.',
 'NUMERIC_PROPOSAL_REVISION02.json':'Final authored closed numeric derivation, amplitude domain, proof bounds, retained measured experiment and hardware limits.',
 'PORTABLE_TEST_EXPECTATIONS.json':'Authored portable hashes/small independent expected-output/control metadata; raw reference vector binary excluded.',
 'REFERENCE_FREEZE_BEFORE_CANDIDATE.json':'Authored independent pre-candidate reference freeze pins; no vector/executable payload.',
 'REFERENCE_HOST_RESULT.json':'Authored measured isolated AOT-policy-vs-host experiment receipt and exact source/binary/range pins, not original source or binary support.',
 'NUMERIC_PROPOSAL_RECEIPT.json':'Historical measured initial proposal receipt; final REVISION02/FINAL_FREEZE retain its scope and later source mapping.',
 'DELIVERABLES.json':'Historical deliverable pin map only; current revision/freeze is separately selected.',
 'DELIVERABLES_REVISION02.json':'Revision02 deliverable pins and retained historical experiment distinction.',
 'candidate-run01/RESULT.json':'Authored closed-adapter experiment result/commands/source pins; private driver/reference support/executable/logs excluded.',
 'loader-failure01/RECEIPT.json':'Retained authored failed-loader attempt; preserves failure before corrected reference experiment.',
 'loader-failure01/run_reference_host_probe.py':'Historical authored failed-loader experiment controller; explicitly not a successful experiment recipe.',
 'run_reference_host_probe.py':'Corrected authored private-reference experiment controller; extracts pinned AOT from private source at run time, no original AOT bodies included.',
 'run_closed_candidate.py':'Authored closed-candidate comparison controller; private reference support/vector/executable excluded.',
 'seal_numeric_proposal.py':'Authored numeric derivation/measurement summary sealer.',
 'prepare_portable_test.py':'Authored portable expectation/test preparation controller, no original binary reference vector embedded.',
 'seal_portable_proposal.py':'Authored final portable proposal/derivation/reference pin sealer.'}),
(R/'model01','model01',{
 'SERVER_STATUS01.json':'Recorded server/authorized-model status and zero-request/configuration-change metadata; no new model call made for packaging.',
 'GAME_STEP_SINGLE_OWNER_REVIEW01.json':'Authored independent single-owner gap/recommendation/source-contract review with stated limits.',
 'SHARED_SOURCE_STEP_IMPLEMENTATION_REVIEW01.json':'Retained initial source implementation review findings and source pins.',
 'SHARED_SOURCE_STEP_IMPLEMENTATION_REVIEW02.json':'Follow-up authored review, resolved-findings mapping and remaining actual integration limits.'})
]
def embedded_listing_arrays(x,path='$'):
 found=[]
 if isinstance(x,dict):
  for k,v in x.items():
   if isinstance(v,list)and v and all(isinstance(z,dict)for z in v):
    keys=set().union(*(z.keys()for z in v))
    if keys.intersection({'instruction','disassembly','mnemonic'}):found.append(dict(path=path+'.'+k,rows=len(v)))
   found+=embedded_listing_arrays(v,path+'.'+k)
 elif isinstance(x,list):
  for i,v in enumerate(x):found+=embedded_listing_arrays(v,path+'['+str(i)+']')
 return found
entries=[];inspections=[];before={};manifest_selected_checks=[]
for root,label,names in groups:
 for name,reason in names.items():
  p=root/name;assert p.is_file(),p
  before[str(p)]=pin(p)
  assert p.suffix in('.json','.py') and '.private.'not in p.name
  if p.suffix=='.json':
   j=json.loads(p.read_bytes());arrays=embedded_listing_arrays(j);assert not arrays,(str(p),arrays)
   inspections.append(dict(file=str(p),top_level_keys=list(j),embedded_raw_listing_arrays=0))
  entries.append(dict(source=pin(p),destination_suffix='source-proofs/'+label+'/'+name,
      category='authored_controller'if p.suffix=='.py'else'authored_receipt',coverage=reason,
      reference_following_authorized=False))
# Verify selected entries against existing manifests without walking their private references.
selected_paths={x['source']['path']:x['source']for x in entries}
for root,label,names in groups:
 for manifest_name in ['MANIFEST.json','DELIVERABLES.json','DELIVERABLES_REVISION02.json']:
  m=root/manifest_name
  if manifest_name not in names or not m.exists():continue
  j=json.loads(m.read_bytes());rows=[]
  if isinstance(j.get('files'),dict):rows=[dict(path=str(m.parent/n),**v)for n,v in j['files'].items()]
  elif isinstance(j.get('files'),list):rows=j['files']
  elif isinstance(j.get('authored'),list):rows=j['authored']
  elif isinstance(j.get('authored_files'),list):rows=j['authored_files']
  selected_count=0
  for row in rows:
   if row.get('path')not in selected_paths:continue
   actual=selected_paths[row['path']]
   assert row['bytes']==actual['bytes']and row['sha256']==actual['sha256'],row
   selected_count+=1
  manifest_selected_checks.append(dict(manifest=pin(m),selected_entries_verified=selected_count,
      limit='Only selected exact entries verified. Historical/private/proposal references are not followed or admitted.'))
for p,suffix,reason in [
(Path(__file__),'source-proofs/prepare_source_proof_selection.py','Exact authored nonrecursive allowlist controller; no experiment execution.'),
(R/'inspect_closeout_publication.py','source-proofs/inspect_closeout_publication.py','Authored read-only schema inspection controller.')]:
 entries.append(dict(source=pin(p),destination_suffix=suffix,category='authored_selection_controller',coverage=reason,reference_following_authorized=False))
assert len(entries)==len({x['destination_suffix']for x in entries})
assert all(pin(Path(p))==value for p,value in before.items())
exclusion_examples=[]
for p,reason in [
 (W/'next-clock01/DIRECT_STEP_REFERENCES.json','Direct extracted source instruction-word reference scan is private; authored contract/word-join summaries and scanner controller are selected.'),
 (R/'random-numeric01/reference-outputs.private.bin','Private full reference output stream; only original pin/portable authored expectations selected.'),
 (R/'random-numeric01/adapter_bodies.private.cpp.txt','Extracted original AOT bodies excluded.'),
 (R/'random-numeric01/probe.private.cpp','Private generated AOT/Cpu/FPU reference harness excluded.'),
 (R/'random-numeric01/candidate-run01/reference_support.private.inc','Private original FPU/reference support excluded.'),
 (R/'random-numeric01/candidate-run01/candidate_driver.private.cpp','Private generated comparison driver excluded; authored controlling script selected.'),
 (R/'task-boundary01/ASSIGNED_SOURCE_DIFF.patch','Historical authored source diff is outside requested proof receipt/script selection; root packages canonical source separately.')]:
 if p.exists():exclusion_examples.append(dict(private_artifact_pin=pin(p),reason=reason,copy_authorized=False))
out=dict(schema='mkar.armory-rocks.authored-source-proof-selection.v1',
 status='EXPLICIT_CLOSEOUT_ALLOWLIST_NOT_ADMISSION',
 source_roots=[str(x[0])for x in groups],destination_rule='Parent chooses package root; append the exact destination_suffix. Recheck source bytes/SHA256 before copy. No directory/glob/manifest/reference expansion.',
 files=entries,selected_files=len(entries),selected_bytes=sum(x['source']['bytes']for x in entries),
 selection_groups=dict(collections.Counter(x['destination_suffix'].split('/')[1]for x in entries)),
 schema_inspection=dict(parsed_authored_json_receipts=len(inspections),embedded_raw_listing_arrays=0,
  method='Exact selected JSON files parsed and recursively inspected by this retained controller; no raw listing-row projection required.'),
 selected_manifest_entry_checks=manifest_selected_checks,
 projections=[],projection_reason='All selected word-join receipts contain authored summary metadata without raw instruction listing row arrays; no projection needed.',
 exclusions=['Raw original Ghidra/decompiler/disassembly/objdump/joined listings and raw instruction scans; raw AOT/Cpu/FPU private support.',
  'Original ELF/MKO/SSF/PAK/assets/states/manuals/binaries and full reference output .bin.',
  'Executable/object/archive/DLL/build/cache outputs, raw GPU captures and all unlisted files.',
  'Proposal C++/tests and historical source copies/diffs: canonical source packaging belongs to root.',
  'Baseline/falsifier/build/runtime logs and receipts are outside this source-proof allowlist and remain roots separate closeout task.'],
 excluded_private_examples=exclusion_examples,
 coverage=['Task-boundary original helper and implementation handoff/source-pin evidence.',
  'Original stored clock/task cadence/pause and random adapter operation/draw-order contracts.',
  'Final closed numeric derivation and frozen-reference/portable-expectation receipts plus retained historical failure and experiment controllers.',
  'Recorded model availability and authored independent single-owner/implementation review receipts.'],
 limitations=['Selection is not proof of correctness, a fresh experiment, hardware equality, native gameplay admission or new credit.',
  'Historical unbuilt/initial receipts preserve their original status; later final freeze/review records are separate exact files.',
  'Scripts are publication/review artifacts only. They require private pinned inputs and explicit separate execution authorization; none is run here.',
  'Source-derived numeric metadata, short constant/delay evidence, expected hashes and authored samples are retained; raw original body/listing and binary streams are not selected.',
  'Private paths/hashes in selected receipts/manifests provide provenance only and authorize no copying.'],
 original_selected_files_rehashed_unchanged=len(before),canonical_changes=0,builds_run=0,experiment_scripts_run=0,oracle_runs=0,model_requests=0,live_process_handles=[])
dest=R/'SOURCE_PROOF_PUBLICATION_SELECTION.json';dest.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(dict(selection=pin(dest),files=len(entries),selected_bytes=out['selected_bytes'],original_selected_files_unchanged=len(before),
 selected_manifest_pins_verified=sum(x['selected_entries_verified']for x in manifest_selected_checks)),indent=2))

