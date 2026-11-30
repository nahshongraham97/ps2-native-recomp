from pathlib import Path
import hashlib, json, shutil

R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
O=F/'research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/producer-native'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_bytes())
files=[]
def add(src, relative=None):
    src=Path(src);relative=Path(relative) if relative else src.relative_to(R)
    assert src.is_file(), str(src)
    assert '.private.' not in src.name and src.suffix in {'.json','.py','.log','.txt'}, str(src)
    dst=O/relative;dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists(): assert sha(dst)==sha(src),('Preserve prior packaged bytes',str(relative))
    else: shutil.copyfile(src,dst)
    files.append(dict(path=dst.relative_to(F).as_posix(),sha256=sha(dst),bytes=dst.stat().st_size,private_source=dict(path=str(src),sha256=sha(src))))

assert read(R/'native-final-gates02/RESULT.json')['status']=='PASS_DIAGNOSTIC_COMPONENT_CLOSEOUT_GATES'
for rel in [
 'NATIVE_PRODUCER_COMPONENT_CORRECTED.json','NATIVE_PRODUCER_COMPONENT.json',
 'SCOPED_LAYOUT_CORRECTION.json','PRODUCER_PLANTS18.json','prepare_final_producer_plants.py',
 'collect_producer_build_receipt03.py','refresh_prototypes03.py','update_prototype_measurement03.py',
 'record_final_producer_component.py','record_draw_eligibility_limit.py',
 'prepare_final_checker_regression.py','prepare_final_regression_runners.py','run_validation01.py',
 'native_final_gates01.py','native_final_gates02.py','native-final-gates01/FAILURE.json','package_native_final01.py','publish_native_checkpoint.py',
 'producer-focused-build-03/BUILD.json','producer-falsifier-02/RESULT.json','producer-falsifier-02/PLAN.json',
 'producer-falsifier-02/DRIVER.py','prototype-refresh-03/VERIFICATION.json',
 'validation-01/RESULT.json','validation-01/ADAPTER.json','validation-01/ADAPTED.py',
 'native-protection-01/PROTECTION_RESULT.json','native-final-gates02/RESULT.json','native-final-gates02/PROTECTION.json',
 'native-final-gates02/cpu-raster.log','native-final-gates02/acceptance-open.log','native-final-gates02/sync.log',
 'FALSIFIER_PREFLIGHT_FAILURE01.json','generate-ledgers-01.log','generate-ledgers-02.log','sync-02.log',
 'native-producer-build03.log','native-producer-build04.log','native-light-owners-run03.log',
 'native-light-frame-run03.log','native-light-gpu-run04.log','native-asset-final-run.log','native-raster-final-run.log',
 'final-producer-recipes.log',
 'light-matching01/MANIFEST.json','light-matching01/MATCHING_SUMMARY.json',
 'light-matching01/match_light_helpers.py','light-matching01/finalize_light_matching.py','light-matching01/matrix-01/RESULT.json',
 'mko-queuekey02/MANIFEST.json','mko-queuekey02/MKO_QUEUEKEY_COMMAND_RECEIPT.json','mko-queuekey02/prove_mko_queue_commands.py',
 'raster-saved-context01/MANIFEST.json']:
    add(R/rel)
for item in read(R/'raster-saved-context01/MANIFEST.json')['publishable_authored']:
    src=Path(item['path']);assert sha(src)==item['sha256'];add(src)
for phase in ('baseline-03','all-01','headless-01','negative-01'):
    for name in ('RESULT.json','BUILD.json','PLAN.json','SOURCE_FILES.json','SOURCES_BEFORE.json','SOURCES_AFTER.json'):
        p=R/phase/name
        if p.is_file():add(p)
# Preserve failed/replaced measurements separately; no old receipt is silently repinned.
for rel in ('baseline-01/RESULT.json','baseline-02/RESULT.json','prototype-refresh-02/VERIFICATION.json'):
    p=R/rel
    if p.is_file():add(p)
for c in read(R/'producer-falsifier-02/RESULT.json')['cases']:
    for item in (*c['build'],c['run']):
        p=Path(item['log']['path']);assert sha(p)==item['log']['sha256'];add(p)
for name in ('run_baseline.py',):add(R/'baseline-03'/name)
prior=read(O/'INDEX.json')
for item in prior['files']:assert sha(F/item['path'])==item['sha256']
entries={x['path']:x for x in prior['files']}
entries.update({x['path']:x for x in files})
index=dict(status='PUBLISHED_DIAGNOSTIC_NATIVE_LIGHT_RASTER_COMPONENT_RETAIL_DRAW_OPEN',
    files=sorted(entries.values(),key=lambda x:x['path']), prior_index=dict(path=(O/'INDEX.json').relative_to(F).as_posix(),sha256=sha(O/'INDEX.json')),
    excluded='Original game/state/ELF/MKO/PAK payloads, native lighting asset, raw GPU captures, proprietary compilers, private matching C, object/executable/library files and raw dependency dumps remain private on D:. Their hashes/commands/results are retained in authored receipts.',
    measured=dict(baseline_targets=59,baseline_variants=65,components=28,earlier_plant_groups=25,source_plants=18,positive_controls=4,gpu_checks=6234,successful_component_frames=5,background_depth_pixels=42,separate_spec_control_changed_pixels=42),
    reuses='all/headless/negative use identical runtime/tests/cmake source; later marker-only checker metadata is not native code. Baseline03 and fresh prototype03 pin the final verifier/source state. Full native gameplay is not tested.',
    limits=['Forced diagnostic placement and visibility; six authentic snapshots have B1/B2 render bit4 clear and queue key56.','Actual wall-hider invocation, native player/task/scene-yield ingress, queue/inherited raster state and actual retail draws remain OPEN.','Bounded observed numeric vectors are not general VU or hardware equivalence. Mode7/skinned/point/138/UV/game remain OPEN.'],
    ledger=dict(verified_owners=20,transformed=2,native=236,delta=0),driver=dict(path=str(Path(__file__)),sha256=sha(Path(__file__))))
(O/'FINAL_INDEX.json').write_text(json.dumps(index,indent=2)+'\n',newline='\n')
print('PACKAGED_FINAL_NATIVE_COMPONENT',len(entries),sum(x['bytes']for x in entries.values()),flush=True)
