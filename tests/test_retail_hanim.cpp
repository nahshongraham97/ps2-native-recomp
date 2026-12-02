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
void check(bool b,const char* why){++checks;if(!b)throw std::runtime_error(why);}
}
void* operator new(std::size_t n){
 if(fail_after==0){fail_after=-1;throw std::bad_alloc();}if(fail_after>0)--fail_after;
 auto* p=std::malloc(n?n:1);if(!p)throw std::bad_alloc();
 if(auto probe=std::exchange(allocation_probe,nullptr))probe();
 return p;
}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
namespace {
struct Bytes {
 std::vector<std::byte> value;
 void word(std::uint32_t v){for(unsigned i=0;i<4;++i)value.push_back(std::byte((v>>(i*8))&255));}
 void header(std::uint32_t id,std::uint32_t count){word(0x100);word(id);word(count);}
};
Bytes hierarchy_stream(std::uint32_t id=0x1234){
 Bytes b;b.header(id,2);b.word(0);b.word(36);
 b.word(101);b.word(9);b.word(2);
 b.word(202);b.word(4);b.word(1);
 return b;
}
struct Fixture {
 std::shared_ptr<NativeRetailGameSession> session;
 std::unique_ptr<NativeRetailMemoryOwners> memory;
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator;
 std::shared_ptr<NativeRetailRendererCore> core;
 std::shared_ptr<NativeRetailRendererFrames> frames;
 std::shared_ptr<NativeAnimationTypeRegistry> animations;
 std::shared_ptr<NativeRetailHAnimFrames> hanim;
 explicit Fixture(const std::filesystem::path& path){
  RetailGameSessionFailure sf;session=NativeRetailGameSession::create(sf);check(bool(session),"HAnim actual Session");
  RetailMemoryOwnerFailure mf;memory=NativeRetailMemoryOwners::create(mf);check(bool(memory),"HAnim actual memory owner");
  RetailRendererAllocatorFailure af;allocator=NativeRetailRendererAllocatorService::create(*memory,af);check(bool(allocator),"HAnim actual allocation service");
  mka::content::ContentVolumeFailure vf;auto volume=mka::content::NativeContentVolume::open(path,vf);check(bool(volume),"HAnim actual original content volume");
  RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(session,allocator,*volume,cf);check(bool(core),"HAnim actual Core");
  // Bare actual component constructors, without a fake successful14-plugin
  // prefix, full EngineStart or game/pose equivalence claim.
  check(bool(core->register_factory({0x40f,8},{construct_native_renderer_error,destroy_native_renderer_error},cf)),"HAnim actual040F source error-domain registration");
  check(bool(core->register_factory({0x401,24},{renderer_required::construct_core_plugin_0401,renderer_required::destroy_core_plugin_0401},cf)),"HAnim actual0401 source allocation-factory registration");
  check(bool(core->register_factory({0x403,4},{renderer_required::construct_core_plugin_0403,renderer_required::destroy_core_plugin_0403},cf)),"HAnim actual0403 registration");
  check(core->initialize_animation_types(cf),"HAnim actual1B7 registration");
  check(core->initialize_hanim_plugins(cf),"HAnim actual011E/Frame registration");
  check(core->construct_registered(cf),"HAnim actual040F/0401/0403 then1B7 then011E constructors");
  frames=core->frames(cf);animations=core->animation_types(cf);hanim=core->hanim_frames(cf);
  check(frames&&animations&&hanim,"HAnim actual typed module owners");
 }
 NativeRetailRendererFrameHandle frame(){
  RetailRendererFrameFailure f;auto h=frames->create_base_frame(f);check(bool(h),"HAnim actual base Frame");return *h;
 }
 std::shared_ptr<NativeRetailHAnimHierarchy> load(NativeRetailRendererFrameHandle frame,std::uint32_t id=0x1234){
  auto b=hierarchy_stream(id);RetailHAnimFailure f;
  auto n=hanim->read_frame(frame,b.value,f);check(n&&*n==44,"HAnim source stream consumes actual ordered node records");
  auto h=hanim->hierarchy(frame,f);check(h&&*h,"HAnim stream publishes actual hierarchy");return *h;
 }
};
void stream_vectors(Fixture& x){
 RetailHAnimFailure f;auto frame=x.frame();
 auto initial=x.hanim->observe_frame(frame,f);
 check(initial&&initial->node_id==0xffffffffu&&!initial->hierarchy,"21B1D0 actual Frame HAnim birth");
 check(x.hanim->stream_size(frame,f)==0,"21B5C0 absent default extension size is zero");
 Bytes zero;zero.header(17,0);
 check(x.hanim->read_frame(frame,zero.value,f)==12,"21B380 zero count stores ID without hierarchy");
 check(x.hanim->stream_size(frame,f)==12,"21B5C0 ID-only stream size is12");
 auto h=x.load(frame);
 auto o=h->observe(f);check(bool(o),"HAnim actual hierarchy observation");
 check(o->description.nodes.size()==2&&o->description.nodes[0].id==101&&o->description.nodes[0].index==9&&
       o->description.nodes[0].flags==2&&o->description.nodes[1].id==202&&o->description.nodes[1].index==4&&
       o->description.nodes[1].flags==1,"21B380 retains serialized node ID/index/flags independently");
 check(o->owner_frame.same_identity(frame)&&o->matrices_allocated&&o->matrices.size()==2&&
       !o->matrices[0]&&!o->matrices[1],"HAnim allocated palette remains unproduced instead of identity");
 check(!h->skin_handle().empty(),"only real HAnim hierarchy mints Skin borrow");
 check(x.hanim->stream_size(frame,f)==44,"21B5C0 hierarchy size20+12N");
 Bytes negative;negative.header(19,0xffffffffu);
 check(x.hanim->read_frame(frame,negative.value,f)==12,"21B380 signed negative count performs no hierarchy read");
 auto retained=x.hanim->hierarchy(frame,f);check(retained&&*retained==h,"21B380 nonpositive count preserves existing hierarchy");
 auto before=x.hanim->observe_frame(frame,f);
 for(std::size_t n=0;n<44;++n){
  auto bytes=hierarchy_stream(88);
  auto result=x.hanim->read_frame(frame,std::span<const std::byte>(bytes.value).first(n),f);
  check(!result,"truncated HAnim source table refuses");
  auto after=x.hanim->observe_frame(frame,f);
  check(after&&before&&after->node_id==before->node_id&&after->hierarchy==before->hierarchy,"truncated HAnim failure preserves actual Frame state");
 }
 auto wrong=hierarchy_stream(99);wrong.value[0]=std::byte{1};
 check(!x.hanim->read_frame(frame,wrong.value,f)&&f.kind==RetailHAnimError::version,"HAnim wrong stream version fails by name");
 auto sub=hierarchy_stream();sub.value[12]=std::byte{1};
 check(!x.hanim->read_frame(frame,sub.value,f)&&f.kind==RetailHAnimError::subhierarchy_producer_required,"borrowed subhierarchy never invents independent node ownership");
 check(x.hanim->destroy_hierarchy(h,f),"actual HAnim hierarchy retirement");
 check(h->skin_handle().empty()&&!h->observe(f),"retained hierarchy storage cannot preserve a live Skin borrow after retirement");
 auto now=x.hanim->hierarchy(frame,f);check(now&&!*now,"hierarchy retirement clears actual owner Frame association");
}
void copy_and_attachment(Fixture& x){
 RetailHAnimFailure f;auto a=x.frame(),b=x.frame(),empty=x.frame();
 auto source=x.load(a);
 check(x.hanim->copy_frame(b,a,f),"21B280 actual Frame hierarchy clone");
 auto cloned=x.hanim->hierarchy(b,f);check(cloned&&*cloned&&*cloned!=source,"21B280 creates independent actual hierarchy owner");
 auto c=(*cloned)->observe(f);check(c&&c->owner_frame.same_identity(b)&&c->description.nodes[0].index==9&&
   c->description.nodes[1].index==4&&!c->matrices[0]&&!c->matrices[1],"21B280 copy retains node fields but does not copy or initialize palette");
 check(x.hanim->copy_frame(b,empty,f),"21B280 empty source still copies ID");
 auto preserved=x.hanim->observe_frame(b,f);
 check(preserved&&preserved->node_id==0xffffffffu&&preserved->hierarchy==*cloned,"21B280 source-null hierarchy preserves destination hierarchy");
 check(x.hanim->set_hierarchy(empty,source,f),"21B8F0 binds real existing hierarchy to new owner Frame");
 auto reparented=source->observe(f);check(reparented&&reparented->owner_frame.same_identity(empty),"21B8F0 changes hierarchy owner Frame");
 RetailRendererFrameFailure ff;
 check(x.frames->destroy_leaf(a,ff)&&source->observe(f).has_value(),"nonowner Frame destruction does not destroy shared hierarchy");
 check(x.frames->destroy_leaf(empty,ff)&&!source->observe(f),"owner Frame destruction retires actual hierarchy");
 check(x.frames->destroy_leaf(b,ff)&&!(*cloned)->observe(f),"clone Frame destruction retires independent hierarchy");
}
void constructor_vectors(Fixture& x){
 RetailHAnimHierarchyDescription d;d.flags=2;d.maximum_interpolation_frame_size=36;d.nodes.resize(200);
 for(auto& n:d.nodes)n.index=999;
 RetailHAnimFailure f;auto h=x.hanim->create_hierarchy(d,f);
 check(h&&*h,"actual HAnim native host storage grows beyond source pool block hint");
 auto o=(*h)->observe(f);
 check(o&&!o->matrices_allocated&&o->matrices.empty()&&o->description.nodes.size()==200,
  "21B6E0 no-matrix flag preserves actual absent palette");
 for(std::size_t i=0;i<200;++i)check(!o->description.nodes[i].id&&!o->description.nodes[i].flags&&
  o->description.nodes[i].index==i&&o->description.nodes[i].frame.empty(),
  "21B6E0 constructor sequential indices and absent optional inputs remain distinct");
 check(x.hanim->destroy_hierarchy(*h,f),"typed constructor hierarchy exact retirement");
 d.nodes[0].id=7;
 check(!x.hanim->create_hierarchy(d,f)&&f.kind==RetailHAnimError::uninitialized_node,
  "21B6E0 refuses mixed optional array presence instead of inventing uninitialized inputs");
}
void exact_nested_walk(Fixture& x){
 auto root=x.frame(),a=x.frame(),b=x.frame(),a1=x.frame(),a2=x.frame(),b1=x.frame();
 RetailRendererFrameFailure ff;
 check(x.frames->add_child(root,b,ff)&&x.frames->add_child(root,a,ff)&&
       x.frames->add_child(a,a2,ff)&&x.frames->add_child(a,a1,ff)&&x.frames->add_child(b,b1,ff),"actual Frame child prepend order for nested HAnim walk");
 auto ignored_root=x.load(root,1);auto ha1=x.load(a1,2);auto skipped_a2=x.load(a2,3);auto hb1=x.load(b1,4);
 RetailHAnimFailure f;auto selected=x.hanim->select_child_hierarchy(root,f);
 check(selected&&*selected==hb1,"15FDB0 stops immediate siblings only; later outer subtree overwrites selected hierarchy");
 check(x.frames->destroy_root_hierarchy(root,ff),"actual Frame hierarchy teardown invokes HAnim callbacks");
 check(!ignored_root->observe(f)&&!ha1->observe(f)&&!skipped_a2->observe(f)&&!hb1->observe(f),"hierarchy graph deletion retires every actual HAnim owner");
}
void animation_stream(Fixture& x){
 NativeAnimationFailure f;auto scheme=x.animations->find(1,f);check(scheme&&!scheme->empty(),"HAnim constructor registered actual source type1");
 auto info=x.animations->observe(*scheme,f);check(info&&info->interpolation_frame_bytes==36&&info->animation_frame_bytes==36&&
  info->custom_data_bytes==0&&info->stream_read_bound&&info->stream_size_bound,"source type1 typed descriptor roles");
 std::vector<std::uint8_t> bytes;
 const auto put=[&](std::uint32_t v){for(unsigned i=0;i<4;++i)bytes.push_back(std::uint8_t(v>>(8*i)));};
 const std::uint32_t raw[]{0,0x80000000,0x7fc12345,0x7f800000,0xff800000,1,0x3f800000,0xffffffff};
 for(int row=0;row<2;++row){for(auto w:raw)put(w);put(row?71:0);}
 auto result=x.animations->read(*scheme,bytes,2,f);
 check(result&&result->size()==2&&(*result)[0].previous_index==0&&(*result)[1].previous_index==1,"21AFF0 unsigned quotient floors serialized previous offset and zero is first row");
 for(std::size_t i=0;i<8;++i)check(std::bit_cast<std::uint32_t>((*result)[1].source_reals[i])==raw[i],"21AFF0 preserves raw real32 payload without numeric conversion");
 check(x.animations->stream_size(*scheme,0xffffffffu,f)==0xffffffdcu,"21B0D0 stream size wraps low32 multiplication");
 auto negative=read_hanim_keyframes({},0x80000000u,f);
 check(negative&&negative->empty(),"21AFF0 negative signed count reads no data");
 bytes.back()=255;bytes[68]=255;bytes[69]=255;bytes[70]=255;
 check(!x.animations->read(*scheme,bytes,2,f)&&f.kind==NativeAnimationError::malformed_stream,"out-of-animation previous keyframe refuses without pointer token");
}
std::shared_ptr<NativeRetailRendererFrames> probe_frames;
NativeRetailRendererFrameHandle probe_frame;
bool probe_refused{};
void try_destroy_during_hanim_allocation(){
 RetailRendererFrameFailure f;probe_refused=!probe_frames->destroy_leaf(probe_frame,f)&&f.kind==RetailRendererFrameError::reentrant;
}
std::shared_ptr<NativeRetailRendererCore> retirement_core;
bool retired_during_observation{};
void retire_actual_core_during_observation(){
 RetailRendererCoreFailure f;retired_during_observation=retirement_core->destroy_constructed(f);
}
void failures_and_thread(Fixture& x){
 auto src=x.frame(),dst=x.frame();x.load(src);
 RetailHAnimFailure f;probe_frames=x.frames;probe_frame=src;probe_refused=false;
 allocation_probe=try_destroy_during_hanim_allocation;
 check(x.hanim->copy_frame(dst,src,f)&&probe_refused,"HAnim allocation cannot reenter actual Frame retirement");
 probe_frames.reset();allocation_probe=nullptr;
 bool succeeded{};
 for(int cut=0;cut<60;++cut){
  auto target=x.frame();auto before=x.hanim->observe_frame(target,f);
  auto bytes=hierarchy_stream(77);fail_after=cut;
  auto result=x.hanim->read_frame(target,bytes.value,f);fail_after=-1;
  if(result){succeeded=true;break;}
  ++cuts;auto after=x.hanim->observe_frame(target,f);
  check(after&&before&&after->node_id==before->node_id&&after->hierarchy==before->hierarchy,"HAnim allocation failure preserves actual unpublished Frame state");
 }
 check(succeeded&&cuts>0,"HAnim allocation failure prefixes reach actual successful creation");
 auto before=x.hanim->observe_frame(dst,f);bool refused{};RetailHAnimFailure other;
 std::thread worker([&]{Bytes b;b.header(5,0);refused=!x.hanim->read_frame(dst,b.value,other)&&other.kind==RetailHAnimError::wrong_thread;});
 worker.join();auto after=x.hanim->observe_frame(dst,f);
 check(refused&&before&&after&&before->node_id==after->node_id&&before->hierarchy==after->hierarchy,"foreign thread HAnim refuses before mutable Frame writes");
}
}
int main(int argc,char** argv)try{
 if(argc!=2)throw std::runtime_error("usage: test_native_retail_hanim <original-content-root>");
 Fixture x(argv[1]);std::puts("NATIVE_HANIM_READY");
 stream_vectors(x);copy_and_attachment(x);constructor_vectors(x);exact_nested_walk(x);animation_stream(x);failures_and_thread(x);
 {Fixture z(argv[1]);auto h=z.load(z.frame());retirement_core=z.core;retired_during_observation=false;
  allocation_probe=retire_actual_core_during_observation;RetailHAnimFailure f;
  auto snapshot=h->observe(f);allocation_probe=nullptr;retirement_core.reset();
  check(retired_during_observation&&!snapshot&&h->skin_handle().empty(),
   "HAnim actual Core retirement during observation retains borrowed source arrays until copy ends and refuses stale publication");}
 std::shared_ptr<NativeRetailHAnimHierarchy> retained;NativeRetailSkinHierarchyHandle borrowed;
 {Fixture y(argv[1]);retained=y.load(y.frame());borrowed=retained->skin_handle();RetailRendererCoreFailure f;
  check(y.core->destroy_constructed(f),"actual Core HAnim and type registry teardown");}
 RetailHAnimFailure f;check(!retained->observe(f)&&retained->skin_handle().empty(),"retained hierarchy aliases do not retain actual Core/Session or active Skin lifetime");
 std::printf("PASS_NATIVE_HANIM checks=%u allocation_prefixes=%u; typed callbacks/Frames/lifetime only; pose/attachment/game/GPU remain required\n",checks,cuts);
 return 0;
}catch(const std::exception& e){fail_after=-1;allocation_probe=nullptr;std::fprintf(stderr,"FAIL HAnim: %s\n",e.what());return 1;}

