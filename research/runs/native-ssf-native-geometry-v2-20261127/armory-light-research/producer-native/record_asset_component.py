from pathlib import Path
import hashlib,json,subprocess
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
def pin(p):
    b=p.read_bytes()
    return dict(path=str(p),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
log=R/'native-lighting-asset-run02.log'
assert 'PASS_NATIVE_SCENE_LIGHTING checks=743' in log.read_text()
fixture=R/'mko-source/portable-output/canonical-01/armory.lit'
assert pin(fixture)['sha256']=='c8365d1faed8cacd86ca0ee92f810e2bff348e65bc452af2ae958d259ae7cf0c'
record=dict(status='PASS_NATIVE_LIGHTING_ASSET_COMPONENT_ONLY',
    head=subprocess.check_output(['git','-C',str(F),'rev-parse','HEAD'],text=True).strip(),
    dirty_source=True,source=[pin(F/x) for x in [
      'runtime/include/mka/retail_scene_lighting.hpp',
      'runtime/src/native/retail_scene_lighting.cpp','tests/test_retail_scene_lighting.cpp']],
    fixture=pin(fixture),binary=pin(R/'build/test_native_retail_scene_lighting.exe'),
    build_log=pin(R/'native-lighting-asset-build02.log'),run_log=pin(log),
    argv=[str(R/'build/test_native_retail_scene_lighting.exe'),str(fixture.parent)],
    cwd=str(R),frames=0,audio='NO_ENDPOINT_OR_GAME_RUN',
    checks=743,allocation_failures=9,
    preserved_failure=dict(source=pin(R/'before-authored-mask-test-fix/test_retail_scene_lighting.cpp'),
       build=pin(R/'native-lighting-asset-build01.log'),run=pin(R/'native-lighting-asset-run01.log'),
       reason='Test confused retained authored ambient mask3 with producer-consumed object mask. Decoder/export unchanged; owner must ignore ambient mask.'),
    scope='Native data ingestion, independently source-derived values and malformed/allocation cleanup. No native group owner, actual update task, numeric frame equivalence or real-light GPU acceptance yet.')
(R/'NATIVE_LIGHTING_ASSET_COMPONENT.json').write_text(json.dumps(record,indent=2)+'\n')
path=F/'research/runs/native-ssf-native-geometry-v2-20261127.json'
d=json.loads(path.read_bytes())
u=d['retail_light_producer_20261130']
u['native_asset_component']=dict(status=record['status'],receipt=pin(R/'NATIVE_LIGHTING_ASSET_COMPONENT.json'))
u['native_asset_component']['saved_context']=pin(R/'saved-light-context01/ARMORY_LIGHT_CONTEXT_RESULT.json')
path.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
old='Source identity for retail light/raster producers is verified as research:44light bodies/4,085words and10raster metadata bodies/1,905words, with explicit gaps. Verify this checkpoint published on both main branches before dependent work; then recover actual ArmoryMKO values using existing tools and prove producers before native binding. No new credit; ledger20/2/236 and whole-game OPEN.'
new='The source-only light/raster checkpoint is published on both main branches. Existing mkoasm recovered six Armory light definitions and source group order; typed native asset ingestion passes743 checks including9 allocation cuts. Six authenticated Armory snapshots establish mode4/BACKGROUND1009 and empty selected1/8/1000 groups; directional frames are dirty, so stored world matrices are not fresh-consumer proof. Native owner/activation/update integration, numeric frame binding and real-light GPU remain OPEN. No new credit; ledger20/2/236 and whole-game OPEN.'
for base in [P,F]:
    for name in ['AGENTS.md','TASK_BOARD.md','HANDOFF.md']:
        p=base/name;s=p.read_text()
        if old in s:p.write_text(s.replace(old,new),newline='\n')
    p=base/'PORT_STATUS.md';s=p.read_text()
    a='Its producer trace now has independently checked source identity, activation/ordering and bounded raster findings; actual ArmoryMKO light values, native producer binding, real-light GPU and new falsification remain unimplemented.'
    b='Its source trace is published; existing mkoasm recovered actual ArmoryMKO light values and execution order. Native asset ingestion passes743 checks/9 allocation cuts; six authenticated Armory snapshots provide bounded mode4 common-group inputs. Native group/update binding, numerical frame proof, real-light GPU and new producer falsification remain OPEN.'
    assert a in s
    p.write_text(s.replace(a,b),newline='\n')
    p=base/'README.md';s=p.read_text()
    a='The light/raster producer trace is source research; actual Armory light data and native producer binding remain open.'
    b='The published producer trace and recovered Armory light data now feed a743-check native asset component; native owner/update binding and real-light GPU remain open.'
    assert a in s
    p.write_text(s.replace(a,b),newline='\n')
print('RECORDED_ASSET_COMPONENT',record['binary']['sha256'])
