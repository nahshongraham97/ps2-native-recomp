#include "mka/retail_renderer_textures.hpp"
#include "mka/retail_renderer_texture_dictionaries.hpp"
#include "mka/retail_renderer_images.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_memory_owners.hpp"
#include "mka/retail_main.hpp"
#include "native_retail_startup.hpp"
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <thread>
using namespace mka::retail;
namespace {
std::size_t checks{};
void check(bool value,const char* message){++checks;if(!value){std::fprintf(stderr,"FAIL: %s\n",message);std::exit(1);}}
// Actual source callbacks in a bare component registry. This does not construct
// an unimplemented production prefix, device, EngineOpen or EngineStart.
struct Fixture {
 NativeRetailStartupState startup;
 mka::input::ControllerInput input;
 NativeRetailMainState main;
 std::shared_ptr<NativeRetailRendererCore> core;
 explicit Fixture():startup(open(),{}),main(startup,input){
  StartupFailure f;RetailRendererAllocatorFailure af;RetailRendererCoreFailure cf;
  check(initialize_native_retail_game_session(startup,f)&&initialize_retail_memory_owners(startup,f),"actual Session/memory owners");
  auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);check(bool(allocator),"actual native Permanent allocator");
  core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,cf);check(bool(core),"canonical same-Session Core");
  check(bool(core->register_factory({0x406,544},{renderer_required::construct_core_plugin_0406,renderer_required::destroy_core_plugin_0406},cf)),"actual0406 Image registration");
  check(bool(core->register_factory({0x407,100},{renderer_required::construct_core_plugin_0407,nullptr,renderer_required::destroy_core_plugin_0407_checked},cf)),"actual0407 checked Raster registration");
  check(bool(core->register_factory({0x408,52},{renderer_required::construct_core_plugin_0408,nullptr,renderer_required::destroy_core_plugin_0408_checked},cf)),"actual0408 checked Texture registration");
 }
 ~Fixture(){if(core){RetailRendererCoreFailure f;try{check(core->destroy_constructed(f),"actual checked component teardown");}catch(...){std::fputs("unexpected component teardown transfer\n",stderr);std::abort();}}}
 static mka::content::NativeContentVolume open(){mka::content::ContentVolumeFailure f;auto v=mka::content::NativeContentVolume::open(std::filesystem::path("."),f);check(bool(v),"read-only native fixture volume");return std::move(*v);}
 void start(){RetailRendererCoreFailure f;check(core->construct_registered(f),"actual bare0406/0407/0408 constructors");}
};
}

int main(){
 std::puts("NATIVE_RENDERER_TEXTURE_DICTIONARIES_READY");
 Fixture fixture;RetailRendererCoreFailure cf;
 check(fixture.core->module_0408_count(cf)==0u,"0408 source count initially zero");
 check(!fixture.core->texture_dictionaries(cf),"no dictionary context before actual0408 construction");
 fixture.start();
 check(fixture.core->module_0408_count(cf)==1u,"actual0408 owns dictionary context");
 auto dictionaries=fixture.core->texture_dictionaries(cf);auto textures=fixture.core->textures(cf);
 check(dictionaries&&textures,"actual0408 Texture/Dictionary owners published");
 RetailRendererTextureFailure tf;auto same=textures->dictionaries(tf);
 check(same==dictionaries,"Core dictionary getter aliases actual0408 owner");
 const auto initial=dictionaries->default_dictionary();
 check(!initial.empty()&&dictionaries->active_count()==1&&dictionaries->current_dictionary().same_identity(initial),"actual default Dictionary is born and current");
 RetailRendererTextureDictionaryFailure df;
 auto initial_observation=dictionaries->observe(initial,df);
 check(initial_observation&&initial_observation->is_current&&!initial_observation->destroying,"actual default Dictionary observation");
 auto first=dictionaries->create_dictionary({"arena_textures"},df);
 check(first&&!first->empty()&&dictionaries->active_count()==2,"create first additional Dictionary");
 auto first_observation=dictionaries->observe(*first,df);
 check(first_observation&&first_observation->name=="arena_textures"&&!first_observation->is_current,"new Dictionary is not automatically current");
 check(dictionaries->set_current_dictionary(*first,df)&&dictionaries->current_dictionary().same_identity(*first),"actual current Dictionary selection");
 first_observation=dictionaries->observe(*first,df);check(first_observation&&first_observation->is_current,"selected Dictionary observes current");
 check(dictionaries->set_current_dictionary({},df)&&dictionaries->current_dictionary().empty(),"source current Dictionary may be null");
 check(dictionaries->set_current_dictionary(*first,df),"restore selected Dictionary");
 auto second=dictionaries->create_dictionary({"stage_textures"},df);
 check(second&&dictionaries->active_count()==3,"default plus two additional Dictionaries");
 auto second_observation=dictionaries->observe(*second,df);
 check(second_observation&&second_observation->name=="stage_textures"&&!second_observation->is_current,"second Dictionary name/current state");
 check(dictionaries->set_current_dictionary(*second,df),"select second Dictionary");
 check(dictionaries->destroy_dictionary(*second,df)&&dictionaries->active_count()==2&&dictionaries->current_dictionary().empty(),"destroy current Dictionary clears current and preserves other owners");
 check(!dictionaries->observe(*second,df)&&df.kind==RetailRendererTextureDictionaryError::retired_dictionary,"retired Dictionary handle refused");
 bool wrong_thread=false;
 std::thread thread([&]{RetailRendererTextureDictionaryFailure f;wrong_thread=!dictionaries->create_dictionary({"foreign"},f)&&f.kind==RetailRendererTextureDictionaryError::wrong_thread;});thread.join();
 check(wrong_thread,"foreign-thread Dictionary creation refused");
 check(dictionaries->active_count()==2,"foreign-thread refusal changes no Dictionary count");
 check(dictionaries->destroy_dictionary(*first,df)&&dictionaries->active_count()==1,"destroy remaining additional Dictionary preserves actual default");
 check(!fixture.core->construct_registered(cf)&&cf.kind==RetailRendererCoreError::reentrant,"duplicate live actual component construction refused");
 check(fixture.core->destroy_constructed(cf),"actual0408 checked source teardown");
 check(fixture.core->module_0408_count(cf)==0u&&!fixture.core->texture_dictionaries(cf),"actual0408 clears dictionary alias and count");
 check(!dictionaries->observe(initial,df)&&df.kind==RetailRendererTextureDictionaryError::retired,"old dictionary observer remains retired after module close");
 // No source0409 pipeline construction or destructor is substituted here.
 std::printf("PASS: test_native_retail_renderer_texture_dictionaries checks=%zu source0408 component\n",checks);return 0;
}
