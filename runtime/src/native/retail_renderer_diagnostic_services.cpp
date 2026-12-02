#include "mka/retail_renderer_core.hpp"
#include "mka/retail_game_session.hpp"

namespace mka::retail {
NativeRetailRendererCore::DiagnosticServiceLease::DiagnosticServiceLease(DiagnosticServiceLease&& other)noexcept
    :core_(std::exchange(other.core_,nullptr)),session_(std::move(other.session_)){}
NativeRetailRendererCore::DiagnosticServiceLease::~DiagnosticServiceLease() {
    if(core_)core_->diagnostic_factory_active_=false;
}
std::optional<NativeRetailRendererCore::DiagnosticServiceLease>
NativeRetailRendererCore::begin_diagnostic_service(std::uint32_t identity,RetailRendererCoreFailure& failure)noexcept {
    if(!access(failure))return {};
    const auto session=session_.lock();
    if(!session || session->renderer_core_.get()!=this) {
        failure={RetailRendererCoreError::owner,"diagnostic service requires actual Session Core"};return {};
    }
    if(game_render_definitions_ || world_plugins_ || skin_plugins_ || animation_types_registered_ || hanim_registered_ || construction_profile_==ConstructionProfile::retail) {
        failure={RetailRendererCoreError::registration_closed,
            "diagnostic services cannot replace a retail Core profile"};
        return {};
    }
    if(diagnostic_factory_active_ || (busy_ && active_constructor_id_!=identity)) {
        failure={RetailRendererCoreError::reentrant,
            "diagnostic service construction is already active or outside its callback slot"};
        return {};
    }
    construction_profile_=ConstructionProfile::diagnostic;
    diagnostic_factory_active_=true;
    return DiagnosticServiceLease(this,session);
}
bool NativeRetailRendererCore::construct_diagnostic_services(RetailRendererCoreFailure& failure) {
    if (!access(failure)) return false;
    if (!initialized_ || game_render_definitions_ || world_plugins_ || skin_plugins_ || animation_types_registered_ || hanim_registered_) {
        failure = {RetailRendererCoreError::registration_closed,
            "diagnostic services cannot replace retail game-plugin setup"};
        return false;
    }
    // These proved host services remain useful to component scenes. Their
    // former placement at0409/040A/040B/0412 did not implement the retail
    // callbacks. This explicit profile never selects real EngineStart success.
    const ConstructionOverride replacements[]{
        {0x409,{renderer_diagnostic::construct_texture_dictionaries,renderer_diagnostic::destroy_texture_dictionaries}},
        {0x412,{renderer_diagnostic::construct_world,renderer_diagnostic::destroy_world}},
        {0x40a,{renderer_diagnostic::construct_materials,renderer_diagnostic::destroy_materials}},
        {0x40b,{renderer_diagnostic::construct_geometry,renderer_diagnostic::destroy_geometry}}};
    return construct_with_profile(ConstructionProfile::diagnostic,replacements,failure);
}
} // namespace mka::retail
