#include "mka/retail_render_definitions.hpp"
#include "mka/retail_memory_owners.hpp"
#include "mka/retail_renderer_texture_dictionaries.hpp"
#include "mka/retail_renderer_materials.hpp"
#include "mka/retail_renderer_geometry.hpp"
#include "mka/retail_renderer_world.hpp"
#include <array>
#include <cstdlib>
#include <new>
#include <cstdio>
#include <filesystem>
#include <stdexcept>
#include <string_view>

using namespace mka::retail;
namespace {thread_local void(*allocation_probe)(){};}
void* operator new(std::size_t bytes){
    auto* result=std::malloc(bytes?bytes:1);if(!result)throw std::bad_alloc();
    if(const auto probe=allocation_probe){allocation_probe=nullptr;probe();}
    return result;
}
void operator delete(void* value)noexcept{std::free(value);}
void operator delete(void* value,std::size_t)noexcept{std::free(value);}
namespace {
unsigned checks{};
void check(bool value,const char* text){++checks;if(!value)throw std::runtime_error(text);}
constexpr const char* required0409="0409: native pipeline allocation/context 1C4A80 is unbound";
constexpr const char* mixed_profiles="retail and diagnostic Core construction profiles cannot mix";
struct Fixture {
    std::shared_ptr<NativeRetailGameSession> session;
    std::unique_ptr<NativeRetailMemoryOwners> memory;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator;
    std::shared_ptr<NativeRetailRendererCore> core;
    explicit Fixture(const std::filesystem::path& volume){
        RetailGameSessionFailure sf;session=NativeRetailGameSession::create(sf);check(bool(session),"actual Session");
        RetailMemoryOwnerFailure mf;memory=NativeRetailMemoryOwners::create(mf);check(bool(memory),"actual native memory owners");
        RetailRendererAllocatorFailure af;allocator=NativeRetailRendererAllocatorService::create(*memory,af);check(bool(allocator),"actual Permanent allocator");
        mka::content::ContentVolumeFailure vf;auto content=mka::content::NativeContentVolume::open(volume,vf);check(bool(content),"actual read-only asset volume");
        RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(session,allocator,*content,cf);check(bool(core),"actual Core identity");
        const auto result=core->initialize_core(cf);check(result&&*result,"real default CoreInit metadata without factory fixtures");
    }
};
std::array<std::uint32_t,14> counts(NativeRetailRendererCore& core){
    RetailRendererCoreFailure f;
    const std::array observed{core.error_domain_count(f),core.matrix_domain_count(f),core.module_040d_count(f),
        core.module_0401_count(f),core.module_0403_count(f),core.module_0404_count(f),core.module_0405_count(f),
        core.module_0406_count(f),core.module_0407_count(f),core.module_0408_count(f),core.module_0409_count(f),
        core.module_0412_count(f),core.module_040a_count(f),core.module_040b_count(f)};
    std::array<std::uint32_t,14> result{};
    for(std::size_t i=0;i<result.size();++i){check(bool(observed[i]),"actual module count observation");result[i]=*observed[i];}
    return result;
}
void empty(NativeRetailRendererCore& core){
    check(counts(core)==std::array<std::uint32_t,14>{},"all actual module counters return to zero");
    check(!core.native_plugins_constructed()&&!core.diagnostic_services_constructed(),"no complete construction profile is claimed");
}
void retail_refusal(const std::filesystem::path& volume){
    Fixture f(volume);RetailRendererCoreFailure cf;empty(*f.core);
    check(!f.core->construct_registered(cf)&&cf.kind==RetailRendererCoreError::unbound_factory&&std::string_view(cf.operation)==required0409,"real retail construction stops at exact required0409 effect");
    empty(*f.core);
    check(!f.core->frames(cf)&&!f.core->images(cf)&&!f.core->rasters(cf)&&!f.core->textures(cf)&&!f.core->texture_dictionaries(cf)&&!f.core->materials(cf)&&!f.core->world_module(cf)&&!f.core->geometry(cf),"failed retail prefix unwinds prior services and creates no diagnostic owners");
    check(!f.core->construct_diagnostic_services(cf)&&cf.kind==RetailRendererCoreError::registration_closed&&std::string_view(cf.operation)==mixed_profiles,"failed retail profile cannot switch to diagnostic construction");
    check(f.core->destroy_constructed(cf),"empty failed retail prefix cleanup");
    check(!f.core->construct_diagnostic_services(cf)&&cf.kind==RetailRendererCoreError::registration_closed,"failed retail profile remains sticky after teardown");
    check(!f.core->construct_registered(cf)&&cf.kind==RetailRendererCoreError::unbound_factory&&std::string_view(cf.operation)==required0409,"same retail profile may retry but still requires actual0409");
    empty(*f.core);
}
void direct_required_refusals(const std::filesystem::path& volume){
    Fixture f(volume);RetailRendererCoreFailure cf;
    using Construct=bool(*)(NativeRetailRendererCore&,RetailRendererCoreFailure&);
    struct Row {Construct construct;const char* operation;};
    const std::array<Row,4> required{{
        {renderer_required::construct_core_plugin_0409,required0409},
        {renderer_required::construct_core_plugin_040a,"040a: native vertex/pipeline staging 1C49B0 is unbound"},
        {renderer_required::construct_core_plugin_040b,"040b: native resource-entry lifetime 1A1B30 is unbound"},
        {renderer_required::construct_core_plugin_0412,"0412: native pool owner 1A3DF0 is unbound"}}};
    for(const auto& row:required){
        check(!row.construct(*f.core,cf)&&cf.kind==RetailRendererCoreError::unbound_factory&&std::string_view(cf.operation)==row.operation,"direct source-required factory refuses its actual missing effect");
        empty(*f.core);
    }
    // A direct refused constructor did not select a Core construction profile.
    check(f.core->construct_diagnostic_services(cf),"fresh Core may explicitly choose diagnostic profile after side-effect-free required refusals");
    check(f.core->diagnostic_services_constructed()&&!f.core->native_plugins_constructed(),"direct refusal cannot manufacture native source construction");
    check(f.core->destroy_constructed(cf),"actual effective diagnostic destructors clean direct-refusal control");empty(*f.core);
    // Required destructors are intentionally never called: no corresponding
    // source-required construction succeeded.
}
NativeRetailRendererCore* probe_core{};
bool nested_retail_refused{},nested_registration_refused{},nested_world_refused{};
bool probe_construct(NativeRetailRendererCore&,RetailRendererCoreFailure&){std::abort();}
void probe_destroy(NativeRetailRendererCore&)noexcept{std::abort();}
void probe_preparation(){
    RetailRendererCoreFailure f;
    nested_retail_refused=!probe_core->construct_registered(f)&&f.kind==RetailRendererCoreError::reentrant;
    nested_registration_refused=!probe_core->register_factory({0x7fff1234u,0},{probe_construct,probe_destroy},f)&&f.kind==RetailRendererCoreError::reentrant;
    nested_world_refused=!renderer_diagnostic::construct_world(*probe_core,f)&&f.kind==RetailRendererCoreError::reentrant;
}
void probe_nested_world(){
    RetailRendererCoreFailure f;
    nested_world_refused=!renderer_diagnostic::construct_world(*probe_core,f)&&f.kind==RetailRendererCoreError::reentrant;
}
std::shared_ptr<NativeRetailGameSession>* release_session{};
std::shared_ptr<NativeRetailRendererCore>* release_core{};
std::weak_ptr<NativeRetailGameSession> session_witness;
std::weak_ptr<NativeRetailRendererCore> core_witness;
bool retained_during_direct_allocation{};
void probe_release_owners(){
    release_session->reset();release_core->reset();
    retained_during_direct_allocation=!session_witness.expired()&&!core_witness.expired();
}
void allocation_controls(const std::filesystem::path& volume){
    {
        Fixture f(volume);RetailRendererCoreFailure cf;probe_core=f.core.get();
        nested_retail_refused=nested_registration_refused=nested_world_refused=false;
        allocation_probe=probe_preparation;
        const bool completed=f.core->construct_diagnostic_services(cf);allocation_probe=nullptr;probe_core=nullptr;
        check(completed&&nested_retail_refused&&nested_registration_refused&&nested_world_refused,
            "construction preparation rejects nested retail registration and direct service before any callback");
        const auto rows=f.core->registered(cf);check(rows&&rows->size()==14,"preparation callout cannot grow the source registry");
        check(f.core->diagnostic_services_constructed()&&!f.core->native_plugins_constructed(),"preparation callout cannot overwrite the selected profile");
        check(f.core->destroy_constructed(cf),"preparation control tears down actual effective callbacks");empty(*f.core);
    }
    {
        Fixture f(volume);RetailRendererCoreFailure cf;probe_core=f.core.get();nested_world_refused=false;
        allocation_probe=probe_nested_world;
        const bool completed=renderer_diagnostic::construct_world(*f.core,cf);allocation_probe=nullptr;probe_core=nullptr;
        check(completed&&nested_world_refused,"direct service allocation rejects recursive publication of the same service");
        check(f.core->module_0412_count(cf)==1,"recursive allocation does not duplicate the diagnostic service count");
        renderer_diagnostic::destroy_world(*f.core);empty(*f.core);
    }
    {
        Fixture f(volume);RetailRendererCoreFailure cf;
        session_witness=f.session;core_witness=f.core;auto* borrowed=f.core.get();
        release_session=&f.session;release_core=&f.core;retained_during_direct_allocation=false;
        allocation_probe=probe_release_owners;
        const bool completed=renderer_diagnostic::construct_world(*borrowed,cf);allocation_probe=nullptr;
        check(completed&&retained_during_direct_allocation,"direct service construction retains actual Session and Core through allocator owner release");
        check(session_witness.expired()&&core_witness.expired(),"direct service operation lease has no hidden owner cycle");
        release_session=nullptr;release_core=nullptr;
    }
}
void diagnostic_lifetime(const std::filesystem::path& volume){
    Fixture f(volume);RetailRendererCoreFailure cf;
    check(f.core->construct_diagnostic_services(cf),"actual diagnostic host services construct without factory fixtures");
    check(f.core->diagnostic_services_constructed()&&!f.core->native_plugins_constructed(),"diagnostic success is explicitly separate from native source success");
    const auto before=counts(*f.core);
    for(const auto count:before)check(count==1,"diagnostic profile owns one actual instance of each module");
    auto dictionaries=f.core->texture_dictionaries(cf);auto materials=f.core->materials(cf);
    auto geometry=f.core->geometry(cf);auto worlds=f.core->world_module(cf);
    check(dictionaries&&materials&&geometry&&worlds,"all four preserved actual diagnostic services are available");
    RetailRendererTextureDictionaryFailure df;RetailRendererMaterialFailure mf;
    RetailRendererGeometryFailure gf;RetailRendererWorldFailure wf;
    const auto dictionary=dictionaries->create_dictionary({"profile component"},df);
    const auto material=materials->create_material({},mf);
    const auto shape=geometry->create_geometry(gf);const auto world=worlds->create_world(wf);
    check(dictionary&&material&&shape&&world,"create real resources in all four diagnostic services");
    auto world_owner=worlds->resolve_world(*world,wf);check(bool(world_owner),"actual World resource identity before cleanup");
    check(dictionaries->set_current_dictionary(*dictionary,df),"actual diagnostic dictionary current selection");
    check(dictionaries->active_count()==1&&materials->active_count()==1&&geometry->active_count()==1&&worlds->active_count()==1,"real diagnostic resource counts before teardown");
    check(!f.core->construct_registered(cf)&&cf.kind!=RetailRendererCoreError::none,"active diagnostic Core cannot run retail constructors");
    check(counts(*f.core)==before&&f.core->diagnostic_services_constructed(),"rejected retail call preserves effective diagnostic owners");
    check(f.core->destroy_constructed(cf),"real teardown uses effective diagnostic destructors");empty(*f.core);
    check(dictionaries->active_count()==0&&materials->active_count()==0&&geometry->active_count()==0&&worlds->active_count()==0,"actual diagnostic teardown retires every resource record");
    check(!dictionaries->observe(*dictionary,df)&&!materials->observe(*material,mf)&&!geometry->observe(*shape,gf)&&!worlds->resolve_world(*world,wf)&&!world_owner->same_core(f.core.get()),"retained aliases cannot revive resources after actual module retirement");
    check(!f.core->construct_registered(cf)&&cf.kind==RetailRendererCoreError::registration_closed&&std::string_view(cf.operation)==mixed_profiles,"diagnostic profile cannot switch to retail after teardown");
    check(f.core->construct_diagnostic_services(cf)&&f.core->diagnostic_services_constructed()&&!f.core->native_plugins_constructed(),"same diagnostic profile reconstructs after real teardown");
    check(f.core->materials(cf)!=materials&&f.core->geometry(cf)!=geometry&&f.core->world_module(cf)!=worlds&&f.core->texture_dictionaries(cf)!=dictionaries,"reconstruction publishes fresh actual host service identities");
    check(f.core->destroy_constructed(cf),"second diagnostic lifetime tears down through effective callbacks");empty(*f.core);
}
void game_definition_boundary(const std::filesystem::path& volume){
    Fixture f(volume);RetailRendererCoreFailure cf;RetailRenderDefinitionsFailure df;
    const auto catalogue=f.core->initialize_game_render_definitions(cf);check(bool(catalogue),"actual Core-owned game-definition registration");
    using Kind=RetailRenderDefinitionKind;using Recipe=RetailRenderDefinitionTemplate;
    constexpr std::array<RetailPendingRenderDefinition,5> rows{{
        {2u,0u,Kind::source_kind_two,Recipe::startup_a},{0x10026u,0u,Kind::source_kind_one,Recipe::startup_b},
        {0x10006u,0u,Kind::source_kind_one,Recipe::startup_c},{0x1001u,0u,Kind::source_kind_one,Recipe::startup_d},
        {1u,0u,Kind::source_kind_one,Recipe::startup_d}}};
    for(const auto& row:rows)check(catalogue->append(row,df),"source-ordered five pending definitions");
    const auto before=catalogue->observe(df);check(before&&before->definitions.size()==5,"pending definitions before diagnostic refusal");
    check(!f.core->construct_diagnostic_services(cf)&&cf.kind==RetailRendererCoreError::registration_closed&&std::string_view(cf.operation)=="diagnostic services cannot replace retail game-plugin setup","actual game definitions block diagnostic override before construction effects");
    empty(*f.core);
    check(!catalogue->append(rows[0],df)&&df.kind==RetailRenderDefinitionsError::duplicate_key,"diagnostic precheck leaves registration unsealed rather than selecting a construction profile");
    check(!f.core->construct_registered(cf)&&cf.kind==RetailRendererCoreError::unbound_factory&&std::string_view(cf.operation)==required0409,"real retail profile after diagnostic precheck still reaches required0409");
    empty(*f.core);const auto after=catalogue->observe(df);
    check(after&&after->definitions==before->definitions&&after->rights==before->rights,"unreached131 constructor does not activate or retire pending definitions");
    // This uses the actual default factories and stops earlier at0409. It does
    // not claim that the later131 factory/activation path was executed.
}
}
int main(int argc,char** argv)try{
    std::puts("NATIVE_RENDERER_PROFILES_READY");std::fflush(stdout);
    check(argc==2,"requires one read-only native asset volume");
    direct_required_refusals(argv[1]);retail_refusal(argv[1]);allocation_controls(argv[1]);diagnostic_lifetime(argv[1]);game_definition_boundary(argv[1]);
    std::printf("PASS_NATIVE_RENDERER_PROFILES %u checks; actual default0409 refusal and effective diagnostic lifetimes; no factory fixtures/GPU/gameplay claim\n",checks);
    return 0;
}catch(const std::exception& e){std::fprintf(stderr,"FAIL native renderer profiles: %s\n",e.what());return 1;}
