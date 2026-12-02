#include "mka/retail_gpu_textures.hpp"
#include "mka/retail_native_indexed8.hpp"
#include "mka/retail_game_session.hpp"
#include <atomic>
#include <limits>
#include <algorithm>
#include <thread>
#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <GL/gl.h>
#endif

namespace mka::retail {
struct NativeRetailGpuTexturesState final:video::NativeMovieGpuRetirementTask {
 std::shared_ptr<NativeProductionDisplayService> display;
 std::weak_ptr<video::NativeMovieGpuRetirementOwner> retirement;
 std::uint64_t destination{};
 const std::thread::id thread{std::this_thread::get_id()};
 std::vector<RetailGpuTextureEntry> textures;
 std::atomic_bool closing{false};
 bool deletion_unknown{},texture_upload_active{},cleanup_active{},needs_finish{},closed{};
 bool current()const noexcept {
  return std::this_thread::get_id()==thread&&display&&
   display->destination_identity()==destination&&display->is_context_current();
 }
 video::MovieFenceResult clean()noexcept {
  using namespace video;
  if(std::this_thread::get_id()!=thread||texture_upload_active||cleanup_active)return {MovieFenceState::pending,MovieGpuError::pending};
  cleanup_active=true;struct Guard{bool& b;~Guard(){b=false;}}guard{cleanup_active};
  if(deletion_unknown)return {MovieFenceState::failed,MovieGpuError::stale_resource};
  if(closed)return {MovieFenceState::complete,MovieGpuError::none};
  if(textures.empty()&&!needs_finish){closed=true;return {MovieFenceState::complete,MovieGpuError::none};}
  if(!current())return {MovieFenceState::pending,MovieGpuError::pending};
#ifdef _WIN32
  if(glGetError()!=GL_NO_ERROR)return {MovieFenceState::failed,MovieGpuError::present_failed};
  while(!textures.empty()){
   auto& entry=textures.back();
   if(entry.gl_texture_id){const GLuint id=entry.gl_texture_id;glDeleteTextures(1,&id);
    if(glGetError()!=GL_NO_ERROR){deletion_unknown=true;return {MovieFenceState::failed,MovieGpuError::stale_resource};}}
   textures.pop_back();
  }
  glFinish();
  if(glGetError()!=GL_NO_ERROR){deletion_unknown=true;return {MovieFenceState::failed,MovieGpuError::fence_failed};}
  needs_finish=false;closed=true;return {MovieFenceState::complete,MovieGpuError::none};
#else
  return {MovieFenceState::failed,MovieGpuError::unavailable};
#endif
 }
 video::MovieFenceResult poll_retirement()noexcept override{return clean();}
 video::MovieFenceResult retry_retirement()noexcept override{return clean();}
};
struct NativeRetailGpuTextures::Lease {
 std::shared_ptr<const NativeRetailGpuTextures> self;
 std::shared_ptr<NativeRetailGameSession> session;
 std::shared_ptr<NativeRetailRendererCore> core;
};
NativeRetailGpuTextures::NativeRetailGpuTextures(
 std::weak_ptr<NativeRetailGameSession> s,std::weak_ptr<NativeRetailRendererCore> c,
 std::shared_ptr<NativeRetailRendererRasters> r,std::shared_ptr<NativeRetailRendererTextures> t)noexcept
 :session_(std::move(s)),core_(std::move(c)),rasters_(std::move(r)),textures_(std::move(t)){}
NativeRetailGpuTextures::~NativeRetailGpuTextures(){
 if(state_)state_->closing.store(true,std::memory_order_release);
 registration_.retire();
}
std::optional<NativeRetailGpuTextures::Lease> NativeRetailGpuTextures::admit(RetailGpuTexturesFailure& f)const noexcept {
 f={};
 if(!state_){f.kind=RetailGpuTexturesError::owner;f.operation="native texture GPU owner unbound";return {};}
 if(std::this_thread::get_id()!=state_->thread){f.kind=RetailGpuTexturesError::wrong_thread;f.operation="native texture GPU owner thread required";return {};}
 if(state_->closing.load(std::memory_order_acquire)||state_->closed){f.kind=RetailGpuTexturesError::owner;f.operation="native texture GPU owner closing";return {};}
 const auto s=session_.lock();const auto c=core_.lock();RetailGameSessionFailure sf;
 if(!s||!c||!s->validate_current_thread(sf)||s->renderer_core(sf)!=c||!c->same_session(s)||
    c->rasters(f.core)!=rasters_||c->textures(f.core)!=textures_){
  f.kind=RetailGpuTexturesError::owner;f.operation="native texture GPU requires actual live Session/Core0407/0408";return {};}
 auto self=weak_from_this().lock();if(!self){f.kind=RetailGpuTexturesError::owner;f.operation="native texture GPU shared owner required";return {};}
 const auto current=state_->current();
 // Display identity/current-context observations are actual virtual callouts.
 // A callback may close this service or retire the Core; readmit afterwards.
 if(!current||state_->retirement.expired()||state_->deletion_unknown||
    state_->closing.load(std::memory_order_acquire)||state_->closed||
    !s->validate_current_thread(sf)||s->renderer_core(sf)!=c||
    c->rasters(f.core)!=rasters_||c->textures(f.core)!=textures_){
  f.kind=RetailGpuTexturesError::context;f.operation="native texture GPU requires original current context/retirement generation";return {};}
 return Lease{std::move(self),s,c};
}
std::shared_ptr<NativeRetailGpuTextures> NativeRetailGpuTextures::create(
 std::shared_ptr<NativeRetailGameSession> s,std::shared_ptr<NativeRetailRendererCore> c,
 std::shared_ptr<NativeProductionDisplayService> display,
 std::shared_ptr<video::NativeMovieGpuRetirementOwner> retirement,RetailGpuTexturesFailure& f)noexcept {
 f={};RetailGameSessionFailure sf;
 if(!s||!c||!s->validate_current_thread(sf)||s->renderer_core(sf)!=c||!c->same_session(s)){
  f.kind=RetailGpuTexturesError::owner;f.operation="native texture GPU actual Session/Core required";return {};}
 auto rasters=c->rasters(f.core);auto textures=c->textures(f.core);
 if(!rasters||!textures){f.kind=RetailGpuTexturesError::owner;f.operation="native texture GPU actual0407/0408 required";return {};}
 if(!display||!retirement||!display->destination_identity()||!display->is_context_current()||!display->target_width()||!display->target_height()){
  f.kind=RetailGpuTexturesError::context;f.operation="native texture GPU explicit current display/retirement owner required";return {};}
 try{
  auto value=std::shared_ptr<NativeRetailGpuTextures>(new NativeRetailGpuTextures(s,c,rasters,textures));
  value->state_=std::make_shared<NativeRetailGpuTexturesState>();
  value->state_->display=std::move(display);value->state_->destination=value->state_->display->destination_identity();value->state_->retirement=retirement;
  video::MovieGpuError error;auto receipt=retirement->register_task(value->state_,error);
  if(!receipt){f.kind=RetailGpuTexturesError::allocation;f.operation="native texture GPU pre-register retirement before GL";return {};}
  value->registration_=video::MovieGpuRetirementRegistration(std::move(receipt));
  if(!value->admit(f))return {};
  return value;
 }catch(const std::bad_alloc&){f.kind=RetailGpuTexturesError::allocation;f.operation="native texture GPU ownership allocation";}
 catch(...){f.kind=RetailGpuTexturesError::native_exception;f.operation="native texture GPU ownership construction";}
 return {};
}
std::shared_ptr<NativeProductionDisplayService> NativeRetailGpuTextures::display(RetailGpuTexturesFailure& f)const noexcept {
 const auto self=weak_from_this().lock();const auto state=state_;
 if(!self||!state){f={RetailGpuTexturesError::owner,"native texture GPU shared owner required"};return {};}
 if(std::this_thread::get_id()!=state->thread){f={RetailGpuTexturesError::wrong_thread,"native texture GPU owner thread required"};return {};}
 if(state->texture_upload_active){f={RetailGpuTexturesError::reentrant,"native texture GPU observation is reentrant"};return {};}
 state->texture_upload_active=true;struct Scope{bool& b;~Scope(){b=false;}}scope{state->texture_upload_active};
 const auto keep=admit(f);if(!keep)return {};return state->display;
}
const std::vector<RetailGpuTextureEntry>& NativeRetailGpuTextures::cache()const noexcept {
 static const std::vector<RetailGpuTextureEntry> empty;
 return state_&&std::this_thread::get_id()==state_->thread?state_->textures:empty;
}
bool NativeRetailGpuTextures::close(RetailGpuTexturesFailure& f)noexcept {
 const auto keep=weak_from_this().lock();
 f={};if(!state_)return true;
 if(std::this_thread::get_id()!=state_->thread){f.kind=RetailGpuTexturesError::wrong_thread;f.operation="native texture GPU close requires original host thread";return false;}
 state_->closing.store(true,std::memory_order_release);registration_.retire();
 const auto result=state_->clean();
 if(result.state==video::MovieFenceState::complete){registration_=video::MovieGpuRetirementRegistration{};return true;}
 f.kind=result.state==video::MovieFenceState::pending?RetailGpuTexturesError::context:RetailGpuTexturesError::operation;
 f.operation="native texture GPU retains actual names until original-context cleanup succeeds";return false;
}

std::optional<std::uint32_t> NativeRetailGpuTextures::resolve(
 const NativeRetailTextureHandle& texture,RetailGpuTexturesFailure& f)noexcept {
 const auto self=weak_from_this().lock();const auto state=state_;
 if(!self||!state){f={RetailGpuTexturesError::owner,"native texture GPU shared owner required"};return {};}
 if(std::this_thread::get_id()!=state->thread){f={RetailGpuTexturesError::wrong_thread,"native texture GPU owner thread required"};return {};}
 if(state->texture_upload_active){f={RetailGpuTexturesError::reentrant,"native texture conversion is already active"};return {};}
 state->texture_upload_active=true;
 struct Scope{bool& active;~Scope(){active=false;}}scope{state->texture_upload_active};
 // Guard the first actual display virtual callout, not only later CPU allocations.
 const auto keep=admit(f);if(!keep)return {};
 auto& textures=*textures_;auto& rasters=*rasters_;
    RetailRendererTextureFailure tf;RetailRendererRasterFailure rf;
    auto rh=textures.raster(texture,tf);auto tobs=textures.observe(texture,tf);
    if(!rh||!tobs||tobs->destroying||rh->empty()){f.kind=RetailGpuTexturesError::operation;f.operation="native texture requires live current raster and metadata";return {};}
    auto robs=rasters.observe(*rh,rf);
    if(!robs){f.kind=RetailGpuTexturesError::operation;f.operation=rf.operation;return {};}
    const auto w=robs->description.width,h=robs->description.height;
    const bool indexed=robs->native_indexed8_rgba&&robs->description.depth==8&&robs->description.type==4&&
        robs->format==0x2500&&robs->flags==0x2504&&w==128&&h==128&&robs->stride==128&&robs->palette_bytes==1024;
    const bool rgba=robs->description.depth==32&&robs->description.type==4&&(robs->format&0x0f00)==0x0500&&
        w>0&&static_cast<std::size_t>(w)<=std::numeric_limits<std::size_t>::max()/4&&robs->stride==static_cast<std::size_t>(w)*4;
    if(robs->is_subview||robs->destroying||w<=0||h<=0||(!rgba&&!indexed)||
        static_cast<std::size_t>(w)>std::numeric_limits<std::size_t>::max()/4||
        static_cast<std::size_t>(h)>std::numeric_limits<std::size_t>::max()/(static_cast<std::size_t>(w)*4)){
        f.kind=RetailGpuTexturesError::operation;f.operation="native texture requires contiguousRGBA8 or staged fixed indexed8 root profile";return {};
    }
    if((tobs->filter!=RetailRendererTextureFilter::nearest&&tobs->filter!=RetailRendererTextureFilter::linear)||
       (tobs->address_u!=RetailRendererTextureAddress::clamp&&tobs->address_u!=RetailRendererTextureAddress::wrap)||
       (tobs->address_v!=RetailRendererTextureAddress::clamp&&tobs->address_v!=RetailRendererTextureAddress::wrap)){
        f.kind=RetailGpuTexturesError::operation;f.operation="native texture sampler policy is unbound";return {};
    }
    // The actual root stays alive across all CPU allocations andGL effects.
    // A last-Texture release during an allocation callout refuses while this
    // lease exists instead of invalidating a borrowed pixel span.
    auto residency=rasters.retain_native_residency(*rh,rf);
    if(!residency){f.kind=RetailGpuTexturesError::operation;f.operation=rf.operation;return {};}
    const auto current=[&]()noexcept{
        if(state_!=state||!admit(f))return false;
        const auto live=textures.raster(texture,tf);const auto observation=textures.observe(texture,tf);
        if(!live||!observation||observation->destroying||!live->same_identity(*rh)||
           observation->filter!=tobs->filter||observation->address_u!=tobs->address_u||observation->address_v!=tobs->address_v){
            f.kind=RetailGpuTexturesError::operation;f.operation="native texture changed during CPU/GPU preparation";return false;
        }
        return true;
    };
#ifdef _WIN32
    std::vector<std::byte> upload;
    try{upload.resize(static_cast<std::size_t>(w)*static_cast<std::size_t>(h)*4);}
    catch(...){f.kind=RetailGpuTexturesError::allocation;f.operation="native uploadRGBA snapshot allocation";return {};}
    if(!current())return {};
    auto pixels=rasters.lock_pixels(*rh,rf);
    if(!pixels){f.kind=RetailGpuTexturesError::operation;f.operation=rf.operation;return {};}
    bool copied{};
    if(indexed){
        const auto palette=rasters.lock_palette(*rh,rf);
        if(palette){
            copied=expand_native_indexed8_rgba(static_cast<std::size_t>(w),static_cast<std::size_t>(h),robs->stride,*pixels,*palette,upload);
            const bool unlocked=rasters.unlock_palette(*rh,rf);copied=copied&&unlocked;
        }
    }else if(pixels->size()>=upload.size()){
        std::copy_n(pixels->begin(),upload.size(),upload.begin());copied=true;
    }
    const bool unlocked=rasters.unlock_pixels(*rh,rf);
    if(!copied||!unlocked){f.kind=RetailGpuTexturesError::operation;f.operation="native texture CPU snapshot/lock extent";return {};}
    if(!current())return {};
    // Cache equality is over the actualRGBA upload representation. Palette
    // changes that alter any referenced pixel necessarily change this snapshot.
    for(auto it=state->textures.rbegin();it!=state->textures.rend();++it)if(it->texture.same_identity(texture)){
        if(!it->ready){f.kind=RetailGpuTexturesError::operation;f.operation="earlier upload failed; explicit cleanup required";return {};}
        if(it->raster.same_identity(*rh)&&it->width==w&&it->height==h&&it->filter==tobs->filter&&
           it->address_u==tobs->address_u&&it->address_v==tobs->address_v&&it->source_bytes==upload){
            const auto id=it->gl_texture_id;
            if(!glIsTexture(id)||glGetError()!=GL_NO_ERROR){f.kind=RetailGpuTexturesError::operation;f.operation="ownedGPU texture revoked outside its owner";return {};}
            return id;
        }
        break;
    }
    try{
        RetailGpuTextureEntry entry;entry.texture=texture;entry.raster=*rh;entry.width=w;entry.height=h;
        entry.filter=tobs->filter;entry.address_u=tobs->address_u;entry.address_v=tobs->address_v;
        entry.source_bytes=std::move(upload);
        state->textures.push_back(std::move(entry));
    }catch(...){f.kind=RetailGpuTexturesError::allocation;f.operation="reserve nativeGPU ownership beforeGL allocation";return {};}
    if(!current())return {};
    GLint active{},pbo{},row{},skip_rows{},skip_pixels{},alignment{},max_size{},prior_binding{};
    if(glGetError()!=GL_NO_ERROR){f.kind=RetailGpuTexturesError::operation;f.operation="incoming textureGPU error";return {};}
    glGetIntegerv(0x84e0,&active);glGetIntegerv(0x88ef,&pbo);glGetIntegerv(GL_UNPACK_ROW_LENGTH,&row);
    glGetIntegerv(GL_UNPACK_SKIP_ROWS,&skip_rows);glGetIntegerv(GL_UNPACK_SKIP_PIXELS,&skip_pixels);
    glGetIntegerv(GL_UNPACK_ALIGNMENT,&alignment);glGetIntegerv(GL_MAX_TEXTURE_SIZE,&max_size);glGetIntegerv(GL_TEXTURE_BINDING_2D,&prior_binding);
    if(glGetError()!=GL_NO_ERROR||active!=0x84c0||pbo||row||skip_rows||skip_pixels||alignment!=4||w>max_size||h>max_size){
        f.kind=RetailGpuTexturesError::operation;f.operation="actual native texture context/canonical unpack state required";return {};
    }
    auto& entry=state->textures.back();GLuint id{};state->needs_finish=true;glGenTextures(1,&id);entry.gl_texture_id=id;
    if(!id||glGetError()!=GL_NO_ERROR){f.kind=RetailGpuTexturesError::operation;f.operation="GPU name allocation failed; tracked outcome retained";return {};}
    glBindTexture(GL_TEXTURE_2D,id);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,tobs->filter==RetailRendererTextureFilter::nearest?GL_NEAREST:GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,tobs->filter==RetailRendererTextureFilter::nearest?GL_NEAREST:GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,tobs->address_u==RetailRendererTextureAddress::clamp?0x812f:GL_REPEAT);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,tobs->address_v==RetailRendererTextureAddress::clamp?0x812f:GL_REPEAT);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,w,h,0,GL_RGBA,GL_UNSIGNED_BYTE,entry.source_bytes.data());
    const bool uploaded=glGetError()==GL_NO_ERROR;
    glBindTexture(GL_TEXTURE_2D,static_cast<GLuint>(prior_binding));const bool restored=glGetError()==GL_NO_ERROR;
    if(!uploaded||!restored){f.kind=RetailGpuTexturesError::operation;f.operation="GPU upload/restoration failed; actual name retained for cleanup";return {};}
    entry.ready=true;return id;
#else
    f.kind=RetailGpuTexturesError::unbound;f.operation="native textureGPU upload unavailable";return {};
#endif
}


}
