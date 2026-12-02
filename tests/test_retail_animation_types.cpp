#include "mka/retail_animation_types.hpp"
#include "mka/retail_hanim.hpp"
#include "mka/retail_memory_owners.hpp"
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <stdexcept>
#include <thread>
#include <utility>
using namespace mka::retail;
namespace {
unsigned checks{},cuts{};thread_local int fail_after=-1;
thread_local void(*allocation_probe)(){};
void check(bool value,const char* why){++checks;if(!value)throw std::runtime_error(why);}
}
void* operator new(std::size_t bytes){
 if(fail_after==0){fail_after=-1;throw std::bad_alloc();}if(fail_after>0)--fail_after;
 auto* value=std::malloc(bytes?bytes:1);if(!value)throw std::bad_alloc();
 if(auto probe=std::exchange(allocation_probe,nullptr))probe();return value;
}
void operator delete(void* value)noexcept{std::free(value);}
void operator delete(void* value,std::size_t)noexcept{std::free(value);}
namespace {
struct Fixture {
 std::shared_ptr<NativeRetailGameSession> session;
 std::unique_ptr<NativeRetailMemoryOwners> memory;
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator;
 std::shared_ptr<NativeRetailRendererCore> core;
 std::shared_ptr<NativeAnimationTypeRegistry> registry;
 explicit Fixture(const std::filesystem::path& path,bool construct=true){
  RetailGameSessionFailure sf;session=NativeRetailGameSession::create(sf);check(bool(session),"animation actual Session");
  RetailMemoryOwnerFailure mf;memory=NativeRetailMemoryOwners::create(mf);check(bool(memory),"animation actual memory owners");
  RetailRendererAllocatorFailure af;allocator=NativeRetailRendererAllocatorService::create(*memory,af);check(bool(allocator),"animation actual allocator");
  mka::content::ContentVolumeFailure vf;auto volume=mka::content::NativeContentVolume::open(path,vf);check(bool(volume),"animation actual content volume");
  RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(session,allocator,*volume,cf);check(bool(core),"animation actual Core");
  check(bool(core->register_factory({0x40f,8},{construct_native_renderer_error,destroy_native_renderer_error},cf)),"animation actual040F error owner");
  check(bool(core->register_factory({0x401,24},{renderer_required::construct_core_plugin_0401,renderer_required::destroy_core_plugin_0401},cf)),"animation actual0401 allocation owner");
  check(bool(core->register_factory({0x403,4},{renderer_required::construct_core_plugin_0403,renderer_required::destroy_core_plugin_0403},cf)),"animation actual0403 Frame owner");
  check(core->initialize_animation_types(cf),"animation actual1B7 pending registration");
  if(construct){
   check(core->construct_registered(cf),"animation actual bare source constructor pipeline");
   registry=core->animation_types(cf);check(bool(registry),"animation actual1B7 resource, not EngineStart");
  }
 }
};
NativeAnimationSchemeDefinition scheme(std::int32_t id){
 return {id,36,36,0,read_hanim_keyframes,hanim_keyframe_stream_size};
}
std::vector<std::uint8_t> one_frame(){
 std::vector<std::uint8_t> bytes;
 // Constructed native codec fixture, not an original asset or candidate-derived golden.
 const std::uint32_t words[]{0x3f800000u,0xbf800000u,0x00000000u,0x80000000u,
  0x3f000000u,0x40400000u,0xc0000000u,0x41200000u,0u};
 for(auto word:words)for(unsigned b=0;b<4;++b)bytes.push_back(std::uint8_t(word>>(8*b)));
 return bytes;
}
void ordinary(Fixture& x,Fixture& other){
 NativeAnimationFailure f;
 auto initial=x.registry->observe(f);check(initial&&initial->registered_types==0&&initial->initial_record_reserve==128,"310250 actual native typed initial record reserve");
 check(x.registry->register_scheme(scheme(1),f),"310330 actual typed HAnim scheme registration");
 auto handle=x.registry->find(1,f);check(bool(handle),"native issued scheme handle");
 auto profile=x.registry->observe(*handle,f);check(profile&&profile->source_type_id==1&&profile->animation_frame_bytes==36&&profile->interpolation_frame_bytes==36&&profile->custom_data_bytes==0&&profile->stream_read_bound&&profile->stream_size_bound,"source21B0E0 fixed typed profile");
 auto bytes=one_frame();auto decoded=x.registry->read(*handle,bytes,1,f);
 check(decoded&&decoded->size()==1&&(*decoded)[0].previous_index==0&&std::bit_cast<std::uint32_t>((*decoded)[0].source_reals[3])==0x80000000u,"native registered codec executes and preserves constructed real bits");
 auto negative=x.registry->read(*handle,{},0xffffffffu,f);check(negative&&negative->empty(),"21AFF0 negative signed count reads no frames");
 check(x.registry->stream_size(*handle,0xffffffffu,f)==0xffffffdcu,"21B0D0 size is lowword multiplication, not allocation size");
 check(x.registry->stream_size(*handle,0x80000000u,f)==0u,"21B0D0 engaged zero size remains distinct from refusal");
 NativeAnimationTypeHandle never;check(!x.registry->observe(never,f)&&f.kind==NativeAnimationError::owner,"never-issued animation handle refuses");
 check(!other.registry->observe(*handle,f)&&f.kind==NativeAnimationError::owner,"foreign actual registry cannot substitute numeric type ID");
 check(!x.registry->find(999,f)&&f.kind==NativeAnimationError::unsupported_type,"unknown native type refuses by name");
 check(!x.registry->register_scheme(scheme(1),f)&&f.kind==NativeAnimationError::duplicate_type,"source duplicate registration refuses before publication");
 auto duplicate=x.registry->take_source_error(f);check(duplicate&&*duplicate==RetailRendererErrorRecord{0x1b7,0},"310330 duplicate stores original19F460 record");
 RetailRendererCoreFailure cf;
 check(!x.core->register_factory({0x12345,0},{construct_native_renderer_error,destroy_native_renderer_error},cf),"actual closed Core registration plants a distinguishable earlier error");
 check(!x.registry->register_scheme(scheme(1),f),"duplicate still refuses with existing first error");
 auto first=x.registry->take_source_error(f);check(first&&*first==RetailRendererErrorRecord{0,0x80000017u},"shared actual error domain preserves first source error");
 for(int id=2;id<=17;++id)check(x.registry->register_scheme(scheme(id),f),"native typed registry grows beyond source sixteen-entry comparison limit");
 check(x.registry->observe(f)->registered_types==17,"native seventeen-entry capacity is explicit backend divergence, not retail quota emulation");
 auto unsupported=scheme(18);unsupported.custom_data_bytes=4;
 check(!x.registry->register_scheme(unsupported,f)&&f.kind==NativeAnimationError::unsupported_type&&x.registry->observe(f)->registered_types==17,"unproved nonzero tail policy does not publish metadata");
 auto missing=scheme(19);missing.stream_read={};
 check(!x.registry->register_scheme(missing,f)&&f.kind==NativeAnimationError::invalid_definition,"required real typed codec cannot be replaced by empty success");
 auto refusing=scheme(20);
 refusing.stream_read=[](std::span<const std::uint8_t> data,std::uint32_t n,NativeAnimationFailure& q){
  auto frames=read_hanim_keyframes(data,n,q);q.kind=NativeAnimationError::malformed_stream;q.operation="constructed codec refusal";return frames;};
 check(x.registry->register_scheme(refusing,f),"constructed native mixed-result codec registration");
 auto refusing_handle=x.registry->find(20,f);
 check(!x.registry->read(*refusing_handle,bytes,1,f)&&f.kind==NativeAnimationError::malformed_stream,"native codec refusal cannot be swallowed by post-callback admission");
 auto child=x.registry->create_interpolator(200,36,f);check(bool(child),"310450 actual typed unproduced interpolation state allocation");
 auto co=child->observe(f);check(co&&co->count==200&&co->max_frame_size==36,"310450 count and size metadata retain distinct source arguments");
 check(!x.registry->create_interpolator(1,64,f)&&f.kind==NativeAnimationError::unsupported_type,"unknown interpolation frame capability refuses instead of byte storage");
 check(child->retire(f)&&child->retire(f),"3104F0 exact native child retirement is idempotent while owner lives");
 check(!child->observe(f)&&f.kind==NativeAnimationError::retired,"retired child does not expose interpolation values");
 bool foreign{};std::thread worker([&]{NativeAnimationFailure q;foreign=!x.registry->find(1,q)&&q.kind==NativeAnimationError::wrong_thread;});worker.join();check(foreign,"animation foreign thread refuses before lookup or callback");
}
std::weak_ptr<NativeAnimationTypeRegistry> probe_registry;
std::weak_ptr<NativeRetailRendererCore> probe_core;
bool nested_refused{},core_retired{};
void nested_registration(){if(auto r=probe_registry.lock()){NativeAnimationFailure f;nested_refused=!r->register_scheme(scheme(99),f)&&f.kind==NativeAnimationError::reentrant;}}
void retire_actual_core(){if(auto c=probe_core.lock()){RetailRendererCoreFailure f;core_retired=c->destroy_constructed(f);}}
void callouts_and_allocation(Fixture& x,const std::filesystem::path& path){
 NativeAnimationFailure f;probe_registry=x.registry;nested_refused=false;allocation_probe=nested_registration;
 check(x.registry->register_scheme(scheme(100),f),"outer scheme registration completes after refused nested allocation callout");allocation_probe=nullptr;
 check(nested_refused&&!x.registry->find(99,f),"animation allocation callout cannot publish nested scheme");
 bool success=false;auto before=x.registry->observe(f)->registered_types;
 for(int cut=0;cut<128;++cut){auto definition=scheme(101);fail_after=cut;auto okay=x.registry->register_scheme(definition,f);fail_after=-1;
  if(okay){success=true;break;}++cuts;check(x.registry->observe(f)->registered_types==before&&!x.registry->find(101,f),"animation allocation failure preserves ordered published schemes");}
 check(success&&cuts>0,"animation allocation cuts reach actual successful registration");
 success=false;const auto before_children=x.registry->observe(f)->live_interpolators;
 for(int cut=0;cut<128;++cut){fail_after=cut;auto child=x.registry->create_interpolator(3,36,f);fail_after=-1;
  if(child){success=true;check(child->retire(f),"allocation-prefix child exact cleanup");break;}++cuts;
  check(x.registry->observe(f)->live_interpolators==before_children,"interpolator allocation failure publishes no child");}
 check(success,"interpolator allocation prefixes reach real typed creation");
 {Fixture y(path);auto owner=y.registry;probe_core=y.core;core_retired=false;allocation_probe=retire_actual_core;
  auto okay=owner->register_scheme(scheme(1),f);allocation_probe=nullptr;
  check(core_retired&&!okay&&!owner->find(1,f),"actual Core retirement during scheme allocation prevents stale publication");}
 {Fixture y(path);auto definition=scheme(1);std::weak_ptr<NativeRetailRendererCore> actual=y.core;
  definition.stream_read=[actual](std::span<const std::uint8_t> bytes,std::uint32_t count,NativeAnimationFailure& q){
   if(auto c=actual.lock()){RetailRendererCoreFailure cf;c->destroy_constructed(cf);}return read_hanim_keyframes(bytes,count,q);};
  check(y.registry->register_scheme(definition,f),"actual native revocation codec registered");auto h=y.registry->find(1,f);auto bytes=one_frame();
  check(!y.registry->read(*h,bytes,1,f)&&f.kind==NativeAnimationError::after_effect_refusal,"owner revocation inside real typed callback refuses result publication");}
}
void expiry(const std::filesystem::path& path){
 Fixture x(path);NativeAnimationFailure f;check(x.registry->register_scheme(scheme(1),f),"expiry scheme registered");auto h=x.registry->find(1,f);auto child=x.registry->create_interpolator(2,36,f);check(bool(child),"expiry actual typed child");
 std::weak_ptr<NativeRetailGameSession> weak=x.session;x.session.reset();
 check(weak.expired(),"actual Session last reference expires; registry has no owner cycle");
 check(!x.registry->find(1,f)&&!x.registry->observe(*h,f)&&!x.registry->stream_size(*h,1,f)&&!child->observe(f),"all retained animation capabilities refuse after actual Session expiry");
 auto bytes=one_frame();check(!x.registry->register_scheme(scheme(2),f)&&!x.registry->read(*h,bytes,1,f)&&
  !x.registry->create_interpolator(1,36,f)&&!x.registry->take_source_error(f)&&!x.registry->observe(f)&&
  !x.registry->retire(f)&&!child->retire(f),"expired Session refuses every remaining public animation operation");
}
void factory_allocation_prefixes(const std::filesystem::path& path){
 bool success=false;unsigned failed{};
 for(int cut=0;cut<128;++cut){Fixture x(path,false);RetailRendererCoreFailure f;
  fail_after=cut;const auto okay=x.core->construct_registered(f);fail_after=-1;
  if(okay){auto value=x.core->animation_types(f);NativeAnimationFailure q;
   check(value&&value->observe(q)->initial_record_reserve==128,"successful native constructor owns actual typed reserve");success=true;break;}
  ++failed;++cuts;
  check(!x.core->animation_types(f),"failed source constructor prefix leaves no published animation owner");
 }
 check(success&&failed>0,"real constructor allocation failure prefixes reach success without fake resources");
}
}
int main(int argc,char** argv)try{
 if(argc!=2)throw std::runtime_error("usage: test_native_retail_animation_types <actual-content-root>");
 Fixture a(argv[1]),b(argv[1]);std::puts("NATIVE_ANIMATION_TYPES_READY");std::fflush(stdout);
 ordinary(a,b);callouts_and_allocation(a,argv[1]);expiry(argv[1]);factory_allocation_prefixes(argv[1]);
 std::printf("PASS_NATIVE_ANIMATION_TYPES checks=%u allocation_prefixes=%u; source registry/typed lifetime only, no EngineStart/pose/game admission\n",checks,cuts);return 0;
}catch(const std::exception& e){fail_after=-1;allocation_probe=nullptr;std::fprintf(stderr,"FAIL animation types: %s\n",e.what());return 1;}
