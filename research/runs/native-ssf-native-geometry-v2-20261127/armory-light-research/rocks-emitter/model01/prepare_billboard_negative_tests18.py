from pathlib import Path
import json,hashlib,difflib,re
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
O=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\model01\world-batch18');O.mkdir(exist_ok=False)
p=F/'tests/test_retail_renderer_world.cpp';before=p.read_text();s=before
a='void verify_light_mutation_boundaries(NativeRetailWorld&);';assert s.count(a)==1
s=s.replace(a,'void verify_world_billboard_negative_batches(const std::filesystem::path&); '+a,1)
a='verify_scene_object_exact_cleanup(root); std::puts';assert s.count(a)==1
s=s.replace(a,'verify_scene_object_exact_cleanup(root); verify_world_billboard_negative_batches(root); std::puts',1)
s+=r'''
namespace {
bool same_billboard_vertex_for_negative_batch(const RetailWorldTriangleVertex& a,
    const RetailWorldTriangleVertex& b) noexcept {
    return a.position==b.position&&a.u==b.u&&a.v==b.v&&a.color==b.color&&a.normal==b.normal&&
        a.bone_indices==b.bone_indices&&a.bone_weights==b.bone_weights&&
        a.quantized_normal==b.quantized_normal&&a.stored_color==b.stored_color;
}
bool same_billboard_for_negative_batch(const RetailWorldSceneObject& a,
    const RetailWorldSceneObject& b) noexcept {
    return a.identity.same_identity(b.identity)&&a.frame.same_identity(b.frame)&&
        a.local_center==b.local_center&&a.bounding_radius==b.bounding_radius&&
        a.visible==b.visible&&a.source_queue_key==b.source_queue_key&&
        a.triangles.size()==b.triangles.size()&&
        std::equal(a.triangles.begin(),a.triangles.end(),b.triangles.begin(),same_billboard_vertex_for_negative_batch);
}
void verify_world_billboard_negative_batches(const std::filesystem::path& root) {
    SceneObjectFixture x(root),foreign(root);RetailRendererWorldFailure f;
    const auto sprite=[](const SceneObjectFixture& fixture,std::uint64_t id){
        auto object=fixture.object(id);object.triangles.resize(6);
        object.alpha_blended=true;object.diagnostic_unlit_raw_rgba8=true;return object;
    };
    check(x.world->add_scene_object(sprite(x,1),f)&&x.world->add_scene_object(sprite(x,2),f)&&
        foreign.world->add_scene_object(sprite(foreign,3),f),"billboard negative batches use actual six-vertex native sprite lifetimes");
    const auto first=x.world->scene_objects()[0].identity;
    const auto second=x.world->scene_objects()[1].identity;
    const auto make_update=[](NativeRetailWorldSceneObjectHandle identity,float center){
        RetailWorldDiagnosticBillboardUpdate update{};update.object=identity;update.local_center={center,0,0};
        update.bounding_radius=1;update.submission={true,52};
        constexpr unsigned corners[]{0,1,2,2,1,3};
        constexpr std::array<RetailRendererPoint3,4> points{{{-.25f,-.25f,0},{.25f,-.25f,0},{-.25f,.25f,0},{.25f,.25f,0}}};
        for(unsigned i=0;i<6;++i){update.vertices[i].position=points[corners[i]];update.vertices[i].position.x+=center;
            update.vertices[i].u=float(corners[i]&1);update.vertices[i].v=float(corners[i]>>1);
            update.vertices[i].color={.25f,.5f,.75f,.25f};
            update.vertices[i].stored_color=std::array<std::uint8_t,4>{1,2,3,4};
            update.vertices[i].quantized_normal=std::array<std::int8_t,3>{0,0,1};
        }
        return update;
    };
    std::array initial{make_update(first,0),make_update(second,2)};
    fail_after=0;const bool initialized=x.world->set_diagnostic_billboard_vertices(initial,f);fail_after=-1;
    check(initialized,"valid diagnostic billboard batch commits preallocated arrays without allocation");
    const auto before_first=x.world->scene_objects()[0],before_second=x.world->scene_objects()[1];
    auto changed_first=make_update(first,.5f);changed_first.bounding_radius=2;changed_first.submission={false,53};
    const auto unchanged=[&](){return x.world->scene_objects().size()==2&&
        same_billboard_for_negative_batch(x.world->scene_objects()[0],before_first)&&
        same_billboard_for_negative_batch(x.world->scene_objects()[1],before_second);};
    std::array late{changed_first,make_update(second,2)};late[1].bounding_radius=0;
    check(!x.world->set_diagnostic_billboard_vertices(late,f)&&f.kind==RetailRendererWorldError::invalid_handle&&unchanged(),
        "late invalid billboard culling bound preserves every earlier vertex bound visibility and queue");
    late[1]=make_update(second,2);late[1].vertices.back().position.z=std::numeric_limits<float>::quiet_NaN();
    check(!x.world->set_diagnostic_billboard_vertices(late,f)&&f.kind==RetailRendererWorldError::invalid_handle&&unchanged(),
        "late nonfinite billboard vertex cannot partially publish earlier geometry");
    std::array duplicate{changed_first,changed_first};
    check(!x.world->set_diagnostic_billboard_vertices(duplicate,f)&&f.kind==RetailRendererWorldError::invalid_handle&&unchanged(),
        "duplicate billboard lifetime rejects whole batch before geometry or submission writes");
    late[1]=make_update({},2);
    check(!x.world->set_diagnostic_billboard_vertices(late,f)&&f.kind==RetailRendererWorldError::invalid_handle&&unchanged(),
        "late never-issued billboard identity preserves admitted earlier object");
    const auto foreign_before=foreign.world->scene_objects()[0];late[1]=make_update(foreign_before.identity,2);
    check(!x.world->set_diagnostic_billboard_vertices(late,f)&&f.kind==RetailRendererWorldError::invalid_handle&&unchanged()&&
        same_billboard_for_negative_batch(foreign.world->scene_objects()[0],foreign_before),
        "late live foreign World identity cannot mutate either World's billboard storage");
    check(x.world->remove_scene_object(2,f)&&x.world->add_scene_object(sprite(x,2),f),
        "billboard negative batch original removed and same diagnostic ID reused");
    const auto replacement=x.world->scene_objects()[1];late[1]=make_update(second,2);
    check(!replacement.identity.same_identity(second)&&!x.world->set_diagnostic_billboard_vertices(late,f)&&
        f.kind==RetailRendererWorldError::invalid_handle&&same_billboard_for_negative_batch(x.world->scene_objects()[0],before_first)&&
        same_billboard_for_negative_batch(x.world->scene_objects()[1],replacement),
        "expired billboard lifetime cannot revive through same-ID replacement or partially update earlier object");
    late[1]=make_update(replacement.identity,2);
    auto borrow=x.world->begin_scene_submission(x.world,f);check(bool(borrow),"billboard negative batch holds actual World submission scope");
    check(!x.world->set_diagnostic_billboard_vertices(late,f)&&f.kind==RetailRendererWorldError::reentrant&&
        same_billboard_for_negative_batch(x.world->scene_objects()[0],before_first)&&
        same_billboard_for_negative_batch(x.world->scene_objects()[1],replacement)&&borrow->validate(f),
        "real submission borrow preserves all billboard geometry bounds visibility and queue");
    borrow.reset();
    fail_after=0;const bool committed=x.world->set_diagnostic_billboard_vertices(late,f);fail_after=-1;
    check(committed&&x.world->scene_objects()[0].triangles[0].position==changed_first.vertices[0].position&&
        x.world->scene_objects()[0].local_center==changed_first.local_center&&
        x.world->scene_objects()[0].bounding_radius==changed_first.bounding_radius&&
        !x.world->scene_objects()[0].visible&&x.world->scene_objects()[0].source_queue_key==53&&
        x.world->scene_objects()[1].identity.same_identity(replacement.identity)&&x.world->scene_objects()[1].visible,
        "borrow release permits allocation-free complete valid billboard batch commit");
    x.world->clear_scene_objects();foreign.world->clear_scene_objects();
}
} // namespace
'''
# Keep every prior original assertion at its prior source line.
for i,line in enumerate(before.splitlines(),1):
 if re.search(r'\bcheck\(',line):assert s.splitlines()[i-1]==line,(i,line)
q=O/'proposal/tests/test_retail_renderer_world.cpp';q.parent.mkdir(parents=True);q.write_bytes(s.encode())
d=O/'WORLD_BILLBOARD_NEGATIVE_TESTS18.diff';d.write_bytes(''.join(difflib.unified_diff(before.splitlines(True),s.splitlines(True),fromfile=str(p),tofile=str(q))).encode())
def pin(path):return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size}
r={'status':'D_ONLY_AUTHORED_NEGATIVE_BATCH_TESTS_NOT_BUILT','base_fixture':pin(p),'proposal':pin(q),'diff':pin(d),'runtime_header':pin(F/'runtime/include/mka/retail_renderer_world.hpp'),'runtime_implementation':pin(F/'runtime/src/native/retail_renderer_world.cpp'),'negative_cases':['Late invalid L1 culling bound.','Late nonfinite final vertex.','Duplicate object identity.','Late never-issued identity.','Live foreign World identity.','Expired original after same numeric-ID replacement.','Actual active submission borrow.'],'unchanged_fields':['Every vertex position/normal/UV/color/bone indices/bone weights/optional quantized normal/optional stored color.','Object identity, actual frame identity, local center, radius, visible and source_queue_key.'],'positive_controls':['Initial valid two-entry batch with fail_after0 must commit without allocation.','After real borrow release, complete updated batch must commit without allocation.'],'prior_assertion_lines':'All original check lines preserved; only existing declaration/call lines extended and new helper appended.','canonical_edits':0,'builds':0,'tests_executed':0,'oracle_runs':0,'model_requests':0}
w=O/'WORLD_BILLBOARD_NEGATIVE_TEST_PROPOSAL18.json';w.write_bytes((json.dumps(r,indent=2)+'\n').encode());print(json.dumps(pin(w),indent=2))
