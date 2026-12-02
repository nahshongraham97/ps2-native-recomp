#include "mka/retail_specular_resources.hpp"
#include "mka/retail_native_indexed8.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_memory_owners.hpp"
#include "mka/retail_main.hpp"
#include "native_retail_startup.hpp"
#include "../runtime/src/native/retail_main_control.hpp"
#include "native_test_sha256.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <limits>
#include <new>
#include <stdexcept>
#include <thread>
#include <utility>
using namespace mka::retail;
namespace {
std::size_t checks{},allocation_cuts{};
thread_local int fail_after=-1;
void check(bool v,const char* name){++checks;if(!v){std::fprintf(stderr,"FAIL Specular: %s\n",name);std::exit(EXIT_FAILURE);}}
}
void* operator new(std::size_t n){
 if(fail_after==0){fail_after=-1;throw std::bad_alloc();}if(fail_after>0)--fail_after;
 if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();
}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
namespace {
constexpr std::array<const char*,3> reference_hashes{
 "d05809ad75b41001fded8d6d620fcbd33983b454ac3a892a52cd4cd4f9b8d4e3",
 "34733dc16024a488bf471654d9475e7f02bdd12b15f2a6d89286770a4f75fe5e",
 "56d7307e131f40c8d2b78e22d0491434f4555aba9a91e017a47eda79820b0590"};
// These hashes are from frozen original-AOT outputs before the native
// generator existed. This test supplies no original execution/EE hardware claim.
std::string digest(std::span<const std::byte> bytes){NativeTestSha256 h;h.add(bytes.data(),bytes.size());return h.finish();}
struct Fixture {
 NativeRetailStartupState startup;
 mka::input::ControllerInput input;
 NativeRetailMainState main;
 std::shared_ptr<NativeRetailRendererCore> core;
 std::shared_ptr<NativeRetailSpecularResources> owner;
 std::shared_ptr<NativeRetailRendererImages> images;
 std::shared_ptr<NativeRetailRendererRasters> rasters;
 std::shared_ptr<NativeRetailRendererTextures> textures;
 std::array<char,32> events{};std::size_t event_count{};
 unsigned raster_attempts{},raster_completed{};
 bool transfer_cleanup{};
 explicit Fixture(const std::filesystem::path& root):startup(open(root),{}),main(startup,input){
  StartupFailure f;RetailRendererAllocatorFailure af;RetailRendererCoreFailure cf;
  check(initialize_native_retail_game_session(startup,f)&&initialize_retail_memory_owners(startup,f),"Specular actual Session/memory birth");
  const auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);check(bool(allocator),"Specular actual Permanent allocator");
  core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,cf);check(bool(core),"Specular canonical same-Session Core");
  // Actual source callbacks in a bare component Core. No successful missing
  // production prefix, fake device, EngineOpen or EngineStart is supplied.
  check(bool(core->register_factory({0x406,544},{renderer_required::construct_core_plugin_0406,renderer_required::destroy_core_plugin_0406},cf)),"Specular real Image module registration");
  check(bool(core->register_factory({0x407,100},{renderer_required::construct_core_plugin_0407,nullptr,renderer_required::destroy_core_plugin_0407_checked},cf)),"Specular real Raster module registration");
  check(bool(core->register_factory({0x408,52},{renderer_required::construct_core_plugin_0408,nullptr,renderer_required::destroy_core_plugin_0408_checked},cf)),"Specular real Texture module registration");
  check(bool(core->register_factory({0xff,0},{renderer_required::construct_specular_plugin_00ff,nullptr,renderer_required::destroy_specular_plugin_00ff},cf)),"Specular actualFF checked callback registration");
 }
 ~Fixture(){
  if(core){RetailRendererCoreFailure f;
   try{if(!core->destroy_constructed(f))std::fprintf(stderr,"Specular fixture retained cleanup: %s\n",f.operation);}
   catch(...){std::fputs("Specular fixture unexpected teardown transfer\n",stderr);}
  }
 }
 static mka::content::NativeContentVolume open(const std::filesystem::path& root){
  mka::content::ContentVolumeFailure f;auto v=mka::content::NativeContentVolume::open(root,f);check(bool(v),"Specular read-only content volume");return std::move(*v);
 }
 std::size_t live(){RetailMemoryOwnerFailure f;auto s=startup.memory_owners->observe(RetailMemoryRole::permanent,f);check(bool(s),"Specular native heap observation");return s->heap.actual_live_allocations;}
 void start(){
  RetailRendererCoreFailure f;check(core->construct_registered(f),"actualFF constructs real Image and three Texture/Raster owners");
  owner=core->specular_resources(f);images=core->images(f);rasters=core->rasters(f);textures=core->textures(f);
  check(owner&&images&&rasters&&textures,"Specular actual published same-Core resource graph");
 }
 bool close(RetailRendererCoreFailure& f){
  if(!core->destroy_constructed(f))return false;
  // Retired service aliases are real native objects. Release the fixture's
  // own strong observations before comparing the pre-module heap baseline.
  images.reset();rasters.reset();textures.reset();return true;
 }
 void log(char event)noexcept{if(event_count<events.size())events[event_count++]=event;}
 void observe_image_cleanup(){
  auto extension=std::make_shared<RetailRendererImageExtension>();extension->id=0x7fff1001;
  extension->construct=[](NativeRetailRendererImages& images,NativeRetailImageHandle image,std::shared_ptr<NativeRetailImageExtensionState>&,RetailRendererImageFailure& f){
   const auto v=images.observe(image,f);return v&&v->description.depth==8&&v->description.width==128&&v->description.height==128;
  };
  extension->destroy=[this](NativeRetailRendererImages&,NativeRetailImageHandle,std::shared_ptr<NativeRetailImageExtensionState>&){log('I');};
  RetailRendererCoreFailure f;check(core->register_image_extension(std::move(extension),f),"Specular component image lifecycle observer registration");
 }
 void backend(){
  RetailRendererRasterBackendCallbacks callbacks;
  callbacks.destroy=[this](NativeRetailRendererRasters&,NativeRetailRasterHandle){
   ++raster_attempts;
   if(transfer_cleanup){transfer_cleanup=false;reenter_native_retail_main(main,77);}
   ++raster_completed;log('R');
  };
  RetailRendererRasterFailure f;check(rasters->set_backend_callbacks(std::move(callbacks),f),"Specular actual component Raster teardown observer");
 }
};
void check_resources(Fixture& x){
 RetailSpecularResourceFailure sf;auto state=x.owner->observe(sf);
 check(state&&state->engine_constructed&&!state->closing&&!state->cleanup_pending&&state->source_live_count==1&&state->image,
  "FF actual resource state after completed source constructor");
 RetailRendererImageFailure im;const auto image=x.images->observe(*state->image,im);
 check(image&&image->description.width==128&&image->description.height==128&&image->description.depth==8&&
  image->stride==std::optional<std::size_t>{128}&&image->pixel_bytes==16384&&image->palette_bytes==1024&&image->flags==0,
  "FF source Image8 borrowed pixels/palette preserve flags0 and stride128");
 for(std::size_t i=0;i<3;++i){
  check(!state->orphan_rasters[i],"FF completed Texture claims leave no orphan Raster");
  const auto texture=x.owner->texture(static_cast<RetailSpecularLookup>(i),sf);check(bool(texture),"FF real lookup Texture identity");
  RetailRendererTextureFailure tf;auto to=x.textures->observe(*texture,tf);auto raster=x.textures->raster(*texture,tf);
  check(to&&raster&&!raster->empty()&&to->ref_count==1&&to->filter==RetailRendererTextureFilter::linear&&
   to->address_u==RetailRendererTextureAddress::clamp&&to->address_v==RetailRendererTextureAddress::clamp,
   "FF source full sampler3302 and one actual Texture reference");
  RetailRendererRasterFailure rf;const auto ro=x.rasters->observe(*raster,rf);
  check(ro&&ro->description.width==128&&ro->description.height==128&&ro->description.depth==8&&ro->description.type==4&&
   ro->flags==0x2504&&ro->format==0x2500&&ro->stride==128&&ro->pixel_bytes==16384&&ro->palette_bytes==1024&&
   ro->native_indexed8_rgba&&!ro->has_gpu_backing,"FF actual indexed8 Raster staging preserves source profile without fake GPU");
  auto pixels=x.rasters->lock_pixels(*raster,rf);auto palette=x.rasters->lock_palette(*raster,rf);
  check(pixels&&palette,"FF actual Raster CPU data locks");
  const auto actual=digest(*pixels);check(actual==reference_hashes[i],"FF all16384 indices match independent frozen original-AOT output");
  for(unsigned index=0;index<256;++index)for(unsigned c=0;c<4;++c)
   check((*palette)[4*index+c]==std::byte(c==3?255:index),"FF palette exact nativeRGBA grayscale/alpha255");
  std::array<std::byte,128*128*4> rgba{};
  check(expand_native_indexed8_rgba(128,128,128,*pixels,*palette,rgba),"native indexed8 expansion admits exact backed profile");
  for(std::size_t p=0;p<16384;++p){
   for(unsigned c=0;c<3;++c)check(rgba[4*p+c]==(*pixels)[p],"native indexed8 RGB equals independent grayscale index");
   check(rgba[4*p+3]==std::byte{255},"native indexed8 RGBA preserves actual palette alpha255");
  }
  check(x.rasters->unlock_palette(*raster,rf)&&x.rasters->unlock_pixels(*raster,rf),"FF actual Raster data locks released");
 }
 std::array<std::byte,16384> final_image{};
 check(x.images->read_bytes(*state->image,false,0,final_image,im)&&digest(final_image)==reference_hashes[2],
  "FF shared Image retains source last(power40) pixel contents");
 check(!x.owner->texture(static_cast<RetailSpecularLookup>(99),sf)&&sf.kind==RetailSpecularResourceError::invalid_lookup,
  "FF cast-invalid lookup refuses before indexing");
 bool refused{};RetailSpecularResourceFailure foreign;
 std::thread thread([&]{refused=!x.owner->observe(foreign)&&foreign.kind==RetailSpecularResourceError::wrong_thread;});thread.join();
 check(refused,"FF foreign thread refuses actual owner observation");
}
void normal_and_aliases(const std::filesystem::path& root){
 Fixture x(root);const auto baseline=x.live();RetailRendererCoreFailure before_birth;
 check(!renderer_required::destroy_specular_plugin_00ff(*x.core,before_birth)&&before_birth.kind==RetailRendererCoreError::owner&&x.live()==baseline,
  "FF missing retained cleanup row refuses instead of successful null-owner teardown");
 x.start();check_resources(x);
 std::array<NativeRetailTextureHandle,3> aliases;std::array<NativeRetailRasterHandle,3> rasters;
 for(std::size_t i=0;i<3;++i){RetailSpecularResourceFailure f;aliases[i]=*x.owner->texture(static_cast<RetailSpecularLookup>(i),f);
  RetailRendererTextureFailure tf;rasters[i]=*x.textures->raster(aliases[i],tf);
  check(x.textures->add_ref(aliases[i],tf)==std::optional<std::size_t>{2},"FF external actual Texture alias retains one reference");}
 // Direct actualFF callback isolates that destructor from the later Core
 // Texture-module shutdown. It proves last-ref semantics, not EngineClose.
 RetailRendererCoreFailure cf;check(renderer_required::destroy_specular_plugin_00ff(*x.core,cf),"actualFF checked callback releases only its own references");
 RetailSpecularResourceFailure sf;const auto closed=x.owner->observe(sf);
 check(closed&&!closed->engine_constructed&&!closed->image&&!closed->source_live_count&&!closed->cleanup_pending,
  "FF actual close completes image-first and balances source count once");
 for(std::size_t i=0;i<3;++i){RetailRendererTextureFailure tf;RetailRendererRasterFailure rf;
  const auto t=x.textures->observe(aliases[i],tf);check(t&&t->ref_count==1&&x.rasters->observe(rasters[i],rf),"external Texture alias/current Raster survive FF reference release");
  check(x.textures->destroy_texture(aliases[i],tf)&&!x.rasters->observe(rasters[i],rf),"real last Texture reference frees actual current Raster");}
 check(x.close(cf)&&x.live()==baseline,"FF repeated close and real dependency teardown release native allocations");
 check(x.core->construct_registered(cf),"FF actual engine resource reopen");
 x.owner=x.core->specular_resources(cf);x.images=x.core->images(cf);x.rasters=x.core->rasters(cf);x.textures=x.core->textures(cf);
 check_resources(x);check(x.close(cf)&&x.live()==baseline,"FF reopened actual resource graph closes without leaks");
}
void pending_and_transfer(const std::filesystem::path& root){
 {
  Fixture x(root);x.observe_image_cleanup();const auto baseline=x.live();x.start();x.backend();
  RetailSpecularResourceFailure sf;auto texture=x.owner->texture(RetailSpecularLookup::power10,sf);
  RetailRendererTextureFailure tf;auto raster=x.textures->raster(*texture,tf);RetailRendererRasterFailure rf;
  auto lease=x.rasters->retain_native_residency(*raster,rf);check(bool(lease),"FF actual Raster borrow blocks last-ref cleanup");
  RetailRendererCoreFailure cf;check(!x.core->destroy_constructed(cf)&&cf.kind==RetailRendererCoreError::pending_cleanup&&cf.cleanup_plugin_id==0xff,
   "FF pending cleanup stops actual Core before Image/Raster/Texture dependencies retire");
  const auto state=x.owner->observe(sf);check(state&&state->cleanup_pending&&!state->source_live_count&&!state->image&&state->textures[0]&&state->textures[1]&&state->textures[2],
   "FF pending close retains exact Texture identities and once-only source decrement");
  check(x.event_count==1&&x.events[0]=='I'&&x.raster_attempts==0,"FF source image-first cleanup occurs before borrowed Raster refusal");
  check(x.textures->observe(*texture,tf)&&x.rasters->observe(*raster,rf),"FF pending dependency stores remain physically live");
  check(!x.core->construct_registered(cf)&&cf.kind==RetailRendererCoreError::pending_cleanup,"FF pending cleanup forbids reconstruction");
  lease->reset();check(x.close(cf),"FF explicit close retry drains retained suffix before dependency teardown");
  check(x.event_count==4&&x.events[0]=='I'&&x.events[1]=='R'&&x.events[2]=='R'&&x.events[3]=='R'&&x.raster_completed==3,
   "FF Image and three current Raster cleanup effects commit exactly once in source order");
  check(x.live()==baseline,"FF ordinary refusal/retry releases real native allocations");
 }
 {
  Fixture x(root);x.observe_image_cleanup();const auto baseline=x.live();x.start();x.backend();x.transfer_cleanup=true;
  bool transferred{};RetailRendererCoreFailure cf;
  try{(void)x.core->destroy_constructed(cf);}catch(const detail::NativeMainReentry& t){transferred=t.owner==&x.main&&t.value==77;}
  check(transferred,"actual Main transfer propagates through checked FF/Core teardown without noexcept swallow");
  RetailSpecularResourceFailure sf;auto state=x.owner->observe(sf);
  check(state&&state->cleanup_pending&&!state->source_live_count&&!state->image&&state->textures[0]&&x.raster_attempts==1&&x.raster_completed==0,
   "FF transferred cleanup retains exact pending Texture and already-completed Image effect");
  check(x.close(cf)&&x.raster_attempts==4&&x.raster_completed==3&&x.live()==baseline,
   "FF post-transfer retry commits remaining real cleanup once and balances dependencies");
 }
}
void allocations(const std::filesystem::path& root){
 bool success{};
 for(int cut=0;cut<192;++cut){
  Fixture x(root);const auto before=x.live();RetailRendererCoreFailure f;
  fail_after=cut;const bool built=x.core->construct_registered(f);fail_after=-1;
  if(built){success=true;check(x.close(f)&&x.live()==before,"FF successful allocation prefix owns/releases complete real resources");break;}
  ++allocation_cuts;check(f.kind!=RetailRendererCoreError::none&&f.operation&&*f.operation,"FF allocation refusal is named");
  check(x.close(f)&&x.live()==before,"FF failed allocation prefix rolls back exact real child identities");
 }
 check(success&&allocation_cuts>3,"FF all observed allocation prefixes reach real success without arbitrary zero-failure claim");
}
struct ImageBirthState final:NativeRetailImageExtensionState {};
struct RasterBirthState final:NativeRetailRasterExtensionState {};
void transferred_births(const std::filesystem::path& root){
 {
  Fixture x(root);const auto baseline=x.live();bool destroyed{};
  auto extension=std::make_shared<RetailRendererImageExtension>();extension->id=0x7fff1002;
  extension->construct=[&](NativeRetailRendererImages&,NativeRetailImageHandle,
   std::shared_ptr<NativeRetailImageExtensionState>& state,RetailRendererImageFailure&)->bool{
   state=std::make_shared<ImageBirthState>();RetailRendererCoreFailure f;x.owner=x.core->specular_resources(f);
   reenter_native_retail_main(x.main,81);
  };
  extension->destroy=[&](NativeRetailRendererImages&,NativeRetailImageHandle,std::shared_ptr<NativeRetailImageExtensionState>& state){
   destroyed=bool(std::dynamic_pointer_cast<ImageBirthState>(state));state.reset();
  };
  RetailRendererCoreFailure f;check(x.core->register_image_extension(extension,f),"FF interrupted Image birth actual observer registration");
  bool transfer{};try{(void)x.core->construct_registered(f);}catch(const detail::NativeMainReentry& t){transfer=t.owner==&x.main&&t.value==81;}
  check(transfer&&x.owner,"FF Image constructor transfers actual Main with retained metadata owner");
  RetailSpecularResourceFailure sf;const auto state=x.owner->observe(sf);
  check(state&&state->cleanup_pending&&state->source_live_count==1&&state->image&&!state->textures[0]&&!state->orphan_rasters[0],
   "FF staged Image identity survives interrupted birth before Texture effects");
  check(x.close(f)&&destroyed&&x.live()==baseline,"FF interrupted Image birth drains exact partial extension and allocation journal");
 }
 {
  Fixture x(root);const auto baseline=x.live();bool destroyed{};
  auto extension=std::make_shared<RetailRendererRasterExtension>();extension->id=0x7fff1003;
  extension->construct=[&](NativeRetailRendererRasters&,NativeRetailRasterHandle,
   std::shared_ptr<NativeRetailRasterExtensionState>& state,RetailRendererRasterFailure&)->bool{
   state=std::make_shared<RasterBirthState>();RetailRendererCoreFailure f;x.owner=x.core->specular_resources(f);
   reenter_native_retail_main(x.main,82);
  };
  extension->destroy=[&](NativeRetailRendererRasters&,NativeRetailRasterHandle,std::shared_ptr<NativeRetailRasterExtensionState>& state){
   destroyed=bool(std::dynamic_pointer_cast<RasterBirthState>(state));state.reset();
  };
  RetailRendererCoreFailure f;check(x.core->register_raster_extension(extension,f),"FF interrupted Raster birth actual observer registration");
  bool transfer{};try{(void)x.core->construct_registered(f);}catch(const detail::NativeMainReentry& t){transfer=t.owner==&x.main&&t.value==82;}
  check(transfer&&x.owner,"FF Raster constructor transfers actual Main with retained metadata owner");
  RetailSpecularResourceFailure sf;const auto state=x.owner->observe(sf);
  check(state&&state->cleanup_pending&&state->source_live_count==1&&state->image&&!state->textures[0]&&state->orphan_rasters[0],
   "FF staged Raster identity survives interrupted birth before Texture claim");
  check(x.close(f)&&destroyed&&x.live()==baseline,"FF interrupted Raster birth drains exact partial extension and orphan journal");
 }
}
void invalid_expansion(){
 std::array<std::byte,4> indices{};std::array<std::byte,1024> palette{};std::array<std::byte,16> out;
 out.fill(std::byte{0x5a});const auto before=out;
 check(!expand_native_indexed8_rgba(0,2,2,indices,palette,out)&&out==before,"indexed8 zero extent refuses before writes");
 check(!expand_native_indexed8_rgba(2,2,1,indices,palette,out)&&out==before,"indexed8 short stride refuses before writes");
 check(!expand_native_indexed8_rgba(2,2,2,indices,std::span<const std::byte>(palette).first(1023),out)&&out==before,"indexed8 truncated palette refuses before writes");
 check(!expand_native_indexed8_rgba(std::numeric_limits<std::size_t>::max(),2,2,indices,palette,out)&&out==before,"indexed8 host extent overflow refuses before writes");
 std::array<std::byte,1040> alias{};const auto alias_before=alias;
 check(!expand_native_indexed8_rgba(2,2,2,std::span<const std::byte>(alias).first(4),std::span<const std::byte>(alias).subspan(16,1024),
  std::span<std::byte>(alias).first(16))&&alias==alias_before,"indexed8 aliased destination refuses before writes");
}
}
#include "mka/retail_renderer_geometry.hpp"
#include "mka/retail_renderer_materials.hpp"
#include "mka/retail_renderer_texture_dictionaries.hpp"
namespace mka::retail::renderer_required {
bool construct_world_plugin_0501(NativeRetailRendererCore&, RetailRendererCoreFailure&);
void destroy_world_plugin_0501(NativeRetailRendererCore&) noexcept;
bool construct_world_plugin_0503(NativeRetailRendererCore&, RetailRendererCoreFailure&);
void destroy_world_plugin_0503(NativeRetailRendererCore&) noexcept;
}
namespace {
void append_u32_le(std::vector<std::byte>& out, std::uint32_t v) {
    for (unsigned i = 0; i < 4; ++i)
        out.push_back(static_cast<std::byte>((v >> (8 * i)) & 0xffu));
}
std::vector<std::byte> rw_chunk(std::uint32_t type, const std::vector<std::byte>& payload) {
    std::vector<std::byte> out;
    out.reserve(12 + payload.size());
    append_u32_le(out, type);
    append_u32_le(out, static_cast<std::uint32_t>(payload.size()));
    append_u32_le(out, 0x1803ffffu);
    out.insert(out.end(), payload.begin(), payload.end());
    return out;
}
std::vector<std::byte> rw_string_chunk(std::string_view text) {
    std::vector<std::byte> p;
    for (char ch : text) p.push_back(static_cast<std::byte>(ch));
    p.push_back(std::byte{0});
    while (p.size() % 4u != 0u) p.push_back(std::byte{0});
    return rw_chunk(2u, p);
}
std::vector<std::byte> make_specular_tex_chunk_stream(std::uint32_t has_tex, std::string_view name) {
    std::vector<std::byte> stream;
    append_u32_le(stream, has_tex);
    if (has_tex == 0u) return stream;
    std::vector<std::byte> st;
    append_u32_le(st, 0x3302u);
    auto body = rw_chunk(1u, st);
    auto n = rw_string_chunk(name);
    auto m = rw_string_chunk("");
    auto ext = rw_chunk(3u, {});
    body.insert(body.end(), n.begin(), n.end());
    body.insert(body.end(), m.begin(), m.end());
    body.insert(body.end(), ext.begin(), ext.end());
    auto tex_chunk = rw_chunk(6u, body);
    stream.insert(stream.end(), tex_chunk.begin(), tex_chunk.end());
    return stream;
}
void plugin_extensions_01ff(const std::filesystem::path& root) {
    using namespace mka::retail;
    // 1. Absent 0x00FF registration: Geometry and Material births succeed cleanly
    //    without 0x01FF state, and specular getters refuse cleanly.
    {
        NativeRetailStartupState st([&]{
            mka::content::ContentVolumeFailure vf;
            auto v = mka::content::NativeContentVolume::open(root, vf);
            check(bool(v), "01FF absent volume open");
            return std::move(*v);
        }(), {});
        StartupFailure sf;
        check(initialize_native_retail_game_session(st, sf) && initialize_retail_memory_owners(st, sf),
              "01FF absent session/memory");
        RetailRendererAllocatorFailure af;
        auto alloc = NativeRetailRendererAllocatorService::create(*st.memory_owners, af);
        check(bool(alloc), "01FF absent allocator");
        RetailRendererCoreFailure cf;
        auto core = NativeRetailRendererCore::for_session(st.game_session, alloc, st.content, cf);
        check(bool(core), "01FF absent core");
        check(core->specular_geometry_registered(cf) == std::optional<bool>{false} &&
              core->specular_material_registered(cf) == std::optional<bool>{false},
              "01FF initially unregistered on fresh Core");
        check(bool(core->register_factory({0x501, 0}, {renderer_required::construct_world_plugin_0501, renderer_required::destroy_world_plugin_0501}, cf)) &&
              bool(core->register_factory({0x503, 0}, {renderer_required::construct_world_plugin_0503, renderer_required::destroy_world_plugin_0503}, cf)),
              "01FF absent registers 0501/0503");
        check(core->construct_registered(cf), "01FF absent constructs 0501/0503");
        auto geom = core->geometry(cf);
        auto mats = core->materials(cf);
        check(bool(geom) && bool(mats), "01FF absent stores active");
        RetailRendererGeometryFailure gf;
        auto g1 = geom->create_geometry(gf);
        auto g2 = geom->create_geometry(gf);
        check(bool(g1) && bool(g2), "01FF absent geometry births");
        check(!geom->specular_state(*g1, gf) && gf.kind == RetailRendererGeometryError::specular,
              "01FF absent refuses geometry specular_state");
        check(geom->copy_specular(*g2, *g1, gf), "01FF absent geometry copy_specular is safe no-op");
        RetailRendererMaterialFailure mf;
        auto m1 = mats->create_material(mf);
        auto m2 = mats->create_material(mf);
        check(bool(m1) && bool(m2), "01FF absent material births");
        check(!mats->specular_state(*m1, mf) && mf.kind == RetailRendererMaterialError::specular,
              "01FF absent refuses material specular_state");
        check(mats->copy_specular(*m2, *m1, mf), "01FF absent material copy_specular is safe no-op");
        check(core->destroy_constructed(cf), "01FF absent teardown");
    }
    // 2. Active 0x00FF Specular registration: verifies 2DFA80/2DFAB0/2DFB00 (Geometry 0x01FF)
    //    and 2DFB70/2DFC10/2DFC20/2DFC80/2DFD20 (Material 0x01FF) including TextureRead & size.
    {
        Fixture x(root);
        RetailRendererCoreFailure cf;
        check(bool(x.core->register_factory({0x501, 0}, {renderer_required::construct_world_plugin_0501, renderer_required::destroy_world_plugin_0501}, cf)) &&
              bool(x.core->register_factory({0x503, 0}, {renderer_required::construct_world_plugin_0503, renderer_required::destroy_world_plugin_0503}, cf)),
              "01FF active registers 0501/0503");
        check(x.core->initialize_specular_plugins(cf), "01FF register 2DFD70 before construct");
        check(x.core->specular_geometry_registered(cf) == std::optional<bool>{true} &&
              x.core->specular_material_registered(cf) == std::optional<bool>{true},
              "01FF geometry/material flags active after 2DFD70");
        x.start();
        auto geom = x.core->geometry(cf);
        auto mats = x.core->materials(cf);
        auto dicts = x.core->texture_dictionaries(cf);
        check(bool(geom) && bool(mats) && bool(dicts), "01FF active modules available");

        // Geometry 0x01FF lifecycle & shallow copy
        RetailRendererGeometryFailure gf;
        auto g1 = geom->create_geometry(gf);
        auto g2 = geom->create_geometry(gf);
        check(bool(g1) && bool(g2), "01FF active geometry births");
        auto gs1 = geom->specular_state(*g1, gf);
        check(gs1 && !gs1->precomputed_buffer && gs1->material_index == -1,
              "01FF 2DFA80 initializes Geometry buffer null and material_index -1");
        check(geom->set_specular_material_index(*g1, 3, gf), "01FF set material_index");
        check(geom->copy_specular(*g2, *g1, gf), "01FF 2DFB00 copies Geometry specular");
        auto gs2 = geom->specular_state(*g2, gf);
        check(gs2 && gs2->material_index == 3, "01FF Geometry copy preserves material_index");
        check(geom->destroy_geometry(*g1, gf) && geom->destroy_geometry(*g2, gf),
              "01FF 2DFAB0 destroys Geometry cleanly");

        // Material 0x01FF defaults, stream size, stream read, copy, and literal no-op destroy
        RetailRendererMaterialFailure mf;
        auto m1 = mats->create_material(mf);
        auto m2 = mats->create_material(mf);
        check(bool(m1) && bool(m2), "01FF active material births");
        auto ms1 = mats->specular_state(*m1, mf);
        check(ms1 && ms1->texture.empty() && ms1->saved_texture.empty() && ms1->light.empty() &&
              ms1->camera_frame.empty() && !ms1->saved_surface && ms1->auxiliary_state == 0 &&
              ms1->gloss_bits == 0 && ms1->tint == RetailRendererRgbaColor{255, 255, 255, 255} &&
              ms1->auxiliary_word == 0 && ms1->flags == 0,
              "01FF 2DFB70 initializes Material specular defaults");
        auto sz0 = mats->specular_stream_size(*m1, mf);
        check(sz0 == std::optional<std::uint32_t>{4u},
              "01FF 2DFD20 untextured Material specular stream size is 4");

        // Zero has_texture stream leaves fields intact and advances cursor by 4
        {
            auto zstream = make_specular_tex_chunk_stream(0u, "");
            std::size_t zcur = 0;
            check(mats->read_specular_stream(*m1, zstream, zcur, mf) && zcur == 4u,
                  "01FF 2DFC80 zero-flag stream succeeds and advances cursor");
        }

        // Real named texture registered into default dictionary -> stream read & size!
        RetailRendererTextureFailure tf;
        RetailRendererTextureDictionaryFailure df;
        auto dict = dicts->default_dictionary();
        check(!dict.empty(), "01FF 0408 default dictionary active");
        RetailRendererTextureDescription tdesc{
            "spec_norm", "", RetailRendererTextureFilter::linear,
            RetailRendererTextureAddress::clamp, RetailRendererTextureAddress::clamp};
        auto spec_tex = x.textures->create_texture(tdesc, NativeRetailRasterHandle{}, tf);
        check(bool(spec_tex) && dicts->add_texture(dict, *spec_tex, df),
              "01FF seed named texture in default dictionary");
        auto expected_payload = x.textures->stream_payload_size(*spec_tex, tf);
        check(bool(expected_payload), "01FF texture stream_payload_size available");

        auto tstream = make_specular_tex_chunk_stream(1u, "spec_norm");
        std::size_t tcur = 0;
        check(mats->read_specular_stream(*m1, tstream, tcur, mf) && tcur == tstream.size(),
              "01FF 2DFC80 reads embedded rwID_TEXTURE into specular.texture");
        auto ms1_loaded = mats->specular_state(*m1, mf);
        check(ms1_loaded && ms1_loaded->texture.same_identity(*spec_tex),
              "01FF 2DFC80 bound resolved texture identity");
        auto sz1 = mats->specular_stream_size(*m1, mf);
        check(sz1 == std::optional<std::uint32_t>{16u + *expected_payload},
              "01FF 2DFD20 textured stream size equals 4 + 12 + texture payload");

        // Malformed streams refuse closed
        {
            std::array<std::byte, 2> short_stream{};
            std::size_t scur = 0;
            check(!mats->read_specular_stream(*m1, short_stream, scur, mf) &&
                  mf.kind == RetailRendererMaterialError::malformed_stream,
                  "01FF short stream rejected");
            auto bad_type = make_specular_tex_chunk_stream(1u, "spec_norm");
            bad_type[4] = std::byte{99};
            std::size_t bcur = 0;
            check(!mats->read_specular_stream(*m1, bad_type, bcur, mf) &&
                  mf.kind == RetailRendererMaterialError::malformed_stream,
                  "01FF non-rwID_TEXTURE chunk rejected");
        }

        // Copy callback 2DFC20 copies only specified 6 fields and preserves saved/aux fields
        NativeRetailSpecularMaterialValues dst_seed;
        initialize_specular_material_2dfb70(dst_seed);
        dst_seed.saved_surface = RetailRendererSurfaceProperties{0.2f, 0.4f, 0.6f};
        dst_seed.auxiliary_state = 0x11223344u;
        dst_seed.auxiliary_word = 0x55667788u;
        check(mats->set_specular_state(*m2, dst_seed, mf), "01FF seed m2 preserved fields");

        auto src_seed = *ms1_loaded;
        src_seed.gloss_bits = 0x42200000u;
        src_seed.tint = {10, 20, 30, 40};
        src_seed.flags = 7u;
        check(mats->set_specular_state(*m1, src_seed, mf), "01FF seed m1 source fields");
        check(mats->copy_specular(*m2, *m1, mf), "01FF 2DFC20 copies Material specular");
        auto m2_after = mats->specular_state(*m2, mf);
        check(m2_after && m2_after->texture.same_identity(*spec_tex) &&
              m2_after->gloss_bits == 0x42200000u &&
              m2_after->tint == RetailRendererRgbaColor{10, 20, 30, 40} &&
              m2_after->flags == 7u &&
              m2_after->saved_surface == RetailRendererSurfaceProperties{0.2f, 0.4f, 0.6f} &&
              m2_after->auxiliary_state == 0x11223344u &&
              m2_after->auxiliary_word == 0x55667788u,
              "01FF 2DFC20 preserves untouched saved_surface/aux fields");

        // 2DFC10 destroy_material must not decrement spec_tex refcount!
        auto obs_before = x.textures->observe(*spec_tex, tf);
        check(mats->destroy_material(*m1, mf) && mats->destroy_material(*m2, mf),
              "01FF 2DFC10 destroys materials cleanly");
        auto obs_after = x.textures->observe(*spec_tex, tf);
        check(obs_before && obs_after && obs_after->ref_count == obs_before->ref_count,
              "01FF 2DFC10 literal no-op preserves texture refcount");

        check(x.textures->destroy_texture(*spec_tex, tf), "01FF destroy seeded texture");
        check(x.close(cf), "01FF active Core checked teardown");
    }
}
}
int main(int argc,char** argv)try{
 if(argc!=2){std::fprintf(stderr,"usage: test_native_retail_specular_resources native_content_volume\n");return 2;}
 std::puts("NATIVE_SPECULAR_RESOURCES_READY");std::fflush(stdout);
 invalid_expansion();normal_and_aliases(argv[1]);pending_and_transfer(argv[1]);transferred_births(argv[1]);allocations(argv[1]);plugin_extensions_01ff(argv[1]);
 std::printf("PASS_NATIVE_SPECULAR_RESOURCES checks=%zu allocation_prefixes=%zu; actual FF Image8/Texture owners, 0x01FF Geometry/Material plugins and native CPU indexed bridge; sourceWorld/EngineOpen/GPU not claimed\n",checks,allocation_cuts);
 return 0;
}catch(const std::exception& e){fail_after=-1;std::fprintf(stderr,"EXCEPTION: %s\n",e.what());return 1;}
