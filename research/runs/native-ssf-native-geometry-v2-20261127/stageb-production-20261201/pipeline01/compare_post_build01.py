import hashlib,json
from pathlib import Path
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');B=Path(r'D:\Codex\work\mkar-pivot-20261201/build')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads((R/'strict-proof01/V2_STAGE_B_RECEIPT.json').read_text());rows=[]
for c in d['checks']:
 name=c['name']
 p=B/({'v2-unit':'test_native_typed_v2.exe','v2-e2':'test_native_typed_v2_e2.exe','v2-retail':'test_native_typed_v2_retail.exe','native-object':'libmka_native_typed_v2_retail.a'}[name])
 old=c.get('binary_sha256',c.get('archive_sha256'));now=sha(p);rows.append({'name':name,'path':str(p),'recorded_sha256':old,'current_sha256':now,'matches':old==now})
old=json.loads((R/'verification01/VERIFICATION.json').read_text());p=B/'test_phase5_generated_transform.exe';oldsha=old['binary_sha256'];rows.append({'name':'legacy-binary','path':str(p),'recorded_sha256':oldsha,'current_sha256':sha(p),'matches':oldsha==sha(p)})
p=B/'libmka_transformed_overlay_initializers.a';oldsha=next(x['archive_sha256']for x in old['checks']if x['name']=='native-object');rows.append({'name':'legacy-archive','path':str(p),'recorded_sha256':oldsha,'current_sha256':sha(p),'matches':oldsha==sha(p)})
res={'status':'RECHECKED_CURRENT_POST_BUILD','rows':rows,'all_match':all(x['matches']for x in rows)};(R/'pipeline01/POST_BUILD_PIN_COMPARISON01.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res))
