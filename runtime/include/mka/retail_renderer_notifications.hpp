#pragma once

#include "mka/retail_game_session.hpp"
#include <memory>

namespace mka::retail {

enum class RetailRendererNotificationError {
    none, missing_session, session, unregistered, unsupported_registration
};
struct RetailRendererNotificationFailure {
    RetailRendererNotificationError kind{RetailRendererNotificationError::none};
    const char* operation{""};
    RetailGameSessionFailure session;
};

// Complete selected225D40 ->1AD1B0 registration. No EngineOpen/Start,
// completion owner or device/queue work is created by these state helpers.
bool register_retail_renderer_notifications_225d40(
    const std::shared_ptr<NativeRetailGameSession>&,
    RetailRendererNotificationFailure&) noexcept;

// Complete225DA0: set the source flag to1, without inferring its consumers.
bool set_retail_renderer_source_flag_225da0(
    const std::shared_ptr<NativeRetailGameSession>&,
    RetailRendererNotificationFailure&) noexcept;

// Dispatch the installed, known225D50 identity: notice1 becomes3; every
// other32-bit notice is unchanged. Its incoming source poll arguments are
// unused, and163CC0 has no effect. This native dispatch helper requires an
// installed known identity; the source queue's absent-callback branch belongs
// to its separately required completion procedure, not this helper.
bool poll_retail_renderer_notifications_225d50(
    const std::shared_ptr<NativeRetailGameSession>&,
    RetailRendererNotificationFailure&) noexcept;

} // namespace mka::retail
