from pathlib import Path
import hashlib,json
W=Path(__file__).resolve().parent
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
p=F/'tests/test_retail_light_producers_gpu.cpp';s=p.read_text()
needle='    save_pixels(output,"source-axis-shown-b1",shown);\n'
assert s.count(needle)==1
code=r'''
    // Observe the actual GPU depth immediately after the first source draw.
    // Distinct material groups give independent single-group references; no
    // CPU raster or renderer-internal draw-order telemetry supplies the answer.
    const std::array group_zero{inverse_handles[0]},group_one{inverse_handles[1]};
    check(scene.world->set_scene_object_submission(group_zero,{false,56},wf)&&
        scene.world->set_scene_object_submission(group_one,{true,56},wf),"source queue group-one reference selection");
    const auto only_one=capture();save_pixels(output,"source-queue-group-one",only_one);
    check(scene.world->set_scene_object_submission(group_zero,{true,56},wf)&&
        scene.world->set_scene_object_submission(group_one,{false,56},wf),"source queue group-zero reference selection");
    const auto only_zero=capture();save_pixels(output,"source-queue-group-zero",only_zero);
    check(only_zero.depth!=only_one.depth&&
        std::any_of(only_zero.depth.begin(),only_zero.depth.end(),[](float d){return d<1.0f;})&&
        std::any_of(only_one.depth.begin(),only_one.depth.end(),[](float d){return d<1.0f;}),
        "authentic material groups provide distinct nonempty GPU depth references");
    check(scene.world->set_scene_object_submission(group_zero,{true,std::numeric_limits<std::int32_t>::max()},wf)&&
        scene.world->set_scene_object_submission(group_one,{true,std::numeric_limits<std::int32_t>::min()},wf),
        "explicit signed source-key extrema override native insertion order");
    std::vector<float> first_draw_depth(64*48,2.0f);bool prefix_read_ok{};
    display->on_draw=[&]{glReadPixels(0,0,64,48,GL_DEPTH_COMPONENT,GL_FLOAT,first_draw_depth.data());
        display->record_diagnostic_readback(1);prefix_read_ok=glGetError()==GL_NO_ERROR;};
    const auto signed_order=capture();
    check(prefix_read_ok&&first_draw_depth==only_one.depth&&signed_order.depth==background.depth,
        "GPU first source draw follows signed queue key rather than insertion order");
    {std::ofstream out(output/"source-queue-signed-first-draw.depth",std::ios::binary);
        out.write(reinterpret_cast<const char*>(first_draw_depth.data()),std::streamsize(first_draw_depth.size()*sizeof(float)));
        check(bool(out),"persist signed-key GPU draw-prefix depth observation");}
    check(scene.world->set_scene_object_submission(inverse_handles,{true,56},wf),"equal source queue keys restore native enqueue order");
    std::fill(first_draw_depth.begin(),first_draw_depth.end(),2.0f);prefix_read_ok=false;
    display->on_draw=[&]{glReadPixels(0,0,64,48,GL_DEPTH_COMPONENT,GL_FLOAT,first_draw_depth.data());
        display->record_diagnostic_readback(1);prefix_read_ok=glGetError()==GL_NO_ERROR;};
    const auto equal_order=capture();
    check(prefix_read_ok&&first_draw_depth==only_zero.depth&&equal_order.rgba==background.rgba&&equal_order.depth==background.depth,
        "GPU equal source keys preserve material-group enqueue order");
    {std::ofstream out(output/"source-queue-equal-first-draw.depth",std::ios::binary);
        out.write(reinterpret_cast<const char*>(first_draw_depth.data()),std::streamsize(first_draw_depth.size()*sizeof(float)));
        check(bool(out),"persist equal-key GPU draw-prefix depth observation");}
'''
assert '#include <limits>' not in s
before=hashlib.sha256(p.read_bytes()).hexdigest()
s=s.replace('#include <functional>','#include <functional>\n#include <limits>')
s=s.replace(needle,needle+code)
p.write_text(s,newline='\n')
(W/'GPU_ORDER_TEST_HARDENING.json').write_text(json.dumps(dict(status='IMPLEMENTED_NOT_EXECUTED',before_sha256=before,after_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),reason='Review showed same-key GPU coverage cannot reject renderer sort-bypass. New test compares first-draw hardware depth with independent single-group hardware references for signed extrema and equal-key insertion order.',scope='Test-only diagnostic readback, not production pixel readback or source game execution.'),indent=2)+'\n',newline='\n')
print('ADDED_ACTUAL_GPU_SOURCE_ORDER_CONTROLS')
