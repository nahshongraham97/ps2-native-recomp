#include "mka/retail_game_session.hpp"
#include "mka/retail_memory_owners.hpp"
#include "mka/retail_renderer_core.hpp"
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <stdexcept>
#include <thread>
#include <utility>

using namespace mka::retail;
namespace {
thread_local int failure_cut=-1,probe_cut=-1;
thread_local void(*allocation_probe)(){};
thread_local unsigned allocation_attempts{};
std::atomic<std::ptrdiff_t> live_host_allocations{};
unsigned checks{},probed_allocations{},failed_allocations{},callbacks_called{};
void check(bool okay,const char* why){++checks;if(!okay)throw std::runtime_error(why);}
}
void* operator new(std::size_t bytes){
    ++allocation_attempts;
    if(failure_cut==0){failure_cut=-1;throw std::bad_alloc();}
    if(failure_cut>0)--failure_cut;
    auto* out=std::malloc(bytes?bytes:1);if(!out)throw std::bad_alloc();
    ++live_host_allocations;
    if(allocation_probe && probe_cut--==0){const auto probe=std::exchange(allocation_probe,nullptr);probe();}
    return out;
}
void operator delete(void* value)noexcept{if(value){--live_host_allocations;std::free(value);}}
void operator delete(void* value,std::size_t)noexcept{::operator delete(value);}
namespace {
// Only test metadata callbacks. A legitimate constructor invocation is neither
// needed nor admitted by this allocation/registration-only component.
bool metadata_constructor(NativeRetailRendererCore&,RetailRendererCoreFailure& f){
    ++callbacks_called;f={RetailRendererCoreError::unbound_factory,"test metadata constructor must remain uncalled"};return false;
}
void metadata_destructor(NativeRetailRendererCore&)noexcept{std::abort();}
constexpr RetailRendererPluginCallbacks callbacks{metadata_constructor,metadata_destructor};
constexpr RetailRendererPluginSpec anchor{0x7f000100u,0},candidate{0x7f000101u,0};
struct Fixture {
    std::shared_ptr<NativeRetailGameSession> session;
    std::unique_ptr<NativeRetailMemoryOwners> memory;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator;
    std::shared_ptr<NativeRetailRendererCore> core;
    explicit Fixture(const std::filesystem::path& volume){
        RetailGameSessionFailure sf;session=NativeRetailGameSession::create(sf);check(bool(session),"actual Session");
        RetailMemoryOwnerFailure mf;memory=NativeRetailMemoryOwners::create(mf);check(bool(memory),"native memory owners");
        RetailRendererAllocatorFailure af;allocator=NativeRetailRendererAllocatorService::create(*memory,af);check(bool(allocator),"actual Permanent service");
        mka::content::ContentVolumeFailure vf;auto v=mka::content::NativeContentVolume::open(volume,vf);check(bool(v),"actual read-only volume");
        RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(session,allocator,*v,cf);check(bool(core),"actual Session-owned Core");
        check(bool(core->register_factory(anchor,callbacks,cf)),"initial immutable metadata entry");
    }
    std::size_t permanent_allocations(){RetailMemoryOwnerFailure f;auto s=memory->observe(RetailMemoryRole::permanent,f);check(bool(s),"real Permanent observation");return s->heap.actual_live_allocations;}
};
enum class Probe { nested_registration,nested_construction,release_session,release_both };
Fixture* current{};Probe mode{};bool nested_refused{},session_retained{},core_retained{},called{};
std::weak_ptr<NativeRetailGameSession> watched_session;
std::weak_ptr<NativeRetailRendererCore> watched_core;
void observe_allocation(){
    called=true;RetailRendererCoreFailure f;
    switch(mode){
    case Probe::nested_registration:{auto nested=current->core->register_factory(candidate,callbacks,f);nested_refused=!nested&&f.kind==RetailRendererCoreError::reentrant;break;}
    case Probe::nested_construction:nested_refused=!current->core->construct_registered(f)&&f.kind==RetailRendererCoreError::reentrant;break;
    case Probe::release_both:current->core.reset();[[fallthrough]];
    case Probe::release_session:current->session.reset();session_retained=!watched_session.expired();core_retained=!watched_core.expired();break;
    }
}
unsigned positive_control(const std::filesystem::path& volume){
    Fixture f(volume);RetailRendererCoreFailure cf;
    const auto before=allocation_attempts;auto entry=f.core->register_factory(candidate,callbacks,cf);const auto attempts=allocation_attempts-before;
    check(entry&&(*entry)->spec()==candidate,"ordinary metadata registration succeeds without invoking factories");
    auto duplicate=f.core->register_factory(candidate,callbacks,cf);check(duplicate&&*duplicate==*entry,"ordinary duplicate returns existing immutable registration");
    auto rows=f.core->registered(cf);check(rows&&rows->size()==2&&(*rows)[0]==anchor&&(*rows)[1]==candidate,"ordinary duplicate preserves ordered two-entry registry");
    check(callbacks_called==0&&!f.core->native_plugins_constructed()&&!f.core->diagnostic_services_constructed(),"metadata-only control cannot claim EngineStart");
    check(attempts>0&&attempts<64,"bounded measured allocation probe denominator");
    std::puts("NATIVE_REGISTRY_ADMISSION_POSITIVE_CONTROL");return attempts;
}
void run_probe(const std::filesystem::path& volume,unsigned cut,Probe selected){
    Fixture fixture(volume);current=&fixture;mode=selected;called=nested_refused=session_retained=core_retained=false;
    watched_session=fixture.session;watched_core=fixture.core;auto* raw=fixture.core.get();
    RetailRendererCoreFailure cf;probe_cut=static_cast<int>(cut);allocation_probe=observe_allocation;
    auto result=raw->register_factory(candidate,callbacks,cf);allocation_probe=nullptr;probe_cut=-1;current=nullptr;
    check(called,"each measured registration allocation receives its one-shot observer");++probed_allocations;
    check(result&&(*result)->spec()==candidate,"admitted outer registration completes");
    if(selected==Probe::nested_registration){
        check(nested_refused,"registration allocation callout cannot publish duplicate same-key metadata");
    }else if(selected==Probe::nested_construction){
        check(nested_refused&&callbacks_called==0,"registration preparation cannot construct or seal its registry");
    }else{
        check(session_retained&&core_retained,"registration retains actual Session and Core through allocation");
        check(watched_session.expired(),"registration releases its Session lease after guard unwind");
        if(selected==Probe::release_both){check(watched_core.expired(),"registration raw borrow cannot retain or outlive Core after lease unwind");return;}
        check(!fixture.core->registered(cf)&&cf.kind==RetailRendererCoreError::owner,"expired Session refuses later Core access");return;
    }
    auto rows=fixture.core->registered(cf);
    check(rows&&rows->size()==2&&(*rows)[0]==anchor&&(*rows)[1]==candidate,"allocation observer leaves exactly one ordered publication");
    auto next=fixture.core->register_factory({0x7f000102u,0},callbacks,cf);check(bool(next),"registration guard unwinds without sealing ordinary registration");
}
void allocation_failures(const std::filesystem::path& volume,unsigned attempts){
    for(unsigned cut=0;cut<attempts;++cut){
        Fixture f(volume);RetailRendererCoreFailure cf;const auto host_before=live_host_allocations.load();const auto heap_before=f.permanent_allocations();
        failure_cut=static_cast<int>(cut);auto entry=f.core->register_factory(candidate,callbacks,cf);failure_cut=-1;
        check(!entry,"allocation refusal cannot publish metadata");++failed_allocations;
        check(live_host_allocations.load()==host_before&&f.permanent_allocations()==heap_before,"registration failure rolls back host and actual Permanent ownership");
        auto rows=f.core->registered(cf);check(rows&&rows->size()==1&&rows->front()==anchor,"failed publication preserves original registry");rows.reset();
        check(bool(f.core->register_factory(candidate,callbacks,cf)),"ordinary registration retry after failed allocation");
    }
}
}
int main(int argc,char** argv)try{
    check(argc==2,"existing native asset volume required");std::puts("NATIVE_RENDERER_REGISTRY_ADMISSION_READY");
    const std::filesystem::path volume=argv[1];const auto attempts=positive_control(volume);
    for(const auto selected:{Probe::nested_registration,Probe::nested_construction,Probe::release_session,Probe::release_both})
        for(unsigned cut=0;cut<attempts;++cut)run_probe(volume,cut,selected);
    allocation_failures(volume,attempts);
    {
        Fixture f(volume);bool rejected{};std::thread foreign([&]{RetailRendererCoreFailure cf;rejected=!f.core->register_factory(candidate,callbacks,cf)&&cf.kind==RetailRendererCoreError::wrong_thread;});foreign.join();check(rejected,"actual registration rejects foreign thread");
    }
    check(callbacks_called==0,"no metadata constructor or destructor was executed");
    std::printf("PASS_NATIVE_RENDERER_REGISTRY_ADMISSION %u checks; %u allocation positions; %u observers; %u allocation refusals; no factory/EngineStart/GPU/gameplay claim\n",checks,attempts,probed_allocations,failed_allocations);return 0;
}catch(const std::exception& e){failure_cut=probe_cut=-1;allocation_probe=nullptr;std::fprintf(stderr,"FAIL native renderer registry admission: %s\n",e.what());return 1;}
