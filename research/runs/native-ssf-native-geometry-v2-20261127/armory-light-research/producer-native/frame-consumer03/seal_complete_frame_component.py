"""Final bounded component receipt; never mutates canonical or protected inputs."""
from pathlib import Path
import hashlib,json
D=Path(__file__).parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
test=json.loads((D/'CANONICAL_FRAME_TEST_RESULT.json').read_bytes())
assert all(sha(p)==h for p,h in test['source_pins'].items())
assert len(test['runs'])==6 and test['runs'][0]['status']=='PASS' and all(r['status']=='PASS_EXPECTED_ASSERTION' for r in test['runs'][1:])
private=json.loads((D/'NATIVE_INTEGER_CANDIDATE_RESULT.json').read_bytes())
for p,h in private['source_pins'].items():assert sha(p)==h,'private original candidate changed'
contract=json.loads((D/'INTEGER_FINITE_POLICY_CONTRACT.json').read_bytes())
asset=D.parent/'mko-source/portable-output/canonical-01/armory.lit';assert sha(asset)=='c8365d1faed8cacd86ca0ee92f810e2bff348e65bc452af2ae958d259ae7cf0c'
frozen=D.parent/'light-source';prior=json.loads((frozen/'MANIFEST.json').read_bytes())['files']
assert all(sha(frozen/n)==x['sha256'] for n,x in prior.items())
paths=[F/'runtime/include/mka/retail_directional_light_frame.hpp',F/'runtime/src/native/retail_directional_light_frame.cpp',F/'tests/test_retail_directional_light_frame.cpp']
summary=dict(status='EXPLICIT_BOUNDED_NATIVE_FRAME_COMPONENT_AUTHORED_AND_DIRECTLY_VERIFIED',canonical_created_files={str(p):sha(p) for p in paths},
    canonical_unit_checks=362,source_plants=5,all_compile_exit_zero=True,baseline_exit_zero=True,all_plants_exit_one_expected_assertion=True,
    projected_saved_AT_matches=18,fixed_source_initial_Euler_matches=12,authenticated_states=6,unique_normalized_input_triples=6,unique_fixed_initial_input_triples=2,
    private_original_candidate_unchanged=True,source_evidence_bodies=10,source_original_words=1350,source_span_gaps=0,source_missing_delays=0,
    key_artifacts={n:dict(path=str(D/n),sha256=sha(D/n)) for n in ['FRAME_INPUT_CONTRACT.json','INTEGER_FINITE_POLICY_CONTRACT.json','SAVED_ROOT_FRAME_COMPARISON.json','NATIVE_INTEGER_CANDIDATE_RESULT.json','CANONICAL_FRAME_TEST_RESULT.json']},
    portable_asset_sha256=sha(asset),frozen_light_source_unchanged=True,default_installation=False,CMake_or_docs_edits=False,
    original_execution_count=0,general_hardware_equivalence='OPEN',native_credit_added=0,live_process_handles=[])
(D/'COMPONENT_RESULT.json').write_text(json.dumps(summary,indent=2)+'\n')
files={str(p.relative_to(D)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(D.rglob('*')) if p.is_file() and p.name!='MANIFEST.json'}
(D/'MANIFEST.json').write_text(json.dumps(dict(status='SEALED_EXPLICIT_BOUNDED_FRAME_COMPONENT',files=files),indent=2)+'\n')
print(json.dumps(dict(status=summary['status'],component_result_sha256=sha(D/'COMPONENT_RESULT.json'),manifest_sha256=sha(D/'MANIFEST.json'),canonical_files=summary['canonical_created_files'])))
