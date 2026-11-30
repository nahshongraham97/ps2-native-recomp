"""Read-only result checks, then write a D:-only authored deliverable manifest."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return {'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size}
r=json.loads((ROOT/'matrix-02/RESULT.json').read_text())
assert r['status']=='BOUNDED_ATTEMPT_COMPLETE'
assert len(r['cells'])==12 and len(r['process_checks'])==7
assert all(not c['windows'] and not c['wsl'] for c in r['process_checks'])
u=[c for c in r['cells'] if c['scope']=='uploader']
n=[c for c in r['cells'] if c['scope']=='constructed_interior_scalar_probe']
assert len(u)==len(n)==6
assert all(c['exit_code']==0 and c['status']=='MISMATCH' for c in u)
assert all(c['exit_code']==0 and c['status']=='COMPILED_CONSTRUCTED_KERNEL_ONLY' for c in n)
assert r['constructed_host_compile']['exit_code']==r['constructed_host_execution']['exit_code']==0
assert r['original_uploader']['bytes']==1232 and r['original_uploader']['words']==308
assert r['interior_block']['bytes']==136 and r['interior_block']['words']==34
assert r['interior_block']['status']=='WHOLE_FUNCTION_MATCH_NOT_APPLICABLE'
for p in [r['driver'],r['checker'],*r['drafts'].values()]:assert sha(Path(p['path']))==p['sha256']
assert all(r[k]==0 for k in ('oracle_executions','model_calls','ownership_admissions','transformed_credit_added','native_credit_added'))
assert not r['canonical_sources_edited']
f=json.loads((ROOT/'matrix-01/FAILURE.json').read_text());assert f['compiler_invocations']==0
names=['run_matrix.py','run_matrix.failed-gp.py',
       'validate_receipt.py','BOUNDED_REPORT.md','matching_source_pilot_paragraph.txt',
       'matrix-01/FAILURE.json','WRAPPER_FAILURE.json','matrix-02/RESULT.json']
manifest={'schema':'mkar.armory.compiler-authored-deliverables.v1','status':'VALIDATED_BOUNDED_ATTEMPT_NOT_EQUIVALENCE',
          'files':[pin(ROOT/n) for n in names],
          'private_draft_hashes':[dict(pin(ROOT/n),publication_allowed=False) for n in ('uploader_candidate.c','normal_scale_probe.c')],
          'exclude':['ALL C compiler draft/probe contents','original binary words/listings','compiler binaries','objects','native probe executable','private disassembly'],
          'result':r['summary'],'full_function_claim':'0/6 exact; six untrimmed MISMATCH results',
          'interior_claim':'standalone original matching NOT_APPLICABLE; six constructed compile passes and three host scalar vectors only',
          'retained_failures':['matrix-01/FAILURE.json','WRAPPER_FAILURE.json'],
          'credit_added':0,'canonical_edits':False}
(ROOT/'DELIVERABLES.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('VALIDATED_BOUNDED_ATTEMPT cells=12 original_exact=0/6 interior_matching=NOT_APPLICABLE host_vectors=3/3 retained_failures=2 canonical_edits=0')
