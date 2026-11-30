from pathlib import Path
import hashlib,json,re,subprocess
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
def pin(p):
    b=p.read_bytes();return dict(path=str(p),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
gpu=(R/'native-light-gpu-run04.log').read_text()
assert 'checks=6234 background_pixels=42 spec_changed_pixels=42 rendered_frames=5' in gpu
assert 'allocation_cuts=19' in (R/'native-light-owners-run03.log').read_text()
assert 'checks=743' in (R/'native-asset-final-run.log').read_text()
assert 'native_factory_vectors":23' in (R/'native-raster-final-run.log').read_text()
assert 'checks=362' in (R/'native-light-frame-run03.log').read_text()
sources=json.loads((R/'baseline-02/SOURCES_BEFORE.json').read_bytes())
assert all(pin(F/n)['sha256']==h for n,h in sources.items())
receipt=dict(status='PASS_BOUNDED_CONNECTED_NATIVE_LIGHT_RASTER_COMPONENT',
    head=subprocess.check_output(['git','-C',str(F),'rev-parse','HEAD'],text=True).strip(),
    dirty_source=True,source_snapshot=pin(R/'baseline-02/SOURCES_BEFORE.json'),
    build=pin(R/'native-producer-build03.log'),gpu_fixture_build=pin(R/'native-producer-build04.log'),
    configuration=pin(R/'build/CMakeCache.txt'),compile_recipes=pin(R/'final-producer-recipes.log'),
    measured=dict(asset_checks=743,asset_allocation_cuts=9,raster_vectors=23,
      owner_allocation_cuts=19,frame_checks=362,frame_saved_AT_observations=18,
      unique_frame_normalized_inputs=6,fixed_initial_Euler_observations=12,unique_fixed_authored_inputs=2,
      gpu_checks=6234,background_depth_pixels=42,isolated_spec_changed_pixels=42,successful_frames=5),
    device=next(line for line in gpu.splitlines() if line.startswith('SOURCE_LIGHT_GPU_DEVICE')),
    binaries=[pin(R/'build'/(n+'.exe')) for n in [
      'test_native_retail_scene_lighting','test_native_retail_source_raster',
      'test_native_retail_scene_light_owners','test_native_retail_directional_light_frame',
      'test_native_retail_light_producers_gpu']],
    run_logs=[pin(R/n) for n in ['native-asset-final-run.log','native-raster-final-run.log',
      'native-light-owners-run03.log','native-light-frame-run03.log','native-light-gpu-run04.log']],
    input_resource=pin(R/'gpu-content01/armory.lit'),
    gpu_captures=[pin(p) for p in sorted((R/'gpu-producer-run04').iterdir()) if p.is_file()],
    argv_gpu=[str(R/'build/test_native_retail_light_producers_gpu.exe'),str(R/'gpu-content01'),str(R/'gpu-producer-run04')],
    cwd=str(R),audio='NONE_NO_AUDIO_ENDPOINT',oracle_runs=0,native_credit_added=0,
    source_derived_scope='Native asset/owner creation, ordered disabled attachment, explicit common bindings, opaque native light lifetimes, group activation/deactivation, in-place refresh, bounded root-frame arithmetic, source texture/raster selection, explicit scene-yield continuation and225D40/Main/125D60 teardown.',
    limits=['Source-corresponding native player/tick/scene-yield production bindings remain unbound; GPU fixture supplies observed player state and manual continuation.',
      'Mode7 factory clones, general numeric/hardware equivalence, skinned/point/ID138/activeUV and full scene/gameplay remain OPEN.',
      'Six mode4 snapshots establish only bounded common-group context;18 AT observations contain6 unique normalized triples.',
      'GPU geometry/camera placement is explicit component placement, not the recovered first-scene camera.',
      'Source group100 selection is a separate control; authentic BACKGROUND keeps mask1009.',
      'No whole-function or ownership/transform/native admission from these component checks.'],
    preserved_failed_attempts=[
      'Reporting wrapper initially assumed optional compile_commands.json existed. No component result changed; actual Ninja command recipes are now explicitly pinned instead.',
      'Asset run01 expected zero consumed ambient mask instead of retained authored3; only expectation corrected, asset unchanged.',
      'Owner run02 reset only public Session pointer; game_record_reset retained Session. Corrected fixture removes both and asserts expiration. No refusal gate relaxed.',
      'First GPU fixture restored assumed white rather than observed source material. Its isolated spec-change claim is withdrawn; run04 restores actual source color and repeats the isolated comparison.',
      'Ordinary host-nearest frame arithmetic fails saved-bit comparisons; explicit bounded integer policy is not general original hardware equivalence.',
      'Pre-fix callback/closed-controller/ID-reuse source snapshots and private debug loader failure are retained.'])
(R/'NATIVE_PRODUCER_COMPONENT.json').write_text(json.dumps(receipt,indent=2)+'\n',newline='\n')
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes())
u=d['retail_light_producer_20261130']
u['status']='VERIFIED_BOUNDED_NATIVE_PRODUCER_COMPONENT; PRODUCTION_SCHEDULER_AND_GENERAL_NUMERICS_OPEN'
u['component']=pin(R/'NATIVE_PRODUCER_COMPONENT.json')
u['published_native_research']=dict(path='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/producer-native/INDEX.json',
    sha256=pin(F/'research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/producer-native/INDEX.json')['sha256'])
u['matching']=dict(status='SOURCE_DISASSEMBLY_VERIFIED_AND_BOUNDED_COMPONENT_TESTED',
    raster_small_helpers=dict(build_cells=6,comparisons=18,exact=0,mismatch=18,refused=0,
      result=pin(R/'raster-producers02/matching-small-01/RESULT.json')),
    retained_earlier_limits='12 helper placement refusals and0/6 uploader matches remain history; no unique compiler or whole-function match claimed.')
u['native_scene_wiring']['status']='COMPILED_CONNECTED_BOUNDED_COMPONENT_PASSES'
u['native_scene_wiring']['limits']=receipt['limits']
u['limits']=receipt['limits']
u['open_limits']=receipt['limits']
u['failed_attempts_and_corrections']=receipt['preserved_failed_attempts']
u['next']='Finish fresh publication gates and push both main branches. Then bind actual native player/task/scene continuation services and mode7 factories from source; keep numeric/general rendering/gameplay gates OPEN.'
p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
resume=('The bounded native light/raster component passes: actual Armory asset ingestion743checks/9allocation cuts, source raster23vectors, owner lifecycle19allocation cuts, frame362checks, and RX6800XT GPU6234checks/5frames/42background depth pixels/42isolated authored-spec changes. Actual native player/task/scene-yield production bindings, mode7, general numeric equivalence and full native gameplay remain OPEN. Fresh publication checks are running; ledger20/2/236 unchanged.')
for base in [P,F]:
    for name,label in [('AGENTS.md','Exact resume'),('TASK_BOARD.md','Exact resume'),('HANDOFF.md','Current component task')]:
        p=base/name;s=p.read_text()
        s,n=re.subn(r'^\*\*'+label+r':\*\*[^\n]*',lambda _:'**'+label+':** '+resume,s,flags=re.M)
        assert n==1,(p,n);p.write_text(s,newline='\n')
    p=base/'ROADMAP.md';s=p.read_text()
    s,n=re.subn(r'^\*\*Current material/light slice[^\n]*',lambda _:'**Current material/light slice (2026-11-30):** '+resume,s,flags=re.M)
    assert n==1;p.write_text(s,newline='\n')
    p=base/'PORT_STATUS.md';s=p.read_text()
    s,n=re.subn(r'^\*\*Current lighting dependency[^\n]*',lambda _:'**Current lighting dependency (2026-11-30):** '+resume+' The existing SSF native-geometry v2 record owns evidence and retained failures.',s,flags=re.M)
    assert n==1;p.write_text(s,newline='\n')
    p=base/'README.md';s=p.read_text()
    s,n=re.subn(r'^The separate unskinned Armory5818D0 lighting policy[^\n]*',
       lambda _:'The unskinned Armory component now consumes source-derived native light/raster owners through225D40/Main/125D60. Its bounded RX6800XT test passes6234checks,5frames and42depth-written background pixels. Actual player/task scheduling, mode7, general numerical equivalence, skinned/point/ID138/activeUV and whole-game acceptance remain OPEN. Ledger20/2/236 unchanged. See [live status](PORT_STATUS.md).',s,flags=re.M)
    assert n==1;p.write_text(s,newline='\n')
    p=base/'NATIVE_PORT_EXECUTION_CONTRACT.md';s=p.read_text()
    old='Source-derived CPU/GPU component tests and compiler/disassembly evidence grant no ownership, transformed or native credit. Preserve the diagnostic policy.'
    new='The later native producer component adds authenticated Armory data, explicit common owners and a bounded integer frame policy with manual component continuation. It does not admit actual native player/task scheduling, mode7 or general numerical equivalence. Source-derived CPU/GPU component tests and compiler/disassembly evidence grant no ownership, transformed or native credit. Preserve the diagnostic policy.'
    assert s.count(old)==1;p.write_text(s.replace(old,new),newline='\n')
print('RECORDED_FINAL_BOUNDED_COMPONENT',pin(R/'NATIVE_PRODUCER_COMPONENT.json')['sha256'])
