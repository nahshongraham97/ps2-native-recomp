"""Prepare authored game-plugin evidence; --publish is for root AFTER final gates.

No git staging/commit/push, builds, source execution, models or oracle runs.
Private original code/listings, matching C, objects, vectors and configs are
never publication candidates. This controller is prepared, not yet executed.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,shutil,subprocess

R=Path(__file__).resolve().parent.parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/game-plugins/'
WORK_RECORD='research/runs/native-ssf-native-geometry-v2-20261127.json'
EXCLUDED={'research/doc-audit-20261118/inventory.json','tools/research/prove_executed_library_ownership.py'}
REGENERATED_SYNC14='''research/ledger/functions.csv
research/ledger/xbox_functions.csv
research/ledger/ps2_xbox_map.csv
research/ledger/ported_function_evidence.json
research/ledger/aot_coverage_inventory.json
research/ledger/function_classification_inventory.json
research/ledger/native_module_classification.json
progress.svg
tools/research/generate_ledgers.py
tools/research/aot_inventory.py
tools/research/compute_cross_isa_evidence.py
tools/research/measure_xbox_capabilities.py
research/runs/xbox-donor-20261121/PUBLICATION.json
research/runs/test_full_existence_validation.py'''.splitlines()
FORK_MODIFIED='''AGENTS.md
HANDOFF.md
PORT_STATUS.md
README.md
REPO_LAYOUT.md
ROADMAP.md
TASK_BOARD.md
cmake/native_game.cmake
research/ledger/ported_function_evidence.json
research/runs/native-ssf-native-geometry-v2-20261127.json
research/runs/test_full_existence_validation.py
runtime/include/mka/retail_renderer_core.hpp
runtime/include/mka/retail_scene_bootstrap_required.hpp
runtime/src/native/retail_first_scene_continuations.cpp
runtime/src/native/retail_first_scene_game_plugins_required.cpp
runtime/src/native/retail_renderer_core.cpp
runtime/src/native/retail_renderer_geometry.cpp
runtime/src/native/retail_renderer_materials.cpp
runtime/src/native/retail_renderer_texture_dictionaries.cpp
runtime/src/native/retail_renderer_world.cpp
tests/test_native_headless_entry_run.cpp
tests/test_retail_archive_mode.cpp
tests/test_retail_armory_rocks_emitter.cpp
tests/test_retail_armory_rocks_gpu.cpp
tests/test_retail_armory_rocks_render.cpp
tests/test_retail_armory_rocks_smoke.cpp
tests/test_retail_auxiliary_texture.cpp
tests/test_retail_hud_submission.cpp
tests/test_retail_light_producers_gpu.cpp
tests/test_retail_renderer_cameras.cpp
tests/test_retail_renderer_geometry.cpp
tests/test_retail_renderer_images.cpp
tests/test_retail_renderer_materials.cpp
tests/test_retail_renderer_rasters.cpp
tests/test_retail_renderer_texture_dictionaries.cpp
tests/test_retail_renderer_textures.cpp
tests/test_retail_renderer_world.cpp
tests/test_retail_scene_archive.cpp
tests/test_retail_scene_light_owners.cpp
tests/test_retail_ssf_native_geometry.cpp
tests/test_retail_ssf_scene.cpp
tools/research/generate_ledgers.py
tools/research/run_check.py'''.splitlines()
NEW_AUTHORED='''runtime/include/mka/retail_render_definitions.hpp
runtime/src/native/retail_first_scene_world_plugins_required.cpp
runtime/src/native/retail_render_definitions.cpp
runtime/src/native/retail_renderer_diagnostic_services.cpp
runtime/src/native/retail_renderer_game_definitions.cpp
runtime/src/native/retail_renderer_required_0409.cpp
runtime/src/native/retail_renderer_required_040a.cpp
runtime/src/native/retail_renderer_required_040b.cpp
runtime/src/native/retail_renderer_required_0412.cpp
tests/test_retail_render_definitions.cpp
tests/test_retail_renderer_profiles.cpp
tools/research/verify_native_render_definitions.py'''.splitlines()
PARENT_MODIFIED='''AGENTS.md
HANDOFF.md
PORT_STATUS.md
README.md
REPO_LAYOUT.md
ROADMAP.md
TASK_BOARD.md
research/ledger/ported_function_evidence.json
research/runs/test_full_existence_validation.py
tools/research/generate_ledgers.py'''.splitlines()
FORK_MODIFIED=sorted(set(FORK_MODIFIED+REGENERATED_SYNC14))
PARENT_MODIFIED=sorted(set(PARENT_MODIFIED+REGENERATED_SYNC14))
TOP_JSON='''START_RECHECK01.json BUILD_COPY_PROVENANCE01.json CONFIGURE_RESULT01.json
DIAGNOSTIC_CALLER_WIRING01.json FOCUSED_PREPARATION01.json FOCUSED_DELIVERY01.json
ANCHOR_REVIEW02.json BASELINE_DELIVERY01.json POST_BASELINE_DELIVERY01.json'''.split()
TOP_SCRIPTS='''bootstrap01.py copy_and_configure01.py correct_cpp_delta_scope01.py
create_required_callbacks01.py guard_diagnostic_factories01.py prepare_anchor_addendum02.py
prepare_full_baseline01.py prepare_maintenance01.py recheck_start01.py
record_dependency_correction01.py record_expanded01.py record_focused_results01.py
record_implementation02.py record_source_plan01.py relocate_preserved_evidence01.py
relocate_preserved_evidence02.py repair_suffix_fixtures01.py run_focused01.py
run_full_baseline01.py run_validation01.py seal_focused_delivery01.py
strengthen_profile_tests01.py update_headless_and_notes01.py use_diagnostic_leases01.py
wire_core_profiles01.py wire_diagnostic_callers01.py run_final_checks01.py
run_auxiliary_falsification01.py independent_falsification_recheck01.py
refresh_prototypes02.py update_prototype_measurement02.py'''.split()
EXACT_META='''source-proof01/DELIVERY01.json source-proof01/DELIVERY02.json source-proof01/DELIVERY03.json
source-proof01/MATCHING_CLOSEOUT01.json source-proof01/MATCHING_CLOSEOUT02.json
source-proof01/MATCHING_CLOSEOUT_CORRECTION02.json source-proof01/SEAL_FAILURE01.json
source-proof01/STARTUP_DEFINITIONS01.json source-proof01/PIPELINE_REGISTRATION_SOURCE_CONTRACT01.json
core-binding-review01/CORE_CALLBACK_BINDING_REVIEW01.json
core-integration-review01/CORE_INTEGRATION_REVIEW01.json
core-integration-review01/CORE_INTEGRATION_ADDENDUM02.json
core-integration-review01/CORE_INTEGRATION_POSTFIX_ADDENDUM03.json
core-integration-review01/SOURCE_PINS01.json
native-review01/BODY_EXTENT_PREPARATION_FAILURE01.json native-review01/DELIVERY01.json
native-review01/NATIVE_COVERAGE_REVIEW01.json native-review01/REGISTRY_CLASS_PROOF01.json
diagnostic-factory-rename01/RENAME_RECEIPT01.json
falsifier-plan01/PLAN01.json falsifier-plan01/DELIVERY01.json
falsifier-quote-search-fix01/FIX_RECEIPT01.json
suffix-fixture-repair01/INDEPENDENT_REVIEW01.json suffix-fixture-repair01/RECEIPT01.json
evidence-lines01/RELOCATION_PLAN01.json evidence-lines02/RELOCATION_PLAN01.json
evidence-lines02/RELOCATION_APPLIED01.json'''.split()
EXACT_CONTROLLERS='''source-proof01/seal_words02.py source-proof01/correct_closeout_size02.py
core-integration-review01/seal_review01.py native-review01/seal_native_review01.py
native-review01/seal_native_review01.FAILED_BODY_EXTENT01.py
diagnostic-factory-rename01/seal_rename01.py falsifier-plan01/prepare_plan01.py
falsifier-quote-search-fix01/DRIVER_BEFORE.py falsifier-quote-search-fix01/seal_fix01.py'''.split()
PACKAGING=['publication-plan01/prepare_publication01.py','publication-plan01/AVAILABLE_INPUTS01.json']
RUN_DIRS=['focused-01','all-01','all-02','baseline-after01','falsification01','falsification02','source-audit01','auxiliary-falsification01','prototype-refresh-02','headless-01','negative-01','validation-01']
WORD_RECEIPTS=['source-proof01/WORD_JOIN01.json','core-binding-review01/ORIGINAL_WORD_JOIN01.json']
REQUIRED_READINESS={'final_baseline','component_clients','focused_components','source_falsification','source_audit','final_closeout'}

def need(value,message):
 if not value:raise RuntimeError(message)
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def pin(path):return dict(path=str(path),bytes=path.stat().st_size,sha256=sha(path))
def save(path,value):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,indent=2);f.write('\n')
def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args],text=True).splitlines()
def safe(relative):
 path=R/relative
 need(path.resolve().is_relative_to(R.resolve()),'bounded task source')
 lower=relative.lower()
 need(not any(x in lower for x in ('model-review','/build/','.private.','.snapshot','matching-01/','/matching/','registry-identities01/')),'private input exclusion: '+relative)
 need(path.suffix in ('.json','.py','.log','.gz'),'authored metadata/controller/log only: '+relative)
 return path
def word_summary(path):
 d=read(path);bodies=d.get('new_complete_bodies',[])+d.get('reused_complete_bodies',[])+d.get('functions',[])
 fields={'role','entry','start','end_exclusive','words','bytes','original_listed_sha256','original_sha256','physical_span_bytes','physical_span_sha256'}
 rows=[]
 for row in bodies:
  item={k:v for k,v in row.items() if k in fields}
  if 'body_ranges' in row:item['body_ranges']=[{k:v for k,v in part.items() if k in {'start','end_exclusive','bytes','sha256','elf_offset'}} for part in row['body_ranges']]
  rows.append(item)
 return dict(schema='mkar.game-plugins.original-range-hashes-only.v1',private_original_receipt=pin(path),original_status=d.get('status'),elf=d.get('elf'),counts=d.get('counts'),bodies=rows,
  scope='Hash/range/count projection only. Original word values, delay instructions, descriptor payload words, listings and private matching/reference input stay outside Git.')
def candidates(extra):
 result=set(TOP_JSON+TOP_SCRIPTS+EXACT_META+EXACT_CONTROLLERS+PACKAGING)
 for name in result:need((R/name).is_file(),'required reviewed evidence is missing: '+name)
 for folder in RUN_DIRS:
  directory=R/folder
  if not directory.is_dir():continue
  for path in directory.rglob('*'):
   if path.is_file() and (path.suffix in ('.json','.log') or path.name.endswith('.log.gz')):
    result.add(path.relative_to(R).as_posix())
 # Final root-reviewed gates/controllers are explicit additions, never a broad
 # recursive scan of model, original source, compiler or build directories.
 for row in extra:
  need(set(row)=={'path','sha256','classification'},'explicit pinned additional authored-file record')
  need(row['classification'] in {'authored_controller','derived_metadata','execution_log'},'reviewed additional file classification')
  relative=row['path'];path=safe(relative)
  need(not any(x in relative.lower() for x in ('word_join','source-intake','source-proof','original','ins_','dec_','body_','draft','vector','matching')),'no raw source/reference additions')
  need(path.is_file() and sha(path)==row['sha256'],'explicit additional file pin: '+relative)
  result.add(relative)
 return sorted(result)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--stage-dir',type=Path,required=True)
 p.add_argument('--readiness',type=Path,required=True)
 p.add_argument('--publish',action='store_true')
 a=p.parse_args();stage=a.stage_dir.resolve()
 need(stage.drive.upper()=='D:' and not stage.exists() and not stage.is_relative_to(F.resolve()),'fresh D-only staging path')
 need(shutil.disk_usage(R).free>=12*(1<<30),'12 GiB storage reserve')
 ready=read(a.readiness);need(ready.get('schema')=='mkar.game-plugins.publication-readiness.v1','explicit reviewed readiness schema')
 gates=ready['gates'];need(set(gates)==REQUIRED_READINESS,'exact final required gate set')
 verified={};pending=[]
 for name,row in gates.items():
  need(row.get('state') in ('VERIFIED','PENDING'),'closed gate readiness state')
  if row['state']=='PENDING':pending.append(name);continue
  path=Path(row['path']).resolve();need(path.is_relative_to(R.resolve()) and path.is_file(),'actual gate result under task root')
  need(sha(path)==row['sha256'],'gate pin mismatch: '+name)
  d=read(path);need(d.get('schema')==row['schema'] and d.get('status')==row['status'] and str(row['status']).startswith('PASS'),'actual known gate schema/status: '+name)
  verified[name]=pin(path)
  if name=='final_baseline':
   need(d.get('targets')==59 and d.get('variants')==65 and d.get('variants_passed')==65 and d.get('source_changes_during_build_and_run')==[] and d.get('original_Q_unchanged') is True,'actual complete unchanged59/65 baseline')
 if a.publish:need(not pending,'publication blocked by unfinished gates: '+','.join(pending))
 # Concrete current schemas, measured independently of the eventual final gate.
 focus=read(R/'focused-01/RESULT.json');all_clients=read(R/'all-02/RESULT.json');falsifier=read(R/'falsification02/RESULT.json')
 need(focus['status']=='PASS' and focus['targets_passed']==4,'actual focused4 pass')
 need(all_clients['status']=='PASS' and (all_clients['clients_passed'],all_clients['clients_total'])==(31,31),'actual all31 pass')
 need(falsifier['status']=='PASS_RENDER_DEFINITIONS_AND_PROFILES_FALSIFICATION' and (falsifier['source_plant_count'],falsifier['private_positive_count'])==(14,2) and falsifier['changed_inputs']==[],'actual14+2 immutable falsification pass')
 matching=read(R/'source-proof01/MATCHING_CLOSEOUT02.json')
 need((matching['counts']['exact_comparisons'],matching['counts']['mismatch_comparisons'])==(12,12),'actual corrected matching12exact/12mismatch summary')
 measured=dict(focused_targets=4,definition_checks=292,profile_checks=357,expanded_clients=31,source_plants=14,private_positives=2,matching_exact_cells=12,matching_mismatch_cells=12,oracle_runs=0,native_credit_delta=0)
 for target,count in [('test_native_retail_render_definitions',292),('test_native_retail_renderer_profiles',357)]:
  row=next(r for r in focus['results'] if r['target']==target)
  need(any((' '+str(count)+' checks;') in s for s in row['actual_summary']),'actual focused check count: '+target)
 if not pending:
  final=read(Path(gates['final_closeout']['path']))
  need(final.get('ledger')==dict(verified_owners=20,transformed=2,native=236),'final ledger stays20/2/236')
  baseline=read(Path(gates['final_baseline']['path']))
  need(baseline.get('targets')==59 and baseline.get('variants_passed')==65,'actual final59/65 baseline fields')
 # Never auto-admit every modified path. These are explicit reviewed paths.
 for root,allowed in [(F,set(FORK_MODIFIED)),(P,set(PARENT_MODIFIED))]:
  need(git(root,'branch','--show-current')==['main'],'main only')
  unexpected=set(git(root,'diff','--name-only'))-allowed-EXCLUDED
  need(not unexpected,'unreviewed tracked changes: '+str(sorted(unexpected)))
 need(not (set(FORK_MODIFIED+NEW_AUTHORED+PARENT_MODIFIED)&EXCLUDED),'excluded inventory/tool cannot enter allowlist')
 for name in NEW_AUTHORED:need((F/name).is_file(),'explicit new authored source exists: '+name)
 extra=list(ready.get('additional_authored_files',[]))
 for record in verified.values():
  extra.append(dict(path=Path(record['path']).relative_to(R).as_posix(),sha256=record['sha256'],classification='derived_metadata'))
 selected=candidates(extra)
 stage.mkdir(parents=True);evidence=stage/'evidence';rows=[]
 for relative in selected:
  source=safe(relative);dest=evidence/relative;raw=source.read_bytes()
  if len(raw)>60000:dest=dest.with_name(dest.name+'.gz');raw=gzip.compress(raw,mtime=0)
  dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
  rows.append(dict(path=B+dest.relative_to(evidence).as_posix(),sha256=sha(dest),bytes=len(raw),measured_original=pin(source),encoding='gzip' if dest.suffix=='.gz' else 'identity'))
 for relative in WORD_RECEIPTS:
  source=R/relative;dest=evidence/'derived-source'/Path(relative).parent/(Path(relative).stem+'.HASH_SUMMARY.json')
  save(dest,word_summary(source));rows.append(dict(path=B+dest.relative_to(evidence).as_posix(),sha256=sha(dest),bytes=dest.stat().st_size,measured_original=pin(source),encoding='derived_hash_summary'))
 save(evidence/'READINESS.json',ready)
 rows.append(dict(path=B+'READINESS.json',sha256=sha(evidence/'READINESS.json'),bytes=(evidence/'READINESS.json').stat().st_size,encoding='authored_gate_admission'))
 save(evidence/'INDEX.json',dict(schema='mkar.game-plugins.authored-publication.v1',status='VERIFIED_AUTHORED_METADATA_READY' if not pending else 'PREPARED_WITH_PENDING_GATES_NO_PUBLICATION',files=rows,verified_gates=verified,pending_gates=pending,measured=measured,private_inputs='Original ELF/code/listings, matching C drafts/objects/compiler binaries, raw vectors, all model/configuration artifacts and build bulk remain private.',whole_game='OPEN',source_activation='UNBOUND',ledger=dict(verified_owners=20,transformed=2,native=236)))
 fork_paths=sorted(set(FORK_MODIFIED+NEW_AUTHORED+[r['path'] for r in rows]+[B+'INDEX.json']))
 save(stage/'APPROVED_FORK_PATHS.json',fork_paths);save(stage/'APPROVED_PARENT_PATHS.json',sorted(PARENT_MODIFIED))
 if a.publish:
  record=read(F/WORK_RECORD);item=record['native_game_plugins_20261201']
  for source in evidence.rglob('*'):
   if source.is_file():need(not (F/B/source.relative_to(evidence)).exists(),'never overwrite publication evidence')
  for source in sorted(evidence.rglob('*')):
   if source.is_file():
    dest=F/B/source.relative_to(evidence);need(not dest.exists(),'never overwrite publication evidence: '+str(dest));dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest);need(sha(dest)==sha(source),'copy hash')
  item.update(status='VERIFIED_PENDING_RENDER_DEFINITIONS_AND_DIAGNOSTIC_PROFILES_NO_ADMISSION',evidence_index=dict(path=B+'INDEX.json',sha256=sha(F/B/'INDEX.json')),publication_measured=measured,publication_gates=verified,whole_game_acceptance='OPEN',native_credit_delta=0)
  (F/WORK_RECORD).write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n')
 save(stage/'PREPARATION_RESULT.json',dict(status='PUBLISHED_AUTHORED_EVIDENCE_NO_GIT_MUTATIONS' if a.publish else 'STAGED_ONLY_NO_CANONICAL_WRITES',index=pin(evidence/'INDEX.json'),evidence_files=len(rows),pending_gates=pending,gate_records=verified,measured=measured,git_commits=0))
 print('PUBLICATION_PACKAGING_COMPLETE',len(rows),'files; publish=',a.publish)

if __name__=='__main__':main()
