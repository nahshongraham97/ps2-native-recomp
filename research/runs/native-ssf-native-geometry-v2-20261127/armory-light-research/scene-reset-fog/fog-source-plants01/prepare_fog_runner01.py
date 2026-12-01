"""Author a D-only collector/runner; do not run the resulting controller."""
from pathlib import Path
import ast, hashlib, json

R=Path(r'D:\Codex\work\mkar-retail-scene-reset-20261130')
O=R/'fog-source-plants01'
prior=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\run_connected13_falsification.py')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):p=Path(p).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)}
plan=O/'FOG_SOURCE_PLANT_PLAN01.json';driver=O/'verify_native_ssf_animation.py'
assert sha(plan)=='7cbb1250171b3e6c533da9b53bfdd9effbc2654995f98ec124a6ec6e7998c0ff'
assert sha(driver)=='8e203cadd52507d50aff6444354b335ffe8d1ed2c51616ac27620ca3db78018d'
source=prior.read_text()
def once(before,after):
 global source
 assert source.count(before)==1,repr(before)
 source=source.replace(before,after,1)
once("R=Path(r'D:\\Codex\\work\\mkar-armory-rocks-emitter-20261130');", "R=Path(r'D:\\Codex\\work\\mkar-retail-scene-reset-20261130');")
once("O=R/'connected-falsification01';O.mkdir(exist_ok=False)","O=R/'fog-falsification01';assert O.resolve().is_relative_to(Path(r'D:\\Codex').resolve());O.mkdir(exist_ok=False)")
once("P=R/'connected-source-plants01/CONNECTED_CONTROL_PLANT_PLAN02.json';V=", "P=R/'fog-source-plants01/FOG_SOURCE_PLANT_PLAN01.json';REFERENCE=R/'fog-reference01/cases.private.tsv';V=")
once("D=O/'STRICT_DRIVER.py';EXPECTED_DRIVER='b89900f5c81d37d55dcb1e459e4c0ec29564d57407389f8f978a272e6903355b'", "D=O/'STRICT_DRIVER.py';PROPOSED_DRIVER=R/'fog-source-plants01/verify_native_ssf_animation.py';EXPECTED_DRIVER='8e203cadd52507d50aff6444354b335ffe8d1ed2c51616ac27620ca3db78018d'")
once("disk();assert sha(CANONICAL_DRIVER)==EXPECTED_DRIVER,'canonical driver differs from reviewed b899';shutil.copyfile(CANONICAL_DRIVER,D);assert sha(D)==EXPECTED_DRIVER;assert sha(P)=='5cb55a4b7b911bd1abe241d6621ca80e7c161a09e0244ca07786b6d722d0099c';plan=json.loads(P.read_bytes());assert len(plan['families'])==3 and len(plan['plants'])==13;assert all(sha(F/n)==h for n,h in plan['frozen_source_pins'].items())",
"disk();assert sha(CANONICAL_DRIVER)=='b89900f5c81d37d55dcb1e459e4c0ec29564d57407389f8f978a272e6903355b','canonical driver changed since proposal review';assert sha(PROPOSED_DRIVER)==EXPECTED_DRIVER;shutil.copyfile(PROPOSED_DRIVER,D);assert sha(D)==EXPECTED_DRIVER;assert sha(P)=='7cbb1250171b3e6c533da9b53bfdd9effbc2654995f98ec124a6ec6e7998c0ff';plan=json.loads(P.read_bytes());assert len(plan['families'])==2 and len(plan['plants'])==12;assert all(sha(F/n)==h for n,h in plan['frozen_source_pins'].items());assert REFERENCE.resolve().is_relative_to(Path(r'D:\\Codex').resolve()) and sha(REFERENCE)=='0e22cf5056153d03d06167fcede982ae829cd1191d5fcf968c80b8261c5f36bc'")
once("'adopted_canonical_driver':pin(CANONICAL_DRIVER)","'base_canonical_driver':pin(CANONICAL_DRIVER),'reviewed_private_driver':pin(PROPOSED_DRIVER),'reference_vectors':pin(REFERENCE)")
once("'family_count':3,'plant_count':13", "'family_count':2,'plant_count':12")
source=source.replace('Focused connected emitter/topology/GPU after completed root gates; no game/oracle or native acceptance claim.','Complete125D60 scalar body and bounded camera ordering plus explicit active-fog rendering refusal; remaining1861B0 suffix is fixture-only/open. No game/oracle/native ownership admission.')
source=source.replace('focused_build_three_targets','focused_build_two_targets').replace('canonical_three_positive_clients','canonical_two_positive_clients').replace('PASS_THREE_FOCUSED_CONNECTED_CLIENTS','PASS_TWO_FOCUSED_FOG_CLIENTS').replace('strict_private_three_positives_and13_runtime_plants','strict_private_two_positives_and12_runtime_plants')
once("output=str(O/('positive_'+name+'_fixtures')))","output=str(O/('positive_'+name+'_fixtures')),reference_vectors=str(REFERENCE))")
once("ninja,cmake,D,CANONICAL_DRIVER]:artifact(p)","ninja,cmake,D,CANONICAL_DRIVER,PROPOSED_DRIVER,REFERENCE]:artifact(p)")
source=source.replace('Passing focused three connected emitter/topology/GPU clients','Passing focused two scalar-fog/GPU-refusal clients')
once("'--original-volume',V,'--plant-plan',P]","'--original-volume',V,'--reference-vectors',REFERENCE,'--plant-plan',P]")
once("result['positive_count']==3 and result['source_plant_count']==13","result['positive_count']==2 and result['source_plant_count']==12")
source=source.replace('PASS_FOCUSED_CONNECTED13_FALSIFICATION','PASS_FOCUSED_FOG12_FALSIFICATION')
ast.parse(source)
assert "--parallel','3" in source and "'max_jobs':3" in source
assert "artifact(p)" in source and 'REFERENCE]:artifact(p)' in source
assert '--reference-vectors' in source
assert 'output=str(O/' in source and "cwd=O/'cwd'" in source
runner=R/'run_fog12_falsification01.py'
with runner.open('x',encoding='utf-8',newline='\n') as stream:stream.write(source)
receipt={'schema':'MKA_FOG_FALSIFIER_RUNNER_PREPARATION_V1','status':'COLLECTOR_READY_NOT_EXECUTED','prior_controller':pin(prior),'preparation_controller':pin(Path(__file__)),'runner':pin(runner),'driver':pin(driver),'plan':pin(plan),'reference_vectors':pin(R/'fog-reference01/cases.private.tsv'),'max_jobs':3,'private_compilers':'sequential strict driver; focused build max3','sequence':['fresh D output/env/cwd/temp/cache','freeze current source tree and exact plan/runtime/fixture hashes','focused two-target build max3 and exact source unchanged check','both canonical positives with exact readiness/pass markers and independent reference TSV','actual Ninja compdb/deps/recipe/link/SDK/artifact/PAK/reference closure receipt','strict preflight against locked receipt','all byte-identical private positive fixtures before any mutation','12 actual native CPP source plants with immutable compiled fixture objects','full locked source/artifact/reference rehash at end'],'guards_preserved':['passing focused build receipt','full actual dependency closure','canonical objects, archives, compiler, Ninja, SDL/SDK pins','exact fixture clone/object identity','unique actual source mutation site','compiler/linker failure never accepted','exact named assertion+nonzero exit+readiness required','all-positive-before-mutation barrier','authenticated original PAK','reference TSV explicit under D, hash-pinned artifact and rechecked before every fixture execution','fresh explicit GPU output under D:/Codex and private D cwd','no canonical source edits or builds during preparation'],'canonical_changes':0,'builds':0,'test_runs':0,'oracle_runs':0,'credit_delta':0}
p=O/'RUNNER_PREPARATION01.json'
with p.open('x',encoding='utf-8',newline='\n') as stream:stream.write(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({'runner':pin(runner),'receipt':pin(p)},indent=2))
