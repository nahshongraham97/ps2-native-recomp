#include "mka/retail_render_definitions.hpp"
#include <new>
#include <utility>

namespace mka::retail {
namespace {
bool reject(RetailRenderDefinitionsFailure& failure,RetailRenderDefinitionsError kind,
    const char* operation) noexcept {
    failure.kind=kind;failure.operation=operation;return false;
}
struct Busy {
    bool& flag;
    const bool& retired;
    std::vector<RetailPendingRenderDefinition>& values;
    Busy(bool& f,const bool& r,std::vector<RetailPendingRenderDefinition>& v)noexcept
        :flag(f),retired(r),values(v){flag=true;}
    ~Busy(){flag=false;if(retired)values.clear();}
};
bool admitted(const RetailPendingRenderDefinition& value,RetailRenderDefinitionsFailure& failure) noexcept {
    using Kind=RetailRenderDefinitionKind;
    using Recipe=RetailRenderDefinitionTemplate;
    switch(value.kind) {
    case Kind::source_kind_one:case Kind::source_kind_two:break;
    default:return reject(failure,RetailRenderDefinitionsError::unknown_kind,"pending render definition kind is unbound");
    }
    switch(value.recipe_template) {
    case Recipe::startup_a:case Recipe::startup_b:case Recipe::startup_c:case Recipe::startup_d:break;
    default:return reject(failure,RetailRenderDefinitionsError::unknown_template,"pending render definition template is unbound");
    }
    //12644C..126524 constructs these independent keyed rows. The two final
    // rows share a recipe but are distinct definitions. Parent is zero in all.
    constexpr std::array<RetailPendingRenderDefinition,5> known{{
        {2u,0u,Kind::source_kind_two,Recipe::startup_a},
        {0x10026u,0u,Kind::source_kind_one,Recipe::startup_b},
        {0x10006u,0u,Kind::source_kind_one,Recipe::startup_c},
        {0x1001u,0u,Kind::source_kind_one,Recipe::startup_d},
        {1u,0u,Kind::source_kind_one,Recipe::startup_d}}};
    for(const auto& row:known)if(value==row)return true;
    return reject(failure,RetailRenderDefinitionsError::unsupported_definition,
        "pending render definition is outside proved startup profile");
}
} // namespace

NativeRetailRenderDefinitions::NativeRetailRenderDefinitions(
    const std::shared_ptr<NativeRetailGameSession>& session,
    const std::shared_ptr<NativeRetailRendererCore>& core) noexcept
    :session_(session),core_(core){}

bool NativeRetailRenderDefinitions::validate_owners(
    const std::shared_ptr<NativeRetailGameSession>& session,
    const std::shared_ptr<NativeRetailRendererCore>& core,
    RetailRenderDefinitionsFailure& failure) noexcept {
    if(!session||!core)
        return reject(failure,RetailRenderDefinitionsError::owner,"render definitions require actual Session and Core");
    if(!session->validate_current_thread(failure.session))
        return reject(failure,RetailRenderDefinitionsError::wrong_thread,"render definitions require Session owner thread");
    const auto actual=session->renderer_core(failure.session);
    if(actual!=core||!core->same_session(session))
        return reject(failure,RetailRenderDefinitionsError::foreign_owner,"render definitions require the Session's actual Core identity");
    // Core grants this class narrow access to its no-allocation admission.
    // A registered() snapshot would itself add allocator callouts to this guard.
    if(!core->access(failure.core))
        return reject(failure,RetailRenderDefinitionsError::core,failure.core.operation);
    return true;
}

std::shared_ptr<NativeRetailRenderDefinitions> NativeRetailRenderDefinitions::create(
    const std::shared_ptr<NativeRetailGameSession>& session_argument,
    const std::shared_ptr<NativeRetailRendererCore>& core_argument,
    RetailRenderDefinitionsFailure& failure) noexcept {
    const auto session=session_argument;
    const auto core=core_argument;
    failure={};
    if(!validate_owners(session,core,failure))return {};
    try {
        auto result=std::shared_ptr<NativeRetailRenderDefinitions>(new NativeRetailRenderDefinitions(session,core));
        // Host object/control-block allocation is a callout. Revalidate before
        // returning an unpublished candidate to its owning Core.
        if(!validate_owners(session,core,failure))return {};
        return result;
    }catch(const std::bad_alloc&){
        reject(failure,RetailRenderDefinitionsError::allocation,"render definition owner allocation");
    }catch(...){
        reject(failure,RetailRenderDefinitionsError::native_exception,"render definition owner construction");
    }
    return {};
}

bool NativeRetailRenderDefinitions::validate(const Retained& keep,RetailRenderDefinitionsFailure& failure)const noexcept {
    if(std::this_thread::get_id()!=thread_)
        return reject(failure,RetailRenderDefinitionsError::wrong_thread,"render definition owner thread required");
    if(retired_)
        return reject(failure,RetailRenderDefinitionsError::retired,"render definition owner retired");
    if(!keep.self||keep.self.get()!=this||session_.lock()!=keep.session||core_.lock()!=keep.core)
        return reject(failure,RetailRenderDefinitionsError::owner,"render definition lifetime identity changed");
    return validate_owners(keep.session,keep.core,failure);
}

std::optional<NativeRetailRenderDefinitions::Retained> NativeRetailRenderDefinitions::retain(
    RetailRenderDefinitionsFailure& failure)const noexcept {
    Retained keep{weak_from_this().lock(),session_.lock(),core_.lock()};
    failure={};
    if(!validate(keep,failure))return {};
    if(busy_){reject(failure,RetailRenderDefinitionsError::reentrant,"render definition operation is active");return {};}
    return keep;
}

bool NativeRetailRenderDefinitions::append(const RetailPendingRenderDefinition& argument,
    RetailRenderDefinitionsFailure& failure) noexcept {
    const auto input=argument;
    const auto keep=retain(failure);if(!keep)return false;
    const auto phase_open=[&]() noexcept {
        if(!keep->core->sealed_&&!keep->core->busy_)return true;
        failure.core.kind=RetailRendererCoreError::registration_closed;
        failure.core.operation="active render definition insertion after Core construction is unbound";
        return reject(failure,RetailRenderDefinitionsError::core,failure.core.operation);
    };
    if(!phase_open())return false;
    if(!admitted(input,failure))return false;
    for(const auto& row:definitions_)if(row.key==input.key)
        return reject(failure,RetailRenderDefinitionsError::duplicate_key,"pending render definition key is already registered");
    Busy guard(busy_,retired_,definitions_);
    try {
        auto staged=definitions_;
        staged.push_back(input);
        if(!validate(*keep,failure))return false;
        if(!phase_open())return false;
        definitions_.swap(staged);
        return true;
    }catch(const std::bad_alloc&){
        return reject(failure,RetailRenderDefinitionsError::allocation,"pending render definition append allocation");
    }catch(...){
        return reject(failure,RetailRenderDefinitionsError::native_exception,"pending render definition append");
    }
}

std::optional<RetailRenderDefinitionsObservation> NativeRetailRenderDefinitions::observe(
    RetailRenderDefinitionsFailure& failure)const noexcept {
    const auto keep=retain(failure);if(!keep)return {};
    Busy guard(busy_,retired_,definitions_);
    try {
        RetailRenderDefinitionsObservation snapshot{definitions_,rights_};
        if(!validate(*keep,failure))return {};
        return snapshot;
    }catch(const std::bad_alloc&){
        reject(failure,RetailRenderDefinitionsError::allocation,"render definition observation allocation");
    }catch(...){
        reject(failure,RetailRenderDefinitionsError::native_exception,"render definition observation");
    }
    return {};
}

std::optional<RetailPendingRenderDefinition> NativeRetailRenderDefinitions::find(std::uint32_t key,
    RetailRenderDefinitionsFailure& failure)const noexcept {
    const auto keep=retain(failure);if(!keep)return {};
    Busy guard(busy_,retired_,definitions_);
    std::optional<RetailPendingRenderDefinition> result;
    for(const auto& row:definitions_)if(row.key==key){result=row;break;}
    if(!validate(*keep,failure))return {};
    return result;
}

bool NativeRetailRenderDefinitions::require_rights(RetailRenderRightsProfile profile,
    RetailRenderDefinitionsFailure& failure)const noexcept {
    const auto keep=retain(failure);if(!keep)return false;
    switch(profile) {
    case RetailRenderRightsProfile::material:
        return reject(failure,RetailRenderDefinitionsError::unbound_rights,"required native Material render-rights assignment is unbound");
    case RetailRenderRightsProfile::atomic:
        return reject(failure,RetailRenderDefinitionsError::unbound_rights,"required native Atomic render-rights assignment is unbound");
    case RetailRenderRightsProfile::world_leaf_sector:
        return reject(failure,RetailRenderDefinitionsError::unbound_rights,"required native World leaf-sector render-rights assignment is unbound");
    default:
        return reject(failure,RetailRenderDefinitionsError::unknown_rights_profile,"native render-rights object profile is unbound");
    }
}

void NativeRetailRenderDefinitions::retire() noexcept {
    retired_=true;
    if(!busy_)definitions_.clear();
}
} // namespace mka::retail
