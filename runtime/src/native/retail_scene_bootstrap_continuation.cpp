#include "mka/retail_main.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_game_records.hpp"
#include "native_retail_startup.hpp"
namespace mka::retail {
namespace {
NativeRetailRenderCameras* domain(NativeRetailMainState& main,StartupFailure& f){
 f={};if(!main.lifetime||!main.lifetime->active_on_owner_thread()||!main.startup.game_session){
  f={StartupError::game_session,"native camera bootstrap actual Main lifetime/Session"};return nullptr;}
 auto* result=main.startup.game_session->render_cameras(f.game);
 if(!result){f.kind=StartupError::game_session;f.operation="native camera bootstrap Session thread";}return result;
}
bool result(bool okay,const RetailCameraWorldFailure& detail,StartupFailure& f){
 if(okay)return true;f.kind=detail.kind==RetailCameraWorldError::allocation?StartupError::allocation:StartupError::game_session;
 f.operation=detail.operation;return false;
}
}
namespace scene_bootstrap_required {
bool continue_scene_reset_after_125d60(NativeRetailMainState& main,StartupFailure& f) {
 f={};
 if(!main.lifetime||!main.lifetime->active_on_owner_thread()||!main.startup.game_session) {
  f={StartupError::game_session,"1861B0 resource prefix actual Main lifetime/Session"};return false;
 }
 const auto session=main.startup.game_session;
 auto* words=session->game_records_values(f.game);
 auto* auxiliary=session->auxiliary_texture(f.game);
 if(!words||!auxiliary){f.kind=StartupError::game_session;f.operation="1861B0 persistent resource values/owner required";return false;}
 RetailAuxiliaryTextureFailure af;
 words->word_64e290=0; //1861D4 precedes the21F9C0 call.
 if(!auxiliary->store_gate_from_source(0,af)||!auxiliary->clear_from_21f9c0(af)) {
  f={StartupError::memory_owners,af.operation};return false;
 }
 // Real callouts may transfer to Main. Never catch NativeMainReentry or undo
 // completed source stores. An ordinary return still must keep this Session.
 if(!main.lifetime||!main.lifetime->active_on_owner_thread()||main.startup.game_session!=session) {
  f={StartupError::game_session,"1861B0 Session/lifetime changed during auxiliary texture cleanup"};return false;
 }
 // No diagnostics or fabricated empty queue substitute for the original
 // two completion passes, registered callback and deferred native effects.
 f={StartupError::memory_owners,"1861B0: native renderer queue completion 126F90 is unbound"};return false;
}
bool continue_scene_reset_at_181a30(NativeRetailMainState& main,StartupFailure& f){
 auto* cameras=domain(main,f);if(!cameras)return false;RetailCameraWorldFailure cf;
 if(!result(cameras->detach_cameras_from_181a30(cf),cf,f))return false;
 RetailGameRecordsFailure rf;
 if(!reset_retail_scene_fog_125d60(*main.startup.game_session,rf)){
  f={StartupError::game_session,rf.operation};f.game=rf.session;return false;
 }
 return continue_scene_reset_after_125d60(main,f);
}
}
}
