#include "native_typed_retail_v2.hpp"

#include <cstdio>
#include <stdexcept>
#include <thread>

using namespace mka::retail;
using namespace mka::retail::generated_v2;

namespace {
void check(bool ok, const char* msg) {
    if (!ok) throw std::runtime_error(msg);
}
} // namespace

int main() {
    try {
        RetailGameSessionFailure failure;
        auto session = NativeRetailGameSession::create(failure);
        check(bool(session), "create NativeRetailGameSession");

        // Verify lifted scalar_mode getter/setter (0x00185cb0, 0x00185cc0) and
        // newly unlocked open-frontier Wave-2 caller fn_00342fb0 ((mode ^ 14) < 1)
        for (const std::int32_t mode : {-1, 0, 1, 7, 13, 14, 15, 17}) {
            check(fn_00185cc0(*session, failure, static_cast<std::uint32_t>(mode)), "fn_00185cc0 store scalar_mode");
            const auto got = fn_00185cb0(*session, failure);
            check(got.has_value() && static_cast<std::int32_t>(*got) == mode, "fn_00185cb0 read scalar_mode");
            const auto is_14 = fn_00342fb0(*session, failure);
            const std::uint32_t expected = (mode == 14) ? 1u : 0u;
            check(is_14.has_value() && *is_14 == expected, "fn_00342fb0 scalar_mode == 14 match");
        }

        // Cross-thread safety: foreign thread must fail closed without mutating session
        check(fn_00185cc0(*session, failure, 14u), "set known mode 14");
        bool foreign_refused = false;
        std::thread([&] {
            RetailGameSessionFailure f2;
            foreign_refused = !fn_00342fb0(*session, f2).has_value() && f2.kind == RetailGameSessionError::wrong_thread;
        }).join();
        check(foreign_refused, "foreign-thread fn_00342fb0 refuses by wrong_thread");
        const auto kept = fn_00342fb0(*session, failure);
        check(kept.has_value() && *kept == 1u, "foreign-thread refusal preserved scalar_mode == 14");

        std::puts("PASS test_native_typed_v2_retail: strict Stage-B + live session scalar_mode/open-frontier checks passed");
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "FAIL test_native_typed_v2_retail: %s\n", e.what());
        return 1;
    }
}
