#include "mka/retail_fx_random.hpp"

namespace mka::retail {
std::optional<std::uint32_t> NativeRetailFxRandom::next_unit_mantissa(
    RetailFxRandomFailure& failure) noexcept {
    failure = {};
    if (std::this_thread::get_id() != owner_thread_) {
        failure = {RetailFxRandomError::wrong_thread,
                   "retail shared particle random owner thread"};
        return std::nullopt;
    }
    // Original MULT low word then ADDIU; unsigned arithmetic preserves the
    // defined modulo-2^32 result. Source SRA6 followed by low23-bit extraction
    // selects precisely bits6..28, independent of sign-extension upper bits.
    state_ = state_ * 0x41C64E6Du + 0x3039u;
    return (state_ >> 6) & 0x7FFFFFu;
}
} // namespace mka::retail
