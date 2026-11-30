from pathlib import Path
import hashlib,json,shutil
W=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/producer-native/wall-visibility01/'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n',newline='\n')
assert read(W/'final-gates02/RESULT.json')['status']=='PASS_BOUNDED_COMPONENT_CLOSEOUT_GATES'
selected={}
def add(source,relative):
    source=Path(source);assert source.is_file(),source
    assert source.suffix in ('.json','.py','.log'),source
    assert '.private.' not in source.name and not source.name.startswith(('ins_','dec_','refs_','meta_')),source
    destination=B+relative
    assert destination not in selected,(source,destination)
    selected[destination]=source

source_selection=read(W/'SOURCE_EVIDENCE_PACKAGE_SELECTION.json')
oldprefix=source_selection['proposed_repository_relative_prefix']+'/'
for entry in source_selection['entries']:
    source=Path(entry['source']['path']);assert source.stat().st_size==entry['source']['bytes'] and sha(source)==entry['source']['sha256']
    assert entry['destination_relative'].startswith(oldprefix)
    add(source,'source/'+entry['destination_relative'][len(oldprefix):])
for name in ('SOURCE_EVIDENCE_PACKAGE_SELECTION.json','NATIVE_VISIBILITY_QUEUE_COMPONENT.json','PRE_CLOSEOUT_RECORD.json',
             'CURRENT_RECEIPTS_AND_PROTECTION.json','FALSIFIER_ASSERTION_ORDER_CORRECTION.json','CLOSEOUT_WRAPPER_FAILURE01.json',
             'SOURCE_PLANTS32.json','SOURCE_PLANTS32_PLAN02.json','FALSIFIER_PREFLIGHT_FAILURE01.json','GPU_ORDER_TEST_HARDENING.json',
             'verify_current_receipts.py','update_closeout_records.py','final_gates.py','final_gates02.py','package_evidence.py',
             'build_focused.py','build_focused02.py','build_focused03.py','collect_scene_build_receipt01.py','collect_scene_build_receipt02.py',
             'run_regressions.py','run_regressions02.py','run_validation01.py','refresh_prototypes01.py','refresh_prototypes02.py',
             'update_prototype_measurement01.py','update_prototype_measurement02.py','add_queue_order_gpu_controls.py','prepare_plants.py'):
    add(W/name,name)
for directory in ('focused-01','focused-02','focused-03','baseline-02','all-02','headless-02','negative-02',
                  'scene-focused-build-01','scene-focused-build-02','family-build01','falsifier-preflight02','validation-01',
                  'prototype-refresh-02','final-gates01','final-gates02','model'):
    folder=W/directory
    assert folder.is_dir(),directory
    for source in sorted(folder.iterdir()):
        if source.is_file() and source.suffix in ('.json','.py','.log'):add(source,directory+'/'+source.name)
for phase in ('falsifier-01','falsifier-02'):
    add(W/phase/'RESULT.json',phase+'/RESULT.json')
    for source in sorted((W/phase).glob('*/*.log')):add(source,phase+'/'+source.relative_to(W/phase).as_posix())
for source in sorted(W.glob('*driver*.log')):add(source,source.name)
add(W/'pre-fix-artifacts01/MANIFEST.json','pre-fix-artifacts01/MANIFEST.json')
add(W/'before-gpu-order-hardening/BINARY.json','before-gpu-order-hardening/BINARY.json')

root=F/B;assert not root.exists(),'Never overwrite a published/previous evidence package'
rows=[]
for relative,source in sorted(selected.items()):
    destination=F/relative;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,destination)
    assert sha(destination)==sha(source)
    rows.append(dict(path=relative,sha256=sha(destination),bytes=destination.stat().st_size,private_original=str(source)))
index=dict(schema='mkar.native-armory-visibility-queue.evidence-index.v1',status='PINNED_AUTHORED_COMPONENT_EVIDENCE',files=rows,
           original_assets_binaries_states_manuals_and_raw_captures_committed=False,
           input_policy='Authored receipts/logs/scripts only. Private original inputs remain separately pinned. Source summary projections are explicitly labelled; raw listing and original execution are not claimed.',
           ledger=dict(verified_owners=20,transformed=2,native=236,delta=0),whole_game_acceptance='OPEN')
save(root/'INDEX.json',index)
record=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';data=read(record)
data['retail_visibility_queue_20261130']['published_evidence']=dict(path=B+'INDEX.json',sha256=sha(root/'INDEX.json'),files=len(rows),bytes=sum(r['bytes']for r in rows))
data['retail_visibility_queue_20261130']['closeout_gates']=dict(path=B+'final-gates02/RESULT.json',sha256=sha(F/(B+'final-gates02/RESULT.json')))
save(record,data)
save(W/'PACKAGE_CREATED.json',dict(files=len(rows),bytes=sum(r['bytes']for r in rows),index=B+'INDEX.json',index_sha256=sha(root/'INDEX.json')))
print('PACKAGED_AUTHORED_EVIDENCE',len(rows),sum(r['bytes']for r in rows),flush=True)
