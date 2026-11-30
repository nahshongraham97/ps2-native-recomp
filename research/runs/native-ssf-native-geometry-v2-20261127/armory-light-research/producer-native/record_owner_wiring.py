from pathlib import Path
import json,hashlib
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
def pin(p):
    b=p.read_bytes();return dict(path=str(p),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes())
u=d['retail_light_producer_20261130']
u['native_scene_wiring']=dict(status='IMPLEMENTED_UNBUILT_INTEGRATION',
    boundaries=['225D40 explicit native lighting asset and owner creation',
      'source mask from the asset must agree with object selection',
      'scene strongly owns controller; world weakly references same-world controller',
      'per-object source activation and fresh ambient selection; draw-scope deactivation including refusal',
      '125D60 explicit owner close before world teardown'],
    limits=['source task continuation is not invoked during creation',
      'numeric frame, player and scheduler providers remain explicit required bindings',
      'mode7 factory cloning remains a named refusal','GPU and full baseline not run on this integration'])
u['source_raster_factory_component']=dict(status='PASS_COMPILED_23_VECTORS_ONLY',
    source=pin(F/'tests/test_retail_source_raster.cpp'),
    binary=pin(R/'build/test_native_retail_source_raster.exe'),
    build=pin(R/'native-source-raster-build02.log'),run=pin(R/'native-source-raster-run02.log'),
    frames=0,audio='NO_ENDPOINT_OR_GAME_RUN',original_program_comparisons=0)
u['open_limits']=[
    'Native owner implementation and scene wiring await connected compilation and source-derived/GPU/falsification verification.',
    'Numeric frame binding, actual scene task resumption/scheduling and mode7 factory clones remain open; ordinary host trig is not admitted.',
    'Saved-state evidence establishes only6 Armory mode4 scene0 contexts, not universal absence of common lights.',
    'Skinned lighting, points, ID138, activeUV, original VU numerical equivalence and whole-game acceptance remain open.']
u['next']='Compile the source-derived native light owner and scene integration, bind bounded source frame behavior, then verify actual Armory GPU/raster/teardown and hardened producer plants before publication.'
u['contradictions_and_failed_attempts_current']=[
    'Original asset test conflated authored ambient mask3 with consumed owner mask0; failed run retained and only expectation corrected.',
    '125D90 sets one global word; it is not a light reset.',
    'Source151DC0 executes group100 then4 then1, not scene-field order.',
    'Six states do not prove common groups universally empty; group2000 has a two-owner counterexample.',
    'Dirty stored world matrices are not fresh-consumer proof. Root1A90B0 copy semantics must authenticate modelAT projection.',
    'Host nearest float frame arithmetic does not match these saved vectors; do not label algebraic agreement original numeric equivalence.']
p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
old='Native owner/activation/update integration, numeric frame binding and real-light GPU remain OPEN.'
new='Scene owner/draw/reset integration is authored but unbuilt; numeric frame binding, actual task scheduling and real-light GPU remain OPEN.'
for base in [P,F]:
    for name in ['AGENTS.md','TASK_BOARD.md','HANDOFF.md']:
        p=base/name
        if p.exists():
            s=p.read_text()
            if old in s:p.write_text(s.replace(old,new),newline='\n')
print('RECORDED_UNBUILT_SCENE_WIRING')
