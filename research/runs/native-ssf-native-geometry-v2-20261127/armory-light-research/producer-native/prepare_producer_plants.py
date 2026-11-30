from pathlib import Path
import json
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
families={
 'asset':dict(target='test_native_retail_scene_lighting',fixture='tests/test_retail_scene_lighting.cpp',
   argv=['{original_volume}'],ready_marker='NATIVE_LIGHTING_ASSET_INPUT_READY',positive_assertion='PASS_NATIVE_SCENE_LIGHTING'),
 'raster':dict(target='test_native_retail_source_raster',fixture='tests/test_retail_source_raster.cpp',
   argv=[],ready_marker='SOURCE_RASTER_VECTOR_READY',positive_assertion='"status":"PASS"'),
 'frame':dict(target='test_native_retail_directional_light_frame',fixture='tests/test_retail_directional_light_frame.cpp',
   argv=[],ready_marker='RETAIL_DIRECTIONAL_FRAME_READY',positive_assertion='RETAIL_DIRECTIONAL_FRAME_PASS'),
 'gpu':dict(target='test_native_retail_light_producers_gpu',fixture='tests/test_retail_light_producers_gpu.cpp',
   argv=['{original_volume}','{output}'],ready_marker='SOURCE_LIGHT_PRODUCER_INPUT_READY',positive_assertion='PASS_NATIVE_RETAIL_LIGHT_PRODUCERS_GPU'),
}
plants=[]
def add(name,family,source,before,after,assertion):
    text=(F/source).read_text()
    assert text.count(before)==1,(name,text.count(before))
    assert assertion in (F/families[family]['fixture']).read_text(),(name,assertion)
    plants.append(dict(name=name,family=family,source=source,before=before,after=after,
                       expected_exit=1,expected_assertion=assertion))
asset='runtime/src/native/retail_scene_lighting.cpp'
add('unknown_native_light_magic_accepted','asset',asset,
    'if (std::memcmp(bytes.data(),"MKARLIT1",8)) {',
    'if (false) {','unknown magic/version refused')
add('unknown_light_kind_accepted','asset',asset,
    'if (kind!=std::uint32_t(RetailWorldLightType::ambient) &&\n            kind!=std::uint32_t(RetailWorldLightType::directional)) {',
    'if (false) {','point or unknown kind refused')
add('duplicate_native_key_accepted','asset',asset,
    'return prior.key==light.key;','return false;','duplicate native owner key refused')
add('invalid_group_reference_accepted','asset',asset,
    'if (index>asset.definitions.size()) {','if (false) {','definition reference outside six records refused')
world='runtime/src/native/retail_renderer_world.cpp'
add('retail_world_prepend_changed_to_append','gpu',world,
    'return insert_light(light, true, f);','return insert_light(light, false, f);',
    'source creation order and reverse world attachment order')
owner='runtime/src/native/retail_scene_light_owners.cpp'
add('light_creation_enabled_early','gpu',owner,
    'r.world_at,r.enabled,r.identity};','r.world_at,true,r.identity};','creation is not activation')
add('all_source_groups_enabled','gpu',owner,
    's.publication[i].enabled=(mask&s.owned[i].group_mask)!=0;',
    's.publication[i].enabled=mask!=0;',
    'Main draws source-light/source-raster Armory component')
add('source_end_of_object_deactivation_skipped','gpu',owner,
    'for(auto& l:publication)l.enabled=false;',
    'for(auto& l:publication)l.enabled=l.enabled;',
    'source end-of-object deactivates groups')
add('owner_close_false_success','gpu',owner,
    'f={};if(!state_||state_->closed)return true;auto& s=*state_;',
    'f={};return true;auto& s=*state_;',
    '125D60 releases native light/world and restores CPU/GL baselines')
raster='runtime/src/native/retail_armory_lighting.cpp'
add('source_framebuffer_alpha_writes_enabled','raster',raster,
    'true,RetailArmoryDepthComparison::less_or_equal,false};',
    'true,RetailArmoryDepthComparison::less_or_equal,true};','source raster vector failure')
add('source_depth_ties_rejected','raster',raster,
    'true,RetailArmoryDepthComparison::less_or_equal,false};',
    'true,RetailArmoryDepthComparison::less,false};','source raster vector failure')
renderer='runtime/src/native/retail_renderer_cameras.cpp'
add('stale_texture_classification_accepted','gpu',renderer,
    'if(!live_texture||draw.source_texture.empty()||!draw.source_texture.same_identity(*live_texture)){',
    'if(false){','changed live texture refuses stale source alpha classification')
add('unrelated_enabled_light_accepted','gpu',renderer,
    'if(light.enabled&&!light_scope.owner->contains_light(light.id)){',
    'if(false){','source draw rejects enabled light outside bound groups')
plan=dict(schema='mkar.native-ssf-animation.source-plans.v1',families=families,plants=plants,
    authentic_retail_binding='Original Armory light/MKO data, explicit bounded mode4 common inputs, native asset and source raster selection. Bounded frame arithmetic/manual continuation; no game/native admission.',
    limits=['Compiler/link failure never counts as plant rejection. Fixtures are unchanged, independently pinned clones.',
      'Source numeric/frame-unit plants remain separate; this plan covers native data/owner/raster/scene behavior.',
      'Depth tie state/equation vectors are not a GPU quantization equivalence claim.',
      'Actual task scheduler, mode7, skinned, points, ID138, activeUV and full native acceptance remain OPEN.'])
(R/'PRODUCER_PLANTS.json').write_text(json.dumps(plan,indent=2)+'\n',newline='\n')
print('PREPARED_PRODUCER_PLANTS',len(families),len(plants))
