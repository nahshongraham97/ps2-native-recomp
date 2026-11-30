from pathlib import Path
import hashlib,json,shutil
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
def pin(p):
    b=p.read_bytes();return dict(path=str(p),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
O=R/'first-connected-component01';O.mkdir()
for target in ['test_native_retail_scene_light_owners','test_native_retail_directional_light_frame','test_native_retail_light_producers_gpu']:
    shutil.copyfile(R/'build'/(target+'.exe'),O/(target+'.exe'))
for log in ['native-producer-build01.log','native-light-owners-run01.log','native-light-frame-run01.log','native-light-gpu-run01.log']:
    shutil.copyfile(R/log,O/log)
assert 'background_pixels=42 spec_changed_pixels=42' in (O/'native-light-gpu-run01.log').read_text()
receipt=dict(status='PASS_FIRST_CONNECTED_COMPONENT_PRE_CALLBACK_REVOCATION_FIX',
    gpu_checks=6231,background_depth_pixels=42,scoped_spec_changed_pixels=42,
    frame_checks=362,saved_AT_observations=18,fixed_initial_euler_observations=12,
    owner_allocation_cuts=16,oracle_runs=0,audio='NO_ENDPOINT_OR_GAME_RUN',
    native_gpu=True,scope='Authenticated Armory atomic69/material137, actual native-light asset, source background1009 with explicitly supplied bounded mode4 common inputs; source group100 is a separately labelled component selection control. Native camera/object placement and manual continuation. Not retail first-scene/full-frame equivalence.',
    limits=['General numerical/hardware equivalence remains open; bounded integer policy only.',
      'Actual scheduler/scene-yield/player native producers and mode7 factories remain unbound.',
      'Review found post-tick-attach Session revocation gap; first passing component does not cover it. Separate fix/test in progress.',
      'No new admission/native credit. Full baseline/new hardened source plants pending.'],
    preserved_artifacts=[pin(p) for p in sorted(O.iterdir()) if p.is_file()],
    frames=[pin(p) for p in sorted((R/'gpu-producer-run01').iterdir()) if p.is_file()])
(O/'RESULT.json').write_text(json.dumps(receipt,indent=2)+'\n',newline='\n')
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes())
u=d['retail_light_producer_20261130']
u['first_connected_component']=pin(O/'RESULT.json')
u['native_scene_wiring']['status']='COMPILED_FIRST_GPU_COMPONENT_PASSES_REVIEW_FIX_PENDING'
u['native_scene_wiring']['limits']=receipt['limits']
p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
old='Scene owner/draw/reset integration is authored but unbuilt; numeric frame binding, actual task scheduling and real-light GPU remain OPEN.'
new='The connected native owner/draw/reset component compiles and passes6231 GPU checks (42 background depth pixels/42 authored-spec control changes); the explicit bounded integer frame policy passes362 checks including18 saved direction observations. A post-scheduler-attach Session-revocation review fix, hardened producer plants and fresh full baseline remain pending. Actual task scheduling, general numerical equivalence and whole-game acceptance stay OPEN.'
for base in [P,F]:
    for name in ['AGENTS.md','TASK_BOARD.md','HANDOFF.md']:
        p=base/name
        if p.exists():
            s=p.read_text()
            if old in s:p.write_text(s.replace(old,new),newline='\n')
    p=base/'PORT_STATUS.md';s=p.read_text()
    old='Native group/update binding, numerical frame proof, real-light GPU and new producer falsification remain OPEN.'
    new='Native owner/draw/reset wiring passes its first bounded GPU component (42 background depth pixels/42 authored-spec control changes). General numerical equivalence and actual scheduler binding remain OPEN; a callback-revocation fix, new producer falsification and full baseline are pending.'
    if old in s:p.write_text(s.replace(old,new),newline='\n')
    p=base/'README.md';s=p.read_text()
    old='native owner/update binding and real-light GPU remain open.'
    new='connected owner/draw/reset GPU checks now pass for a bounded component, while actual task scheduling, general numerical equivalence and fresh publication gates remain open.'
    if old in s:p.write_text(s.replace(old,new),newline='\n')
print('RECORDED_FIRST_CONNECTED_COMPONENT',pin(O/'RESULT.json')['sha256'])
