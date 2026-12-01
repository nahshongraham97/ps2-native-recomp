from pathlib import Path
import importlib.util,json
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');spec=importlib.util.spec_from_file_location('pub',R/'publish01.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
old=m.load(m.F/m.PACKAGE/'INDEX.json')['files']
files=[R/'strict-proof03/V2_STAGE_B_PROOF.json',R/'strict-proof03/V2_STAGE_B_RECEIPT.json',R/'verification03/VERIFICATION.json',R/'pipeline01/POST_BUILD_PIN_COMPARISON01.json']
new=m.publish_files(files);allrows={x['path']:x for x in old+new};m.save(m.F/m.PACKAGE/'INDEX.json',dict(schema='mkar.stageb.production.evidence-index.v1',files=[allrows[k]for k in sorted(allrows)],scope='Authored verification and controller snapshots only; early pipeline preparation records are historical. Final measurement uses strict-proof03 and verification03 after retained full rebuild.'))
def rel(p):return m.PACKAGE+'/'+p
receipt=m.load(R/'strict-proof03/V2_STAGE_B_RECEIPT.json');proof=m.load(R/'strict-proof03/V2_STAGE_B_PROOF.json');legacy=m.load(R/'verification03/VERIFICATION.json')
assert receipt['status']==legacy['status']=='PASS';assert receipt['functions']==proof['functions']
for root in(m.P,m.F):
 path=root/'research/ledger/aot_coverage_inventory.json';inv=m.load(path);x=inv['memory_abi_transform'];oldx=json.loads(json.dumps(x))
 assert len(x['functions'])==x['transformed_count'];g=x['additional_measurements'];assert len(g)==1 and g[0]['schema']=='native_typed_v2_stage_b_v1';assert g[0]['functions']==proof['functions']
 g[0].update(proof_path=rel('strict-proof03/V2_STAGE_B_PROOF.json'),proof_sha256=m.sha(files[0]),receipt_path=rel('strict-proof03/V2_STAGE_B_RECEIPT.json'),receipt_sha256=m.sha(files[1]))
 measurement=x['measurement'];assert measurement['receipt_sha256']==m.sha(files[2]);measurement['receipt_path']=rel('verification03/VERIFICATION.json')
 assert x['functions']==oldx['functions']and x['transformed_count']==oldx['transformed_count']
 m.save(path,inv)
print('REPOINTED_SAME_MEASURED_FUNCTIONS_TO_PUBLISHED_CURRENT_RECEIPTS',len(proof['functions']))
