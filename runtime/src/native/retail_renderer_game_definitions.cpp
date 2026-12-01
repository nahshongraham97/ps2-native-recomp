#include "mka/retail_renderer_core.hpp"
#include "mka/retail_render_definitions.hpp"
#include "mka/retail_game_session.hpp"
#include <new>
#include <utility>

namespace mka::retail {
namespace {
struct RegistrationBusy {
    bool& value;
    explicit RegistrationBusy(bool& flag)noexcept:value(flag){value=true;}
    ~RegistrationBusy(){value=false;}
};
bool reject(RetailRendererCoreFailure& failure,RetailRendererCoreError kind,const char* operation)noexcept {
    failure.kind=kind;failure.operation=operation;return false;
}
}

std::shared_ptr<NativeRetailRenderDefinitions>
NativeRetailRendererCore::initialize_game_render_definitions(RetailRendererCoreFailure& failure)noexcept {
    if (!access(failure)) return {};
    const auto session=session_.lock();
    if (!initialized_ || !session || session->renderer_core_.get()!=this) {
        reject(failure,RetailRendererCoreError::owner,"30E5B0 requires actual initialized Session Core");return {};
    }
    if (busy_ || sealed_ || game_render_definitions_ || construction_profile_!=ConstructionProfile::unselected) {
        reject(failure,RetailRendererCoreError::registration_closed,"30E5B0 already registered or Core registration is closed");return {};
    }
    for(const auto& entry:entries_)if(entry->spec_.id==0x131) {
        reject(failure,RetailRendererCoreError::registration_closed,"30E5B0 conflicting native131 registration");return {};
    }
    RegistrationBusy guard(busy_);
    RetailRenderDefinitionsFailure detail;
    auto pending=NativeRetailRenderDefinitions::create(session,session->renderer_core_,detail);
    if(!pending) {
        if(detail.kind==RetailRenderDefinitionsError::core)failure=detail.core;
        else reject(failure,detail.kind==RetailRenderDefinitionsError::allocation?
            RetailRendererCoreError::allocation:detail.kind==RetailRenderDefinitionsError::native_exception?
            RetailRendererCoreError::native_exception:RetailRendererCoreError::owner,detail.operation);
        return {};
    }
    const RetailRendererPluginCallbacks callbacks{
        [](NativeRetailRendererCore& core,RetailRendererCoreFailure& f){return core.activate_game_render_definitions(f);},
        [](NativeRetailRendererCore& core)noexcept{core.retire_game_render_definitions();}};
    auto allocation=allocator_->allocate(sizeof(NativeRetailRendererPluginRegistration),failure.allocator);
    if(!allocation) {
        reject(failure,RetailRendererCoreError::allocator,"30E5B0 native131 metadata allocation");return {};
    }
    try {
        auto* metadata=new(allocation->data())NativeRetailRendererPluginRegistration({0x131,0},callbacks);
        auto entry=std::shared_ptr<NativeRetailRendererPluginRegistration>(metadata,
            [heap=allocator_,storage=std::move(*allocation)](auto* object)mutable{object->~NativeRetailRendererPluginRegistration();});
        // All fallible preparation precedes publication to the real Core. The
        // Session lease keeps this Core alive through allocator observations.
        if(!access(failure) || session->renderer_core_.get()!=this)return {};
        entries_.push_back(std::move(entry));
        if(!access(failure) || session->renderer_core_.get()!=this) {
            entries_.pop_back();return {};
        }
        game_render_definitions_=std::move(pending);
        return game_render_definitions_;
    }catch(const std::bad_alloc&) {
        reject(failure,RetailRendererCoreError::allocation,"30E5B0 native131 registration ownership");
    }catch(...) {
        reject(failure,RetailRendererCoreError::native_exception,"30E5B0 native131 registration preparation");
    }
    return {};
}

std::shared_ptr<NativeRetailRenderDefinitions>
NativeRetailRendererCore::game_render_definitions(RetailRendererCoreFailure& failure)const noexcept {
    if(!access(failure))return {};
    if(!game_render_definitions_) {
        reject(failure,RetailRendererCoreError::owner,"native render definitions were not registered by30E5B0");return {};
    }
    return game_render_definitions_;
}

bool NativeRetailRendererCore::activate_game_render_definitions(RetailRendererCoreFailure& failure) {
    const auto owner=game_render_definitions(failure);if(!owner)return false;
    RetailRenderDefinitionsFailure detail;
    const auto pending=owner->observe(detail);
    if(!pending)return reject(failure,RetailRendererCoreError::construction,detail.operation);
    // Source30EA70 builds kind1 before kind2, regardless of insertion order.
    // The real five-row startup therefore first requires native key10026.
    // Registration does not produce a GPU pipeline or discharge this factory.
    for(const auto kind:{RetailRenderDefinitionKind::source_kind_one,RetailRenderDefinitionKind::source_kind_two}) {
        for(const auto& definition:pending->definitions)if(definition.kind==kind) {
            return reject(failure,RetailRendererCoreError::unbound_factory,
                definition.key==0x10026u?
                "131: native render pipeline 00010026 construction is unbound":
                "131: native render-pipeline construction is unbound");
        }
    }
    return reject(failure,RetailRendererCoreError::unbound_factory,
        "131: native activation of an empty render-definition profile is unbound");
}

void NativeRetailRendererCore::retire_game_render_definitions()noexcept {
    if(game_render_definitions_)game_render_definitions_->retire();
    game_render_definitions_.reset();
}
} // namespace mka::retail
