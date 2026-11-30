from pathlib import Path
import json
W=Path(__file__).resolve().parent;R=W.parent
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
plan=json.loads((R/'PRODUCER_PLANTS18.json').read_bytes())
plan['families']['world']=dict(target='test_native_retail_renderer_world',fixture='tests/test_retail_renderer_world.cpp',argv=[],ready_marker='SOURCE_SCENE_SUBMISSION_INPUT_READY',positive_assertion='PASS_NATIVE_SOURCE_SCENE_VALUES')
def plant(name,family,source,before,after,assertion):
 text=(F/source).read_text();assert text.count(before)==1,(name,text.count(before))
 plan['plants'].append(dict(name=name,family=family,source=source,before=before,after=after,expected_exit=1,expected_assertion=assertion))
cpp='runtime/src/native/retail_scene_submission.cpp';world='runtime/src/native/retail_renderer_world.cpp';gpu='runtime/src/native/retail_renderer_cameras.cpp'
plant('source_key_unsigned_compare','world',cpp,'left.key < right.key','static_cast<std::uint32_t>(left.key) < static_cast<std::uint32_t>(right.key)','source signed queue keys and equal-key enqueue order')
plant('source_key_equal_order_reversed','world',cpp,'left.enqueue_order < right.enqueue_order','left.enqueue_order > right.enqueue_order','source signed queue keys and equal-key enqueue order')
plant('axis_plane_equality_accepted','world',cpp,'position.x>plane','position.x>=plane','source axis strict threshold equality adjacent sign and domain edges')
plant('axis_unproved_domain_accepted','world',cpp,'if((magnitude!=0&&magnitude<0x00800000u)||magnitude>0x5d800000u) {','if(false) {','unproved denormal nonfinite or oversized position refuses on every component')
plant('scene_object_supplied_stale_identity_retained','world',world,'obj.identity=NativeRetailWorldSceneObjectHandle(record);','if(obj.identity.empty())obj.identity=NativeRetailWorldSceneObjectHandle(record);','insertion ignores supplied stale identity and allocates fresh lifetime')
source=(F/world).read_text()
start=source.index('bool NativeRetailWorld::set_scene_object_submission(');end=source.index('bool NativeRetailWorld::remove_scene_object(',start);body=source[start:end]
needle='        if(std::none_of(scene_objects_.begin(),scene_objects_.end(),[&](const auto& object){return object.identity.same_identity(handle);}))'
assert body.count(needle)==1
early='        for(auto& object:scene_objects_)if(object.identity.same_identity(handle)){object.visible=submission.visible;object.source_queue_key=submission.source_queue_key;}\n'+needle
plant('scene_batch_effect_before_final_validation','world',world,body,body.replace(needle,early),'invalid trailing batch identity cannot partially publish visibility or key')
guard='if(scene_submission_active_.load(std::memory_order_acquire)||scene_object_mutation_active_)'
assert body.count(guard)==1
plant('scene_borrow_allows_display_queue_mutation','gpu',world,body,body.replace(guard,'if(scene_object_mutation_active_)'),'display begin clear and draw callbacks cannot mutate the borrowed source submission')
start=source.index('bool NativeRetailWorld::add_scene_object(');end=source.index('bool NativeRetailWorld::set_scene_object_submission(',start);body=source[start:end]
needle='if(!access_world(f))return false;';assert body.count(needle)==4
head,separator,tail=body.partition(needle)
plant('scene_allocation_session_revalidation_removed','world',world,body,head+separator+tail.replace(needle,''),'Session expiry during identity allocation is revalidated before publication')
plant('renderer_source_sort_uses_enqueue_only','gpu',gpu,'return retail_constant_depth_scene_precedes(left.position,right.position);','return left.position.enqueue_order<right.position.enqueue_order;','GPU first source draw follows signed queue key rather than insertion order')
plant('renderer_hidden_source_still_submitted','gpu',gpu,'if(!obj.visible)continue;','if(false)continue;','source-derived hidden inverse has no depth-written GPU pixels')
plant('renderer_key45_depth_refusal_removed','gpu',gpu,'if(object.source_queue_key&&!retail_scene_key_has_constant_depth(*object.source_queue_key)){','if(false){','source queue key45 depth producer refuses before submission')
plant('renderer_missing_source_key_accepted','gpu',gpu,'if(object.armory_lit&&object.armory_lit->source_raster&&!object.source_queue_key){','if(false){','source queue missing producer refuses before submission')
plant('renderer_source_queue_submission_skipped','gpu',gpu,'if(!submit_object(objs[entry.object_index],entry.model_world)){','if(false){','native source queue actually submits both authentic material groups outside diagnostic passes')
plant('world_force_retire_invalidates_borrowed_hud','world',world,'if(scene_submission_active_.load(std::memory_order_acquire))return;','if(false)return;','forced Module retirement revokes admission immediately but retains borrowed storage')
plan.update(scope='Inherited18 light/raster/frame source plants plus14native scene queue/visibility/ownership plants. Authored immutable fixtures only; no original game/native admission.',native_credit_added=0)
out=W/'SOURCE_PLANTS32.json';assert not out.exists();out.write_text(json.dumps(plan,indent=2)+'\n',newline='\n')
print('PREPARED_SOURCE_PLANTS',len(plan['plants']),len(plan['families']))
