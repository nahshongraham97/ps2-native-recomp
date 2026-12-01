#pragma once

#include <cstdint>
#include "mka/retail_profile_preferences.hpp"

namespace mka::retail {
//125BA0 consumes the three color components and the enable word. The fourth
// serialized word is preserved by273E70/273FA0; its interpretation is unbound.
// File-backed59B560..56C are all1.0 at birth, while64DEB8 is loader-zero BSS.
// These are native values, not offsets into a retained address space.
struct RetailSceneFogState {
    float red{1.0f}, green{1.0f}, blue{1.0f};
    std::uint32_t auxiliary_word{0x3f800000u};
    std::uint32_t enabled_word{};
};
// Closed native callback identity installed by actual225D40/1AD1B0. This is
// not a code address, a general callback registry or proof of device startup.
enum class RetailRendererNotificationRegistration : std::uint32_t {
    none,
    scene_poll_225d50
};
// Source-proven persistent words outside the 185EE0 reset block. Names carry
// provenance, not inferred gameplay meaning or a guest-memory access API.
struct RetailGameRecordsValues {
    std::uint32_t word_660098{};
    std::uint32_t word_6602e4{}, word_6602e8{}, word_6600a4{};
    // Same live preference owner used by1303F0 and later295660; no copies
    // of the overlapping6B6F94/98 values are kept outside this object.
    RetailProfilePreferenceValues profile_preferences;
    std::uint32_t word_64eac0{}, word_64eac4{};
    std::uint64_t word_64e318{}; // Live aggregate override, proven BSS zero birth.
    std::uint32_t word_6602ac{}, word_6602c4{}, word_6602b0{};
    std::uint32_t word_6602b4{}, word_6602b8{}, word_6602bc{};
    std::uint32_t word_6602c0{};
    std::uint32_t word_64e1f0{};
    std::uint32_t word_64debc{};
    std::uint32_t word_64e2a0{}; // 12D9C0 deferred-free phase, BSS zero.
    std::uint32_t word_64e01c{}, word_64e000{};
    std::uint32_t word_64dff4{}, word_64dff0{};
    std::uint32_t word_64dffc{}, word_64dff8{};
    std::uint32_t word_64e018{}, word_64e014{}, word_64e010{};
    std::uint32_t word_64e00c{}, word_64e008{}, word_64e004{};
    std::uint32_t word_64dfec{}, word_64dfe8{};
    std::uint32_t word_64e180{};
    std::uint32_t word_64e290{}; //1861D4 full-word clear; proved loader-zero birth.
    RetailSceneFogState scene_fog;
    // Source64E4FC/64E0DC/64E500 are loader-zero BSS. The source flag's
    // consumers remain unbound; it is not a viewport or vsync setting.
    RetailRendererNotificationRegistration renderer_notification_registration{};
    std::uint32_t renderer_source_flag{};
    std::uint32_t renderer_notice{};
};
} // namespace mka::retail
