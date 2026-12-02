"""Conservative source-ABI holds discovered after the sealed E2 observation run.

A raw branch-likely instruction plus a typed pointer argument is a review
obligation, not proof that the branch reads a pointer. It cannot grant clearance.
"""
from __future__ import annotations
import argparse,hashlib,json,struct
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--e2',required=True,type=Path);ap.add_argument('--out',required=True,type=Path);a=ap.parse_args()
    out=a.out.resolve()
    if out.drive.lower()!='d:':raise ValueError('Outputs must remain on D:')
    out.mkdir(parents=True,exist_ok=False)
    e2=a.e2.resolve();receipt=json.loads((e2/'E2_RECEIPT.json').read_text());run=Path(receipt['run_receipt']).parent
    matrix=json.loads((e2/'FUNCTION_MATRIX.json').read_text());source={r['module']+':'+r['address']:r for r in map(json.loads,(run/'overlay_conversion_rows.jsonl').read_text().splitlines())}
    compiler_path=run/'source/native_typed_v2.cpp';compiler=compiler_path.read_text()
    branch_guard = ('// Apply the same provenance/nullability checks before a branch-likely delay slot.\n                if (!check_and_mark(*bb.term)) return {};' in compiler)
    entries=[];pins={str(e2/'E2_RECEIPT.json'):sha(e2/'E2_RECEIPT.json'),str(e2/'FUNCTION_MATRIX.json'):sha(e2/'FUNCTION_MATRIX.json'),str(Path(__file__).resolve()):sha(__file__)}
    for row in matrix:
        original=source[row['module']+':'+row['address']];image=Path(original['original_bytes']['image_path']);pins[str(image)]=sha(image)
        if pins[str(image)]!=row['image_sha256']:raise ValueError('Wrong original module image')
        raw=image.read_bytes();b=original['original_bytes'];offset=b['file_offset'];length=int(b['end_exclusive'],16)-int(b['begin'],16)
        typed_pointer_registers=[p['register']for p in original['params']if p['kind']in(5,6)]
        branches=[]
        if typed_pointer_registers:
            for index,(word,)in enumerate(struct.iter_unpack('<I',raw[offset:offset+length])):
                if word>>26 in(20,21):branches.append({'pc':f"{int(row['address'],16)+index*4:08x}",'word':f'{word:08x}','rs':(word>>21)&31,'rt':(word>>16)&31})
        reasons=list(row['membership_reasons'])if row['E2_membership']=='unverified'else[]
        if branches and not branch_guard:reasons.append('Branch-likely typed-pointer provenance/identity handling needs original CFG proof or a strengthened analyzer guard; raw span scan cannot clear it')
        entries.append({'module':row['module'],'image_sha256':row['image_sha256'],'address':row['address'],
            'observed_constructed_membership':row['E2_membership'],'typed_pointer_parameter_registers':typed_pointer_registers,
            'branch_likely_source_words':branches,'additional_abi_hold':bool(branches) and not branch_guard,'reasons':reasons,
            'source_ABI_admitted':False,'native_admission':'OPEN','credit_added':0})
    result={'schema':'mkar.overlay-abi-prerequisites/v1','inputs':pins,'sealed_e2_receipt_sha256':sha(e2/'E2_RECEIPT.json'),
        'compiler_source_path':str(compiler_path),'compiler_source_sha256':sha(compiler_path),
        'branch_likely_guard_present':branch_guard,
        'candidate_functions':len(entries),'observed_constructed_all_modes_pass':receipt['constructed_all_measured_modes_pass'],
        'prior_execution_or_partial_alias_unverified':receipt['unverified_candidate_functions'],
        'additional_branch_likely_review_holds':sum(r['additional_abi_hold']for r in entries),
        'source_ABI_admitted':0,'native_admission':'OPEN','credit_added':0,'entries':entries,
        'limit':'This supplement preserves measured positives/nonpasses and imposes conservative review holds. An unflagged raw span is not proof of SourceABI, ownership, lifetime, physical-EE numeric semantics or historical game-state equivalence.'}
    (out/'ABI_PREREQUISITES.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('candidate_functions','observed_constructed_all_modes_pass','prior_execution_or_partial_alias_unverified','additional_branch_likely_review_holds','source_ABI_admitted')}))
if __name__=='__main__':main()
