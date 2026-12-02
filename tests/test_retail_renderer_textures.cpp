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
 std::puts("NATIVE_RENDERER_TEXTURES_READY");
 Fixture fixture;RetailRendererCoreFailure cf;
 check(fixture.core->module_0408_count(cf)==0u,"0408 source count initially zero");
 check(!fixture.core->textures(cf)&&cf.kind==RetailRendererCoreError::unbound_factory,"no Texture owner before actual constructor");
 fixture.start();
 check(fixture.core->module_0408_count(cf)==1u,"0408 source count after completed constructor");
 auto textures=fixture.core->textures(cf);auto rasters=fixture.core->rasters(cf);
 check(textures&&rasters,"actual published Texture/Raster services");
 check(textures->active_count()==0&&textures->default_texture().empty(),"source0408 has no default dummy Texture");
 RetailRendererTextureFailure tf;
 auto dictionaries=textures->dictionaries(tf);check(bool(dictionaries),"actual0408 dictionary context");
 check(dictionaries->active_count()==1&&!dictionaries->default_dictionary().empty()&&
  dictionaries->current_dictionary().same_identity(dictionaries->default_dictionary()),"actual default/current Dictionary birth");
 RetailRendererRasterFailure rf;
 auto raster=rasters->create_raster({16,16,32,4,4,0x500},rf);check(bool(raster),"actual Raster for Texture");
 RetailRendererTextureDescription description;description.name="kombat_logo";description.mask="kombat_mask";
 description.filter=RetailRendererTextureFilter::nearest;description.address_u=RetailRendererTextureAddress::clamp;description.address_v=RetailRendererTextureAddress::mirror;
 auto texture=textures->create_texture(description,*raster,tf);check(texture&&!texture->empty(),"actual Texture creation");
 auto observation=textures->observe(*texture,tf);
 check(observation&&observation->name=="kombat_logo"&&observation->mask=="kombat_mask","Texture name/mask retained");
 check(observation->filter==RetailRendererTextureFilter::nearest&&observation->address_u==RetailRendererTextureAddress::clamp&&observation->address_v==RetailRendererTextureAddress::mirror,"explicit Texture sampler retained");
 check(observation->has_raster&&!observation->is_default&&observation->ref_count==1,"real Texture current Raster and first reference");
 // This preexisting API remains explicitly borrowed native global observation;
 // actual source lookup/read has separate Dictionary scope and one added ref.
 auto found=textures->find_texture("kombat_logo",tf);check(found&&found->same_identity(*texture),"borrowed native exact-name observation");
 found=textures->find_texture("KOMBAT_LOGO",tf);check(found&&found->same_identity(*texture),"borrowed native ASCII case-insensitive observation");
 check(!textures->find_texture("missing_tex",tf)&&tf.kind==RetailRendererTextureError::none,"missing borrowed observation is not an owner failure");
 check(textures->add_ref(*texture,tf)==2u,"one actual Texture reference added");
 check(textures->destroy_texture(*texture,tf),"release one Texture reference");
 observation=textures->observe(*texture,tf);check(observation&&observation->ref_count==1,"one Texture reference remains");
 bool wrong_thread=false;
 std::thread thread([&]{RetailRendererTextureFailure f;wrong_thread=!textures->observe(*texture,f)&&f.kind==RetailRendererTextureError::wrong_thread;});thread.join();
 check(wrong_thread,"foreign-thread actual Texture observation refused");
 check(textures->destroy_texture(*texture,tf),"last Texture ref destroys its actual current Raster");
 check(!textures->observe(*texture,tf)&&tf.kind==RetailRendererTextureError::retired_texture,"retired Texture handle refused");
 check(!rasters->observe(*raster,rf),"last Texture ref retired current Raster");
 // Actual1A9720 permits null Raster and initializes sampler1101. The former
 // empty-Raster rejection and dummy-Texture expectations were disproved.
 auto nullable=textures->create_texture({},NativeRetailRasterHandle{},tf);check(bool(nullable),"source Texture creation permits null Raster");
 observation=textures->observe(*nullable,tf);
 check(observation&&!observation->has_raster&&observation->ref_count==1&&observation->filter==RetailRendererTextureFilter::nearest&&
  observation->address_u==RetailRendererTextureAddress::wrap&&observation->address_v==RetailRendererTextureAddress::wrap,"source nullable Texture default sampler1101");
 check(textures->destroy_texture(*nullable,tf),"nullable Texture releases without fabricated Raster");
 check(!renderer_required::construct_core_plugin_0408(*fixture.core,cf)&&cf.kind==RetailRendererCoreError::reentrant,"duplicate source Texture context refuses replacing its live owner");
 check(!fixture.core->construct_registered(cf)&&cf.kind==RetailRendererCoreError::reentrant,"duplicate live Core construction refused");
 check(fixture.core->destroy_constructed(cf),"actual checked Texture/Raster teardown");
 check(fixture.core->module_0408_count(cf)==0u&&!fixture.core->textures(cf),"0408 actual owner/count cleared only after completed close");
 check(!textures->observe(*nullable,tf)&&tf.kind==RetailRendererTextureError::retired,"retained old service observer remains retired");
 std::printf("PASS: test_native_retail_renderer_textures checks=%zu source0408 component\n",checks);return 0;
}
