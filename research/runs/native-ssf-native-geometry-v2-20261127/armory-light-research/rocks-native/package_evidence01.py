from pathlib import Path
import gzip,hashlib,json,shutil
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/rocks-native/'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n',newline='\n')
assert read(R/'final-gates01/RESULT.json')['status']=='PASS_NATIVE_ARMORY_DEPENDENCIES_CLOSEOUT_GATES'
selected={}
def add(source,suffix):
    source=Path(source);assert source.is_file(),source
    assert source.suffix in('.json','.py','.log'),source
    assert '.private.'not in source.name and not any(part in ('build','captures','temp')for part in source.relative_to(source.anchor).parts),source
    assert suffix not in selected,suffix
    selected[suffix]=source
selection=read(R/'SOURCE_PROOF_PUBLICATION_SELECTION.json')
assert selection['status']=='EXPLICIT_CLOSEOUT_ALLOWLIST_NOT_ADMISSION'
for row in selection['files']:
    source=Path(row['source']['path']);assert source.stat().st_size==row['source']['bytes'] and sha(source)==row['source']['sha256']
    assert row['reference_following_authorized']is False
    add(source,row['destination_suffix'])
for name in('START.json','NATIVE_ARMORY_DEPENDENCIES_COMPONENT.json','RANDOM_ADOPTION01.json','SHARED_SOURCE_STEP_IMPLEMENTATION01.json',
            'PRODUCTION_SOURCE_AUDIT01.json','CPU_RASTER_AUDIT01.log','RECEIPTS_AND_PROTECTION01.json','SOURCE_PROOF_PUBLICATION_SELECTION.json',
            'SOURCE_PLANTS09.json','SOURCE_PLANTS41.json','EVIDENCE_LINE_RELOCATION01.json','EVIDENCE_RELOCATION_WRAPPER_FAILURE01.json','EVIDENCE_LINES_BEFORE01.json',
            'FALSIFIER_PREFLIGHT_FAILURE01.json','COLLECTOR_PATH_ESCAPE_FAILURE02.json','REGRESSION_ADAPTERS01.json','REGRESSION_PROGRESS01.json',
            'VERIFICATION_PROGRESS01.json','VERIFICATION_PROGRESS02.json','FALSIFICATION_PROGRESS01.json','FALSIFICATION_PROGRESS02.json',
            'build_focused01.py','complete_focused02.py','prepare_source_plants01.py','run_regressions01.py','refresh_prototypes01.py',
            'update_prototype_measurement01.py','refresh_preserved_evidence_lines01.py','refresh_preserved_evidence_lines02.py',
            'run_validation01.py','run_validation02.py','collect_dependency_receipt01.py','collect_dependency_receipt03.py',
            'finish_verification01.py','finish_verification02.py','falsify_current01.py','falsify_current02.py',
            'verify_phase_receipts01.py','final_gates01.py','closeout_records01.py','package_evidence01.py'):
    add(R/name,name)
for folder in('focused-01','focused-02','baseline-01','all-01','headless-01','negative-01','prototype-refresh-01',
              'validation-01','validation-02','dependency-build-01','dependency-build-03','falsifier-preflight02','final-gates01'):
    directory=R/folder;assert directory.is_dir(),folder
    for path in sorted(directory.iterdir()):
        if path.is_file()and path.suffix in('.json','.py','.log'):add(path,folder+'/'+path.name)
add(R/'falsifier-01/RESULT.json','falsifier-01/RESULT.json')
for path in sorted((R/'falsifier-01').glob('*/*.log')):add(path,'falsifier-01/'+path.relative_to(R/'falsifier-01').as_posix())
for path in sorted(R.glob('*driver*.log')):add(path,path.name)
add(R/'gpu-regression01.log','gpu-regression01.log');add(R/'gpu-regression-build01.log','gpu-regression-build01.log')
root=F/B;assert not root.exists(),'Never overwrite a previous/published package'
rows=[]
for suffix,source in sorted(selected.items()):
    raw=source.read_bytes();raw_sha=hashlib.sha256(raw).hexdigest()
    compress=source.suffix=='.log'or len(raw)>524288
    destination=F/(B+suffix+('.gz'if compress else ''));destination.parent.mkdir(parents=True,exist_ok=True)
    data=gzip.compress(raw,mtime=0)if compress else raw
    destination.write_bytes(data)
    assert (gzip.decompress(data)if compress else data)==raw
    rows.append(dict(path=destination.relative_to(F).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
                     encoding='gzip'if compress else 'identity',uncompressed_bytes=len(raw),uncompressed_sha256=raw_sha,private_original=str(source)))
index=dict(schema='mkar.native-armory-rocks.authored-evidence.v1',status='PINNED_NATIVE_DEPENDENCY_COMPONENT_EVIDENCE',files=rows,
           raw_assets_binaries_states_private_vectors_original_listings_and_GPU_captures_committed=False,
           compression='All logs and large JSON are byte-reversible deterministic gzip; both raw and stored hashes are pinned. No measured log content/expectation is edited.',
           whole_game_acceptance='OPEN',ledger=dict(verified_owners=20,transformed=2,native=236,delta=0))
save(root/'INDEX.json',index)
record=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';j=read(record)
j['retail_armory_rocks_20261130']['published_evidence']=dict(path=B+'INDEX.json',sha256=sha(root/'INDEX.json'),files=len(rows),stored_bytes=sum(x['bytes']for x in rows),raw_bytes=sum(x['uncompressed_bytes']for x in rows))
save(record,j)
save(R/'PACKAGE_CREATED01.json',j['retail_armory_rocks_20261130']['published_evidence'])
print('PACKAGED_NATIVE_DEPENDENCY_EVIDENCE',len(rows),sum(x['bytes']for x in rows),flush=True)
