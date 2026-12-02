#include "mka/retail_specular_resources.hpp"
#include "mka/retail_game_session.hpp"
#include "retail_main_control.hpp"
#include <algorithm>
#include <cstdio>
#include <exception>
#include <new>

namespace mka::retail {
namespace {
bool fail(RetailSpecularResourceFailure& f,RetailSpecularResourceError k,const char* op)noexcept{f.kind=k;f.operation=op;return false;}
struct Busy {bool& value;explicit Busy(bool& b):value(b){value=true;}~Busy(){value=false;}};
template<std::size_t N>struct ImageBytes final:NativeRetailImageBytes {
 std::array<std::byte,N> storage{};
 std::span<std::byte> bytes()noexcept override{return storage;}
};
}
NativeRetailSpecularResources::NativeRetailSpecularResources(
 std::weak_ptr<NativeRetailGameSession> s,std::weak_ptr<NativeRetailRendererCore> c)noexcept
 :session_(std::move(s)),core_(std::move(c)){}
NativeRetailSpecularResources::~NativeRetailSpecularResources(){
 // Core owns the retry journal, including failed construction. A source
 // teardown transfer cannot be replayed from an arbitrary C++ destructor.
 bool pending=counted_||constructed_||bool(image_);for(const auto& h:textures_owned_)pending|=bool(h);
 for(const auto& h:orphan_rasters_)pending|=bool(h);
 if(pending){std::fputs("FF invariant: Core dropped undrained real Specular resources\n",stderr);std::terminate();}
}
std::shared_ptr<NativeRetailSpecularResources> NativeRetailSpecularResources::create(
 const std::shared_ptr<NativeRetailGameSession>& session,const std::shared_ptr<NativeRetailRendererCore>& core,
 RetailSpecularResourceFailure& f)noexcept{
 f={};RetailGameSessionFailure sf;
 if(!session||!core||!session->validate_current_thread(sf)||session->renderer_core(sf)!=core||!core->same_session(session)){
  fail(f,RetailSpecularResourceError::owner,"FF actual Session/Core required");return {};}
 try{
  auto value=std::shared_ptr<NativeRetailSpecularResources>(new NativeRetailSpecularResources(session,core));
  if(!session->validate_current_thread(sf)||session->renderer_core(sf)!=core){fail(f,RetailSpecularResourceError::owner,"FF Core changed during metadata allocation");return {};}
  return value;
 }catch(const std::bad_alloc&){fail(f,RetailSpecularResourceError::allocation,"FF actual metadata owner allocation");}
 catch(...){fail(f,RetailSpecularResourceError::native_exception,"FF actual metadata owner construction");}
 return {};
}
std::optional<NativeRetailSpecularResources::Lease> NativeRetailSpecularResources::admit(
 RetailSpecularResourceFailure& f,bool own,bool cleanup)const noexcept{
 f={};if(std::this_thread::get_id()!=thread_){fail(f,RetailSpecularResourceError::wrong_thread,"FF owner thread");return {};}
 if(!active_){fail(f,RetailSpecularResourceError::retired,"FF resource owner retired");return {};}
 auto session=session_.lock();auto core=core_.lock();RetailGameSessionFailure sf;
 if(!core||core->specular_resources_.get()!=this){fail(f,RetailSpecularResourceError::owner,"FF actual Core resource owner lifetime");return {};}
 if(!(core->in_destructor_&&cleanup)){
  if(!session||!session->validate_current_thread(sf)||session->renderer_core(sf)!=core||
   !core->same_session(session)){fail(f,RetailSpecularResourceError::owner,"FF actual Core resource owner lifetime");return {};}
 }else if(session&&!session->validate_current_thread(sf)){
  fail(f,RetailSpecularResourceError::owner,"FF actual Core resource owner lifetime");return {};
 }
 if(!core->access(f.core,cleanup)){fail(f,RetailSpecularResourceError::owner,f.core.operation);return {};}
 if(busy_&&!own){fail(f,RetailSpecularResourceError::reentrant,"FF resource lifetime transition active");return {};}
 return Lease{std::move(session),std::move(core),shared_from_this()};
}
bool NativeRetailSpecularResources::construct_engine(RetailSpecularResourceFailure& f){
 const auto keep=admit(f);if(!keep)return false;
 if(constructed_||counted_||closing_)return fail(f,RetailSpecularResourceError::reentrant,"FF engine birth requires completed prior cleanup");
 Busy busy(busy_);cancelled_=false;
 images_=keep->core->images(f.core);rasters_=keep->core->rasters(f.core);textures_=keep->core->textures(f.core);
 if(!images_||!rasters_||!textures_)return fail(f,RetailSpecularResourceError::owner,"FF requires actual same-Core0406/0407/0408 modules");
 // 2DFA40 increments before2DF860. Native safety refuses failed birth instead
 // of reproducing its ignored return; the count is balanced exactly once by
 // the retained cleanup journal, including a partially constructed engine.
 counted_=true;source_live_count_+=std::uint32_t{1};
 const auto current=[&](){
  if(!admit(f,true))return false;
  if(cancelled_)return fail(f,RetailSpecularResourceError::retired,"FF birth cancelled during allocation/callout");
  return true;
 };
 const auto refused=[&](){closing_=true;pending_failure_=f;return false;};
 try{
  // This is the closed actual128x128 domain generator, independently compared
  // to the frozen original-AOT results. No caller-selected numeric provider.
  auto data=generate_retail_specular_lookups(f.lookup);
  if(!data){fail(f,RetailSpecularResourceError::lookup,"FF fixed native lookup generation");return refused();}
  if(!current())return refused();
  pixel_backing_=std::make_shared<ImageBytes<16384>>();
  if(!current())return refused();
  palette_backing_=std::make_shared<ImageBytes<1024>>();
  if(!current())return refused();
  auto image=images_->create_image_staged({128,128,8},image_,f.image);
  if(!image){fail(f,RetailSpecularResourceError::image,"FF actual indexed8 Image birth");return refused();}
  if(!current())return refused();
  // Source Image borrows its pixel/palette storage; allocating owned Image
  // pixels would invent owned-storage mask1. Native shared buffers replace the two
  // global CPU arrays while retaining flags0 and the realImage lifetime.
  if(!images_->bind_borrowed(*image_,128,pixel_backing_,{},f.image)){
   fail(f,RetailSpecularResourceError::image,"FF actual borrowed Image8 pixels");return refused();}
  for(std::size_t i=0;i<3;++i){
   auto raster=rasters_->create_raster_staged({128,128,8,4,0x2504,0x2500},orphan_rasters_[i],f.raster);
   if(!raster){fail(f,RetailSpecularResourceError::raster,"FF actual indexed8 Raster birth");return refused();}
   if(!current())return refused();
   auto texture=textures_->create_texture({"","",RetailRendererTextureFilter::linear,
    RetailRendererTextureAddress::wrap,RetailRendererTextureAddress::wrap},*orphan_rasters_[i],f.texture);
   if(!texture){fail(f,RetailSpecularResourceError::texture,"FF actual Texture current-Raster claim");return refused();}
   textures_owned_[i]=*texture;orphan_rasters_[i].reset();
   if(!current())return refused();
   if(!textures_->set_filter_addressing(*texture,RetailRendererTextureFilter::linear,
    RetailRendererTextureAddress::clamp,RetailRendererTextureAddress::clamp,f.texture)){
    fail(f,RetailSpecularResourceError::texture,"FF actual filter2/address33 publication");return refused();}
  }
  const auto palette=std::as_bytes(data->palette());
  std::copy(palette.begin(),palette.end(),palette_backing_->bytes().begin());
  if(!images_->bind_borrowed_palette(*image_,palette_backing_,f.image)){
   fail(f,RetailSpecularResourceError::image,"FF actual borrowed Image palette");return refused();}
  for(std::size_t i=0;i<3;++i){
   const auto indices=data->indices(static_cast<RetailSpecularLookup>(i));
   if(!indices){fail(f,RetailSpecularResourceError::lookup,"FF fixed constructor lookup selector");return refused();}
   if(!images_->write_bytes(*image_,false,0,std::as_bytes(*indices),f.image)){
    fail(f,RetailSpecularResourceError::image,"FF actual Image indexed pixels");return refused();}
   const auto raster=textures_->raster(*textures_owned_[i],f.texture);
   if(!raster||raster->empty()){fail(f,RetailSpecularResourceError::texture,"FF actual Texture current Raster");return refused();}
   if(!rasters_->stage_native_indexed8(*raster,*images_,*image_,f.raster)){
    fail(f,RetailSpecularResourceError::raster,"FF native indexed8 Image-to-Raster staging");return refused();}
   if(!current())return refused();
  }
  constructed_=true;pending_failure_={};return true;
 }catch(const detail::NativeMainReentry&){
  closing_=true;pending_failure_.kind=RetailSpecularResourceError::cleanup_pending;
  pending_failure_.operation="FF birth transferred Main; exact partial resource journal retained";throw;
 }catch(const std::bad_alloc&){fail(f,RetailSpecularResourceError::allocation,"FF actual resource birth allocation");return refused();}
 catch(...){fail(f,RetailSpecularResourceError::native_exception,"FF actual resource birth exception");return refused();}
}
bool NativeRetailSpecularResources::drain(RetailSpecularResourceFailure& f){
 // Do not repeat the source count decrement when a callout refuses/transfers.
 if(counted_){source_live_count_-=std::uint32_t{1};counted_=false;}
 constructed_=false;
 if(image_){
  if(!images_->destroy_image(*image_,f.image))return fail(f,RetailSpecularResourceError::image,"FF retained Image cleanup");
  image_.reset();
  pixel_backing_.reset();palette_backing_.reset();
  if(!admit(f,true,true))return false;
 }
 // A failed Image allocation can leave only these native buffers staged.
 pixel_backing_.reset();palette_backing_.reset();
 for(std::size_t i=0;i<3;++i){
  // Release only FF's one Texture reference. An actual external alias keeps
  // both Texture and its CURRENT Raster alive until the real last reference.
  if(textures_owned_[i]){
   if(!textures_->destroy_texture(*textures_owned_[i],f.texture))return fail(f,RetailSpecularResourceError::texture,"FF retained Texture/current-Raster cleanup");
   textures_owned_[i].reset();
   if(!admit(f,true,true))return false;
  }
  if(orphan_rasters_[i]){
   if(!rasters_->destroy_raster(*orphan_rasters_[i],f.raster))return fail(f,RetailSpecularResourceError::raster,"FF retained orphan Raster cleanup");
   orphan_rasters_[i].reset();
   if(!admit(f,true,true))return false;
  }
 }
 return true;
}
bool NativeRetailSpecularResources::destroy_engine(RetailSpecularResourceFailure& f){
 const auto keep=admit(f,true,true);if(!keep)return false;
 cancelled_=true;closing_=true;
 if(busy_)return fail(f,RetailSpecularResourceError::reentrant,"FF active birth must return before dependency teardown");
 Busy busy(busy_);
 try{
  if(!drain(f)){pending_failure_=f;return false;}
 }catch(const detail::NativeMainReentry&){
  pending_failure_.kind=RetailSpecularResourceError::cleanup_pending;
  pending_failure_.operation="FF resource cleanup transferred Main; dependency suffix retained";throw;
 }
 closing_=false;pending_failure_={};images_.reset();textures_.reset();rasters_.reset();return true;
}
bool NativeRetailSpecularResources::retire(RetailSpecularResourceFailure& f){
 if(std::this_thread::get_id()!=thread_)return fail(f,RetailSpecularResourceError::wrong_thread,"FF final retirement thread");
 if(!active_){f={};return true;}
 if(!destroy_engine(f))return false;active_=false;images_.reset();textures_.reset();rasters_.reset();return true;
}
bool NativeRetailSpecularResources::retire_closed_metadata()noexcept{
 if(std::this_thread::get_id()!=thread_||busy_||counted_||constructed_||image_||pixel_backing_||palette_backing_)return false;
 for(const auto& h:textures_owned_)if(h)return false;
 for(const auto& h:orphan_rasters_)if(h)return false;
 active_=false;closing_=false;images_.reset();textures_.reset();rasters_.reset();return true;
}
std::optional<NativeRetailTextureHandle> NativeRetailSpecularResources::texture(
 RetailSpecularLookup which,RetailSpecularResourceFailure& f)const noexcept{
 const auto keep=admit(f);if(!keep)return {};
 const auto i=static_cast<unsigned>(which);if(i>=3){fail(f,RetailSpecularResourceError::invalid_lookup,"FF closed lookup selector");return {};}
 if(!constructed_||closing_){fail(f,RetailSpecularResourceError::engine_required,"FF completed actual resource birth required");return {};}
 if(!textures_owned_[i]||!textures_->observe(*textures_owned_[i],f.texture)){
  fail(f,RetailSpecularResourceError::texture,"FF retained actual Texture identity expired");return {};}
 return textures_owned_[i];
}
std::optional<RetailSpecularResourceObservation> NativeRetailSpecularResources::observe(
 RetailSpecularResourceFailure& f)const noexcept{
 const auto keep=admit(f,false,true);if(!keep)return {};
 return RetailSpecularResourceObservation{constructed_,closing_,closing_,source_live_count_,image_,
  textures_owned_,orphan_rasters_,pending_failure_};
}
}
