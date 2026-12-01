"""Refresh the immutable plan after the root-owned GPU exit-code correction.

This controller only writes D-only authored plans/receipts/runner text. It does
not import the verifier, invoke the runner, compile or execute any fixture.
"""
from pathlib import Path
import ast,hashlib,json
R=Path(r'D:\Codex\work\mkar-retail-scene-reset-20261130')
O=R/'fog-source-plants01'
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):p=Path(p).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)}
def fresh(p,b):
 with p.open('xb') as stream:stream.write(b)
def save(p,j):fresh(p,(json.dumps(j,indent=2)+'\n').encode())
prior=O/'FOG_SOURCE_PLANT_PLAN01.json'
assert sha(prior)=='7cbb1250171b3e6c533da9b53bfdd9effbc2654995f98ec124a6ec6e7998c0ff'
plan=json.loads(prior.read_bytes())
driver=O/'verify_native_ssf_animation.py'
assert sha(driver)=='8e203cadd52507d50aff6444354b335ffe8d1ed2c51616ac27620ca3db78018d'
ast.parse(driver.read_text())
for plant in plan['plants']:
 assert (F/plant['source']).read_text().count(plant['before'])==1,plant['name']
 assert plant['expected_assertion'] in (F/plan['families'][plant['family']]['fixture']).read_text(),plant['name']
for family in plan['families'].values():
 text=(F/family['fixture']).read_text()
 assert text.count(family['ready_marker'])==1 and family['positive_assertion'] in text
cpu=(F/'tests/test_retail_scene_fog_reset.cpp').read_text()
assert cpu.index('READY_SCENE_FOG_RESET')<cpu.index('actual Session fog birth is RGBones')
gpu=(F/'tests/test_retail_first_scene_pipeline.cpp').read_text()
assert 'int main(int argc,char** argv) try {' in gpu
assert 'catch(const std::exception&' in gpu or 'catch (const std::exception&' in gpu
assert gpu.index('NATIVE_SCENE_FOG_GUARD_GPU_READY')<gpu.index('active fog refuses before GPU frame publication')
assert 'std::filesystem::absolute(argv[1])' in gpu and '"D:/Codex"' in gpu
assert 'first-scene fixture preserves an existing output' in gpu
assert 'first-scene fixture cleanup retains verified absolute task target' in gpu
changes=[]
for relative,old in plan['frozen_source_pins'].items():
 current=sha(F/relative)
 if current!=old:changes.append({'path':relative,'before_sha256':old,'after_sha256':current})
 plan['frozen_source_pins'][relative]=current
assert [x['path'] for x in changes]==['tests/test_retail_first_scene_pipeline.cpp'],changes
plan['revision']={'previous_plan':pin(prior),'reason':'Root added top-level GPU fixture std::exception catch returning1; no assertion or expectation change. Priorplan01 remains preserved/unexecuted.','changed_source_pins':changes}
p=O/'FOG_SOURCE_PLANT_PLAN02.json';save(p,plan)
old_runner=R/'run_fog12_falsification01.py';source=old_runner.read_text()
assert sha(old_runner)=='77c98977ee1c862b123ad9a6b8c2a17160dcde9d389a6ec10b85ed81ac1daf38'
def replace(a,b):
 global source
 assert source.count(a)==1,repr(a)
 source=source.replace(a,b,1)
replace("O=R/'fog-falsification01'","O=R/'fog-falsification02'")
replace('fog-source-plants01/FOG_SOURCE_PLANT_PLAN01.json','fog-source-plants01/FOG_SOURCE_PLANT_PLAN02.json')
replace('7cbb1250171b3e6c533da9b53bfdd9effbc2654995f98ec124a6ec6e7998c0ff',sha(p))
replace("assert sha(CANONICAL_DRIVER)=='b89900f5c81d37d55dcb1e459e4c0ec29564d57407389f8f978a272e6903355b','canonical driver changed since proposal review'", "assert sha(CANONICAL_DRIVER) in {'b89900f5c81d37d55dcb1e459e4c0ec29564d57407389f8f978a272e6903355b',EXPECTED_DRIVER},'canonical driver must be exact reviewed base or exact root-adopted proposal'")
replace("assert snapshot()==before,'source changed during focused positive execution'", "assert snapshot()==before,'source changed during focused positive execution';assert sha(REFERENCE)=='0e22cf5056153d03d06167fcede982ae829cd1191d5fcf968c80b8261c5f36bc','reference TSV changed during focused build/positives'")
ast.parse(source)
runner=R/'run_fog12_falsification02.py';fresh(runner,source.encode())
receipt={'schema':'MKA_SCENE_FOG_FALSIFIER_FINAL_PREPARATION_V2','status':'FROZEN_PLAN_AND_COLLECTOR_READY_NOT_EXECUTED','controller':pin(Path(__file__)),'driver':pin(driver),'base_driver':pin(O/'verify_native_ssf_animation.before.py'),'strict_driver_diff':pin(O/'STRICT_DRIVER.diff'),'plan':pin(p),'runner':pin(runner),'reference_vectors':pin(R/'fog-reference01/cases.private.tsv'),'frozen_sources':[pin(F/x) for x in sorted(plan['frozen_source_pins'])],'prior_plan_preserved':pin(prior),'prior_runner_preserved':pin(old_runner),'fixture_change_from_plan01':changes,'families':2,'native_cpp_plants':12,'source_sites':'all12 unique actual native CPP sites; five scalar store omissions including final auxiliary, missing call, two order changes, foreign thread bypass, wrong file-backed birth, two GPU active-fog guard changes','expected_assertions':'all literal immutable fixture assertions checked present; strict readiness precedes targeted birth/GPU failures','reference_policy':'Required explicit same D TSV, exact expected hash in collector before/after focused positives and locked artifact receipt, rechecked before every private fixture execution; no data copying/search/generation/fallback','max_jobs':3,'python_parse':'AST only; no driver import or execution','canonical_edits':0,'builds':0,'fixture_runs':0,'oracle_runs':0,'credit_delta':0,'scope':'Complete125D60 scalar and bounded181A30 order; full1861B0 suffix, actual active-fog renderer, hardware equivalence, native admission and gameplay OPEN.'}
final=O/'FINAL_PREPARATION02.json';save(final,receipt)
print(json.dumps({'driver':pin(driver),'plan':pin(p),'runner':pin(runner),'receipt':pin(final)},indent=2))
