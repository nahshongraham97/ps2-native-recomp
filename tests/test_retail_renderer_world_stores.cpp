#include "mka/retail_game_session.hpp"
#include "mka/retail_memory_owners.hpp"
#include "mka/retail_renderer_core.hpp"
#include "mka/retail_renderer_materials.hpp"
#include "mka/retail_renderer_geometry.hpp"
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <memory>
#include <new>
#include <stdexcept>
#include <thread>
#include <type_traits>
#include <utility>

using namespace mka::retail;
namespace {
thread_local int fail_cut=-1,probe_cut=-1;
thread_local void (*allocation_probe)(){};
thread_local unsigned allocation_attempts{};
unsigned checks{},construction_cuts{},material_cuts{},geometry_cuts{},observations{};
void check(bool okay,const char* message){++checks;if(!okay)throw std::runtime_error(message);}
}
void* operator new(std::size_t bytes){
    ++allocation_attempts;
    if(fail_cut==0){fail_cut=-1;throw std::bad_alloc();}
    if(fail_cut>0)--fail_cut;
    void* result=std::malloc(bytes?bytes:1);if(!result)throw std::bad_alloc();
    if(allocation_probe&&probe_cut--==0){auto callback=std::exchange(allocation_probe,nullptr);callback();}
    return result;
}
void operator delete(void* value)noexcept{std::free(value);}
void operator delete(void* value,std::size_t)noexcept{std::free(value);}
void* operator new[](std::size_t size){return ::operator new(size);}
void operator delete[](void* value)noexcept{::operator delete(value);}
void operator delete[](void* value,std::size_t)noexcept{::operator delete(value);}

namespace {
// Source expectations: REGISTRATION_SOURCE_CONTRACT02.json (2b44adee...)
// identifies 0501 Material and 0503 Geometry. The callback protocol below is
// a bare-Core component, not the complete 1CDBE0/EngineStart startup route.
constexpr RetailRendererPluginCallbacks material_callbacks{
    renderer_required::construct_world_plugin_0501,
    renderer_required::destroy_world_plugin_0501};
constexpr RetailRendererPluginCallbacks geometry_callbacks{
    renderer_required::construct_world_plugin_0503,
    renderer_required::destroy_world_plugin_0503};

struct Fixture {
    std::shared_ptr<NativeRetailGameSession> session;
    std::unique_ptr<NativeRetailMemoryOwners> memory;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator;
    std::shared_ptr<NativeRetailRendererCore> core;
    explicit Fixture(const std::filesystem::path& path){
        RetailGameSessionFailure sf;session=NativeRetailGameSession::create(sf);check(bool(session),"actual Session birth");
        RetailMemoryOwnerFailure mf;memory=NativeRetailMemoryOwners::create(mf);check(bool(memory),"actual native memory owners");
        RetailRendererAllocatorFailure af;allocator=NativeRetailRendererAllocatorService::create(*memory,af);check(bool(allocator),"actual Permanent allocator");
        mka::content::ContentVolumeFailure vf;auto volume=mka::content::NativeContentVolume::open(path,vf);check(bool(volume),"actual read-only volume");
        RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(session,allocator,*volume,cf);check(bool(core),"actual canonical Session Core");
        check(bool(core->register_factory({0x0501,4},material_callbacks,cf)),"register actual Material callback");
        check(bool(core->register_factory({0x0503,4},geometry_callbacks,cf)),"register actual Geometry callback");
    }
    std::size_t permanent_live(){RetailMemoryOwnerFailure f;auto state=memory->observe(RetailMemoryRole::permanent,f);check(bool(state),"observe actual Permanent allocations");return state->heap.actual_live_allocations;}
    void counts(unsigned material,unsigned geometry){
        RetailRendererCoreFailure f;
        check(core->module_0501_count(f)==material&&core->module_0503_count(f)==geometry,"source store counters have independent exact liveness");
        check(core->module_040a_count(f)==0&&core->module_040b_count(f)==0,"source stores never acquire diagnostic counters");
    }
    void construct(){RetailRendererCoreFailure f;check(core->construct_registered(f),"actual registered source store callbacks construct");counts(1,1);}
};

struct Material {
    using Store=NativeRetailRendererMaterials;using Failure=RetailRendererMaterialFailure;
    using Handle=NativeRetailMaterialHandle;using Error=RetailRendererMaterialError;
    static auto get(Fixture& f){RetailRendererCoreFailure e;return f.core->materials(e);}
    static auto create(Store& s,Failure& f){return s.create_material(f);}
    static auto observe(Store& s,Handle h,Failure& f){return s.observe(h,f);}
};
struct Geometry {
    using Store=NativeRetailRendererGeometry;using Failure=RetailRendererGeometryFailure;
    using Handle=NativeRetailGeometryHandle;using Error=RetailRendererGeometryError;
    static auto get(Fixture& f){RetailRendererCoreFailure e;return f.core->geometry(e);}
    static auto create(Store& s,Failure& f){return s.create_geometry(f);}
    static auto observe(Store& s,Handle h,Failure& f){return s.observe(h,f);}
};

void ordinary_lifetime(const std::filesystem::path& path){
    Fixture fixture(path);RetailRendererCoreFailure cf;fixture.counts(0,0);
    check(!renderer_required::construct_world_plugin_0501(*fixture.core,cf)&&cf.kind==RetailRendererCoreError::reentrant,"Material callback refuses outside its retail constructor slot");
    check(!renderer_required::construct_world_plugin_0503(*fixture.core,cf)&&cf.kind==RetailRendererCoreError::reentrant,"Geometry callback refuses outside its retail constructor slot");
    fixture.counts(0,0);fixture.construct();
    auto materials=fixture.core->materials(cf);auto geometry=fixture.core->geometry(cf);
    check(materials&&geometry,"real source callbacks publish actual typed stores");
    RetailRendererMaterialFailure mf;auto m=materials->create_material(mf);check(bool(m),"source Material store creates native record");
    auto mo=materials->observe(*m,mf);
    check(mo&&mo->color==RetailRendererRgbaColor{255,255,255,255}&&mo->surface==RetailRendererSurfaceProperties{1,1,1}&&mo->ref_count==1&&!mo->has_texture,"native Material defaults and empty Texture lifetime");
    check(materials->set_color(*m,{17,39,81,128},mf)&&materials->set_surface_properties(*m,{.25f,.5f,.75f},mf),"real Material setters operate on source-owned store");
    check(materials->get_color(*m,mf)==RetailRendererRgbaColor{17,39,81,128}&&materials->get_surface_properties(*m,mf)==RetailRendererSurfaceProperties{.25f,.5f,.75f},"Material observation retains independent supplied values");
    check(materials->add_ref(*m,mf)==2&&materials->release(*m,mf),"Material alias reference operations");
    mo=materials->observe(*m,mf);check(mo&&mo->ref_count==1,"Material alias release preserves live record");
    RetailRendererGeometryFailure gf;
    // Explicit native description only: no original vertex/triangle/UV/material
    // buffers are allocated or claimed by these count fields.
    auto g=geometry->create_geometry({0x1234u,7,11},gf);check(bool(g),"source Geometry store creates native description record");
    auto go=geometry->observe(*g,gf);check(go&&go->flags==0x1234u&&go->num_triangles==7&&go->num_vertices==11&&go->ref_count==1,"Geometry description values are retained without opaque payload");
    check(geometry->add_ref(*g,gf)==2&&geometry->release(*g,gf),"Geometry alias reference operations");
    go=geometry->observe(*g,gf);check(go&&go->ref_count==1,"Geometry alias release preserves native record");
    check(!fixture.core->native_plugins_constructed()&&!fixture.core->diagnostic_services_constructed(),"bare callback component cannot claim initialized EngineStart");
    check(fixture.core->destroy_constructed(cf),"real Core callback teardown");fixture.counts(0,0);
    check(materials->active_count()==0&&geometry->active_count()==0,"held stores retire all native records");
    check(!materials->observe(*m,mf)&&mf.kind==RetailRendererMaterialError::retired,"held Material alias refuses after source teardown");
    check(!geometry->observe(*g,gf)&&gf.kind==RetailRendererGeometryError::retired,"held Geometry alias refuses after source teardown");
    check(!fixture.core->materials(cf)&&!fixture.core->geometry(cf),"Core clears both source owner slots");
    renderer_required::destroy_world_plugin_0501(*fixture.core);renderer_required::destroy_world_plugin_0503(*fixture.core);fixture.counts(0,0);
    fixture.construct();check(fixture.core->destroy_constructed(cf),"same retail callback profile reconstructs and tears down");fixture.counts(0,0);
}

std::shared_ptr<NativeRetailRendererMaterials> observed_materials;
std::shared_ptr<NativeRetailRendererGeometry> observed_geometry;
bool source_pair_seen{};
bool refusal_observer(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){
    observed_materials=core.materials(f);observed_geometry=core.geometry(f);
    source_pair_seen=observed_materials&&observed_geometry&&core.module_0501_count(f)==1&&core.module_0503_count(f)==1;
    f={RetailRendererCoreError::unbound_factory,"component deliberate later refusal"};return false;
}
void never_destroy_refused(NativeRetailRendererCore&)noexcept{std::abort();}
void ordered_unwind(const std::filesystem::path& path){
    Fixture fixture(path);RetailRendererCoreFailure f;
    check(bool(fixture.core->register_factory({0x7f050100u,0},{refusal_observer,never_destroy_refused},f)),"register explicit observing refusal after source pair");
    source_pair_seen=false;check(!fixture.core->construct_registered(f)&&f.kind==RetailRendererCoreError::unbound_factory,"later source callback refusal is preserved");
    check(source_pair_seen,"later callback observes both actual source stores before unwind");fixture.counts(0,0);
    RetailRendererMaterialFailure mf;RetailRendererGeometryFailure gf;
    check(!observed_materials->create_material(mf)&&mf.kind==RetailRendererMaterialError::retired,"constructor unwind retires held Material store");
    check(!observed_geometry->create_geometry(gf)&&gf.kind==RetailRendererGeometryError::retired,"constructor unwind retires held Geometry store");
    observed_materials.reset();observed_geometry.reset();
}

bool mismatched_slot(NativeRetailRendererCore& core,RetailRendererCoreFailure& f){
    return renderer_required::construct_world_plugin_0501(core,f);
}
void reject_mismatched_slot(const std::filesystem::path& path){
    // A real Core registration invokes the actual callback under a different
    // constructor identity; no private Core fields are manufactured here.
    Fixture f(path);RetailRendererCoreFailure e;
    check(bool(f.core->register_factory({0x7f050101u,0},{mismatched_slot,never_destroy_refused},e)),"register explicit wrong-slot callback after source pair");
    check(!f.core->construct_registered(e)&&e.kind==RetailRendererCoreError::reentrant,"source Material callback rejects a different actual constructor slot");
    f.counts(0,0);
}

unsigned construction_allocations(const std::filesystem::path& path){
    Fixture f(path);RetailRendererCoreFailure e;const auto before=allocation_attempts;
    const bool okay=f.core->construct_registered(e);const auto n=allocation_attempts-before;
    check(okay&&n>0&&n<64,"measured bounded real source constructor allocation denominator");check(f.core->destroy_constructed(e),"measured source pair teardown");return n;
}
void construction_failures(const std::filesystem::path& path,unsigned count){
    for(unsigned cut=0;cut<count;++cut){
        Fixture f(path);RetailRendererCoreFailure e;const auto before=f.permanent_live();
        fail_cut=static_cast<int>(cut);const bool okay=f.core->construct_registered(e);fail_cut=-1;
        check(!okay&&e.kind!=RetailRendererCoreError::none,"source constructor allocation refusal is named");++construction_cuts;
        f.counts(0,0);check(!f.core->materials(e)&&!f.core->geometry(e),"failed source pair publishes no surviving typed store");
        check(f.permanent_live()==before,"source constructor rollback releases actual Permanent allocations");
        f.construct();check(f.core->destroy_constructed(e),"same source profile retries after allocation failure");
    }
}

template<class T>unsigned child_allocations(const std::filesystem::path& path){
    Fixture f(path);f.construct();auto store=T::get(f);typename T::Failure error;
    const auto before=allocation_attempts;auto h=T::create(*store,error);const auto n=allocation_attempts-before;
    check(h&&n>0&&n<64,"measured bounded real child-birth allocation denominator");return n;
}
template<class T>void child_failures(const std::filesystem::path& path,unsigned count){
    for(unsigned cut=0;cut<count;++cut){
        Fixture f(path);f.construct();auto store=T::get(f);typename T::Failure error;const auto before=f.permanent_live();
        fail_cut=static_cast<int>(cut);auto h=T::create(*store,error);fail_cut=-1;
        check(!h&&error.kind!=T::Error::none,"child allocation failure is named and unpublished");
        check(store->active_count()==0&&f.permanent_live()==before,"child allocation rollback preserves empty actual store and Permanent liveness");
        auto retry=T::create(*store,error);check(bool(retry)&&store->active_count()==1,"child creation retries after allocation rollback");
        if constexpr(std::is_same_v<T,Material>)++material_cuts;else ++geometry_cuts;
    }
}
enum class ChildProbe {nested,retire,drop_session};
Fixture* probed_fixture{};ChildProbe selected_probe{};bool probe_seen{},nested_refused{},session_held{};
std::weak_ptr<NativeRetailGameSession> watched_session;
template<class T>struct ProbeState {static inline std::shared_ptr<typename T::Store> store;};
template<class T>void child_probe(){
    probe_seen=true;auto& store=ProbeState<T>::store;
    if(selected_probe==ChildProbe::nested){typename T::Failure e;auto h=T::create(*store,e);nested_refused=!h&&e.kind==T::Error::reentrant;}
    else if(selected_probe==ChildProbe::retire)store->retire();
    else {probed_fixture->session.reset();session_held=!watched_session.expired();}
}
template<class T>void child_observers(const std::filesystem::path& path,unsigned count){
    for(const auto mode:{ChildProbe::nested,ChildProbe::retire,ChildProbe::drop_session})for(unsigned cut=0;cut<count;++cut){
        Fixture f(path);f.construct();ProbeState<T>::store=T::get(f);auto& store=ProbeState<T>::store;
        probed_fixture=&f;selected_probe=mode;probe_seen=nested_refused=session_held=false;watched_session=f.session;
        typename T::Failure error;probe_cut=static_cast<int>(cut);allocation_probe=child_probe<T>;
        auto h=T::create(*store,error);allocation_probe=nullptr;probe_cut=-1;probed_fixture=nullptr;++observations;
        check(probe_seen,"each measured child allocation receives an actual one-shot observer");
        if(mode==ChildProbe::nested)check(h&&nested_refused&&store->active_count()==1,"child allocation cannot reenter publication or duplicate native records");
        else if(mode==ChildProbe::retire)check(!h&&error.kind==T::Error::retired&&store->active_count()==0,"allocation-time retirement refuses child publication and drains safely");
        else {
            check(h&&session_held&&watched_session.expired(),"child method retains actual Session only through guard unwind");
            check(!T::observe(*store,*h,error)&&error.kind==T::Error::owner,"expired Session refuses later child access");
        }
        store.reset();
    }
}
void wrong_slot_and_thread(const std::filesystem::path& path){
    Fixture fixture(path);bool refused{};
    std::thread foreign([&]{RetailRendererCoreFailure f;refused=!renderer_required::construct_world_plugin_0501(*fixture.core,f)&&f.kind==RetailRendererCoreError::wrong_thread;});foreign.join();
    check(refused,"source callback rejects foreign thread before publication");fixture.counts(0,0);
    fixture.construct();auto m=Material::get(fixture);auto g=Geometry::get(fixture);
    bool material_refused{},geometry_refused{};
    std::thread child_thread([&]{RetailRendererMaterialFailure mf;RetailRendererGeometryFailure gf;material_refused=!m->create_material(mf)&&mf.kind==RetailRendererMaterialError::wrong_thread;geometry_refused=!g->create_geometry(gf)&&gf.kind==RetailRendererGeometryError::wrong_thread;});child_thread.join();
    check(material_refused&&geometry_refused&&m->active_count()==0&&g->active_count()==0,"both real stores reject foreign-thread child creation");
}
}
int main(int argc,char** argv)try{
    check(argc==2,"existing native asset volume required");std::puts("NATIVE_RENDERER_WORLD_STORES_READY");
    const std::filesystem::path path=argv[1];ordinary_lifetime(path);ordered_unwind(path);reject_mismatched_slot(path);wrong_slot_and_thread(path);
    const auto ct=construction_allocations(path);construction_failures(path,ct);
    const auto mt=child_allocations<Material>(path),gt=child_allocations<Geometry>(path);
    child_failures<Material>(path,mt);child_failures<Geometry>(path,gt);
    child_observers<Material>(path,mt);child_observers<Geometry>(path,gt);
    std::printf("PASS_NATIVE_RENDERER_WORLD_STORES %u checks; constructor cuts %u; Material cuts %u; Geometry cuts %u; allocation observers %u; native stores only; full Geometry producer/EngineStart/gameplay OPEN\n",checks,construction_cuts,material_cuts,geometry_cuts,observations);return 0;
}catch(const std::exception& e){fail_cut=probe_cut=-1;allocation_probe=nullptr;std::fprintf(stderr,"FAIL native renderer world stores: %s\n",e.what());return 1;}
