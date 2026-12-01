from pathlib import Path
import hashlib,json
D=Path(__file__).parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
names=[
 ('runtime/include/mka/retail_main.hpp','NativeRetailMainState.timing_factors[2] is existing normal source step; milliseconds_per_frame is a distinct field.'),
 ('runtime/src/native/retail_scene_bootstrap_prefix.cpp','refresh_retail_timing_factors_122ad0 implements normal factor refresh in root,inverse,scale array order; later manual setter/zero ingress is not supplied here.'),
 ('runtime/include/mka/material_maintenance.hpp','NativeMaterialGameStep exposes source-selected normal refresh/snapshot only; does not expose full122B90/17A9A0 mutable scalar state.'),
 ('runtime/src/native/material_maintenance.cpp','Normal factor literal producer; do not invent two independently refreshed live clocks.'),
 ('runtime/include/mka/retail_task_domain.hpp','Native task-domain and live control/root gate surface already exist.'),
 ('runtime/src/native/retail_task_domain.cpp','Current domain first-root zero-flag dispatch and source session controls; A010 required-data producer remains separate.'),
 ('runtime/include/mka/retail_task_registry.hpp','Existing real body/observed E8/EC identity/lifetime publication and ordered registry.'),
 ('runtime/src/native/retail_task_registry.cpp','Only admitted zero-flag source branches. Captures next before callout; original live12E670 reads next after callout. No automatic correspondence for effectfulA010.'),
 ('runtime/include/mka/retail_task_execution.hpp','Existing explicit returned/yield/wait native continuation boundary, no VM.'),
 ('runtime/src/native/retail_task_execution.cpp','Existing plain/retained finite callback return/cleanup logic. Source readiness is separate; A010 runtime binding not created.'),
 ('runtime/src/native/retail_task_dispatch_main.cpp','Current first-root zero-flag-only caller explicitly refuses unsupported producers; no complete A010 source-bearing data/cadence admission.'),
 ('runtime/src/native/retail_main_frame_gates.cpp','Live task-dispatch inhibition via Session controls/root wait; factor0 is distinct from those gates.')]
rows=[dict(file=pin(F/n),reusable_boundary_and_limit=note)for n,note in names]
(D/'NATIVE_BOUNDARY_INVENTORY.json').write_text(json.dumps(dict(status='EXISTING_NATIVE_API_REFERENCE_NOT_ADMISSION',items=rows),indent=2)+'\n')
c=D/'CLOCK_AND_A010_SOURCE_CONTRACT.json';j=json.loads(c.read_bytes())
j['source_identity']['native_boundary_inventory']='NATIVE_BOUNDARY_INVENTORY.json'
j['source_identity']['word_receipt_sha256']=sha((D/'WORD_JOIN_RECEIPT.json').read_bytes())
j['source_identity']['scan_sha256']=sha((D/'DIRECT_STEP_REFERENCES.json').read_bytes())
j['normal_step_producer']['storage_limit']='64DE94 lies beyond original file-backed PT_LOAD end64DE80: runtime BSS state. Factors are established by joined instructions, not by reading embedded field constants.'
def clarify(x):
 if isinstance(x,str):
  for a,b in [('D0mask01','D0mask0x01'),('D0mask08','D0mask0x08'),('D0mask10','D0mask0x10'),('D0mask20','D0mask0x20'),('taskD0 mask10','taskD0 mask0x10'),('source byte660081 mask20','source byte660081 mask0x20')]:x=x.replace(a,b)
  return x
 if isinstance(x,dict):return {k:clarify(v)for k,v in x.items()}
 if isinstance(x,list):return [clarify(v)for v in x]
 return x
j=clarify(j);c.write_text(json.dumps(j,indent=2)+'\n')
files={str(p.relative_to(D)):dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes()))for p in sorted(D.rglob('*'))if p.is_file()and p.name!='MANIFEST.json'}
manifest=dict(status='SEALED_PRIVATE_BOUNDED_NEXT_CLOCK_SOURCE',files=files,complete_bodies=10,listed_words=699,omitted_nops=2,missing_delay_slots=0,
 coverage='Stored-step writer/normal refresh/manualzero+setter source, plain A010 task birth-to-return readiness/cadence gates and Main order; existing native API gaps explicit.',
 limits='No full numeric/gameplay equivalence, runtime binding, native credit, real-time Hz guarantee, hardware execution, source alias census, or canonical change.',
 canonical_edits=0,builds_run=0,oracle_runs=0,original_executions=0,live_process_handles=[])
(D/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(dict(contract=pin(c),word_receipt=pin(D/'WORD_JOIN_RECEIPT.json'),manifest=pin(D/'MANIFEST.json'),files=len(files)),indent=2))

