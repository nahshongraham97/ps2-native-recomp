"""Pin bounded source/projection evidence without running original or native runtime."""
from pathlib import Path
import hashlib,json
D=Path(__file__).parent;BASE=D.parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
w=json.loads((D/'WORD_JOINS.json').read_bytes());r=json.loads((D/'SAVED_ROOT_FRAME_COMPARISON.json').read_bytes())
contract=json.loads((D/'FRAME_INPUT_CONTRACT.json').read_bytes())
assert w['total_bodies']==10 and w['listed_words']==1350 and w['omitted_span_words']==w['missing_listed_delays']==0
assert len(r['records'])==18 and len({x['state'] for x in r['records']})==6
assert all(x['root_flags_before']==15 and x['root_flags_after_1a90b0']==10 and x['parent']=='00000000' and x['child']=='00000000' for x in r['records'])
rates=[dict(policy=r['records'][0]['numeric_policy_comparisons'][i]['policy'],at_exact=sum(x['numeric_policy_comparisons'][i]['exact_match_modelling_at'] for x in r['records']),
            at_total=18,fixed_initial_Euler_exact=sum(x['numeric_policy_comparisons'][i]['fixed_record_produced_euler_matches'] is True for x in r['records']),fixed_initial_Euler_total=12) for i in range(3)]
assert [x['at_exact'] for x in rates]==[0,0,18] and [x['fixed_initial_Euler_exact'] for x in rates]==[6,6,12]
asset=BASE/'mko-source/portable-output/canonical-01/armory.lit'
assert sha(asset)=='c8365d1faed8cacd86ca0ee92f810e2bff348e65bc452af2ae958d259ae7cf0c'
summary=dict(status='BOUNDED_ROOT_FRAME_CONSUMPTION_SOURCE_AND_SAVED_POLICY_EVIDENCE',
    source_bodies=10,original_words=1350,span_gaps=0,missing_listed_delays=0,authenticated_states=6,root_directionals=18,
    root_copy_bytes=64,all_parent_null_root_self_child_null=True,all_stored_world_already_equals_model=True,
    numeric_policy_rates=rates,numeric_authority='Bounded protected-runtime-policy agreement with actual saved finite values; no general hardware equivalence.',
    unchanged_portable_asset_sha256=sha(asset),ambient_source_mask_retained=3,ambient_owner_mask_consumption='ignored by original128140tag1',
    source_input_pins={str(p):sha(p) for p in [BASE/'saved-light-context01/INTAKE_RESULT.json',BASE/'saved-light-context01/ARMORY_LIGHT_CONTEXT_RESULT.json',BASE/'saved-light-context01/PRODUCER_ABI_RECEIPT.json',BASE/'mko-source/EULER_PRODUCER_CONTRACT.json',Path(r['implementation_policy_source']['path'])]},
    oracle_runs=0,runtime_processes=0,savedstate_mutations=0,canonical_edits=0,native_credit_added=0,live_process_handles=[])
(D/'RESULT.json').write_text(json.dumps(summary,indent=2)+'\n')
manifest={str(p.relative_to(D)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(D.rglob('*')) if p.is_file() and p.name!='MANIFEST.json'}
(D/'MANIFEST.json').write_text(json.dumps(dict(status='SEALED_ROOT_FRAME_CONSUMER03',files=manifest),indent=2)+'\n')
print(json.dumps(dict(status=summary['status'],result_sha256=sha(D/'RESULT.json'),contract_sha256=sha(D/'FRAME_INPUT_CONTRACT.json'),manifest_sha256=sha(D/'MANIFEST.json'))))
