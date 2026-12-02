"""Verify complete per-image E2 membership without discarding any nonpass."""
from __future__ import annotations
import argparse,copy,hashlib,json,re
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,why):
    if not ok:raise ValueError(why)
def key(r):return(r['module'],r['image_sha256'],r['address'])
def verify_inputs(pins):
    for p,h in pins.items():require(sha(p)==h,'Stale input/output:'+p)

def verify_membership(receipt,matrix,candidates):
    required={key(r):r for r in candidates};actual={}
    for r in receipt['observations']:
        k=key(r);require(k in required,'Wrong module/image E2 observation')
        require(r['mode']not in actual.setdefault(k,{}),'Duplicate per-function E2 mode');actual[k][r['mode']]=r
    require(set(actual)==set(required),'Omitted E2 candidate function')
    projected={}
    for k,r in required.items():
        modes={'baseline','heldout'}
        if sum(p['kind']in(5,6)for p in r['params'])>=2:modes.add('alias')
        require(set(actual[k])==modes,'Missing required source-ABI alias/heldout obligation')
        projected[k]=any(o['exit_code']!=0 for o in actual[k].values())
    actual_matrix={}
    for r in matrix:
        k=key(r);require(k not in actual_matrix,'Duplicate function matrix entry');actual_matrix[k]=r
        require(k in required,'Wrong module/image matrix entry')
        require((r['E2_membership']=='unverified')==projected[k],'False E2 membership: failed or alias-refused function promoted')
        require(r['native_admission']=='OPEN' and r['credit_added']==0 and r['original_game_state_comparisons']==0,'Constructed evidence promoted to native/game-state admission')
    require(set(actual_matrix)==set(required),'Omitted function matrix entry')
    passed=sum(not failed for failed in projected.values())
    require(receipt['constructed_all_measured_modes_pass']==passed,'Incorrect E2 passed-function count')
    require(receipt['unverified_candidate_functions']==len(required)-passed,'Nonpass functions hidden')
    require(receipt['candidate_functions']==len(required),'Candidate denominator changed')
    require(receipt['comparison_observations']==sum(len(x)for x in actual.values()),'Observation denominator changed')
    require(receipt['original_game_state_comparisons']==0 and receipt['native_admission']=='OPEN' and receipt['credit_added']==0,'Native/source ownership admission fabricated')
    return passed

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--e2',required=True,type=Path);ap.add_argument('--out',required=True,type=Path);a=ap.parse_args()
    p=a.e2.resolve();out=a.out.resolve();require(out.drive.lower()=='d:','Outputs must stay on D:');out.mkdir(parents=True,exist_ok=False)
    r=json.loads((p/'E2_RECEIPT.json').read_text());verify_inputs(r['inputs']);verify_inputs(r['outputs'])
    require(sha(r['run_receipt'])==r['run_receipt_sha256'],'Overlay compiler/census receipt changed')
    run=Path(r['run_receipt']).parent;source=json.loads(Path(r['run_receipt']).read_text());verify_inputs(source['inputs']);verify_inputs(source['outputs'])
    rows=[x for x in map(json.loads,(run/'overlay_conversion_rows.jsonl').read_text().splitlines())if x['analysis_status']=='typed_analysis_pass']
    matrix=json.loads(Path(r['function_matrix']).read_text());passed=verify_membership(r,matrix,rows)
    for o in r['observations']:
        require(sha(o['log'])==o['log_sha256'],'E2 executed log changed')
        log=Path(o['log']).read_text();m=re.search(r'E2 Differential Summary: total=(\d+) passed=(\d+) mismatches=(\d+) timeouts=(\d+)',log)
        require(m is not None and int(m[1])==1,'E2 observation lacks exact function denominator')
        require((o['exit_code']==0)==(int(m[2])==1 and int(m[3])==0 and int(m[4])==0),'Exit code contradicts actual E2 log')
    for plant in r['comparison_plants']:
        require(plant['exit_code']==1 and sha(plant['log'])==plant['log_sha256'],'Comparison plant did not reject')
        require(plant['rejection_marker']in Path(plant['log']).read_text(),'Comparison plant wrong rejection gate')
    gp=r['GP_prerequisite_controls'];require(sha(gp['path'])==gp['sha256'],'GP control receipt changed')
    require(json.loads(Path(gp['path']).read_text())['negative_controls_rejected']==7,'GP/rodata/callee/mapping controls incomplete')
    tests=[]
    def reject(label,alter,needle):
        rr,mm=copy.deepcopy(r),copy.deepcopy(matrix);alter(rr,mm)
        try:verify_membership(rr,mm,rows)
        except ValueError as e:require(needle in str(e),'Unexpected negative gate:'+str(e));tests.append({'plant':label,'result':'REJECTED','reason':str(e)})
        else:raise ValueError('Accepted planted '+label)
    reject('timeout_function_promoted',lambda rr,mm:next(x for x in mm if x['address']=='007ca9a0').update(E2_membership='constructed_component_all_measured_modes_pass_only'),'False E2 membership')
    reject('partial_width_alias_function_promoted',lambda rr,mm:next(x for x in mm if x['address']=='007d5b78').update(E2_membership='constructed_component_all_measured_modes_pass_only'),'False E2 membership')
    reject('alias_nonpass_discarded',lambda rr,mm:rr['observations'].pop(next(i for i,x in enumerate(rr['observations'])if x['address']=='007d5b78'and x['mode']=='alias')),'Missing required')
    reject('candidate_omitted',lambda rr,mm:rr.update(observations=[x for x in rr['observations']if x['address']!='007ca9a0']),'Omitted E2')
    reject('wrong_image_same_vma',lambda rr,mm:rr['observations'][0].update(image_sha256='0'*64),'Wrong module/image')
    reject('duplicate_observation',lambda rr,mm:rr['observations'].append(copy.deepcopy(rr['observations'][0])),'Duplicate')
    reject('constructed_evidence_claimed_as_game_state',lambda rr,mm:rr.update(original_game_state_comparisons=61),'Native/source ownership')
    pins=dict(r['inputs']);pins[next(iter(pins))]='0'*64
    try:verify_inputs(pins)
    except ValueError as e:tests.append({'plant':'stale_source_digest','result':'REJECTED','reason':str(e)})
    else:raise ValueError('Stale source pin accepted')
    result={'schema':'mkar.overlay-e2-verification/v1','status':'COMPLETE_MATRIX_AND_SOURCE_PINS_VERIFIED',
        'e2_receipt':str(p/'E2_RECEIPT.json'),'e2_receipt_sha256':sha(p/'E2_RECEIPT.json'),'producer_sha256':sha(__file__),
        'candidate_functions':len(rows),'constructed_all_measured_modes_pass':passed,'unverified_functions':len(rows)-passed,
        'membership_plants':tests,'original_game_state_comparisons':0,'native_admission':'OPEN','credit_added':0}
    (out/'VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','candidate_functions','constructed_all_measured_modes_pass','unverified_functions')}))
if __name__=='__main__':
    try:main()
    except(ValueError,KeyError)as e:print('REFUSED:',e);raise SystemExit(2)
