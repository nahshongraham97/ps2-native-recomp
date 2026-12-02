from pathlib import Path
import csv,hashlib,io,json,re
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');O=R/'anchor-correction05';O.mkdir()
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8',newline='\n')
mapping={
 '001a0210':('runtime/src/native/retail_renderer_matrix.cpp','set_tolerances','tests/test_retail_renderer_matrix.cpp','1A0210 exact data copies,not numeric validation;un'),
 '001a3190':('runtime/src/native/retail_renderer_core.cpp','register_factory','tests/test_retail_renderer_core.cpp','duplicate keeps first real entry and factory'),
 '001a3480':('runtime/src/native/retail_renderer_core.cpp','construct_registered','tests/test_retail_renderer_core.cpp','bare callback protocol retains actual prefix owners'),
 '001a66a0':('runtime/src/native/retail_renderer_core.cpp','register_core_plugins','tests/test_retail_renderer_core.cpp','independent original registration order/sizeIDs'),
 '001b72b0':('runtime/src/native/retail_renderer_raster_registration.cpp','register_object_extensions_1b72b0','tests/test_retail_renderer_raster_registration.cpp','production metadata retained by actual Core'),
}
before=(P/'research/ledger/ported_function_evidence.json').read_bytes();d=json.loads(before);new={};changes=[]
for address,(source,method,test,assertion) in mapping.items():
 s=(F/source).read_text().splitlines();sl=[i+1 for i,l in enumerate(s)if method+'(' in l];assert sl
 t=(F/test).read_text().splitlines();tl=[i+1 for i,l in enumerate(t)if assertion in l];assert len(tl)==1,(address,tl)
 new[address]=f'{source}:{sl[0]} [{method}] ({test}:{tl[0]} "{assertion}")'
 changes.append(dict(address=address,before=d[address],after=new[address],scope='Evidence anchor corrected to current independently executed actual callback/runtime assertions. No new admission.'))
 d[address]=new[address]
for root,role in [(P,'parent'),(F,'fork')]:
 ev=root/'research/ledger/ported_function_evidence.json';assert ev.read_bytes()==before
 (O/(role+'-evidence.before.json')).write_bytes(ev.read_bytes());save(ev,d)
 p=root/'research/ledger/functions.csv';data=p.read_bytes();(O/(role+'-functions.before.csv')).write_bytes(data)
 rows=list(csv.DictReader(io.StringIO(data.decode())));old=[dict(r)for r in rows];counts={}
 for row in rows:
  a=row['address'].lower()
  if row['module']=='SLUS_214.10' and a in new:
   assert row['evidence_path']==json.loads(before)[a]
   row['evidence_path']=new[a];counts[a]=counts.get(a,0)+1
 assert counts=={a:1 for a in new}
 for x,y in zip(old,rows):
  assert {k:v for k,v in x.items()if k!='evidence_path'}=={k:v for k,v in y.items()if k!='evidence_path'}
 out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows);p.write_bytes(out.getvalue().encode())
 assert len(rows)==17510
 print(role,sha(ev),sha(p))
save(O/'METADATA_DELTA05.json',dict(status='PASS_FIVE_EXISTING_CREDIT_ROWS_ONLY_EVIDENCE_LOCATORS_CORRECTED',changes=changes,functions_rows=17510,changed_fields=['evidence_path'],unchanged_fields='All other CSV fields including ownership/status/credit/membership/transformation.',fork_evidence_sha256=sha(F/'research/ledger/ported_function_evidence.json'),fork_functions_sha256=sha(F/'research/ledger/functions.csv'),no_compiled_sources_changed=True,full_suite03_scope='Original suite1196-source manifest retained unchanged. Five metadata locators updated after suite; final fresh legacy05 receipt must authenticate new CSV/anchor JSON. No claim that the old1196-key manifest matches this new metadata epoch.'))
