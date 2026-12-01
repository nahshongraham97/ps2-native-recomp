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

        // Verify lifted auxiliary word reset (0x0026f1e0) and increment (0x0026ed50)
        // on live NativeRetailGameSession::auxiliary_words()
        auto* aux = session->auxiliary_words(failure);
        check(aux != nullptr, "session auxiliary_words");
        aux->first = 0x12345678u;
        aux->second = 9u;
        check(fn_0026f1e0(*session, failure), "fn_0026f1e0 reset auxiliary_words");
        check(aux->first == 0u && aux->second == 0u, "fn_0026f1e0 cleared auxiliary first/second");
        const auto inc1 = fn_0026ed50(*session, failure);
        const auto inc2 = fn_0026ed50(*session, failure);
        check(inc1.has_value() && *inc1 == 0ull && inc2.has_value() && *inc2 == 0ull,
              "fn_0026ed50 returns 0");
        check(aux->second == 2u, "fn_0026ed50 incremented auxiliary_second twice");

        // Verify lifted record_word_64e1f0 reset (0x00173570) on live NativeRetailGameSession::game_records_values()
        auto* rec = session->game_records_values(failure);
        check(rec != nullptr, "session game_records_values");
        rec->word_64e1f0 = 0xCAFE1234u;
        check(fn_00173570(*session, failure), "fn_00173570 reset record_word_64e1f0");
        check(rec->word_64e1f0 == 0u, "fn_00173570 cleared record_word_64e1f0");

        // Cross-thread safety: foreign thread must fail closed without mutating session
        rec->word_64e1f0 = 0xBEEF4321u;
        check(fn_00185cc0(*session, failure, 14u), "set known mode 14");
        bool foreign_refused = false;
        std::thread([&] {
            RetailGameSessionFailure f2;
            foreign_refused = !fn_00342fb0(*session, f2).has_value() && f2.kind == RetailGameSessionError::wrong_thread;
            RetailGameSessionFailure f3;
            foreign_refused = foreign_refused && !fn_0026ed50(*session, f3).has_value() && f3.kind == RetailGameSessionError::wrong_thread;
            RetailGameSessionFailure f4;
            foreign_refused = foreign_refused && !fn_0026f1e0(*session, f4) && f4.kind == RetailGameSessionError::wrong_thread;
            RetailGameSessionFailure f5;
            foreign_refused = foreign_refused && !fn_00173570(*session, f5) && f5.kind == RetailGameSessionError::wrong_thread;
        }).join();
        check(foreign_refused, "foreign-thread v2 session calls refuse by wrong_thread");
        const auto kept = fn_00342fb0(*session, failure);
        check(kept.has_value() && *kept == 1u && aux->second == 2u && rec->word_64e1f0 == 0xBEEF4321u,
              "foreign-thread refusal preserved scalar_mode == 14, auxiliary_second == 2, and record_word_64e1f0");

        std::puts("PASS test_native_typed_v2_retail: strict Stage-B + live session scalar_mode/auxiliary/open-frontier checks passed");
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "FAIL test_native_typed_v2_retail: %s\n", e.what());
        return 1;
    }
}
