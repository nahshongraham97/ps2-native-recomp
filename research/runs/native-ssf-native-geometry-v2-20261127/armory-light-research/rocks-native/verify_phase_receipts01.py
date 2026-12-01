from pathlib import Path
import hashlib,importlib.util,json,re,subprocess
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=Path(p).stat().st_size,sha256=sha(p))
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n',newline='\n')
def verify():
    baseline=read(R/'baseline-01/RESULT.json');assert baseline['status']=='PASS'
    assert baseline['targets']==59 and baseline['variants']==baseline['variants_passed']==65
    assert baseline['source_changes_during_build_and_run']==baseline['generated_changes_during_build_and_run']==[]
    for n in ('SOURCES_BEFORE.json','SOURCES_AFTER.json'):
        assert all(sha(F/p)==h for p,h in read(R/'baseline-01'/n).items()),n
    for row in baseline['results']:assert sha(row['binary']['path'])==row['binary']['sha256']
    all_result=read(R/'all-01/RESULT.json');assert all_result['status']=='PASS' and all_result['clients_total']==all_result['clients_passed']==28
    assert all(sha(F/p)==h for p,h in read(R/'all-01/SOURCE_FILES.json').items())
    for row in all_result['client_results']:assert sha(row['argv'][0])==row['executable_sha256']
    for phase in ('headless','negative'):
        j=read(R/(phase+'-01/RESULT.json'));assert j['status']=='PASS' and j['exit']==0 and j['game_run'] is False
        assert j['source_manifest_sha256']==all_result['source_manifest_sha256']
        assert sha(j['argv'][0])==j['executable_sha256']
    focused=read(R/'focused-02/RESULT.json');assert focused['status']=='PASS_NATIVE_ARMORY_DEPENDENCIES_ONLY'
    assert focused['component_clients']==9 and focused['source_changes']==[]
    expected={'test_native_retail_main_settings','test_native_retail_scene_bootstrap_prefix','test_native_retail_task_registry','test_native_retail_task_execution','test_native_retail_stock_task_execution','test_native_retail_task_dispatch_main','test_native_material_maintenance','test_native_retail_random','test_native_retail_armory_rocks_random'}
    binaries=[c for c in focused['commands']if 'binary_before_run'in c]
    assert {Path(c['argv'][0]).stem for c in binaries}==expected and len(binaries)==len(expected)
    for c in binaries:
        assert c['exit_code']==0 and c['binary_before_run']==c['binary_after_run']
        assert sha(c['binary_after_run']['path'])==c['binary_after_run']['sha256']
    assert 'checks=1704065' in (R/'focused-02/test_native_retail_armory_rocks_random.stdout.log').read_text()
    build=read(R/'dependency-build-03/BUILD.json')
    assert build['exit_code']==0 and build['source_changes']==[]
    assert all(sha(F/p)==h for p,h in build['source_pins'].items())
    assert all(sha(p)==h for p,h in build['artifact_pins'].items())
    fals=read(R/'falsifier-01/RESULT.json')
    assert fals['status']=='PASS_NAMED_NATIVE_CAPABILITIES_ONLY' and fals['positive_count']==8 and fals['source_plant_count']==41
    assert len(fals['cases'])==49 and fals['source_changes']==[]
    assert fals['fixture_mutations']==fals['oracle_runs']==fals['native_credit_added']==0
    for c in fals['cases']:
        assert c['status']=='PASS_EXPECTED_ASSERTION'
        assert all(b['exit_code']==0 and not b['timed_out']for b in c['build'])
        assert c['run']['exit_code']==c['expected_exit'] and not c['run']['timed_out']
        assert c['binary_before_run']==c['binary_after_run'] and sha(c['binary_after_run']['path'])==c['binary_after_run']['sha256']
        assert c['artifacts_before_link']==c['artifacts_after_run']
        assert c['required_ready_marker']in c['run']['stdout']
        assert c['required_assertion']in(c['run']['stderr']if c['source_mutation']else c['run']['stdout'])
    validation=read(R/'validation-02/RESULT.json');assert validation['status']=='PASS' and validation['all_temporary_c_writes_restored']is True
    assert read(R/'prototype-refresh-01/VERIFICATION.json')['status']=='PASS'
    gpu=next(x for x in read(R/'VERIFICATION_PROGRESS02.json')if x['log']==str(R/'gpu-regression01.log'))
    assert gpu['exit_code']==0 and gpu['executable_sha256_before']==gpu['executable_sha256_after']==sha(gpu['argv'][0])
    log=(R/'gpu-regression01.log').read_text();assert 'checks=6307'in log and 'background_pixels=42'in log
    return dict(status='PASS_CURRENT_NATIVE_ARMORY_DEPENDENCY_RECEIPTS',baseline_targets=59,baseline_variants=65,clients=28,focused_clients=9,
                source_plants=41,positive_controls=8,earlier_plant_groups=25,random_unique_outputs=851968,random_native_checks=1704065,
                source_pins=len(build['source_pins']),artifact_pins=len(build['artifact_pins']),gpu_readbacks=[pin(p)for p in sorted((R/'gpu-regression01/captures').iterdir())if p.is_file()],
                no_new_credit=True,whole_game_acceptance='OPEN')
if __name__=='__main__':
    result=verify()
    old=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130/native_final_gates02.py')
    spec=importlib.util.spec_from_file_location('protection',old);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    result['protection']=module.protection()
    save(R/'RECEIPTS_AND_PROTECTION01.json',result)
    print(result['status'],result['protection']['protected_files'],flush=True)
