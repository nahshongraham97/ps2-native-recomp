from pathlib import Path
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp');p=F/'tests/test_retail_renderer_profiles.cpp';t=p.read_text()
t=t.replace('#include <array>','#include <array>\n#include <cstdlib>\n#include <new>')
marker='using namespace mka::retail;\nnamespace {'
replacement='''using namespace mka::retail;
namespace {thread_local void(*allocation_probe)(){};}
void* operator new(std::size_t bytes){
    auto* result=std::malloc(bytes?bytes:1);if(!result)throw std::bad_alloc();
    if(const auto probe=allocation_probe){allocation_probe=nullptr;probe();}
    return result;
}
void operator delete(void* value)noexcept{std::free(value);}
void operator delete(void* value,std::size_t)noexcept{std::free(value);}
namespace {'''
assert t.count(marker)==1;t=t.replace(marker,replacement)
t=t.replace('const std::array<Row,3> required{{','const std::array<Row,4> required{{\n        {renderer_required::construct_core_plugin_0409,required0409},')
marker='void diagnostic_lifetime(const std::filesystem::path& volume){'
probe='''NativeRetailRendererCore* probe_core{};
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
'''
assert t.count(marker)==1;t=t.replace(marker,probe+marker)
t=t.replace('retail_refusal(argv[1]);direct_required_refusals(argv[1]);diagnostic_lifetime(argv[1]);game_definition_boundary(argv[1]);','direct_required_refusals(argv[1]);retail_refusal(argv[1]);allocation_controls(argv[1]);diagnostic_lifetime(argv[1]);game_definition_boundary(argv[1]);')
p.write_text(t,encoding='utf-8',newline='\n');print('PROFILE_ALLOCATION_PROBES_AUTHORED')
