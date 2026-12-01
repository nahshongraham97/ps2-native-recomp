from pathlib import Path
import hashlib,json
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
q=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(q.read_bytes());phase=d['native_armory_rocks_emitter_20261130']
phase['connected_verification_in_progress_04']={
 'build':pin(R/'connected04/BUILD.json'),'first_tests_preserved':pin(R/'connected04/COMMANDS.json'),
 'remainder_pass':pin(R/'connected04-remainder02/RESULT.json'),'smoke_owner':pin(R/'smoke-owner-connected01/RESULT.json'),
 'archive_diagnostic_failure':pin(R/'archive-diagnostic05/COMMANDS.json'),
 'identity_journal':pin(R/'model01/identity-journal12/SOURCE_FREEZE13.json'),
 'scope':'14 current successful component clients: motion, transform, rock render, Frames, World, Camera, shared FX raw, smoke program/rotation/definition/authenticassets, SSF texture/bundle and smoke owner. Archive remains refused at geometryoffset932648; combined GPU/full gates/plants/publication are not passed.',
 'checks_verbatim':{'motion':144778,'transform':34547,'shared_fx_raw':4105,'smoke_program':58757265,'smoke_rotation':3158203,'smoke_owner':275},
 'failures_retained':['connected01 incomplete WorldRecord compile','connected02 real Session still retained by game_record_reset fixture','connected04 Archive native VIF position count mismatch masked by witness assertion','connected04-remainder Camera runner omitted mandatory corpus argv; corrected runner passed without source edit','archive-diagnostic05 exact VIF refusal exposed','smoke owner initial cleanup swallowed observer failure; corrected old implementation independently rejected'],
 'remaining':'Actual emitter/Background witness/native task integration; source-proved multi-destination VIF dependency; combined authentic rock/smoke GPU; source plants; full baseline and project gates; source-bound publication.'
}
phase['implementation_status']='Motion/transform/render/sharedFX/smoke numeric+actualresource and generic typed lifetime journal pass bounded component clients. Actual Background103/104 loader refuses a source VIF multi-destination shape at932648. Do not weaken count guard or substitute another Background. Emitter/camera5001/GPU/reset integration, source plants and final gates remain in progress. Ledger20/2/236 unchanged.'
q.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
old='The actual ARMORY_ROCKS emitter phase is in progress on main, from the published native task/current-step/random dependencies. Source proof and native implementations are being connected for real resource/instance ownership, ordered emission/motion, full transforms and smoke/impact effects. Unknown numeric/render/lifetime dependencies remain named blockers; no no-op effects or caller-invented matrices are admitted. Prior verified dependency/visibility results remain historical component evidence. Whole-game acceptance and new function admission remain OPEN; ledger20/2/236 unchanged.'
new='The ARMORY_ROCKS emitter phase is in progress on main. Fourteen current component clients pass for motion, full transforms, native rock resources, exact-handle lifetime journals, shared FX entropy, smoke arithmetic/rotation/assets and the fixed smoke owner. Authentic BACKGROUND atomics103/104 currently refuse a multi-destination VIF shape at932648; source recovery must resolve it without weakening the count guard or substituting an unrelated asset. Actual emitter/5001 traversal, combined GPU/reset integration, source plants and final project gates remain in progress. Full global FX-group scheduling, retail lighting/VU equivalence, whole-game acceptance and admission remain OPEN; ledger20/2/236 unchanged.'
changed=[]
for root in(P,F):
 for name in ['AGENTS.md','HANDOFF.md','ROADMAP.md','TASK_BOARD.md','PORT_STATUS.md']:
  path=root/name;text=path.read_text(encoding='utf-8');count=text.count(old)
  if count:
   assert count==1,(path,count);path.write_text(text.replace(old,new),encoding='utf-8',newline='\n');changed.append(str(path))
assert len(changed)==10,len(changed)
(R/'CURRENT_DOCUMENT_UPDATE04.json').write_text(json.dumps({'changed':changed,'work_item':pin(q),'scope':'In-progress current status only; prior published evidence unchanged'},indent=2)+'\n',newline='\n')
print('Current work item and ten existing maintained docs updated; no credit/publication claim')

