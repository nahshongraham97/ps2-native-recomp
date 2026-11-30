from pathlib import Path
import hashlib, importlib.util, json, subprocess

W = Path(__file__).resolve().parent
F = Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
P = F.parents[2]

def read(p): return json.loads(Path(p).read_bytes())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p): return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def save(p,j): Path(p).write_text(json.dumps(j,indent=2)+'\n',newline='\n')

def verify():
    b=read(W/'baseline-02/RESULT.json')
    assert b['status']=='PASS' and b['targets']==59 and b['variants']==b['variants_passed']==65
    assert b['source_changes_during_build_and_run']==b['generated_changes_during_build_and_run']==[]
    for n in ('SOURCES_BEFORE.json','SOURCES_AFTER.json'):
        assert all(sha(F/p)==h for p,h in read(W/'baseline-02'/n).items()),n
    for row in b['results']: assert sha(row['binary']['path'])==row['binary']['sha256']
    a=read(W/'all-02/RESULT.json');assert a['status']=='PASS' and a['clients_passed']==a['clients_total']==28
    for p,h in read(W/'all-02/SOURCE_FILES.json').items(): assert sha(F/p)==h,p
    for c in a['client_results']: assert sha(c['argv'][0])==c['executable_sha256']
    for phase in ('headless','negative'):
        x=read(W/(phase+'-02/RESULT.json'))
        assert x['status']=='PASS' and x['exit']==0 and x['game_run'] is False
        assert x['source_manifest_sha256']==a['source_manifest_sha256']
        assert sha(x['argv'][0])==x['executable_sha256']
    focused=read(W/'focused-03/RESULT.json')
    assert focused['status']=='PASS_COMPONENT_ONLY' and focused['source_changes']==[]
    assert focused['audio']=='NONE' and focused['original_runs']==0
    for n in ('SOURCES_BEFORE.json','SOURCES_AFTER.json'):
        assert all(sha(F/p)==h for p,h in read(W/'focused-03'/n).items()),n
    for c in focused['commands']:
        assert c['exit_code']==0
        if 'binary_before_run' in c:
            assert c['binary_before_run']==c['binary_after_run']
            assert sha(c['binary_after_run']['path'])==c['binary_after_run']['sha256']
    build=read(W/'scene-focused-build-02/BUILD.json')
    assert build['exit_code']==0 and build['source_changes']==[]
    assert all(sha(F/p)==h for p,h in build['source_pins'].items())
    assert all(sha(p)==h for p,h in build['artifact_pins'].items())
    fals=read(W/'falsifier-02/RESULT.json')
    assert fals['status']=='PASS_NAMED_NATIVE_CAPABILITIES_ONLY'
    assert fals['positive_count']==5 and fals['source_plant_count']==32 and len(fals['cases'])==37
    assert fals['source_changes']==[] and fals['fixture_mutations']==fals['oracle_runs']==fals['native_credit_added']==0
    for c in fals['cases']:
        assert c['status']=='PASS_EXPECTED_ASSERTION'
        assert all(x['exit_code']==0 and not x['timed_out'] for x in c['build'])
        assert c['run']['exit_code']==c['expected_exit'] and not c['run']['timed_out']
        assert c['binary_before_run']==c['binary_after_run']
        assert sha(c['binary_after_run']['path'])==c['binary_after_run']['sha256']
        assert c['artifacts_before_link']==c['artifacts_after_run']
        assert c['required_ready_marker'] in c['run']['stdout']
        assert c['required_assertion'] in (c['run']['stderr'] if c['source_mutation'] else c['run']['stdout'])
    v=read(W/'validation-01/RESULT.json')
    assert v['status']=='PASS' and v['all_temporary_c_writes_restored'] is True
    assert sha(P/'research/runs/test_full_existence_validation.py')==v['original_checker_sha256']
    assert read(W/'prototype-refresh-02/VERIFICATION.json')['status']=='PASS'
    path='tests/test_retail_renderer_world.cpp'
    original=subprocess.check_output(['git','show','259ba10a:'+path],cwd=F,text=True).splitlines()
    current=(F/path).read_text().splitlines()
    checks=[(i,line) for i,line in enumerate(original) if 'check(' in line]
    assert len(checks)==39,len(checks)
    assert all(current[i]==line for i,line in checks),'original assertion lines changed'
    captures=[pin(p) for p in sorted((W/'focused-03/gpu-captures').iterdir()) if p.is_file()]
    assert len(captures)==14
    return dict(status='PASS_CURRENT_RECEIPT_SOURCE_BINARY_IDENTITIES',baseline_targets=59,baseline_variants=65,
                component_clients=28,positive_controls=5,source_plants=32,earlier_plant_groups=25,
                original_world_assertion_lines_preserved=39,source_pins=len(build['source_pins']),
                artifact_pins=len(build['artifact_pins']),gpu_readbacks=captures,
                whole_game_acceptance='OPEN',native_credit_added=0)

if __name__=='__main__':
    result=verify()
    spec=importlib.util.spec_from_file_location('prior_protection',W.parent/'native_final_gates02.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    result['protection']=m.protection()
    save(W/'CURRENT_RECEIPTS_AND_PROTECTION.json',result)
    print(result['status'],result['protection']['protected_files'])
