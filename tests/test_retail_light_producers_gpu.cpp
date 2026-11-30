#include "mka/retail_directional_light_frame.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_scene_owners.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_display_service.hpp"
#include "mka/retail_renderer_allocator.hpp"
#include "mka/retail_scene_visibility.hpp"
#include "native_retail_startup.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <functional>
#include <limits>
#include <stdexcept>
#include <vector>
#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#undef near
#undef far
#include <GL/gl.h>
#endif
using namespace mka::retail;
namespace {
std::size_t checks{};
void check(bool ok,const char* why) {
    ++checks;
    if(!ok){std::fprintf(stderr,"LIGHT_PRODUCER_ASSERTION: %s\n",why);throw std::runtime_error(why);}
}
// Test-only forwarding boundary over the real hidden GPU service. Callouts
// exercise the same admitted virtual surface as production display providers.
struct CallbackDisplay final:NativeProductionDisplayService {
    std::shared_ptr<NativeProductionDisplayService> actual;
    std::function<void()> on_begin,on_clear,on_draw;
    std::size_t begin_calls{},clear_calls{};
    bool callback_failed{};
    explicit CallbackDisplay(std::shared_ptr<NativeProductionDisplayService> d):actual(std::move(d)){}
    void invoke(std::function<void()>& slot) noexcept {auto call=std::move(slot);slot={};try{if(call)call();}catch(...){callback_failed=true;}}
    bool acquire_context(DisplayServiceFailure& f) noexcept override{return actual->acquire_context(f);}
    bool release_context(DisplayServiceFailure& f) noexcept override{return actual->release_context(f);}
    bool is_context_current() const noexcept override{return actual->is_context_current();}
    void* native_display_handle() const noexcept override{return actual->native_display_handle();}
    std::uint64_t destination_identity() const noexcept override{return actual->destination_identity();}
    bool begin_render_target(const std::shared_ptr<const NativeDisplayDrawOwner>& o,DisplayViewportRect r,bool d,DisplayServiceFailure& f) noexcept override{++begin_calls;invoke(on_begin);return actual->begin_render_target(o,r,d,f);}
    bool clear_render_target(const NativeDisplayDrawOwner& o,const std::optional<std::array<float,4>>& c,std::optional<float> d,DisplayServiceFailure& f) noexcept override{++clear_calls;invoke(on_clear);return actual->clear_render_target(o,c,d,f);}
    bool end_render_target(const NativeDisplayDrawOwner& o,DisplayServiceFailure& f) noexcept override{return actual->end_render_target(o,f);}
    bool owns_render_target(const NativeDisplayDrawOwner& o) const noexcept override{return actual->owns_render_target(o);}
    bool restore_abandoned_render_target(DisplayServiceFailure& f) noexcept override{return actual->restore_abandoned_render_target(f);}
    std::uint32_t logical_width() const noexcept override{return actual->logical_width();}
    std::uint32_t logical_height() const noexcept override{return actual->logical_height();}
    DisplayViewportRect compute_viewport(std::uint32_t w,std::uint32_t h,DisplayAspectMode a) const noexcept override{return actual->compute_viewport(w,h,a);}
    bool swap_buffers(DisplayServiceFailure& f) noexcept override{return actual->swap_buffers(f);}
    bool set_vsync(bool v,DisplayServiceFailure& f) noexcept override{return actual->set_vsync(v,f);}
    std::uint32_t target_width() const noexcept override{return actual->target_width();}
    std::uint32_t target_height() const noexcept override{return actual->target_height();}
    DisplayTelemetry telemetry() const noexcept override{return actual->telemetry();}
    void record_gl_draw(std::uint32_t n=1) noexcept override{invoke(on_draw);actual->record_gl_draw(n);}
    void record_diagnostic_readback(std::uint32_t n=1) noexcept override{actual->record_diagnostic_readback(n);}
    void record_frame_readback(std::uint32_t n=1) noexcept override{actual->record_frame_readback(n);}
    void reset_telemetry() noexcept override{actual->reset_telemetry();}
};
struct Fixture {
    NativeRetailStartupState startup;
    mka::input::ControllerInput input;
    std::unique_ptr<NativeRetailMainState> main;
    std::shared_ptr<NativeRetailRendererCore> core;
    RetailRendererCoreFailure failure;
    explicit Fixture(const std::filesystem::path& root):startup([&]{
        mka::content::ContentVolumeFailure f;
        auto volume=mka::content::NativeContentVolume::open(root,f);
        check(bool(volume),"explicit native content volume");return std::move(*volume);
    }(),{}) {
        StartupFailure sf;
        check(initialize_native_retail_game_session(startup,sf)&&initialize_retail_memory_owners(startup,sf),
            "Session and native memory owners");
        main=std::make_unique<NativeRetailMainState>(startup,input);
        RetailRendererAllocatorFailure af;
        auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);
        check(bool(allocator),"native renderer allocator");
        core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,failure);
        auto initialized=core?core->initialize_core(failure):std::optional<bool>{};
        check(initialized&&*initialized&&core->construct_registered(failure),"persistent native renderer modules");
        auto* cameras=startup.game_session->render_cameras(sf.game);RetailCameraWorldFailure cf;
        check(cameras&&cameras->store_initial_count_from_127260(cf),"source camera count admitted");
    }
};
struct SavedPlayer final:NativeRetailSceneLightPlayerProvider {
    std::optional<std::array<float,3>> player_zero_euler(RetailSceneLightingFailure& f) noexcept override {
        f={};
        // Authenticated Armory frame17793: source1817C0(0), actual saved object.
        return std::array{std::bit_cast<float>(0x3dcaddaaU),std::bit_cast<float>(0x40490a8cU),0.0f};
    }
};
struct Pixels {std::vector<unsigned char> rgba;std::vector<float> depth;};
void save_pixels(const std::filesystem::path& root,const char* name,const Pixels& pixels) {
    std::ofstream rgba(root/(std::string(name)+".rgba"),std::ios::binary);
    rgba.write(reinterpret_cast<const char*>(pixels.rgba.data()),std::streamsize(pixels.rgba.size()));
    check(bool(rgba),"component RGBA capture written");
    std::ofstream depth(root/(std::string(name)+".depth"),std::ios::binary);
    depth.write(reinterpret_cast<const char*>(pixels.depth.data()),std::streamsize(pixels.depth.size()*sizeof(float)));
    check(bool(depth),"component depth capture written");
}
}
int main(int argc,char** argv) try {
    check(argc==3,"usage: <explicit_pak_and_native_asset_volume> <fresh_private_output>");
    const std::filesystem::path output(argv[2]);
    check(output.is_absolute()&&!std::filesystem::exists(output),"fresh absolute component output required");
    check(std::filesystem::create_directory(output),"component output created");
    std::puts("SOURCE_LIGHT_PRODUCER_INPUT_READY");std::fflush(stdout);
#ifndef _WIN32
    check(false,"native hidden OpenGL provider required");
#else
    DisplayServiceFailure df;auto display=std::make_shared<CallbackDisplay>(NativeOffscreenDisplayService::create(64,48,df));
    check(bool(display->actual),"actual native display backing exists");
    check(display&&display->acquire_context(df),"hidden native GL context");
    PIXELFORMATDESCRIPTOR format{};
    const auto dc=wglGetCurrentDC();const int selected_format=dc?GetPixelFormat(dc):0;
    check(selected_format>0&&DescribePixelFormat(dc,selected_format,sizeof(format),&format)&&
        (!(format.dwFlags&PFD_GENERIC_FORMAT)||(format.dwFlags&PFD_GENERIC_ACCELERATED)),
        "actual hardware-accelerated native OpenGL pixel format");
    const auto vendor=glGetString(GL_VENDOR),renderer=glGetString(GL_RENDERER),version=glGetString(GL_VERSION);
    check(vendor&&renderer&&version,"actual native GL device identity");
    std::printf("SOURCE_LIGHT_GPU_DEVICE vendor=%s renderer=%s version=%s pixel_format_flags=%lu\n",
        reinterpret_cast<const char*>(vendor),reinterpret_cast<const char*>(renderer),
        reinterpret_cast<const char*>(version),static_cast<unsigned long>(format.dwFlags));
    Fixture x(argv[1]);
    auto frames=x.core->frames(x.failure);auto cameras=x.core->camera_module(x.failure);
    auto rasters=x.core->rasters(x.failure);auto textures=x.core->textures(x.failure);
    auto materials=x.core->materials(x.failure);auto worlds=x.core->world_module(x.failure);
    check(frames&&cameras&&rasters&&textures&&materials&&worlds,"typed native renderer modules");
    auto counts=[&] {
        RetailRendererFrameFailure ff;RetailRendererCameraFailure cf;RetailRendererRasterFailure rf;
        auto f=frames->observe_module(ff);auto c=cameras->live_base_cameras(cf);auto r=rasters->live_rasters(rf);
        check(f&&c&&r,"live native resource observations");
        return std::array<std::size_t,7>{f->live_base_frames,f->dirty_roots,*c,*r,
            textures->active_count(),materials->active_count(),worlds->active_count()};
    };
    const auto before=counts();
    x.main->scene=std::make_shared<NativeRetailSceneOwners>();
    auto& config=x.main->scene->config;
    config.viewport_width=64;config.viewport_height=48;config.near_clip=.01f;config.far_clip=2000;
    config.display=display;config.call_show_raster=false;config.clear_color={.1f,.2f,.3f,1};
    RetailSsfSceneSelection selection;
    selection.archive_resource_key="mkda.pak";selection.member.index=0;selection.section_index=0;
    selection.clump_resource.name="BACKGROUND";selection.atomic_index=69;selection.texture_resource_indices={41,49};
    selection.render_policy=RetailSsfSceneRenderPolicy::retail_armory_unskinned;
    selection.armory_source_raster=RetailArmorySourceRasterDescriptor{};
    // Deliberately constructed visibility; the six authentic saved atomics
    // are hidden. Queue56 is source-proved, not a guessed constructor default.
    selection.armory_source_submission=RetailWorldSceneObjectSubmission{true,56};
    config.ssf_scene=selection;
    RetailFirstSceneLightingRequest request;
    request.resource_key="armory.lit";request.first_world_light_id=500;
    // Six authenticated source mode4 states establish THESE empty inputs.
    // This is not a claim about other modes, time, effects or future owners.
    request.common_groups={{8,{}},{0x1000,{}}};
    request.bindings.mode=RetailSceneLightOwnerMode::ordinary;
    request.bindings.scheduling=RetailSceneLightScheduling::manual_component_updates;
    request.bindings.frames=std::make_shared<NativeRetailBoundedSceneLightFrameProvider>(
        RetailDirectionalLightFramePolicy::bounded_truncating_binary32);
    request.bindings.players=std::make_shared<SavedPlayer>();
    config.lighting=request;
    StartupFailure sf;
    config.lighting->common_groups.pop_back();
    check(scene_bootstrap_required::continue_first_scene_at_225d40(*x.main,x.core,sf)==RetailStartupGate::native_failure,
        "missing explicit common group refuses source scene");
    check(counts()==before,"failed source scene restores native resource baseline");
    config.lighting=request;
    check(scene_bootstrap_required::continue_first_scene_at_225d40(*x.main,x.core,sf)==RetailStartupGate::ready,
        "225D40 creates authentic Armory scene and native light owners");
    auto& scene=*x.main->scene;
    check(scene.lights&&scene.world&&scene.ssf_data&&scene.world->scene_objects().size()==2,
        "actual BACKGROUND atomic69/material137 scene owners");
    const auto& lights=scene.world->lights();
    check(lights.size()==4&&lights[0].id==503&&lights[1].id==502&&lights[2].id==501&&lights[3].id==500,
        "source creation order and reverse world attachment order");
    check(std::none_of(lights.begin(),lights.end(),[](const auto& l){return l.enabled;}),
        "creation is not activation");
    auto originals=scene.world->scene_objects();
    for(const auto& obj:originals)check(obj.armory_lit&&obj.armory_lit->source_raster&&
        obj.armory_lit->source_light_mask==0x1009,
        "actual native asset supplies BACKGROUND light mask1009");
    // Explicit component viewport/placement, not a recovered first-scene camera.
    const auto& geometry=scene.ssf_data->geometry;
    const auto frame=originals.front().frame;const auto c=geometry.bound_center;
    const float scale=1.4f/geometry.bound_radius;RetailRendererFrameFailure ff;
    auto observed=frames->observe(frame,ff);check(bool(observed),"native object frame");
    if(!observed->parent.empty())check(frames->detach(frame,ff),"component placement detach");
    check(frames->set_modelling(frame,{{{scale,0,0},{0,scale,0},{0,0,scale},
        {-c.x*scale,-.65f-c.y*scale,-c.z*scale}},0},ff),"explicit component object placement");
    check(frames->set_modelling(scene.camera_init->primary.frame,
        {{{1,0,0},{0,1,0},{0,0,1},{0,0,-3}},0},ff),"explicit component camera");
    check(!main_binding::render_retail_frame(*x.main,sf),"source scene yield cannot be skipped");
    RetailSceneLightOwnerFailure lf;
    check(scene.lights->continue_after_scene_yield(lf),"explicit manual component continuation");
    auto capture=[&] {
        glDepthFunc(GL_GREATER);glDepthMask(GL_FALSE);glDisable(GL_DEPTH_TEST);
        glColorMask(GL_FALSE,GL_TRUE,GL_FALSE,GL_TRUE);glDisable(GL_BLEND);
        const bool ok=main_binding::render_retail_frame(*x.main,sf);
        if(!ok)std::fprintf(stderr,"source producer render refusal: %s\n",sf.operation);
        check(ok,"Main draws source-light/source-raster Armory component");
        GLint func{};GLboolean depth{},mask[4]{};
        glGetIntegerv(GL_DEPTH_FUNC,&func);glGetBooleanv(GL_DEPTH_WRITEMASK,&depth);
        glGetBooleanv(GL_COLOR_WRITEMASK,mask);
        check(func==GL_GREATER&&!depth&&!glIsEnabled(GL_DEPTH_TEST)&&
            !glIsEnabled(GL_BLEND)&&!mask[0]&&mask[1]&&!mask[2]&&mask[3],
            "source pass restores caller depth blend and RGBA mask");
        check(std::none_of(lights.begin(),lights.end(),[](const auto& l){return l.enabled;}),
            "source end-of-object deactivates groups");
        RetailRendererCameraFailure cf;
        check(cameras->begin_update(scene.camera_init->primary.camera,cf),"native readback target");
        Pixels p;p.rgba.resize(64*48*4);p.depth.resize(64*48);
        glReadPixels(0,0,64,48,GL_RGBA,GL_UNSIGNED_BYTE,p.rgba.data());
        glReadPixels(0,0,64,48,GL_DEPTH_COMPONENT,GL_FLOAT,p.depth.data());
        display->record_diagnostic_readback(2);
        check(cameras->end_update(scene.camera_init->primary.camera,cf)&&glGetError()==GL_NO_ERROR,
            "native readback completes without GL errors");return p;
    };
    std::vector<NativeRetailWorldSceneObjectHandle> guarded_handles;
    for(const auto& obj:scene.world->scene_objects())guarded_handles.push_back(obj.identity);
    std::array<bool,3> callbacks_seen{};
    std::array<bool,3> mutation_rejected{};
    const std::weak_ptr<NativeRetailWorld> guarded_world=scene.world;
    auto attempt=[&](std::size_t stage){callbacks_seen[stage]=true;RetailRendererWorldFailure failure;
        const auto current=guarded_world.lock();mutation_rejected[stage]=current&&
            !current->set_scene_object_submission(guarded_handles,{true,45},failure)&&
            failure.kind==RetailRendererWorldError::reentrant;};
    display->on_begin=[&]{attempt(0);};
    display->on_clear=[&]{attempt(1);};
    display->on_draw=[&]{attempt(2);};
    const auto background=capture();
    check(callbacks_seen==std::array<bool,3>{true,true,true}&&
        mutation_rejected==std::array<bool,3>{true,true,true}&&!display->callback_failed,
        "display begin clear and draw callbacks cannot mutate the borrowed source submission");
    RetailCameraProducerFailure queue_failure;
    const auto queue_stats=render_world_scene_frame(*cameras,*frames,scene.camera_init->primary.camera,
        scene.camera_init->primary.world_link,scene.world,config.clear_color,config.clear_flags,false,
        queue_failure,materials.get(),textures.get(),rasters.get());
    check(queue_stats&&queue_stats->source_queued_objects==2&&queue_stats->opaque_objects==0&&
        queue_stats->alpha_objects==0&&queue_stats->submitted_triangles>0,
        "native source queue actually submits both authentic material groups outside diagnostic passes");
    const auto pixels=std::count_if(background.depth.begin(),background.depth.end(),[](float z){return z<.9999f;});
    check(pixels>=10,"authentic BACKGROUND has measurable depth-written pixels");
    for(std::size_t i=3;i<background.rgba.size();i+=4)
        check(background.rgba[i]==255,"source FRAME policy preserves framebuffer alpha");
    save_pixels(output,"authentic-background",background);
    RetailRendererMaterialFailure alpha_failure;
    const auto source_material=materials->observe(originals.front().material,alpha_failure);
    check(bool(source_material),"original live source material retained for partial-alpha control");
    check(materials->set_color(originals.front().material,{255,255,255,64},alpha_failure),
        "explicit live partial-alpha raster control");
    const auto partial=capture();
    for(std::size_t i=3;i<partial.rgba.size();i+=4)
        check(partial.rgba[i]==255,"live partial-alpha source pass preserves framebuffer alpha");
    check(materials->set_color(originals.front().material,source_material->color,alpha_failure),
        "restore source material color after partial-alpha control");
    RetailRendererWorldFailure wf;
    // A predicate/owner projection, not the full source wall task: its FX and
    // callback31 are required dependencies and are deliberately not bypassed
    // or relabelled as implemented by this diagnostic render-only control.
    check(geometry.atomic_plugin_words[1]==0xb1u,"authentic selected atomic belongs to inverse B1");
    std::vector<NativeRetailWorldSceneObjectHandle> inverse_handles;
    for(const auto& obj:scene.world->scene_objects())inverse_handles.push_back(obj.identity);
    RetailSceneVisibilityFailure visibility_failure;
    const auto observed_position=RetailRendererPoint3{0.0f,
        std::bit_cast<float>(std::uint32_t{0x3fc66666}),std::bit_cast<float>(std::uint32_t{0x407983a1})};
    const auto observed_wall=evaluate_retail_armory_axis_wall_states(observed_position,visibility_failure);
    check(observed_wall&&!observed_wall->inverse_b1&&!observed_wall->inverse_b2,
        "authenticated frame17793 follow-transform position selects both inverse walls hidden");
    check(scene.world->set_scene_object_submission(inverse_handles,{observed_wall->inverse_b1,56},wf),
        "native lifetime-bound batch hides all material groups of inverse B1");
    const auto hidden=capture();
    check(std::all_of(hidden.depth.begin(),hidden.depth.end(),[](float z){return z==1.0f;}),
        "source-derived hidden inverse has no depth-written GPU pixels");
    save_pixels(output,"source-axis-hidden-b1",hidden);
    const auto crossing=evaluate_retail_armory_axis_wall_states(
        {std::bit_cast<float>(std::uint32_t{0x411f1688}),observed_position.y,observed_position.z},visibility_failure);
    check(crossing&&crossing->inverse_b1&&!crossing->inverse_b2,
        "constructed adjacent source-plane crossing selects inverse B1");
    check(scene.world->set_scene_object_submission(inverse_handles,{crossing->inverse_b1,56},wf),
        "native lifetime-bound batch enables inverse B1 without replacing geometry or owners");
    const auto shown=capture();
    check(shown.rgba==background.rgba&&shown.depth==background.depth,
        "source-axis enabled inverse restores the same authentic geometry and GPU pixels");
    save_pixels(output,"source-axis-shown-b1",shown);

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
    check(scene.world->set_scene_object_submission(inverse_handles,{true,45},wf),
        "constructed source depth-required key control");
    const auto refused_begin_calls=display->begin_calls,refused_clear_calls=display->clear_calls;
    const auto refused_draws=display->telemetry().gl_draw_calls;
    check(!main_binding::render_retail_frame(*x.main,sf),"source queue key45 depth producer refuses before submission");
    check(display->begin_calls==refused_begin_calls&&display->clear_calls==refused_clear_calls&&
        display->telemetry().gl_draw_calls==refused_draws,"key45 refusal performs no target begin clear or draw");
    check(scene.world->set_scene_object_submission(inverse_handles,{true,{}},wf),
        "constructed absent source queue binding control");
    check(!main_binding::render_retail_frame(*x.main,sf),"source queue missing producer refuses before submission");
    check(display->begin_calls==refused_begin_calls&&display->clear_calls==refused_clear_calls&&
        display->telemetry().gl_draw_calls==refused_draws,"missing source queue refusal performs no target begin clear or draw");
    RetailRendererCameraFailure refused_readback_failure;
    check(cameras->begin_update(scene.camera_init->primary.camera,refused_readback_failure),
        "read existing target after named source refusals");
    Pixels unchanged;unchanged.rgba.resize(shown.rgba.size());unchanged.depth.resize(shown.depth.size());
    glReadPixels(0,0,64,48,GL_RGBA,GL_UNSIGNED_BYTE,unchanged.rgba.data());
    glReadPixels(0,0,64,48,GL_DEPTH_COMPONENT,GL_FLOAT,unchanged.depth.data());
    display->record_diagnostic_readback(2);
    check(cameras->end_update(scene.camera_init->primary.camera,refused_readback_failure)&&
        glGetError()==GL_NO_ERROR&&unchanged.rgba==shown.rgba&&unchanged.depth==shown.depth,
        "named queue refusals preserve actual GPU color and depth bytes");
    check(scene.world->set_scene_object_submission(inverse_handles,{false,45},wf),
        "hidden source object cannot enqueue or require depth");
    check(capture().depth==hidden.depth,"hidden key45 has no executed depth obligation");
    check(scene.world->set_scene_object_submission(inverse_handles,{true,56},wf),
        "restore explicit diagnostic source submission after named refusals");
    std::puts("SOURCE_WALL_AXIS_GPU_DIAGNOSTIC verified=predicate_owner_projection full_wall_task=OPEN");
    check(scene.world->add_light({9000,RetailWorldLightType::ambient,{1,1,1},{0,0,-1},true},wf),
        "unrelated native light for fail-closed control");
    check(!main_binding::render_retail_frame(*x.main,sf),
        "source draw rejects enabled light outside bound groups");
    check(scene.world->remove_light(9000,wf),"unrelated test light removed");
    // Same authentic geometry and authored source spec light, with an explicit
    // component-only group selection. This does not relabel BACKGROUND1009.
    for(auto obj:originals) {
        check(scene.world->remove_scene_object(obj.id,wf),"scoped source group control replaces object");
        obj.armory_lit->source_light_mask=0x100;
        check(scene.world->add_scene_object(std::move(obj),wf),"scoped source spec group100");
    }
    const auto spec=capture();std::size_t changed{};
    for(std::size_t i=0;i<background.depth.size();++i)
        if(background.depth[i]<.9999f&&!std::equal(background.rgba.begin()+4*i,
            background.rgba.begin()+4*i+3,spec.rgba.begin()+4*i))++changed;
    check(changed>0,"authored retail spec direction/color changes actual GPU pixels");
    save_pixels(output,"scoped-authored-spec-control",spec);
    check(scene.lights->update(lf),"manual component player-follow update");
    check(scene.lights->observe(lf).has_value(),"light owners remain observable after source-derived update");
    for(auto obj:originals) {
        check(scene.world->remove_scene_object(obj.id,wf),"restore BACKGROUND group control");
        check(scene.world->add_scene_object(std::move(obj),wf),"restore source BACKGROUND1009");
    }
    const auto restored=capture();
    check(restored.rgba==background.rgba&&restored.depth==background.depth,
        "source group switching preserves authentic BACKGROUND result");
    const auto first=originals[0].material,second=originals[1].material;
    RetailRendererMaterialFailure mf;
    const auto t0=materials->get_texture(first,mf),t1=materials->get_texture(second,mf);
    check(t0&&t1&&!t0->same_identity(*t1),"two authentic source texture identities");
    check(materials->set_texture(first,*t1,mf),"explicit stale-classification control");
    check(!main_binding::render_retail_frame(*x.main,sf),"changed live texture refuses stale source alpha classification");
    check(materials->set_texture(first,*t0,mf),"restore actual source texture");
    check(capture().rgba==background.rgba,"source render recovers after texture refusal");
    const auto program=scene.world->gpu_lit_program(wf);
    check(program&&program->program_id(),"real native GL program retained by world");
    const auto program_id=program->program_id();
    std::vector<GLuint> texture_ids;for(const auto& t:scene.world->gpu_texture_cache())texture_ids.push_back(t.gl_texture_id);
    const std::weak_ptr<NativeRetailWorld> retired=scene.world;
    const std::weak_ptr<NativeRetailSceneLightOwners> retired_lights=scene.lights;
    const auto rendered_frames=scene.frames_rendered;
    auto retained_lights=scene.lights;
    check(scene_bootstrap_required::continue_scene_reset_at_125d60(*x.main,sf),"125D60 closes light tasks and scene owners");
    using IsProgram=GLboolean(APIENTRY*)(GLuint);
    const auto is_program=reinterpret_cast<IsProgram>(wglGetProcAddress("glIsProgram"));
    check(is_program&&!is_program(program_id)&&!program->program_id(),"125D60 deletes actual GL program");
    for(auto id:texture_ids)check(!glIsTexture(id),"125D60 deletes actual GL textures");
    check(retained_lights->closed()&&retired.expired()&&counts()==before&&glGetError()==GL_NO_ERROR,
        "125D60 releases native light/world and restores CPU/GL baselines");
    retained_lights.reset();
    check(retired_lights.expired(),"closed light controller releases after last external observer");
    check(display->release_context(df),"hidden context released");
    std::printf("PASS_NATIVE_RETAIL_LIGHT_PRODUCERS_GPU checks=%zu background_pixels=%lld spec_changed_pixels=%zu rendered_frames=%llu additional_direct_queue_frames=1 audio=none scope=bounded_component\n",
        checks,static_cast<long long>(pixels),changed,static_cast<unsigned long long>(rendered_frames));
#endif
    return 0;
} catch(const std::exception& e) {
    std::fprintf(stderr,"LIGHT_PRODUCER_EXCEPTION: %s\n",e.what());return 1;
}
