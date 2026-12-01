from pathlib import Path
import importlib.util,json,subprocess
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');spec=importlib.util.spec_from_file_location('pub',R/'publish01.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
v=m.load(R/'validation-01/RESULT.json');assert v['status']=='PASS'and v['all_temporary_c_writes_restored']
work=m.F/m.WORK;d=m.load(work);q=d['strict_stageb_production_followup_20261201'];q['status']='VERIFIED_PRODUCTION_CONVERSION_BATCH_FINAL_GATES_PASS_NO_NEW_NATIVE_ADMISSION';q['verification']['full_existence_validation']=m.pin(R/'validation-01/RESULT.json');q['final_validation_scope']='Canonical assertions executed through reversible D-only temporary-path adapter; temporary tracked metadata/source mutations fully restored. Bookkeeping writer change after native baseline separately validated here and by bounded-ledger05.'
m.save(work,d)
for root in(m.P,m.F):
 for n in('AGENTS.md','README.md','TASK_BOARD.md','PORT_STATUS.md','ROADMAP.md'):
  p=root/n;t=p.read_text();assert 'final full-existence validation is pending before publication.'in t
  t=t.replace('final full-existence validation is pending before publication.','full-existence validation and its planted failures passed. Completed conversion batch is ready for publication; actualRpSkin21A630 and later startup dependencies remain next.')
  p.write_text(t,encoding='utf-8',newline='\n')
old=m.load(m.F/m.PACKAGE/'INDEX.json')['files'];oldby={x['path']:x for x in old}
files=[R/p for p in('check_catalogue_idempotence02.py','preserve_catalogue_mtime01.py','record_results01.py','repoint_current_proof03.py','record_final01.py','publish01.py')if(R/p).is_file()]
for name in('all-01','headless-01','negative-01','lighting01','validation-01','pipeline01','strict-proof03','verification03'):
 for p in(R/name).rglob('*'):
  if p.is_file()and p.suffix in('.json','.py','.log','.gz','.txt')and'temp'not in p.parts:
   # Only standalone authored receipts, controllers and logs, never fixture or generated-source trees.
   if name in('all-01','headless-01','negative-01')and p.parent!=R/name:continue
   if name=='validation-01'and p.parent!=R/name:continue
   if name=='verification03'and p.name!='VERIFICATION.json':continue
   dest=m.PACKAGE+'/'+p.relative_to(R).as_posix()+('.gz'if p.stat().st_size>180000 and p.suffix!='.gz'else'')
   if dest not in oldby:files.append(p)
new=m.publish_files(files);allrows={x['path']:x for x in old+new}
m.save(m.F/m.PACKAGE/'INDEX.json',dict(schema='mkar.stageb.production.evidence-index.v1',files=[allrows[k]for k in sorted(allrows)],scope='Authored controllers, proof and verification snapshots. Earlier pipeline preparations/receipts remain historical; strict-proof03 and verification03 are current. No private binaries/assets/original machine-code dumps distributed.'))
d=m.load(work);d['strict_stageb_production_followup_20261201']['published_evidence']=dict(path=m.PACKAGE+'/INDEX.json',sha256=m.sha(m.F/m.PACKAGE/'INDEX.json'));m.save(work,d)
# A source seal joins the compiled native source delta and current verifier/bookkeeping sources.
compiled=['cmake/native_typed.cmake','recomp/native_typed_v2.cpp','recomp/native_typed_v2_main.cpp','runtime/include/mka/retail_game_session.hpp','runtime/src/native/retail_game_session.cpp','runtime/src/native/retail_game_records.cpp','runtime/src/native/retail_renderer_notifications.cpp','tests/test_native_typed_v2.cpp','tests/test_native_typed_v2_e2.cpp','tests/test_native_typed_v2_retail.cpp']
before=m.load(R/'full-suite01/SOURCE_BEFORE.json')
for n in compiled:assert m.sha(m.F/n)==before[n],('Compiled delta changed since full baseline',n)
measured={n:m.sha(m.F/n)for n in compiled+['tools/research/verify_native_typed_v2.py','tools/research/generate_ledgers.py','research/runs/test_full_existence_validation.py']};m.save(m.O/'MEASURED_PUBLIC_SOURCE_FILES.json',measured)
docs={'AGENTS.md','NATIVE_PORT_EXECUTION_CONTRACT.md','PORT_STATUS.md','README.md','ROADMAP.md','TASK_BOARD.md'}
shared={'progress.svg','research/ledger/aot_coverage_inventory.json','research/ledger/functions.csv','tools/research/generate_ledgers.py'}
fork=docs|shared|set(compiled)|{'tools/research/verify_native_typed_v2.py',m.WORK,m.PACKAGE+'/INDEX.json'}|set(allrows)
parent=docs|shared
m.save(m.O/'fork-ALLOWLIST.json',sorted(fork));m.save(m.O/'parent-ALLOWLIST.json',sorted(parent))
m.check_preserved();print('READY_TO_COMMIT_MAIN',len(fork),len(parent),'all final gates passed; no Skin WIP or ownership script staged')
