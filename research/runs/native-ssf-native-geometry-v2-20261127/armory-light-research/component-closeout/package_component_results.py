from pathlib import Path
import json,hashlib,shutil,copy
R=Path(r'D:\Codex\work\mkar-material-light-20261130');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
O=F/'research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/component-closeout'
O.mkdir()
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
published=[]
def copy_file(src,dest):
 p=O/dest;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
 v=dict(path=p.relative_to(F).as_posix(),sha256=sha(p),bytes=p.stat().st_size,source=pin(src))
 published.append(v);return {k:v[k] for k in ('path','sha256','bytes')}
receipts={}
for name in ('baseline-03','all-02','headless-02','negative-02','gate-closeout-02','armory-gpu-11','armory-cpu-source-vectors-02','armory-falsifier-independent-review-01','armory-falsifier-pin-controls-01','armory-parent-wrapper-controls-01','validation-03','armory-protection-01'):
 source=R/name/('PROTECTION_RESULT.json' if name=='armory-protection-01' else 'RESULT.json')
 receipts[name]=copy_file(source,name+'.json')
for name in ('armory-focused-build-01/BUILD.json','all-02/SOURCE_FILES.json','baseline-03/SOURCES_BEFORE.json','prototype-refresh-03/VERIFICATION.json'):
 receipts[name]=copy_file(R/name,name.replace('/','-'))
for src,name in [(R/'armory-falsifier-01/PLAN.json','runtime-plant-plan.json'),(R/'armory-falsifier-01/DRIVER.py','verify_native_ssf_animation.py'),(R/'test_falsifier_pins.py','historical_pin_controls_driver.py'),(R/'validation-03/ADAPTER.json','validation-path-adapter.json'),(R/'validation-03/ADAPTED.py','validation-adapted.py')]:
 copy_file(src,name)
# Retain actual test output, recipe identities and every exact assertion; deduplicate
# repeated dependency closures by content hash, leaving the full raw receipt private.
raw=read(R/'armory-falsifier-01/RESULT.json')
compact={k:v for k,v in raw.items() if k not in ('cases','source_pins','commands')}
compact.update(raw_receipt=pin(R/'armory-falsifier-01/RESULT.json'),locked_pin_count=len(raw['source_pins']),locked_pin_list_sha256=hashlib.sha256(json.dumps(raw['source_pins'],sort_keys=True).encode()).hexdigest(),cases=[])
for c in raw['cases']:
 c=copy.deepcopy(c);deps=c.pop('actual_dependency_closure')
 c['actual_dependency_closure_summary']=dict(count=len(deps),sha256=hashlib.sha256(json.dumps(deps,sort_keys=True).encode()).hexdigest())
 compact['cases'].append(c)
write(O/'runtime-falsification.json',compact);published.append(dict(path=(O/'runtime-falsification.json').relative_to(F).as_posix(),sha256=sha(O/'runtime-falsification.json'),bytes=(O/'runtime-falsification.json').stat().st_size,source=pin(R/'armory-falsifier-01/RESULT.json')))
for source,name in [(R/'all-02/output.log.gz','all-components.log.gz'),(R/'validation-03.console.log','validation.log'),(R/'validation-02.console.log','retained-validation-stale-receipt.log')]:
 copy_file(source,name)
# No protected input contents, binaries, matching C drafts, compiler archives or models.
write(O/'INDEX.json',dict(scope='Authored component receipts and scripts only; original payloads and executable/compiler artifacts remain private. Raw full runtime receipt is hash-pinned and retained on D:.',files=published))
record_path=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';record=read(record_path);d=record['material_light_20261130'];u=d['current_owner_scope']
d['status']='VERIFIED_BOUNDED_ARMORY_LIT_COMPONENT; PUBLICATION_PENDING; WHOLE_GAME_OPEN'
d['material_layout_gates_historical']=d['gates'];d['gates']={k:v for k,v in receipts.items()}
d['gates']['runtime_falsification']=dict(path=(O/'runtime-falsification.json').relative_to(F).as_posix(),sha256=sha(O/'runtime-falsification.json'))
d['mutation_scope_historical']=d['mutation_scope'];d['mutation_scope']=dict(positive_families=2,runtime_source_plants=11,fixture_mutations=0,all_compiled_and_linked=True,all_named_assertions=True,full_raw_receipt=pin(R/'armory-falsifier-01/RESULT.json'),scope='8 CPU source mutations and3 GPU source mutations; bounded Armory base path only.')
u.update(verification='PASS: source-derived9 CPU vectors, authentic unskinned atomic69/material137 GPU component,11 compiled source mutants,5 forged-input controls,4 parent-wrapper controls,59targets/65variants,28clients,headless/negative and25 validation plant groups. No original VU equivalence or native credit.',component_evidence_index=dict(path=(O/'INDEX.json').relative_to(F).as_posix(),sha256=sha(O/'INDEX.json')),measured_gpu=dict(authentic_atomic=69,material_id=137,pixels=42,direction=42,intensity=42,live_material=42,half_alpha_blend=42,opaque_depth_preserved=True,GL_state_restored=True,actual_program_and_texture_deletion=True,CPU_owner_baseline_restored=True,allocation_failure_rollback=True,lights_camera_raster='EXPLICIT_TEST_INPUTS_NOT_RETAIL_DEFAULTS',scene_route='225D40 -> Main ->125D60'),source_vector_comparison=receipts['armory-cpu-source-vectors-02'])
d['source_recovery_in_progress']['status']='HISTORICAL_SOURCE_ONLY_CHECKPOINT_SUPERSEDED_BY_CURRENT_OWNER_SCOPE'
n=d['normal_attribute_retention'];n['initial_unbuilt_snapshot']=dict(status=n['status'],files=n['files'],retail_lit_policy=n['retail_lit_policy']);n.update(status='COMPILED_COMPONENT_VERIFIED',retail_lit_policy='BOUNDED_UNSKINNED5818D0_IMPLEMENTED',files={name:sha(F/name)for name in n['files']},component=receipts['all-02'])
d['not_verified']=['Original VU execution/equivalence: existing private reference refuses LQ at entry,0 pairs/0 vectors compared.','Retail first-scene light/raster producers and defaults; explicit TEST data are used.','Skinned Ashrah, point lights, material138, active57A960 UV and source-specific deferred effects remain refused/unbound.','Exact exceptional PS2 float behavior, near-threshold rounding, filtered texture/interpolation and full GS raster equivalence.','Full107-atomic/282-material lighting, whole-function admission, live native gameplay and whole-game acceptance.','Actual linked animation tables/players/tasks, header events/root motion and remaining structural animation refusals.']
d['contradictions'] += u['corrected_external_claims']+['Earlier current in-progress/unimplemented text is superseded by this bounded verified component. Historical material-only receipts remain explicitly dated.','Normal-retention initial file hashes described an unbuilt intermediate snapshot; current hashes and actual baseline are recorded separately.','First fresh validation attempt correctly rejected stale prototype receipt source pins; fresh existing-prototype regression and receipt refresh precede passing retry. No credit or test assertions were relaxed.']
d['native_safety_divergences'] += ['The lit policy refuses unsupported source IDs/storage/flags, active or unbound UV owners, missing quantized attributes, unbound untextured selection and nonfinite arithmetic by name.','One enabled directional light plus ambient is the bound component scope; multiple directionals, points and unknown types refuse.','Explicit caller raster policy replaces a guessed default. World-owned cached native GL program and context-bound retirement replace console upload state; OOM/error paths unwind owned resources.']
d['prototype_evidence_refresh']['previous'].append(d['prototype_evidence_refresh']['verification']);d['prototype_evidence_refresh']['verification']=pin(R/'prototype-refresh-03/VERIFICATION.json')
d['next']='Publish this bounded unskinned Armory5818D0 component checkpoint on both main branches. Remaining source dependencies: retail light/raster producers, active UV ownership, excluded materials/skinned paths and gameplay integration. Full acceptance stays OPEN.'
write(record_path,record)
print('PACKAGED_COMPONENT_FILES',len(published))
