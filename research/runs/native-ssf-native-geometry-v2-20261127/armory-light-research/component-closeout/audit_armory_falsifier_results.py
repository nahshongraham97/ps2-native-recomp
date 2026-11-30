"""Read-only independent inspection of completed falsifier artifacts."""
import hashlib
import json
from pathlib import Path
R=Path(r'D:\Codex\work\mkar-material-light-20261130')
D=R/'armory-falsifier-01'
O=R/'armory-falsifier-independent-review-01'
O.mkdir()
def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for b in iter(lambda:stream.read(4<<20),b''):h.update(b)
    return h.hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
result=load(D/'RESULT.json');plan=load(D/'PLAN.json');receipt=load(plan['build_receipt']['path'])
assert result['status']=='PASS_NAMED_NATIVE_CAPABILITIES_ONLY'
assert result['positive_count']==2 and result['source_plant_count']==11
assert result['source_changes']==[] and result['fixture_mutations']==0 and result['oracle_runs']==0
assert receipt['exit_code']==0 and receipt['source_changes']==[]
all_pins={}
def collect(value):
    if isinstance(value,dict):
        if {'path','sha256','bytes'}<=value.keys():
            prior=all_pins.get(value['path'])
            assert prior is None or prior==value['sha256'],value['path']
            all_pins[value['path']]=value['sha256']
        for child in value.values():collect(child)
    elif isinstance(value,list):
        for child in value:collect(child)
collect(result);collect(plan)
for path,expected in all_pins.items():assert digest(path)==expected,('actual artifact/source hash mismatch',path)
locked={p['path']:p['sha256'] for p in result['source_pins']}
expected={str((Path(receipt['source_root'])/rel).resolve()):h for rel,h in receipt['source_pins'].items()}
expected.update({str(Path(p).resolve()):h for p,h in receipt['artifact_pins'].items()})
assert locked==expected and result['source_pins']==plan['source_pins']
fixture=Path(receipt['source_root'])/'tests/test_retail_ssf_native_geometry.cpp'
fixture_hash=digest(fixture)
rows=[]
for case in result['cases']:
    mutation=case['source_mutation']
    assert case['status']=='PASS_EXPECTED_ASSERTION'
    assert len(case['build'])==(3 if mutation else 2)
    assert all(b['exit_code']==0 and not b['timed_out'] for b in case['build'])
    run=case['run']
    assert not run['timed_out'] and run['exit_code']==(1 if mutation else 0)
    assert run['argv'][1:]==[str(Path(run['argv'][1])),str(D/case['name']/'fixtures'),'--armory-lit-only']
    assert case['required_ready_marker'] in run['stdout']
    assert case['required_assertion'] in (run['stderr'] if mutation else run['stdout'])
    assert case['fixture_source']['sha256']==fixture_hash
    assert case['binary_before_run']==case['binary_after_run']
    assert case['artifacts_before_link']==case['artifacts_after_run']
    link=case['build'][-1]['argv']
    assert '-c' not in link and not any('allow-multiple-definition' in arg for arg in link)
    assert link.count(case['fixture_object']['path'])==1
    if mutation:
        canonical=Path(mutation['source']['path']).read_text()
        assert canonical.count(mutation['before'])==1
        assert Path(mutation['clone']['path']).read_text()==canonical.replace(mutation['before'],mutation['after'],1)
        assert case['build'][1]['argv'][case['build'][1]['argv'].index('-c')+1]==mutation['clone']['path']
        assert link.count(str(D/case['name']/'plant.obj'))==1
    for dep in case['actual_dependency_closure']:
        assert dep['path'] in locked or dep['path'] in {case['fixture_source']['path'],mutation['clone']['path'] if mutation else ''}
        if dep['path'] in locked:assert dep['sha256']==locked[dep['path']]
    rows.append(dict(name=case['name'],compile_link_exit_codes=[b['exit_code'] for b in case['build']],run_exit=run['exit_code'],ready=case['required_ready_marker'],assertion=case['required_assertion']))
assert len(rows)==13
failures=[c for c in result['commands'] if c['exit_code']!=0 or c['timed_out']]
assert len(failures)==11
assert sorted(c['argv'][0] for c in failures)==sorted(c['run']['argv'][0] for c in result['cases'] if c['source_mutation'])
assert digest(D/'DRIVER.py')==digest(Path(receipt['source_root'])/'tools/research/verify_native_ssf_animation.py')
summary=dict(status='PASS_INDEPENDENT_READ_ONLY_RESULT_AUDIT',checked_unique_recorded_file_hashes=len(all_pins),locked_input_pins=len(locked),
             locked_input_bytes=sum(p['bytes'] for p in result['source_pins']),commands=len(result['commands']),
             unexpected_command_failures=0,positive_count=2,source_plant_count=11,rows=rows,
             result_sha256=digest(D/'RESULT.json'),build_receipt_sha256=digest(plan['build_receipt']['path']),
             fixture_sha256=fixture_hash,source_changes=[],fixture_mutations=0,oracle_runs=0,
             limit='Independent audit of named component source-plant records; no claim of hardware/original-VU numeric equivalence or whole-game acceptance.')
(O/'RESULT.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
print(summary['status'],len(all_pins),'hashes;',len(rows),'cases; no unexpected failed command')
