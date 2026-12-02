"""Extend the immutable catalogue baseline with real overlay attempts and E2 holds.

This accounts for attempts only. Historical credit, SourceABI, original-state
comparisons and native admission remain separate gates.
"""
from __future__ import annotations
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check(ok,why):
    if not ok:raise ValueError(why)
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--overlay-run',type=Path,required=True);ap.add_argument('--e2',type=Path,required=True);ap.add_argument('--abi-audit',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    out=a.out.resolve();check(out.drive.lower()=='d:','New files must remain on D:');out.mkdir(parents=True,exist_ok=False)
    base=a.baseline.resolve();run=a.overlay_run.resolve();e2=a.e2.resolve();audit_path=a.abi_audit.resolve();pins={}
    def obj(p):p=Path(p).resolve();pins[str(p)]=sha(p);return json.loads(p.read_text())
    bm=obj(base/'conversion_inventory.json');orm=obj(run/'RUN_RECEIPT.json');er=obj(e2/'E2_RECEIPT.json');ar=obj(audit_path)
    for m in(bm,orm,er,ar):
        for label in('inputs','outputs'):
            for p,h in m.get(label,{}).items():check(sha(p)==h,'Stale source/output:'+p)
    check(er['run_receipt_sha256']==sha(run/'RUN_RECEIPT.json'),'Wrong overlay candidate E2 source')
    check(ar['sealed_e2_receipt_sha256']==sha(e2/'E2_RECEIPT.json'),'Wrong ABI prerequisite audit E2 source')
    rows=[json.loads(l)for l in(base/'conversion_rows.jsonl').read_text().splitlines()]
    overlay=[json.loads(l)for l in(run/'overlay_conversion_rows.jsonl').read_text().splitlines()]
    matrix=obj(e2/'FUNCTION_MATRIX.json');ob={};mm={};aa={}
    for r in overlay:
        k=r['module']+':'+r['address'];check(k not in ob,'Duplicate overlay candidate key');ob[k]=r
    for r in matrix:
        k=(r['module'],r['image_sha256'],r['address']);check(k not in mm,'Duplicate E2 matrix key');mm[k]=r
    for r in ar['entries']:
        k=(r['module'],r['image_sha256'],r['address']);check(k not in aa,'Duplicate ABI audit key');aa[k]=r
    check(len(mm)==len(aa)==orm['analysis_passed'],'Overlay E2/ABI candidate denominator changed')
    check(len(rows)==17510 and len(ob)==2538,'Full catalogue/overlay denominator changed')
    required={r['identity']for r in rows if r['module']in('GAMER.ovl','MOVIER.ovl')and r['scope']=='in_scope'}
    check(set(ob)==required,'Overlay catalogue omission or wrong module')
    attempted=0
    for r in rows:
        if r['identity']in ob:
            o=ob[r['identity']];check(o['image_sha256']==r['original_image']['sha256'],'Overlay image confused at same VMA')
            k=(o['module'],o['image_sha256'],o['address'])
            r['native_conversion_attempt']={'status':o['analysis_status'],'module_image_entry':o['identity'],
                'overlay_observation':o,'E2_observation':mm.get(k),'SourceABI_prerequisites':aa.get(k),
                'census_receipt':str(run/'RUN_RECEIPT.json'),'E2_receipt':str(e2/'E2_RECEIPT.json'),
                'native_admission':'OPEN','credit_added':0}
        else:
            decision=r['typed_v2'];r['native_conversion_attempt']={'status':decision['status'],
                'scope':'original sealed SLUS strict census; recorded verification unchanged','native_admission':'OPEN','credit_added':0}
        if r['scope']=='in_scope'and r['catalogue_kind']=='callable':
            check(r['native_conversion_attempt']['status']in('emitted','refused','typed_analysis_pass','typed_analysis_refused'),'In-scope callable lacks actual analysis result')
            attempted+=1
    check(attempted==15669,'Incomplete actual callable attempt coverage')
    path=out/'conversion_rows.jsonl';path.write_text(''.join(json.dumps(r,sort_keys=True)+'\n'for r in rows),encoding='utf-8')
    report={'schema':'mkar.overlay-qualified-full-catalogue/v1','inputs':pins,'producer_sha256':sha(__file__),
        'catalogue_rows':len(rows),'in_scope_raw':15670,'in_scope_callable':15669,'actual_callable_attempts':attempted,
        'unattempted_in_scope_callable':0,'descriptor_count':1,'excluded_online_rows':1840,
        'overlay_actual_analysis_pass':orm['analysis_passed'],'overlay_actual_analysis_refused':orm['analysis_refused'],
        'overlay_constructed_all_measured_modes_pass_only':er['constructed_all_measured_modes_pass'],
        'overlay_execution_or_alias_unverified':er['unverified_candidate_functions'],
        'overlay_additional_branch_likely_ABI_holds':ar['additional_branch_likely_review_holds'],
        'prior_credited_native_ledger_entries':bm['summary']['prior_credited_native_ledger_entries'],
        'generated_family_obligations':bm['summary']['generated_family_obligations'],
        'native_service_closure':bm['summary']['native_service_closure'],
        'full_native_closure':0,
        'original_game_state_comparisons_added':0,'native_credit_added':0,'native_admission':'OPEN',
        'outputs':{str(path):sha(path)},'attempt_coverage':'COMPLETE_EXPLICIT_RESULTS_OR_REFUSALS',
        'limits':'Complete attempt accounting is not complete conversion, SourceABI, ownership, historical-state E2, dynamic-family coverage or gameplay acceptance.'}
    (out/'COVERAGE.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in('actual_callable_attempts','unattempted_in_scope_callable','overlay_actual_analysis_pass','overlay_actual_analysis_refused','native_admission')}))
if __name__=='__main__':
    try:main()
    except(ValueError,KeyError)as e:print('REFUSED:',e);raise SystemExit(2)
