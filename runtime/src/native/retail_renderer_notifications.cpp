#include "mka/retail_renderer_notifications.hpp"
#include "mka/retail_game_records_values.hpp"
#include "native_typed_retail_v2.hpp"

namespace mka::retail {
namespace {
bool reject(RetailRendererNotificationFailure& failure,
    RetailRendererNotificationError kind, const char* operation) noexcept {
    failure.kind=kind;
    failure.operation=operation;
    return false;
}

RetailGameRecordsValues* values(
    const std::shared_ptr<NativeRetailGameSession>& session,
    RetailRendererNotificationFailure& failure) noexcept {
    if(!session) {
        reject(failure,RetailRendererNotificationError::missing_session,
            "renderer notifications require actual Session ownership");
        return nullptr;
    }
    auto* result=session->game_records_values(failure.session);
    if(!result)
        reject(failure,RetailRendererNotificationError::session,
            "renderer notifications require Session owner thread and game-record values");
    return result;
}
} // namespace

bool register_retail_renderer_notifications_225d40(
    const std::shared_ptr<NativeRetailGameSession>& session_argument,
    RetailRendererNotificationFailure& failure) noexcept {
    const auto session=session_argument;
    failure={};
    auto* state=values(session,failure);
    if(!state)return false;
    state->renderer_notification_registration=
        RetailRendererNotificationRegistration::scene_poll_225d50;
    return true;
}

bool set_retail_renderer_source_flag_225da0(
    const std::shared_ptr<NativeRetailGameSession>& session_argument,
    RetailRendererNotificationFailure& failure) noexcept {
    const auto session=session_argument;
    failure={};
    auto* state=values(session,failure);
    if(!state)return false;
    if(!generated_v2::fn_00225da0(*session,failure.session))
        return reject(failure,RetailRendererNotificationError::session,
            "225DA0 transformed native Session store failed");
    return true;
}

bool poll_retail_renderer_notifications_225d50(
    const std::shared_ptr<NativeRetailGameSession>& session_argument,
    RetailRendererNotificationFailure& failure) noexcept {
    const auto session=session_argument;
    failure={};
    auto* state=values(session,failure);
    if(!state)return false;
    switch(state->renderer_notification_registration) {
    case RetailRendererNotificationRegistration::none:
        return reject(failure,RetailRendererNotificationError::unregistered,
            "225D50 notification dispatch requires actual225D40 registration");
    case RetailRendererNotificationRegistration::scene_poll_225d50:
        break;
    default:
        return reject(failure,RetailRendererNotificationError::unsupported_registration,
            "renderer notification callback identity is unbound");
    }
    //225D60 BNEL skips the store unless the complete source word equals1.
    //225D68 ORI2 and225D70 SW precede the no-effect163CC0 call.
    if(state->renderer_notice==1u)state->renderer_notice|=2u;
    return true;
}
} // namespace mka::retail
