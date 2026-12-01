import hashlib,json
from pathlib import Path
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';B=Path(r'D:\Codex\work\mkar-pivot-20261201/build')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for family,path in [('strict',R/'strict-proof03/V2_STAGE_B_RECEIPT.json'),('legacy',R/'verification03/VERIFICATION.json')]:
 d=json.loads(path.read_text())
 for name,expected in d['source_sha256'].items():
  p=(B/Path(name).relative_to('b'))if name.startswith('b/')else F/name
  actual=sha(p)if p.is_file()else None;rows.append({'family':family,'kind':'source','key':name,'path':str(p),'expected_sha256':expected,'actual_sha256':actual,'matches':expected==actual})
 if family=='strict':
  for c in d['checks']:
   name=c['name'];leaf={'v2-unit':'test_native_typed_v2.exe','v2-e2':'test_native_typed_v2_e2.exe','v2-retail':'test_native_typed_v2_retail.exe','native-object':'libmka_native_typed_v2_retail.a'}[name];expected=c.get('binary_sha256',c.get('archive_sha256'));p=B/leaf;actual=sha(p);rows.append({'family':family,'kind':'binary_or_archive','key':name,'path':str(p),'expected_sha256':expected,'actual_sha256':actual,'matches':expected==actual})
 else:
  for leaf,expected in [('test_phase5_generated_transform.exe',d['binary_sha256']),('libmka_transformed_overlay_initializers.a',next(c['archive_sha256']for c in d['checks']if c['name']=='native-object'))]:
   p=B/leaf;actual=sha(p);rows.append({'family':family,'kind':'binary_or_archive','key':leaf,'path':str(p),'expected_sha256':expected,'actual_sha256':actual,'matches':expected==actual})
 for key,leaf in [('input_manifest_sha256',P/'launchers/oracle_original_manifest.json'),('elf_sha256',P/'research/inputs/SLUS_214.10')]:
  if key in d:rows.append({'family':family,'kind':'input','key':key,'path':str(leaf),'expected_sha256':d[key],'actual_sha256':sha(leaf),'matches':d[key]==sha(leaf)})
v=json.loads((R/'validation-01/RESULT.json').read_text());changed=[row for row in rows if not row['matches']]
obj={'schema':'mkar.stageb.final-receipt-pin-recheck.v1','status':'PASS'if not changed and v['status']=='PASS'and v['all_temporary_c_writes_restored']else'FAIL','pins_checked':len(rows),'changed':changed,'rows':rows,'validation_status':v['status'],'temporary_c_files_restored':len(v['existing_c_files_before']),'all_temporary_c_writes_restored':v['all_temporary_c_writes_restored'],'native_build_or_clients_executed':False}
p=R/'pipeline01/POST_VALIDATION_PINS01.json';p.write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps({'status':obj['status'],'checked':len(rows),'changed':len(changed),'temporary_c_files_restored':obj['temporary_c_files_restored'],'sha256':sha(p),'validation_sha256':sha(R/'validation-01/RESULT.json')}));assert obj['status']=='PASS'
