#include "mka/retail_gpu_textures.hpp"
#include "mka/retail_specular_resources.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_memory_owners.hpp"
#include "mka/retail_main.hpp"
#include "native_retail_startup.hpp"
#include "native_test_sha256.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <thread>
#include <vector>
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <GL/gl.h>
using namespace mka::retail;
namespace {
std::size_t checks{},draws{},readbacks{},linear_probes{};
thread_local void(*allocation_hook)(void*)noexcept=nullptr;
thread_local void* allocation_context{};
void check(bool ok,const char* name){++checks;if(!ok){std::fprintf(stderr,"SPECULAR_GPU_ASSERTION: %s\n",name);std::fflush(stderr);std::exit(EXIT_FAILURE);}}
}
void* operator new(std::size_t n){
 if(auto hook=allocation_hook){allocation_hook=nullptr;hook(allocation_context);}
 if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();
}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
namespace {
constexpr std::array<const char*,3> reference{
 "d05809ad75b41001fded8d6d620fcbd33983b454ac3a892a52cd4cd4f9b8d4e3",
 "34733dc16024a488bf471654d9475e7f02bdd12b15f2a6d89286770a4f75fe5e",
 "56d7307e131f40c8d2b78e22d0491434f4555aba9a91e017a47eda79820b0590"};
// A real provider forwarding boundary; every platform operation delegates
// to the actual hidden GL display. Only a one-shot callout is observed here.
struct CallbackDisplay final:NativeProductionDisplayService {
 std::shared_ptr<NativeProductionDisplayService> actual;
 mutable void(*on_current)(void*)noexcept=nullptr;mutable void* context{};
 explicit CallbackDisplay(std::shared_ptr<NativeProductionDisplayService> d):actual(std::move(d)){}
 bool acquire_context(DisplayServiceFailure& f)noexcept override{return actual->acquire_context(f);}
 bool release_context(DisplayServiceFailure& f)noexcept override{return actual->release_context(f);}
 bool is_context_current()const noexcept override{auto call=on_current;on_current=nullptr;if(call)call(context);return actual->is_context_current();}
 void* native_display_handle()const noexcept override{return actual->native_display_handle();}
 std::uint64_t destination_identity()const noexcept override{return actual->destination_identity();}
 bool begin_render_target(const std::shared_ptr<const NativeDisplayDrawOwner>& o,DisplayViewportRect r,bool d,DisplayServiceFailure& f)noexcept override{return actual->begin_render_target(o,r,d,f);}
 bool clear_render_target(const NativeDisplayDrawOwner& o,const std::optional<std::array<float,4>>& c,std::optional<float> d,DisplayServiceFailure& f)noexcept override{return actual->clear_render_target(o,c,d,f);}
 bool end_render_target(const NativeDisplayDrawOwner& o,DisplayServiceFailure& f)noexcept override{return actual->end_render_target(o,f);}
 bool owns_render_target(const NativeDisplayDrawOwner& o)const noexcept override{return actual->owns_render_target(o);}
 bool restore_abandoned_render_target(DisplayServiceFailure& f)noexcept override{return actual->restore_abandoned_render_target(f);}
 std::uint32_t logical_width()const noexcept override{return actual->logical_width();}
 std::uint32_t logical_height()const noexcept override{return actual->logical_height();}
 DisplayViewportRect compute_viewport(std::uint32_t w,std::uint32_t h,DisplayAspectMode a)const noexcept override{return actual->compute_viewport(w,h,a);}
 bool swap_buffers(DisplayServiceFailure& f)noexcept override{return actual->swap_buffers(f);}
 bool set_vsync(bool v,DisplayServiceFailure& f)noexcept override{return actual->set_vsync(v,f);}
 std::uint32_t target_width()const noexcept override{return actual->target_width();}
 std::uint32_t target_height()const noexcept override{return actual->target_height();}
 DisplayTelemetry telemetry()const noexcept override{return actual->telemetry();}
 void record_gl_draw(std::uint32_t n=1)noexcept override{actual->record_gl_draw(n);}
 void record_diagnostic_readback(std::uint32_t n=1)noexcept override{actual->record_diagnostic_readback(n);}
 void record_frame_readback(std::uint32_t n=1)noexcept override{actual->record_frame_readback(n);}
 void reset_telemetry()noexcept override{actual->reset_telemetry();}
};
struct Fixture {
 NativeRetailStartupState startup;
 std::shared_ptr<NativeRetailRendererCore> core;
 std::shared_ptr<NativeRetailSpecularResources> source;
 std::shared_ptr<NativeRetailRendererRasters> rasters;
 std::shared_ptr<NativeRetailRendererTextures> textures;
 RetailRendererCoreFailure cf;
 explicit Fixture(const std::filesystem::path& root):startup([&]{
  mka::content::ContentVolumeFailure f;auto v=mka::content::NativeContentVolume::open(root,f);
  check(bool(v),"GPU actual native content volume");return std::move(*v);}(),{}){
  StartupFailure sf;check(initialize_native_retail_game_session(startup,sf)&&initialize_retail_memory_owners(startup,sf),"GPU actual Session/memory owners");
  RetailRendererAllocatorFailure af;auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);
  core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,cf);check(bool(core),"GPU actual canonical Core");
  check(bool(core->register_factory({0x406,544},{renderer_required::construct_core_plugin_0406,renderer_required::destroy_core_plugin_0406},cf)),"GPU actual0406 registration");
  check(bool(core->register_factory({0x407,100},{renderer_required::construct_core_plugin_0407,nullptr,renderer_required::destroy_core_plugin_0407_checked},cf)),"GPU actual0407 registration");
  check(bool(core->register_factory({0x408,52},{renderer_required::construct_core_plugin_0408,nullptr,renderer_required::destroy_core_plugin_0408_checked},cf)),"GPU actual0408 registration");
  check(bool(core->register_factory({0xff,0},{renderer_required::construct_specular_plugin_00ff,nullptr,renderer_required::destroy_specular_plugin_00ff},cf)),"GPU actualFF checked registration");
  check(core->construct_registered(cf),"GPU actualFF resource producer without World/EngineOpen substitution");
  source=core->specular_resources(cf);rasters=core->rasters(cf);textures=core->textures(cf);
  check(source&&rasters&&textures,"GPU actual same-Core source modules");
 }
 ~Fixture(){if(core)check(core->destroy_constructed(cf),"GPU actual checked Core resource teardown");}
};
std::vector<unsigned char> draw_sample(GLuint texture,int extent,const std::shared_ptr<NativeOffscreenDisplayService>& display){
 glViewport(0,0,extent,extent);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glDisable(GL_ALPHA_TEST);glDisable(GL_BLEND);
 glDisable(GL_DITHER);glDisable(GL_SCISSOR_TEST);glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
 glMatrixMode(GL_PROJECTION);glLoadIdentity();glOrtho(0,extent,0,extent,-1,1);
 glMatrixMode(GL_MODELVIEW);glLoadIdentity();glClearColor(.07f,.11f,.19f,.23f);glClear(GL_COLOR_BUFFER_BIT);
 glEnable(GL_TEXTURE_2D);glBindTexture(GL_TEXTURE_2D,texture);glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);glColor4f(1,1,1,1);
 glBegin(GL_TRIANGLE_STRIP);
 glTexCoord2f(0,0);glVertex2f(0,0);glTexCoord2f(1,0);glVertex2f(float(extent),0);
 glTexCoord2f(0,1);glVertex2f(0,float(extent));glTexCoord2f(1,1);glVertex2f(float(extent),float(extent));glEnd();
 ++draws;display->record_gl_draw();
 std::vector<unsigned char> rgba(std::size_t(extent)*extent*4);
 glReadPixels(0,0,extent,extent,GL_RGBA,GL_UNSIGNED_BYTE,rgba.data());
 ++readbacks;display->record_diagnostic_readback();
 check(glGetError()==GL_NO_ERROR,"GPU actual texture draw/readback has no GL error");return rgba;
}
std::vector<unsigned char> read_texture(GLuint id){
 glBindTexture(GL_TEXTURE_2D,id);std::vector<unsigned char> rgba(128*128*4);
 glGetTexImage(GL_TEXTURE_2D,0,GL_RGBA,GL_UNSIGNED_BYTE,rgba.data());++readbacks;
 check(glGetError()==GL_NO_ERROR,"GPU actual uploaded texture readback");return rgba;
}
std::vector<unsigned char> original_indices(Fixture& x,NativeRetailRasterHandle raster,std::size_t k){
 RetailRendererRasterFailure f;auto bytes=x.rasters->lock_pixels(raster,f);check(bool(bytes),"GPU actual source Raster pixels");
 NativeTestSha256 digest;digest.add(bytes->data(),bytes->size());
 check(digest.finish()==reference[k],"GPU source indices match independently frozen original-AOT hash before pixel expectations");
 std::vector<unsigned char> out(bytes->size());for(std::size_t i=0;i<out.size();++i)out[i]=std::to_integer<unsigned char>((*bytes)[i]);
 check(x.rasters->unlock_pixels(raster,f),"GPU actual source pixel lock released");return out;
}
struct Hook {
 Fixture* fixture{};std::shared_ptr<NativeRetailGpuTextures> gpu;NativeRetailTextureHandle texture;
 bool reached{},nested_refused{},sampler_changed{},close_refused{};
 static void nested_upload(void* raw)noexcept{
   auto& h=*static_cast<Hook*>(raw);h.reached=true;RetailGpuTexturesFailure f;
   h.nested_refused=!h.gpu->resolve(h.texture,f)&&f.kind==RetailGpuTexturesError::reentrant;
  }
 static void change_sampler(void* raw)noexcept{
  auto& h=*static_cast<Hook*>(raw);h.reached=true;RetailGpuTexturesFailure f;
  h.nested_refused=!h.gpu->resolve(h.texture,f)&&f.kind==RetailGpuTexturesError::reentrant;
  RetailRendererTextureFailure tf;h.sampler_changed=h.fixture->textures->set_filter_addressing(h.texture,
   RetailRendererTextureFilter::nearest,RetailRendererTextureAddress::clamp,RetailRendererTextureAddress::clamp,tf);
 }
 static void close_owner(void* raw)noexcept{
  auto& h=*static_cast<Hook*>(raw);h.reached=true;RetailGpuTexturesFailure f;h.close_refused=!h.gpu->close(f)&&f.kind==RetailGpuTexturesError::context;
 }
};
}
int main(int argc,char** argv){
 check(argc==3,"usage: native_volume fresh_absolute_D_output");
 const std::filesystem::path output(argv[2]);check(output.is_absolute()&&!std::filesystem::exists(output),"GPU fresh output required");
 check(std::filesystem::create_directories(output),"GPU output created");
 std::puts("NATIVE_SPECULAR_GPU_READY");std::fflush(stdout);
 DisplayServiceFailure df;auto display=NativeOffscreenDisplayService::create(512,512,df);
 check(display&&display->acquire_context(df),"GPU actual hidden current context");
 PIXELFORMATDESCRIPTOR pf{};auto dc=wglGetCurrentDC();auto format=GetPixelFormat(dc);
 check(format&&DescribePixelFormat(dc,format,sizeof(pf),&pf)&&(!(pf.dwFlags&PFD_GENERIC_FORMAT)||(pf.dwFlags&PFD_GENERIC_ACCELERATED)),"GPU actual accelerated native GL pixel format");
 const auto vendor=glGetString(GL_VENDOR),renderer=glGetString(GL_RENDERER),version=glGetString(GL_VERSION);
 check(vendor&&renderer&&version,"GPU real device identity");
 std::printf("SPECULAR_GPU_DEVICE vendor=%s renderer=%s version=%s alpha_bits=%u\n",vendor,renderer,version,unsigned(pf.cAlphaBits));
 mka::video::MovieGpuError error;auto retirement=mka::video::NativeMovieGpuRetirementOwner::create(error);
 check(bool(retirement),"GPU actual host retirement owner");
 {
  Fixture x(argv[1]);RetailGpuTexturesFailure f;
  auto forwarding=std::make_shared<CallbackDisplay>(display);
  auto gpu=NativeRetailGpuTextures::create(x.startup.game_session,x.core,forwarding,retirement,f);check(bool(gpu),"GPU actual source-to-platform upload owner");
  std::array<NativeRetailTextureHandle,3> textures;std::array<NativeRetailRasterHandle,3> rasters;std::array<GLuint,3> ids{};
  std::array<std::vector<unsigned char>,3> indices;
  for(std::size_t k=0;k<3;++k){
   RetailSpecularResourceFailure sf;auto texture=x.source->texture(static_cast<RetailSpecularLookup>(k),sf);check(bool(texture),"GPU actualFF lookup Texture");textures[k]=*texture;
   RetailRendererTextureFailure tf;auto raster=x.textures->raster(*texture,tf);check(bool(raster),"GPU actual Texture current Raster");rasters[k]=*raster;
   indices[k]=original_indices(x,*raster,k);
   glBindTexture(GL_TEXTURE_2D,0);auto resolved=gpu->resolve(*texture,f);check(bool(resolved),"GPU real indexed8 upload through shared production service");ids[k]=*resolved;
   GLint binding{};glGetIntegerv(GL_TEXTURE_BINDING_2D,&binding);check(binding==0,"GPU uploader restores incoming actual texture binding");
   check(gpu->resolve(*texture,f)==resolved&&gpu->cache().size()==k+1,"GPU actual identical snapshot cache hit");
   auto uploaded=read_texture(*resolved);
   for(std::size_t i=0;i<16384;++i){
    for(unsigned c=0;c<3;++c)check(uploaded[4*i+c]==indices[k][i],"GPU uploaded RGB matches authenticated original index");
    check(uploaded[4*i+3]==255,"GPU indexed8 upload preserves palette alpha255");
   }
   auto drawn=draw_sample(*resolved,128,display);
   for(std::size_t i=0;i<16384;++i)for(unsigned c=0;c<3;++c)
    check(std::abs(int(drawn[4*i+c])-int(indices[k][i]))<=1,"GPU actual FF texture contributes authenticated sample color");
  }
  std::puts("SPECULAR_GPU_ACTUAL_DRAW_REACHED");std::fflush(stdout);
  const auto enlarged=draw_sample(ids[0],512,display);const auto& expected=indices[0];
  for(int y=1;y<511;++y)for(int xcoord=1;xcoord<511;++xcoord){
   const double sx=(xcoord+.5)/4-.5,sy=(y+.5)/4-.5;const int ax=int(std::floor(sx)),ay=int(std::floor(sy));
   const double fx=sx-ax,fy=sy-ay;
   const auto get=[&](int x,int y2){return double(expected[std::size_t(std::clamp(y2,0,127))*128+std::clamp(x,0,127)]);};
   const double linear=(1-fy)*((1-fx)*get(ax,ay)+fx*get(ax+1,ay))+fy*((1-fx)*get(ax,ay+1)+fx*get(ax+1,ay+1));
   const double nearest=get(int(std::floor(sx+.5)),int(std::floor(sy+.5)));
   if(std::abs(linear-nearest)<4)continue;
   ++linear_probes;check(std::abs(double(enlarged[(std::size_t(y)*512+xcoord)*4])-linear)<=2,"actual indexed8 material draw preserves linear magnification");
  }
  check(linear_probes>100,"GPU magnification comparison reaches real discriminating samples");
  RetailRendererRasterFailure rf;auto palette=x.rasters->lock_palette(rasters[0],rf);check(bool(palette),"GPU actual palette mutation lock");
  const auto changed_index=indices[0][64*128+64];std::array<std::byte,4> old;
  std::copy_n(palette->begin()+changed_index*4,4,old.begin());
  const std::array<std::byte,4> changed{std::byte{13},std::byte{103},std::byte{231},std::byte{77}};
  std::copy(changed.begin(),changed.end(),palette->begin()+changed_index*4);check(x.rasters->unlock_palette(rasters[0],rf),"GPU actual palette mutation unlock");
  auto refreshed=gpu->resolve(textures[0],f);check(refreshed&&*refreshed!=ids[0],"actual indexed8 material draw refreshes changed referenced palette entry");
  const auto changed_gpu=read_texture(*refreshed);
  for(unsigned c=0;c<4;++c)check(changed_gpu[(64*128+64)*4+c]==std::to_integer<unsigned char>(changed[c]),"GPU palette-aware snapshot preserves changed RGBA channels");
  const auto changed_draw=draw_sample(*refreshed,128,display);
  for(unsigned c=0;c<3;++c)check(std::abs(int(changed_draw[(64*128+64)*4+c])-std::to_integer<int>(changed[c]))<=1,"GPU actual changed palette reaches framebuffer color");
  palette=x.rasters->lock_palette(rasters[0],rf);check(bool(palette),"GPU palette restoration lock");std::copy(old.begin(),old.end(),palette->begin()+changed_index*4);check(x.rasters->unlock_palette(rasters[0],rf),"GPU source palette restored");
  bool wrong_thread{};std::thread other([&]{RetailGpuTexturesFailure tf;wrong_thread=!gpu->resolve(textures[0],tf)&&tf.kind==RetailGpuTexturesError::wrong_thread;});other.join();check(wrong_thread,"GPU foreign thread refuses before GL access");
  Hook hook{&x,gpu,textures[0]};forwarding->context=&hook;forwarding->on_current=Hook::nested_upload;
  check(gpu->resolve(textures[0],f)&&hook.reached&&hook.nested_refused,"GPU first display admission callout cannot reenter upload");
  hook={&x,gpu,textures[0]};allocation_context=&hook;allocation_hook=Hook::change_sampler;
  const auto before=gpu->cache().size();auto refused=gpu->resolve(textures[0],f);allocation_hook=nullptr;
  check(hook.reached&&hook.nested_refused&&hook.sampler_changed&&!refused&&gpu->cache().size()==before,"GPU allocation reentry cannot publish changed sampler or nested upload");
  RetailRendererTextureFailure tf;check(x.textures->set_filter_addressing(textures[0],RetailRendererTextureFilter::linear,RetailRendererTextureAddress::clamp,RetailRendererTextureAddress::clamp,tf),"GPU source sampler restored");
  hook={&x,gpu,textures[0]};allocation_hook=Hook::close_owner;
  refused=gpu->resolve(textures[0],f);allocation_hook=nullptr;
  check(hook.reached&&hook.close_refused&&!refused&&!gpu->cache().empty(),"GPU allocation close revokes upload and retains actual names until retry");
  std::vector<GLuint> names;for(const auto& entry:gpu->cache())names.push_back(entry.gl_texture_id);
  check(gpu->close(f)&&gpu->cache().empty(),"GPU explicit current-context close drains retained texture ownership");
  for(auto id:names)check(!glIsTexture(id),"GPU real names deleted exactly by their retirement owner");
  check(!gpu->resolve(textures[0],f),"GPU closed owner cannot silently reopen upload");
  check(retirement->poll().state==mka::video::MovieFenceState::complete&&retirement->empty(),"GPU actual host retirement receipt drains");
 }
 check(display->release_context(df),"GPU actual hidden context released after resource cleanup");
 std::printf("PASS_NATIVE_SPECULAR_GPU checks=%zu draws=%zu readbacks=%zu linear_probes=%zu\n",checks,draws,readbacks,linear_probes);return 0;
}
