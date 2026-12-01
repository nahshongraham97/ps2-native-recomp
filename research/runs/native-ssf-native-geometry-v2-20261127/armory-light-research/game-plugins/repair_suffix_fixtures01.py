from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parent
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
rows=[]
for name in ('cameras','images','rasters','textures'):
 p=F/f'tests/test_retail_renderer_{name}.cpp'; before=p.read_bytes();t=before.decode()
 backup=R/'suffix-fixture-repair01'/p.name;backup.parent.mkdir(parents=True,exist_ok=True);assert not backup.exists();backup.write_bytes(before)
 # These are generic Core lifetime/transfer tests around actual0403..0408,
 # not full diagnostic-service clients. Preserve the real prefix and all
 # assertions; make the newly required suffix an explicit test-only fixture.
 marker='#undef OTHER';assert t.count(marker)==1
 sep='' if name in ('cameras','images') else ' '
 additions=f'OTHER(0412,{sep}0x412)\nOTHER(040a,{sep}0x40a)\n'
 t=t.replace(marker,additions+marker)
 if name in ('images','rasters'):
  t=t.replace('// Actual0408/0412/040A services are now linked dependencies. The\n// refusal/transfer fixture remains at0409; all original assertions remain.','// Actual0408 remains linked. Source0409/0412/040A/040B are explicit\n// test-only suffix fixtures; host diagnostic services are not source callbacks.')
 if name=='textures':
  t=t.replace('// Actual0412/040A containers are linked dependencies; keep remaining\n// fixture suffix boundaries and every resource/lifetime assertion.','// Source0409/0412/040A/040B are explicit test-only suffix fixtures.\n// Keep actual0408 and every resource/lifetime assertion unchanged.')
 if name=='cameras':
  t=t.replace('OTHER(0412,0x412)','// Source0409/0412/040A/040B are explicit test-only suffix fixtures.\nOTHER(0412,0x412)')
 p.write_text(t,encoding='utf-8',newline='\n')
 rows.append({'path':str(p.relative_to(F)),'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'change':'Add explicit test-only0412/040A suffix callbacks; preserve actual prefix and all assertions; no production callback replacement.'})
out=R/'suffix-fixture-repair01/RECEIPT01.json';out.write_text(json.dumps({'failed_run':str(R/'all-01/RESULT.json'),'status':'FIXTURE_CORRECTION_RERUN_PENDING','failures':4,'rows':rows},indent=2)+'\n')
tool=R/'falsifier-plan01/proposal/tools/research/verify_native_render_definitions.py'
assert hashlib.sha256(tool.read_bytes()).hexdigest()=='6d116e61e36668ec34104eb4983d832c230299f72ceae09f2f2da876aacd751e'
dest=F/'tools/research/verify_native_render_definitions.py';assert not dest.exists();shutil.copyfile(tool,dest)
print('SUFFIX_FIXTURE_CORRECTIONS_AND_EXACT_CHECKER_COPY_COMPLETE')
