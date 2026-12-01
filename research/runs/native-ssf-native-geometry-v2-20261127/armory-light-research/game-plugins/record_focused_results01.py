from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
receipt=R/'focused-01/RESULT.json';data=json.loads(receipt.read_bytes());assert data['status']=='PASS' and data['targets']==data['targets_passed']==4
summary='The actual126420 prefix now owns native131 registration plus five pending source-ordered render definitions and stops at required1CDBE0 BEFORE1861B0 reset. Focused compilation and4/4clients pass:292definition checks (five birth-allocation andfour append/observation failures) and357profile checks, existing Core protocol and exactheadless frontier. Source0409/040A/040B callbacks remain required native pipeline/context/resource effects;0412 pool semantics remain required. Four host services are preserved under an explicit diagnostic profile with effective teardown, constructor-slot/operation leases and sticky separation; they do not implement those retail callbacks. The expanded31-client run is in progress; full59/65 baseline and new source plants are pending for this source. Earlier59/65/29 evidence remains historical. Headless recordsone required1CDBE0 call, zero game/movie frames and no audio. ActualEngineOpen/Start, pipeline factories/rights, remaininggameplugins, completion/reset and whole-game acceptance remain OPEN. Ledger20/2/236 unchanged; no admission or credit.'
for root in (P,F):
 for name in ('README.md','TASK_BOARD.md','PORT_STATUS.md','AGENTS.md','ROADMAP.md'):
  p=root/name;t=p.read_text(encoding='utf-8');lines=t.splitlines();n=0
  for i,line in enumerate(lines):
   if line.startswith('**') and 'The actual127260 startup now performs typed Session-owned225D40' in line:
    parts=line.split('**',2);lines[i]='**'+parts[1]+'** '+summary;n+=1
  assert n==1;p.write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
 p=root/'tools/research/generate_ledgers.py';t=p.read_text();assert t.count('before required126420 refusal')==1;t=t.replace('before required126420 refusal','before required1CDBE0 refusal');p.write_text(t,encoding='utf-8',newline='\n')
 p=root/'HANDOFF.md'
 if p.is_file():
  t=p.read_text().replace('`127260: native game-plugin setup 126420 and later engine effects are unbound`','`126420: native world-plugin setup 1CDBE0 and later engine effects are unbound`');p.write_text(t,encoding='utf-8',newline='\n')
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes());q=d['native_game_plugins_20261201'];q.update(status='FOCUSED_NATIVE_COMPONENT_PASS_EXPANDED_CHECKS_PENDING',focused_verification={'receipt':str(receipt),'sha256':hashlib.sha256(receipt.read_bytes()).hexdigest(),'targets':4,'targets_passed':4,'definition_checks':292,'birth_allocation_failures':5,'append_observation_allocation_failures':4,'profile_checks':357,'source_changes':[],'original_Q_build_unchanged':True,'frontier':'required1CDBE0 before1861B0','game_frames':0,'movie_frames':0,'audio':'NONE','whole_game_acceptance':'OPEN'},verification='Focused native4client pass only; expanded31-client run in progress. New full59/65 and source plants pending. Original bodies/CWmatching not whole-function/native credit.')
p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8',newline='\n');print('FOCUSED_RESULTS_CURRENT_DOCS_RECORDED')
