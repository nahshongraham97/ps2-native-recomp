#include "mka/retail_renderer_textures.hpp"
#include "mka/retail_renderer_texture_dictionaries.hpp"
#include "mka/retail_renderer_images.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_memory_owners.hpp"
#include "mka/retail_main.hpp"
#include "native_retail_startup.hpp"
#include "../runtime/src/native/retail_main_control.hpp"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <thread>
#include <vector>
using namespace mka::retail;
namespace {
std::size_t checks{},birth_cuts{};
thread_local int fail_after=-1;
void check(bool value,const char* message){++checks;if(!value){std::fprintf(stderr,"FAIL TextureContext: %s\n",message);std::exit(1);}}
}
void* operator new(std::size_t n){if(fail_after==0){fail_after=-1;throw std::bad_alloc();}if(fail_after>0)--fail_after;if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
namespace {
struct Fixture {
 NativeRetailStartupState startup;mka::input::ControllerInput input;NativeRetailMainState main;
 std::shared_ptr<NativeRetailRendererCore> core;
 std::shared_ptr<NativeRetailRendererTextures> textures;
 std::shared_ptr<NativeRetailRendererTextureDictionaries> dictionaries;
 std::shared_ptr<NativeRetailRendererRasters> rasters;
 unsigned raster_calls{},completed_calls{};bool transfer{};
 bool attempt_move{},move_refused{};
 NativeRetailTextureHandle moving_texture;
 NativeRetailTextureDictionaryHandle move_destination;
 RetailRendererCoreFailure start_failure;
 explicit Fixture(const std::filesystem::path& root):startup(open(root),{}),main(startup,input){
  StartupFailure f;RetailRendererAllocatorFailure af;RetailRendererCoreFailure cf;
  check(initialize_native_retail_game_session(startup,f)&&initialize_retail_memory_owners(startup,f),"actual Session/memory birth");
  auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);check(bool(allocator),"actual native Permanent");
  core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,cf);check(bool(core),"actual canonical Core");
  check(bool(core->register_factory({0x406,544},{renderer_required::construct_core_plugin_0406,renderer_required::destroy_core_plugin_0406},cf)),"real Image callback");
  check(bool(core->register_factory({0x407,100},{renderer_required::construct_core_plugin_0407,nullptr,renderer_required::destroy_core_plugin_0407_checked},cf)),"real Raster callback");
  check(bool(core->register_factory({0x408,52},{renderer_required::construct_core_plugin_0408,nullptr,renderer_required::destroy_core_plugin_0408_checked},cf)),"real checked Texture callback");
 }
 ~Fixture(){if(core){RetailRendererCoreFailure f;try{check(core->destroy_constructed(f),"fixture real checked teardown");}catch(...){std::fputs("unexpected TextureContext teardown transfer\n",stderr);std::abort();}}}
 static mka::content::NativeContentVolume open(const std::filesystem::path& root){mka::content::ContentVolumeFailure f;auto v=mka::content::NativeContentVolume::open(root,f);check(bool(v),"read-only native content");return std::move(*v);}
 bool start(){RetailRendererCoreFailure cf;if(!core->construct_registered(cf)){start_failure=cf;return false;}
  textures=core->textures(cf);rasters=core->rasters(cf);RetailRendererTextureFailure f;
  dictionaries=textures?textures->dictionaries(f):nullptr;return textures&&rasters&&dictionaries;
 }
 NativeRetailTextureHandle texture(const char* name,NativeRetailRasterHandle raster={}){
  RetailRendererTextureFailure f;RetailRendererTextureDescription d;d.name=name;
  auto h=textures->create_texture(std::move(d),raster,f);check(bool(h),"real nullable-Raster Texture creation");return *h;
 }
 NativeRetailRasterHandle raster(){RetailRendererRasterFailure f;auto h=rasters->create_raster({4,4,32,4,4,0x500},f);check(bool(h),"real Raster creation");return *h;}
 void add(NativeRetailTextureDictionaryHandle d,NativeRetailTextureHandle t){RetailRendererTextureDictionaryFailure f;check(dictionaries->add_texture(d,t,f),"real no-ref dictionary membership");}
 std::size_t refs(NativeRetailTextureHandle t){RetailRendererTextureFailure f;auto o=textures->observe(t,f);check(bool(o),"live Texture reference observation");return o->ref_count;}
 void backend(){RetailRendererRasterBackendCallbacks cb;
  cb.destroy=[this](NativeRetailRendererRasters&,NativeRetailRasterHandle){++raster_calls;
   if(attempt_move){attempt_move=false;RetailRendererTextureDictionaryFailure f;
    move_refused=!dictionaries->add_texture(move_destination,moving_texture,f)&&f.kind==RetailRendererTextureDictionaryError::closing;
   }
   if(transfer){transfer=false;reenter_native_retail_main(main,91);}++completed_calls;};
  RetailRendererRasterFailure f;check(rasters->set_backend_callbacks(std::move(cb),f),"actual Raster cleanup observer");
 }
};
void word(std::vector<std::byte>& b,std::uint32_t w){for(unsigned i=0;i<4;++i)b.push_back(std::byte((w>>(i*8))&255u));}
void chunk(std::vector<std::byte>& b,std::uint32_t kind,std::span<const std::byte> payload,std::uint32_t version=0x360){word(b,kind);word(b,static_cast<std::uint32_t>(payload.size()));word(b,version);b.insert(b.end(),payload.begin(),payload.end());}
std::vector<std::byte> text(const char* s){std::vector<std::byte> v;do{v.push_back(std::byte(static_cast<unsigned char>(*s)));}while(*s++);return v;}
std::vector<std::byte> payload(const char* name,std::uint32_t sampler=0x13306){
 std::vector<std::byte> out,s;word(s,sampler);chunk(out,1,s);
 const auto n=text(name),m=text("");chunk(out,2,n);chunk(out,2,m);chunk(out,3,{});return out;
}
void membership(const std::filesystem::path& root){
 Fixture x(root);check(x.start(),"0408 source context constructs");
 check(x.textures->active_count()==0&&x.textures->default_texture().empty(),"source0408 creates no dummy Texture");
 auto def=x.dictionaries->default_dictionary();check(!def.empty()&&x.dictionaries->current_dictionary().same_identity(def),"source default/current dictionary identity");
 RetailRendererTextureFailure tf;RetailRendererTextureDictionaryFailure df;
 auto a=x.dictionaries->create_dictionary({"A"},df),b=x.dictionaries->create_dictionary({"B"},df);check(a&&b,"actual additional dictionaries");
 auto first=x.texture("MiXeD"),second=x.texture("mixed"),hidden=x.texture("other");
 x.add(*a,first);x.add(*b,second);
 check(x.refs(first)==1&&x.refs(second)==1,"membership owns no extra Texture reference");
 check(x.dictionaries->set_current_dictionary(*a,df),"select actual dictionary A");
 auto hit=x.textures->resolve_texture("MIXED","ignored",tf);check(hit&&hit->same_identity(first)&&x.refs(first)==2,"source current-only ASCII lookup adds exactly one ref");
 check(!x.textures->resolve_texture("other","",tf)&&tf.kind==RetailRendererTextureError::not_found,"default literal-null read cannot use unattached global Texture");
 check(x.textures->destroy_texture(first,tf),"release actual lookup ref");
 check(x.dictionaries->set_current_dictionary({},df),"source null current context");
 hit=x.textures->resolve_texture("MIXED","different mask",tf);check(hit&&hit->same_identity(second),"null current searches newest dictionary first");check(x.textures->destroy_texture(second,tf),"release all-dictionary lookup ref");
 x.add(*b,first);check(x.refs(first)==1,"moving membership preserves reference count");
 auto prior=x.dictionaries->find_texture(*a,"mixed",df);check(!prior&&df.kind==RetailRendererTextureDictionaryError::none,"move unlinks old dictionary");
 auto latest=x.dictionaries->find_texture(*b,"mixed",df);check(latest&&latest->same_identity(first),"same-dictionary duplicate names retain head insertion order");
 check(x.dictionaries->remove_texture(first,df)&&x.refs(first)==1,"remove membership owns no release");
 check(!x.dictionaries->dictionary_of(first,df)&&df.kind==RetailRendererTextureDictionaryError::none,"removed Texture has no dictionary");
 x.add(def,first);check(x.dictionaries->set_current_dictionary(def,df),"restore actual default context");
 check(x.textures->stream_payload_size(first,tf)==64u,"source TextureStreamSize padded names plus52");
 check(x.dictionaries->destroy_dictionary(*a,df)&&x.dictionaries->destroy_dictionary(*b,df),"destroy actual dictionaries releases each child once");
 check(!x.textures->observe(second,tf)&&tf.kind==RetailRendererTextureError::retired_texture,"dictionary child lastref actually retires Texture");
 check(x.textures->destroy_texture(hidden,tf),"release unattached Texture");
 bool refused=false;std::thread t([&]{RetailRendererTextureFailure f;refused=!x.textures->resolve_texture("mixed","",f)&&f.kind==RetailRendererTextureError::wrong_thread;});t.join();check(refused&&x.refs(first)==1,"foreign thread source lookup is effect free");
}
void streams(const std::filesystem::path& root){
 Fixture x(root);check(x.start(),"TextureRead context constructs");auto t=x.texture("cached");x.add(x.dictionaries->default_dictionary(),t);
 RetailRendererTextureFailure f;check(x.textures->set_mipmap_requests({0x87654321u,0xfedcba98u},f),"raw mipmap preference words");
 const auto bytes=payload("CACHED");std::size_t at=0;auto hit=x.textures->read_texture_stream(bytes,at,f);
 check(hit&&hit->same_identity(t)&&at==bytes.size()&&x.refs(t)==2,"source Texture payload cached read consumes exact chunks and adds one ref");
 auto state=x.textures->observe(t,f);check(state&&state->filter==RetailRendererTextureFilter::nearest&&state->address_u==RetailRendererTextureAddress::wrap&&state->address_v==RetailRendererTextureAddress::wrap,"cached TextureRead preserves existing sampler1101");
 auto requests=x.textures->mipmap_requests(f);check(requests&&requests->use==0x87654321u&&requests->generate==0xfedcba98u,"TextureRead restores full raw preference words");
 check(x.textures->destroy_texture(t,f),"release cached TextureRead ref");
 auto missing=payload("missing");at=0;check(!x.textures->read_texture_stream(missing,at,f)&&f.kind==RetailRendererTextureError::not_found&&at==missing.size(),"literal-null default read consumes skipped extension on miss");
 auto malformed=bytes;malformed.pop_back();at=0;check(!x.textures->read_texture_stream(malformed,at,f)&&f.kind==RetailRendererTextureError::malformed_stream&&x.refs(t)==2,"extension failure preserves source-acquired Texture ref");check(x.textures->destroy_texture(t,f),"release known failed-read acquired ref");
 auto version=bytes;version[8]=std::byte{0x39};at=0;check(!x.textures->read_texture_stream(version,at,f)&&f.kind==RetailRendererTextureError::unsupported_stream&&x.refs(t)==1,"unsupported struct version refuses before lookup");
 std::vector<std::byte> wide,s;word(s,0x1101);chunk(wide,1,s);
 std::vector<std::byte> name;for(auto c:std::string("cached")){name.push_back(std::byte(static_cast<unsigned char>(c)));name.push_back(std::byte{0x12});}name.push_back(std::byte{});name.push_back(std::byte{0xff});name.push_back(std::byte{0x88});
 chunk(wide,0x13,name);chunk(wide,2,text(""));chunk(wide,3,{});at=0;
 hit=x.textures->read_texture_stream(wide,at,f);check(hit&&hit->same_identity(t)&&at==wide.size(),"source wide names use low8 and consume odd trailing byte");check(x.textures->destroy_texture(t,f),"release low8 wide lookup ref");
}
void close_order(const std::filesystem::path& root){
 Fixture x(root);check(x.start(),"close context constructs");x.backend();
 auto r=x.raster(),alias_r=x.raster(),outside_r=x.raster();auto member=x.texture("member",r),alias=x.texture("alias",alias_r),outside=x.texture("outside",outside_r);
 x.add(x.dictionaries->default_dictionary(),alias);x.add(x.dictionaries->default_dictionary(),member);
 RetailRendererTextureFailure f;check(x.textures->add_ref(alias,f)==2u,"source-valid external Texture alias");
 RetailRendererTextureDictionaryFailure df;
 auto destination=x.dictionaries->create_dictionary({"cleanup destination"},df);check(bool(destination),"actual independent cleanup destination");
 x.moving_texture=alias;x.move_destination=*destination;x.attempt_move=true;
 x.transfer=true;bool transferred=false;try{(void)x.textures->close_source_context(f);}catch(const detail::NativeMainReentry& e){transferred=e.owner==&x.main&&e.value==91;}
 check(x.move_refused,"cleanup callback cannot move another member out of closing source dictionary");
 check(transferred&&x.raster_calls==1&&x.completed_calls==0&&x.textures->source_context_count()==1,"checked close retains actual default member and count across Main transfer");
 check(x.textures->close_source_context(f)&&x.raster_calls==2&&x.completed_calls==1&&x.textures->source_context_count()==0,"retry performs one completed lastref cleanup then arena revocation");
 RetailRendererRasterFailure rf;check(!x.rasters->observe(r,rf),"default member lastref destroys its actual Raster");
 check(x.rasters->observe(alias_r,rf)&&x.rasters->observe(outside_r,rf),"arena revocation does not invent extra alias/unattached Raster destroy calls");
 check(!x.textures->observe(alias,f)&&!x.textures->observe(outside,f),"arena lifetime revokes remaining Texture aliases");
 check(x.textures->close_source_context(f)&&x.completed_calls==1,"completed context close does not repeat release");
}
void residency_module_retry(const std::filesystem::path& root){
 Fixture x(root);check(x.start(),"residency close context constructs");x.backend();
 const auto alias_r=x.raster(),outside_r=x.raster();
 const auto alias=x.texture("aliased",alias_r),outside=x.texture("unattached",outside_r);
 x.add(x.dictionaries->default_dictionary(),alias);
 RetailRendererTextureFailure tf;check(x.textures->add_ref(alias,tf)==2u,"source-valid logical alias before module close");
 RetailRendererRasterFailure rf;
 auto alias_lease=x.rasters->retain_native_residency(alias_r,rf);
 auto outside_lease=x.rasters->retain_native_residency(outside_r,rf);
 check(alias_lease&&outside_lease,"actual independent Raster residency owners");
 check(!x.rasters->module_retirement_allowed(rf)&&rf.kind==RetailRendererRasterError::resident_resource,
  "no-effect actual Raster module preflight detects residency");
 RetailRendererCoreFailure cf;
 check(!x.core->destroy_constructed(cf)&&cf.kind==RetailRendererCoreError::pending_cleanup&&cf.cleanup_plugin_id==0x407,
  "actual0407 checked row retains pending module after source0408 completed");
 check(x.textures->source_context_count()==0&&!x.textures->observe(alias,tf)&&!x.textures->observe(outside,tf),
  "0408 arena revocation completes despite alias and unattached Raster leases");
 check(x.raster_calls==0&&x.completed_calls==0,"logical aliases and unattached Textures cause no invented Raster destroy callbacks");
 check(x.rasters->observe(alias_r,rf)&&x.rasters->observe(outside_r,rf)&&alias_lease->same_raster(alias_r)&&outside_lease->same_raster(outside_r),
  "pending0407 preserves actual Raster resources and residency identities");
 alias_lease->reset();
 check(!x.core->destroy_constructed(cf)&&cf.kind==RetailRendererCoreError::pending_cleanup&&cf.cleanup_plugin_id==0x407,
  "one remaining unattached Raster lease still blocks actual module retirement");
 check(x.textures->source_context_count()==0&&x.raster_calls==0,"0407 retry does not repeat completed0408 reference effects");
 outside_lease->reset();check(x.rasters->module_retirement_allowed(rf),"released native borrows admit module retirement");
 check(x.core->destroy_constructed(cf),"actual checked0407 close succeeds after final residency release");
 check(!x.rasters->observe(alias_r,rf)&&!x.rasters->observe(outside_r,rf),"actual module retirement revokes retained Raster handles");
 // Independent control: same logical ref topology, no native residency. This
 // must close, catching an invalid blanket logical-reference refusal.
 Fixture control(root);check(control.start(),"logical-reference control context constructs");control.backend();
 const auto ar=control.raster(),ur=control.raster();const auto a=control.texture("alias",ar),u=control.texture("outside",ur);
 (void)u;control.add(control.dictionaries->default_dictionary(),a);
 check(control.textures->add_ref(a,tf)==2u,"control actual extra Texture ref");
 check(control.core->destroy_constructed(cf)&&control.raster_calls==0,"logical Texture aliases alone do not block actual module close");
}
void allocation_rollback(const std::filesystem::path& root){
 bool success=false;
 for(int cut=0;cut<64&&!success;++cut){Fixture x(root);fail_after=cut;success=x.start();fail_after=-1;
  RetailRendererCoreFailure f;check(x.core->destroy_constructed(f),"every failed context birth retains checked cleanup ownership");
  if(!success){
   check(x.start_failure.kind==RetailRendererCoreError::allocation||x.start_failure.kind==RetailRendererCoreError::allocator,
    "context birth allocation refusal preserves nested allocation category");
   ++birth_cuts;
  }
 }
 check(success&&birth_cuts>0,"bounded context allocation sweep reaches an actual successful birth");
}
}
int main(int argc,char** argv){
 std::puts("NATIVE_TEXTURE_CONTEXT_READY");
 if(argc!=2){std::fputs("usage: texture_context native_content_volume\n",stderr);return 2;}
 membership(argv[1]);streams(argv[1]);close_order(argv[1]);residency_module_retry(argv[1]);allocation_rollback(argv[1]);
 std::printf("PASS native source0408 Texture context checks=%zu birth_cuts=%zu\n",checks,birth_cuts);return 0;
}
