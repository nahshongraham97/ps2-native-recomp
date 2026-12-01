import pathlib,json,hashlib,ast
E=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');O=E/'connected-source-plants01';F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp');canon=F/'tools/research/verify_native_ssf_animation.py';proposed=O/'verify_native_ssf_animation.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(proposed)=='b89900f5c81d37d55dcb1e459e4c0ec29564d57407389f8f978a272e6903355b'
assert canon.read_bytes()==(O/'verify_native_ssf_animation.before.py').read_bytes()
plan=O/'CONNECTED_CONTROL_PLANT_PLAN02.json';assert sha(plan)=='5cb55a4b7b911bd1abe241d6621ca80e7c161a09e0244ca07786b6d722d0099c';p=json.loads(plan.read_text())
for rel,h in p['frozen_source_pins'].items():assert sha(F/rel)==h,rel
ast.parse(proposed.read_text());before=sha(canon);canon.write_bytes(proposed.read_bytes());assert sha(canon)==sha(proposed)
(O/'DRIVER_ADOPTION02.json').write_text(json.dumps({'status':'EXACT_REVIEWED_DRIVER_ADOPTED_AFTER_ROOT_GATE_AUTHORIZATION','canonical_file':str(canon),'before_sha256':before,'after_sha256':sha(canon),'plan02_pins_exact':True,'guard_review':'Exactly2 target/argv/marker tuples added; connected immutable source pins+all-positive barrier strengthen rejection. No object/recipe/fixture/hash/assertion guard removed.','canonical_native_cpp_changes':0,'builds_at_adoption':0},indent=2)+'\n')
source=(E/'model01/run_falsification19.py').read_text()
source=source.replace("O=R/'model01/falsification19'","O=R/'connected-falsification01'")
source=source.replace("P=R/'model01/verifier17/CPU_OWNER_PLANT_PLAN17.json'","P=R/'connected-source-plants01/CONNECTED_CONTROL_PLANT_PLAN02.json'")
source=source.replace("D=F/'tools/research/verify_native_ssf_animation.py';EXPECTED_DRIVER='832a2390dad7c40ce078c47f1607f33c7ed11a83f846340e98f14ec557f33eee'","CANONICAL_DRIVER=F/'tools/research/verify_native_ssf_animation.py';D=O/'STRICT_DRIVER.py';EXPECTED_DRIVER='b89900f5c81d37d55dcb1e459e4c0ec29564d57407389f8f978a272e6903355b'")
source=source.replace("disk();assert sha(D)==EXPECTED_DRIVER,'canonical driver differs from approved extension16';plan=json.loads(P.read_bytes());assert len(plan['families'])==5 and len(plan['plants'])==21","disk();assert sha(CANONICAL_DRIVER)==EXPECTED_DRIVER,'canonical driver differs from reviewed b899';shutil.copyfile(CANONICAL_DRIVER,D);assert sha(D)==EXPECTED_DRIVER;assert sha(P)=='5cb55a4b7b911bd1abe241d6621ca80e7c161a09e0244ca07786b6d722d0099c';plan=json.loads(P.read_bytes());assert len(plan['families'])==3 and len(plan['plants'])==13;assert all(sha(F/n)==h for n,h in plan['frozen_source_pins'].items())")
source=source.replace("'family_count':5,'plant_count':21","'family_count':3,'plant_count':13")
source=source.replace("'plan':pin(P),'driver':pin(D)","'plan':pin(P),'driver':pin(D),'adopted_canonical_driver':pin(CANONICAL_DRIVER)")
source=source.replace('Focused CPU/Owner only; no full baseline requirement, game/oracle/GPU or native acceptance claim.','Focused connected emitter/topology/GPU after completed root gates; no game/oracle or native acceptance claim.')
source=source.replace('focused_build_five_targets','focused_build_three_targets').replace('canonical_five_positive_clients','canonical_three_positive_clients').replace('PASS_FIVE_FOCUSED_CPU_OWNER_CLIENTS','PASS_THREE_FOCUSED_CONNECTED_CLIENTS').replace('strict_private_five_positives_and21_runtime_plants','strict_private_three_positives_and13_runtime_plants')
source=source.replace("ninja,cmake,D]:artifact(p)","ninja,cmake,D,CANONICAL_DRIVER]:artifact(p)")
source=source.replace('Passing focused five CPU/Owner clients','Passing focused three connected emitter/topology/GPU clients')
source=source.replace("result['positive_count']==5 and result['source_plant_count']==21","result['positive_count']==3 and result['source_plant_count']==13")
source=source.replace('PASS_FOCUSED_CPU_OWNER21_FALSIFICATION','PASS_FOCUSED_CONNECTED13_FALSIFICATION')
assert 'five' not in source and "positive_count']==5" not in source
ast.parse(source);runner=E/'run_connected13_falsification.py';assert not runner.exists();runner.write_text(source,newline='\n')
print('ADOPTED',str(canon),sha(canon));print('RUNNER',str(runner),sha(runner));print('PLAN02 CURRENT PINS EXACT')
