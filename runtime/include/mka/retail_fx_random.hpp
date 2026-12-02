#pragma once
#include <cstdint>
#include <optional>
#include <thread>

namespace mka::retail {
enum class RetailFxRandomError { none, wrong_thread };
struct RetailFxRandomFailure {
    RetailFxRandomError kind{RetailFxRandomError::none};
    const char* operation{""};
};

// The separate game particle-generator stream shared by the proved 2E2xxx /
// 2E3xxx consumers. ELF birth is ABABABAB. This is game RNG state, not a device,
// an Armory-private seed, or the 26D4A0 stream used by the rock range adapters.
// No source seed setter is admitted. Range conversion belongs to the bounded
// effect mapping; this owner makes no floating-point or whole-FX claim.
class NativeRetailFxRandom final {
public:
    NativeRetailFxRandom() noexcept = default;
    NativeRetailFxRandom(const NativeRetailFxRandom&) = delete;
    NativeRetailFxRandom& operator=(const NativeRetailFxRandom&) = delete;
    std::optional<std::uint32_t> next_unit_mantissa(
        RetailFxRandomFailure&) noexcept;
private:
    friend class NativeRetailGameSession;
    std::uint32_t state_{0xABABABABu};
    const std::thread::id owner_thread_{std::this_thread::get_id()};
};
} // namespace mka::retail
