from pathlib import Path
import hashlib,json
R=Path(r'D:\Codex\work\mkar-native-reset-resources-20261201');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp');O=R/'auxiliary-falsification02';d=json.loads((O/'FOCUSED_BUILD_RECEIPT.json').read_bytes());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();locked={str((F/n).resolve()):h for n,h in d['source_pins'].items()}|d['artifact_pins'];changes=[p for p,h in locked.items()if not Path(p).is_file()or sha(p)!=h];assert not changes;result=json.loads((O/'plants/RESULT.json').read_bytes());assert result['source_plant_count']==20 and result['positive_count']==1
for case in result['cases']:
 assert case['status']=='PASS_EXPECTED_ASSERTION'and case['run']['exit_code']==case['expected_exit']==(0 if case['name']=='positive_auxiliary_texture' else 1) and not case['run']['timed_out'];assert case['required_assertion']in case['run']['stdout']+case['run']['stderr']and case['required_ready_marker']in case['run']['stdout']+case['run']['stderr']
(O/'INDEPENDENT_RECHECK.json').write_text(json.dumps(dict(status='PASS_20_PLANTS_ONE_POSITIVE_AND_LOCKED_INPUTS',locked_paths=len(locked),locked_changes=changes,case_count=len(result['cases']),result_sha256=sha(O/'plants/RESULT.json'),scope='Recheckedimmediatelyafterfalsificationbeforelateraffected-clientbuilds. Supersetincludesunselectedoldartifacts; onlyselectedcanonicalrecipes/fixtureobjectsprovefalsification. No whole-game/admission.'),indent=2)+'\n',newline='\n');print('INDEPENDENT_RECHECK_PASS',len(locked))


