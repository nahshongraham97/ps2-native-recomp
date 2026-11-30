#include "mka/retail_directional_light_frame.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_scene_owners.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_display_service.hpp"
#include "mka/retail_renderer_allocator.hpp"
#include "native_retail_startup.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <filesystem>
#include <fstream>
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
    DisplayServiceFailure df;auto display=NativeOffscreenDisplayService::create(64,48,df);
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
    const auto background=capture();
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
    std::printf("PASS_NATIVE_RETAIL_LIGHT_PRODUCERS_GPU checks=%zu background_pixels=%lld spec_changed_pixels=%zu rendered_frames=%llu audio=none scope=bounded_component\n",
        checks,static_cast<long long>(pixels),changed,static_cast<unsigned long long>(rendered_frames));
#endif
    return 0;
} catch(const std::exception& e) {
    std::fprintf(stderr,"LIGHT_PRODUCER_EXCEPTION: %s\n",e.what());return 1;
}
