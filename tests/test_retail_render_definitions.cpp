#include "mka/retail_render_definitions.hpp"
#include "mka/retail_memory_owners.hpp"
#include "mka/retail_renderer_matrix.hpp"
#include "mka/retail_renderer_transforms.hpp"
#include <array>
#include <atomic>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <stdexcept>
#include <string_view>
#include <thread>

using namespace mka::retail;
namespace {
thread_local int allocation_cut=-1;
thread_local void(*allocation_callout)(){};
unsigned checks{},allocation_failures{},birth_allocation_failures{};
std::atomic<std::ptrdiff_t> host_live_allocations{};
bool allow_constructor_refusal{};
void check(bool okay,const char* text){++checks;if(!okay)throw std::runtime_error(text);}
}
void* operator new(std::size_t bytes){
    if(allocation_cut==0){allocation_cut=-1;throw std::bad_alloc();}
    if(allocation_cut>0)--allocation_cut;
    auto* result=std::malloc(bytes?bytes:1);if(!result)throw std::bad_alloc();
    ++host_live_allocations;
    if(const auto call=allocation_callout){allocation_callout=nullptr;call();}
    return result;
}
void operator delete(void* value)noexcept{if(value){--host_live_allocations;std::free(value);}}
void operator delete(void* value,std::size_t)noexcept{::operator delete(value);}

namespace {
using Kind=RetailRenderDefinitionKind;
using Recipe=RetailRenderDefinitionTemplate;
// Independent source table:12644C..126524 and pre-implementation
// STARTUP_DEFINITIONS01 / PIPELINE_REGISTRATION_SOURCE_CONTRACT01.
// This is pending registration data, not an original-execution/GPU result.
constexpr std::array<RetailPendingRenderDefinition,5> expected{{
    {2u,0u,Kind::source_kind_two,Recipe::startup_a},
    {0x10026u,0u,Kind::source_kind_one,Recipe::startup_b},
    {0x10006u,0u,Kind::source_kind_one,Recipe::startup_c},
    {0x1001u,0u,Kind::source_kind_one,Recipe::startup_d},
    {1u,0u,Kind::source_kind_one,Recipe::startup_d}}};
constexpr std::array<RetailRenderRightsRegistration,3> expected_rights{{
    {RetailRenderRightsProfile::material,RetailRenderRightsBinding::required_unbound},
    {RetailRenderRightsProfile::atomic,RetailRenderRightsBinding::required_unbound},
    {RetailRenderRightsProfile::world_leaf_sector,RetailRenderRightsBinding::required_unbound}}};

struct Fixture {
    std::shared_ptr<NativeRetailGameSession> session;
    std::unique_ptr<NativeRetailMemoryOwners> memory;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator;
    std::shared_ptr<NativeRetailRendererCore> core;
    std::shared_ptr<NativeRetailRenderDefinitions> catalogue;
    explicit Fixture(const std::filesystem::path& volume,bool prepare=true){
        RetailGameSessionFailure sf;session=NativeRetailGameSession::create(sf);
        check(bool(session),"actual Session birth");
        RetailMemoryOwnerFailure mf;memory=NativeRetailMemoryOwners::create(mf);
        check(bool(memory),"actual native memory owners");
        RetailRendererAllocatorFailure af;allocator=NativeRetailRendererAllocatorService::create(*memory,af);
        check(bool(allocator),"actual Permanent allocator");
        mka::content::ContentVolumeFailure vf;auto content=mka::content::NativeContentVolume::open(volume,vf);
        check(bool(content),"actual read-only native content volume");
        RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(session,allocator,*content,cf);
        check(bool(core),"actual same-Session renderer Core");
        const auto initialized=core->initialize_core(cf);
        check(initialized&&*initialized,"actual CoreInit metadata with production object-extension registration");
        if(prepare){catalogue=core->initialize_game_render_definitions(cf);check(bool(catalogue),"actual Core-owned pending catalogue birth");}
    }
};
RetailRenderDefinitionsObservation snapshot(const std::shared_ptr<NativeRetailRenderDefinitions>& owner){
    RetailRenderDefinitionsFailure f;auto result=owner->observe(f);
    check(result&&f.kind==RetailRenderDefinitionsError::none,"actual pending catalogue observation");return std::move(*result);
}
void unchanged(const std::shared_ptr<NativeRetailRenderDefinitions>& owner,const RetailRenderDefinitionsObservation& before){
    const auto now=snapshot(owner);check(now.definitions==before.definitions&&now.rights==before.rights,"refusal preserves complete pending catalogue");
}
std::size_t metadata_count(NativeRetailRendererCore& core){
    RetailRendererCoreFailure f;const auto rows=core.registered(f);
    check(bool(rows),"actual Core metadata observation");return rows->size();
}
void birth_allocation_rollback(const std::filesystem::path& volume){
    bool observed_success=false;
    for(int cut=0;cut<32&&!observed_success;++cut){
        Fixture f(volume,false);RetailRendererCoreFailure cf;RetailMemoryOwnerFailure mf;
        check(metadata_count(*f.core)==14,"unprepared Core has fourteen base metadata rows");
        const auto before=f.memory->observe(RetailMemoryRole::permanent,mf);
        check(bool(before),"actual Permanent allocation statistics before catalogue birth");
        const auto host_before=host_live_allocations.load();
        allocation_cut=cut;auto result=f.core->initialize_game_render_definitions(cf);allocation_cut=-1;
        if(!result){
            ++birth_allocation_failures;
            check(cf.kind!=RetailRendererCoreError::none,"catalogue birth allocation failure is named");
            check(!f.core->game_render_definitions(cf)&&cf.kind==RetailRendererCoreError::owner,"failed birth leaves no published Core catalogue");
            check(metadata_count(*f.core)==14,"failed birth removes transient131 Core metadata row");
            const auto after=f.memory->observe(RetailMemoryRole::permanent,mf);
            check(after&&after->heap.live_allocations==before->heap.live_allocations&&after->heap.actual_live_allocations==before->heap.actual_live_allocations&&after->heap.inflight_allocations==before->heap.inflight_allocations,"failed birth returns actual Permanent allocation records to baseline");
            check(host_live_allocations.load()==host_before,"failed birth releases transient owner and control-block host allocations");
            result=f.core->initialize_game_render_definitions(cf);
            check(bool(result),"unfaulted catalogue birth retries after every observed allocation failure");
        }else observed_success=true;
        f.catalogue=result;
        check(metadata_count(*f.core)==15&&f.core->game_render_definitions(cf)==result,"successful birth publishes exactly one actual131 entry and owner");
        check(snapshot(result).definitions.empty(),"successful birth keeps definitions pending and empty");
    }
    check(observed_success&&birth_allocation_failures>0,"bounded32-cut search observed actual birth failures followed by success");
}

NativeRetailRenderDefinitions* nested_owner{};
bool nested_observe_refused{},nested_append_refused{},nested_find_refused{};
void reentry(){
    RetailRenderDefinitionsFailure f;
    nested_observe_refused=!nested_owner->observe(f)&&f.kind==RetailRenderDefinitionsError::reentrant;
    nested_append_refused=!nested_owner->append(expected[4],f)&&f.kind==RetailRenderDefinitionsError::reentrant;
    nested_find_refused=!nested_owner->find(expected[0].key,f)&&f.kind==RetailRenderDefinitionsError::reentrant;
}
std::shared_ptr<NativeRetailGameSession>* release_session{};
std::shared_ptr<NativeRetailRendererCore>* release_core{};
std::shared_ptr<NativeRetailRenderDefinitions>* release_catalogue{};
std::weak_ptr<NativeRetailGameSession> session_witness;
std::weak_ptr<NativeRetailRendererCore> core_witness;
std::weak_ptr<NativeRetailRenderDefinitions> catalogue_witness;
bool callout_kept_owners{};
NativeRetailRendererCore* phase_core{};
bool callout_constructor_refused{};
void close_registration_phase(){
    RetailRendererCoreFailure f;
    allow_constructor_refusal=true;
    callout_constructor_refused=!phase_core->construct_registered(f);
    allow_constructor_refusal=false;
}
void drop_external_owners(){
    release_catalogue->reset();release_core->reset();release_session->reset();
    callout_kept_owners=!session_witness.expired()&&!core_witness.expired()&&!catalogue_witness.expired();
}
void normal_and_refusals(const std::filesystem::path& volume){
    Fixture f(volume);RetailRendererCoreFailure cf;RetailRenderDefinitionsFailure df;
    check(f.core->game_render_definitions(cf)==f.catalogue,"Core getter returns its actual single catalogue identity");
    const auto registrations=f.core->registered(cf);
    check(registrations&&registrations->size()==15&&registrations->back().id==0x131u,"actual131 Core metadata follows fourteen base registrations");
    const auto birth=snapshot(f.catalogue);
    check(birth.definitions.empty()&&birth.rights==expected_rights,"empty pending birth with exactly three required-unbound rights profiles");
    check(!f.catalogue->find(0x12345678u,df)&&df.kind==RetailRenderDefinitionsError::none,"missing key is ordinary absence distinct from owner refusal");
    const auto again=f.core->initialize_game_render_definitions(cf);
    check(!again&&cf.kind!=RetailRendererCoreError::none&&std::string_view(cf.operation).find("already")!=std::string_view::npos,"repeated Core initialization refuses by name rather than replacing catalogue");
    check(f.core->game_render_definitions(cf)==f.catalogue,"repeated initialization preserves actual catalogue identity");
    for(std::size_t index=0;index<expected.size();++index){
        check(f.catalogue->append(expected[index],df)&&df.kind==RetailRenderDefinitionsError::none,"source-ordered independent startup definition append");
        const auto now=snapshot(f.catalogue);
        check(now.definitions.size()==index+1,"every append publishes one pending definition");
        for(std::size_t row=0;row<=index;++row)check(now.definitions[row]==expected[row],"source registration order and full pending fields preserved");
        check(now.rights==expected_rights,"insertion never implements or alters rights callbacks");
    }
    const auto all=snapshot(f.catalogue);
    check(all.definitions.size()==5,"fifth valid definition exceeds source birth capacity4 without a native quota");
    check(all.definitions[3].recipe_template==all.definitions[4].recipe_template&&all.definitions[3].key!=all.definitions[4].key,"shared template retains two independently keyed definitions");
    for(const auto& row:expected){const auto found=f.catalogue->find(row.key,df);check(found&&*found==row&&df.kind==RetailRenderDefinitionsError::none,"find returns independent full source row");}
    auto copy=all;copy.definitions[0].key=0xdeadbeefu;
    unchanged(f.catalogue,all);
    for(const auto& row:expected){check(!f.catalogue->append(row,df)&&df.kind==RetailRenderDefinitionsError::duplicate_key,"duplicate key refuses without definition reset");unchanged(f.catalogue,all);}
    auto invalid=expected[0];invalid.kind=static_cast<Kind>(0x7fffffffu);
    check(!f.catalogue->append(invalid,df)&&df.kind==RetailRenderDefinitionsError::unknown_kind,"unknown kind enum refuses");unchanged(f.catalogue,all);
    invalid=expected[0];invalid.recipe_template=static_cast<Recipe>(0xffffffffu);
    check(!f.catalogue->append(invalid,df)&&df.kind==RetailRenderDefinitionsError::unknown_template,"unknown recipe enum refuses");unchanged(f.catalogue,all);
    for(unsigned field=0;field<4;++field){
        invalid=expected[0];
        if(field==0)invalid.key=0x76543210u;
        if(field==1)invalid.parent_key=1u;
        if(field==2)invalid.kind=Kind::source_kind_one;
        if(field==3)invalid.recipe_template=Recipe::startup_b;
        check(!f.catalogue->append(invalid,df)&&df.kind==RetailRenderDefinitionsError::unsupported_definition,"unproved key, parent, kind or recipe pairing refuses");unchanged(f.catalogue,all);
    }
    for(const auto& rights:expected_rights){check(!f.catalogue->require_rights(rights.profile,df)&&df.kind==RetailRenderDefinitionsError::unbound_rights,"each actual registered rights profile remains named unbound");unchanged(f.catalogue,all);}
    check(!f.catalogue->require_rights(static_cast<RetailRenderRightsProfile>(3),df)&&df.kind==RetailRenderDefinitionsError::unknown_rights_profile,"unknown rights profile refuses");unchanged(f.catalogue,all);
    std::array<bool,4> wrong{};
    std::thread thread([&]{RetailRenderDefinitionsFailure other;
        wrong[0]=!f.catalogue->observe(other)&&other.kind==RetailRenderDefinitionsError::wrong_thread;
        wrong[1]=!f.catalogue->find(2u,other)&&other.kind==RetailRenderDefinitionsError::wrong_thread;
        wrong[2]=!f.catalogue->append(expected[0],other)&&other.kind==RetailRenderDefinitionsError::wrong_thread;
        wrong[3]=!f.catalogue->require_rights(RetailRenderRightsProfile::material,other)&&other.kind==RetailRenderDefinitionsError::wrong_thread;
    });thread.join();
    check(wrong==std::array{true,true,true,true},"all catalogue operations reject actual foreign thread");unchanged(f.catalogue,all);
}
void allocation_and_reentry(const std::filesystem::path& volume){
    Fixture f(volume);RetailRenderDefinitionsFailure df;
    const auto empty=snapshot(f.catalogue);
    allocation_cut=0;const bool first=f.catalogue->append(expected[0],df);allocation_cut=-1;
    check(!first&&df.kind==RetailRenderDefinitionsError::allocation,"failed first append allocation is unpublished");++allocation_failures;unchanged(f.catalogue,empty);
    check(f.catalogue->append(expected[0],df),"first append after actual allocation failure retries");
    const auto one=snapshot(f.catalogue);
    for(int cut=0;cut<2;++cut){allocation_cut=cut;const bool okay=f.catalogue->append(expected[1],df);allocation_cut=-1;
        check(!okay&&df.kind==RetailRenderDefinitionsError::allocation,"staged copy and growth allocation failures both roll back append");++allocation_failures;unchanged(f.catalogue,one);}
    allocation_cut=0;const auto failed=f.catalogue->observe(df);allocation_cut=-1;
    check(!failed&&df.kind==RetailRenderDefinitionsError::allocation,"failed observation allocation returns no partial snapshot");++allocation_failures;unchanged(f.catalogue,one);
    nested_owner=f.catalogue.get();allocation_callout=reentry;
    check(f.catalogue->append(expected[1],df),"append survives real allocator callback without nested mutation");
    check(nested_observe_refused&&nested_append_refused&&nested_find_refused,"allocation reentry sees named active-operation refusal");
    const auto two=snapshot(f.catalogue);check(two.definitions==std::vector<RetailPendingRenderDefinition>{expected[0],expected[1]},"only outer append publishes after allocation reentry");
    allocation_callout=reentry;const auto observed=f.catalogue->observe(df);
    check(observed&&nested_observe_refused&&nested_append_refused&&nested_find_refused,"observation retains immutable source during allocator reentry");nested_owner=nullptr;
}
void lifetime(const std::filesystem::path& volume){
    {Fixture f(volume);RetailRenderDefinitionsFailure df;
     check(f.catalogue->append(expected[0],df),"actual data before Session expiration");
     std::weak_ptr<NativeRetailGameSession> witness=f.session;f.session.reset();
     check(witness.expired(),"catalogue and Core weak Session links do not form a cycle");
     check(!f.catalogue->find(2u,df)&&df.kind==RetailRenderDefinitionsError::owner,"expired Session is named owner failure distinct from missing key");
     f.core.reset();
     check(!f.catalogue->observe(df)&&df.kind==RetailRenderDefinitionsError::retired,"actual Core destruction retires retained catalogue");}
    {Fixture f(volume);RetailRenderDefinitionsFailure df;
     session_witness=f.session;core_witness=f.core;catalogue_witness=f.catalogue;
     release_session=&f.session;release_core=&f.core;release_catalogue=&f.catalogue;
     auto* borrowed=f.catalogue.get();allocation_callout=drop_external_owners;
     const bool result=borrowed->append(expected[0],df);
     check(result&&callout_kept_owners,"actual append retains self, Session and Core through allocator owner release");
     check(session_witness.expired()&&core_witness.expired()&&catalogue_witness.expired(),"operation leases release after return without hidden ownership cycle");
     release_session=nullptr;release_core=nullptr;release_catalogue=nullptr;}
}
void sealed_registration(const std::filesystem::path& volume){
    Fixture f(volume);RetailRendererCoreFailure cf;RetailRenderDefinitionsFailure df;
    const auto before=snapshot(f.catalogue);
    // Explicit constructor-refusal fixture only: real Core seals and unwinds
    // its earlier base constructors. No131 activation or whole EngineOpen claim.
    allow_constructor_refusal=true;const bool constructed=f.core->construct_registered(cf);allow_constructor_refusal=false;
    check(!constructed,"explicit base-constructor refusal leaves actual Core construction phase sealed");
    check(!f.catalogue->append(expected[0],df)&&df.kind==RetailRenderDefinitionsError::core&&df.core.kind==RetailRendererCoreError::registration_closed,"sealed Core refuses unimplemented active insertion before mutation");
    unchanged(f.catalogue,before);
    Fixture during(volume);const auto original=snapshot(during.catalogue);
    phase_core=during.core.get();allocation_callout=close_registration_phase;
    const bool inserted=during.catalogue->append(expected[0],df);
    phase_core=nullptr;
    check(callout_constructor_refused&&!inserted&&df.kind==RetailRenderDefinitionsError::core&&df.core.kind==RetailRendererCoreError::registration_closed,"allocation callout closing Core phase cannot publish stale pending insertion");
    unchanged(during.catalogue,original);
}
}

namespace mka::retail::renderer_required {
// These unresolved module fixtures are NEVER successful implementations. Only
// the labelled0403 refusal above is invoked; all other constructor uses abort.
bool construct_core_plugin_0403(NativeRetailRendererCore&,RetailRendererCoreFailure& f){
    if(!allow_constructor_refusal)std::abort();f={};f.kind=RetailRendererCoreError::construction;f.operation="explicit unit0403 constructor refusal";return false;
}
void destroy_core_plugin_0403(NativeRetailRendererCore&)noexcept{std::abort();}
#define UNUSED_MODULE(ID) bool construct_core_plugin_##ID(NativeRetailRendererCore&,RetailRendererCoreFailure&){std::abort();} void destroy_core_plugin_##ID(NativeRetailRendererCore&)noexcept{std::abort();}
UNUSED_MODULE(0404) UNUSED_MODULE(0405) UNUSED_MODULE(0406) UNUSED_MODULE(0407)
UNUSED_MODULE(0408) UNUSED_MODULE(0409) UNUSED_MODULE(040a) UNUSED_MODULE(040b) UNUSED_MODULE(0412)
#undef UNUSED_MODULE
void transform_point_exact(RetailRendererPoint3&,const RetailRendererPoint3&,const RetailRendererAffine&){std::abort();}
void transform_points_exact(std::span<RetailRendererPoint3>,std::span<const RetailRendererPoint3>,const RetailRendererAffine&){std::abort();}
void transform_vector_exact(RetailRendererPoint3&,const RetailRendererPoint3&,const RetailRendererAffine&){std::abort();}
void transform_vectors_exact(std::span<RetailRendererPoint3>,std::span<const RetailRendererPoint3>,const RetailRendererAffine&){std::abort();}
bool multiply_affines_19f680(RetailRendererAffine&,const RetailRendererAffine&,const RetailRendererAffine&,RetailRendererMatrixFailure&){std::abort();}
bool classify_matrix_1a0240(RetailRendererMatrixValue&,const RetailRendererMatrixTolerances&,RetailRendererMatrixFailure&){std::abort();}
bool invert_nonidentity_matrix_1a07a0(RetailRendererMatrixValue&,const RetailRendererMatrixValue&,RetailRendererMatrixFailure&){std::abort();}
}
int main(int argc,char** argv)try{
    std::puts("NATIVE_RENDER_DEFINITIONS_READY");std::fflush(stdout);
    check(argc==2,"requires one read-only native asset volume argument");
    normal_and_refusals(argv[1]);birth_allocation_rollback(argv[1]);allocation_and_reentry(argv[1]);lifetime(argv[1]);sealed_registration(argv[1]);
    std::printf("PASS_NATIVE_RENDER_DEFINITIONS %u checks; five pending source definitions; three unbound rights profiles; %u append/observation allocation failures; %u birth allocation failures; no activation/GPU claim\n",checks,allocation_failures,birth_allocation_failures);
    return 0;
}catch(const std::exception& e){
    allocation_cut=-1;allocation_callout=nullptr;std::fprintf(stderr,"FAIL native render definitions: %s\n",e.what());return 1;
}
