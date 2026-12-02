#include "native_typed_retail_v2.hpp"
#include "mka/retail_game_records.hpp"
#include "mka/retail_renderer_notifications.hpp"

#include <array>
#include <bit>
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

        using Getter = std::optional<std::int32_t> (NativeRetailGameSession::*)(RetailGameSessionFailure&) const noexcept;
        using Store = bool (NativeRetailGameSession::*)(std::int32_t, RetailGameSessionFailure&) noexcept;
        struct Binding { Getter get; Store store; std::uint32_t* existing; };
        const std::array<Binding,3> words{{
            {&NativeRetailGameSession::record_word_64deb8, &NativeRetailGameSession::store_record_word_64deb8_from_source, &rec->scene_fog.enabled_word},
            {&NativeRetailGameSession::record_word_64e500, &NativeRetailGameSession::store_record_word_64e500_from_source, &rec->renderer_notice},
            {&NativeRetailGameSession::record_word_64e0dc, &NativeRetailGameSession::store_record_word_64e0dc_from_source, &rec->renderer_source_flag}
        }};
        for (const auto& word : words) {
            check(*word.existing == 0u, "renderer source words have actual Session zero birth");
            for (const std::uint32_t raw : {0u,1u,2u,3u,0x7fffffffu,0x80000000u,0xffffffffu,0x7fc01234u}) {
                check((session.get()->*word.store)(std::bit_cast<std::int32_t>(raw),failure), "Session raw source-word store succeeds");
                check(*word.existing == raw, "Session store aliases existing Records word without normalization");
                *word.existing = raw ^ 0xdeadbeefu;
                const auto value = (session.get()->*word.get)(failure);
                check(value && std::bit_cast<std::uint32_t>(*value) == (raw ^ 0xdeadbeefu), "Session getter observes existing Records word bit-exactly");
            }
        }
        struct ScalarBinding {Getter get;Store store;};
        const std::array<ScalarBinding,72> scalar_words{{
            {&NativeRetailGameSession::record_word_64deb0,&NativeRetailGameSession::store_record_word_64deb0_from_source},
            {&NativeRetailGameSession::record_word_64deb4,&NativeRetailGameSession::store_record_word_64deb4_from_source},
            {&NativeRetailGameSession::record_word_64dfa8,&NativeRetailGameSession::store_record_word_64dfa8_from_source},
            {&NativeRetailGameSession::record_word_64dfac,&NativeRetailGameSession::store_record_word_64dfac_from_source},
            {&NativeRetailGameSession::record_word_64dfcc,&NativeRetailGameSession::store_record_word_64dfcc_from_source},
            {&NativeRetailGameSession::record_word_64dfd0,&NativeRetailGameSession::store_record_word_64dfd0_from_source},
            {&NativeRetailGameSession::record_word_64dfd4,&NativeRetailGameSession::store_record_word_64dfd4_from_source},
            {&NativeRetailGameSession::record_word_64e09c,&NativeRetailGameSession::store_record_word_64e09c_from_source},
            {&NativeRetailGameSession::record_word_64e0ac,&NativeRetailGameSession::store_record_word_64e0ac_from_source},
            {&NativeRetailGameSession::record_word_64e0b4,&NativeRetailGameSession::store_record_word_64e0b4_from_source},
            {&NativeRetailGameSession::record_word_64e0bc,&NativeRetailGameSession::store_record_word_64e0bc_from_source},
            {&NativeRetailGameSession::record_word_64e0c4,&NativeRetailGameSession::store_record_word_64e0c4_from_source},
            {&NativeRetailGameSession::record_word_64e0e0,&NativeRetailGameSession::store_record_word_64e0e0_from_source},
            {&NativeRetailGameSession::record_word_64e148,&NativeRetailGameSession::store_record_word_64e148_from_source},
            {&NativeRetailGameSession::record_word_64e1cc,&NativeRetailGameSession::store_record_word_64e1cc_from_source},
            {&NativeRetailGameSession::record_word_64e1d0,&NativeRetailGameSession::store_record_word_64e1d0_from_source},
            {&NativeRetailGameSession::record_word_64e1e8,&NativeRetailGameSession::store_record_word_64e1e8_from_source},
            {&NativeRetailGameSession::record_word_64e2a4,&NativeRetailGameSession::store_record_word_64e2a4_from_source},
            {&NativeRetailGameSession::record_word_64e2a8,&NativeRetailGameSession::store_record_word_64e2a8_from_source},
            {&NativeRetailGameSession::record_word_64e2ac,&NativeRetailGameSession::store_record_word_64e2ac_from_source},
            {&NativeRetailGameSession::record_word_64e6ac,&NativeRetailGameSession::store_record_word_64e6ac_from_source},
            {&NativeRetailGameSession::record_word_64e784,&NativeRetailGameSession::store_record_word_64e784_from_source},
            {&NativeRetailGameSession::record_word_64e788,&NativeRetailGameSession::store_record_word_64e788_from_source},
            {&NativeRetailGameSession::record_word_64e78c,&NativeRetailGameSession::store_record_word_64e78c_from_source},
            {&NativeRetailGameSession::record_word_64e790,&NativeRetailGameSession::store_record_word_64e790_from_source},
            {&NativeRetailGameSession::record_word_64e7a0,&NativeRetailGameSession::store_record_word_64e7a0_from_source},
            {&NativeRetailGameSession::record_word_64e7fc,&NativeRetailGameSession::store_record_word_64e7fc_from_source},
            {&NativeRetailGameSession::record_word_64e85c,&NativeRetailGameSession::store_record_word_64e85c_from_source},
            {&NativeRetailGameSession::record_word_64e860,&NativeRetailGameSession::store_record_word_64e860_from_source},
            {&NativeRetailGameSession::record_word_64e874,&NativeRetailGameSession::store_record_word_64e874_from_source},
            {&NativeRetailGameSession::record_word_64e878,&NativeRetailGameSession::store_record_word_64e878_from_source},
            {&NativeRetailGameSession::record_word_64e904,&NativeRetailGameSession::store_record_word_64e904_from_source},
            {&NativeRetailGameSession::record_word_64e908,&NativeRetailGameSession::store_record_word_64e908_from_source},
            {&NativeRetailGameSession::record_word_64e9cc,&NativeRetailGameSession::store_record_word_64e9cc_from_source},
            {&NativeRetailGameSession::record_word_64ea04,&NativeRetailGameSession::store_record_word_64ea04_from_source},
            {&NativeRetailGameSession::record_word_64ea80,&NativeRetailGameSession::store_record_word_64ea80_from_source},
            {&NativeRetailGameSession::record_word_64eae0,&NativeRetailGameSession::store_record_word_64eae0_from_source},
            {&NativeRetailGameSession::record_word_64eb34,&NativeRetailGameSession::store_record_word_64eb34_from_source},
            {&NativeRetailGameSession::record_word_64eb54,&NativeRetailGameSession::store_record_word_64eb54_from_source},
            {&NativeRetailGameSession::record_word_64eb70,&NativeRetailGameSession::store_record_word_64eb70_from_source},
            {&NativeRetailGameSession::record_word_64eb7c,&NativeRetailGameSession::store_record_word_64eb7c_from_source},
            {&NativeRetailGameSession::record_word_64eb80,&NativeRetailGameSession::store_record_word_64eb80_from_source},
            {&NativeRetailGameSession::record_word_64eb84,&NativeRetailGameSession::store_record_word_64eb84_from_source},
            {&NativeRetailGameSession::record_word_64eb88,&NativeRetailGameSession::store_record_word_64eb88_from_source},
            {&NativeRetailGameSession::record_word_64ecfc,&NativeRetailGameSession::store_record_word_64ecfc_from_source},
            {&NativeRetailGameSession::record_word_64ed04,&NativeRetailGameSession::store_record_word_64ed04_from_source},
            {&NativeRetailGameSession::record_word_64ed8c,&NativeRetailGameSession::store_record_word_64ed8c_from_source},
            {&NativeRetailGameSession::record_word_64ed98,&NativeRetailGameSession::store_record_word_64ed98_from_source},
            {&NativeRetailGameSession::record_word_64edf4,&NativeRetailGameSession::store_record_word_64edf4_from_source},
            {&NativeRetailGameSession::record_word_64edfc,&NativeRetailGameSession::store_record_word_64edfc_from_source},
            {&NativeRetailGameSession::record_word_64eee4,&NativeRetailGameSession::store_record_word_64eee4_from_source},
            {&NativeRetailGameSession::record_word_64ef04,&NativeRetailGameSession::store_record_word_64ef04_from_source},
            {&NativeRetailGameSession::record_word_64ef08,&NativeRetailGameSession::store_record_word_64ef08_from_source},
            {&NativeRetailGameSession::record_word_64ef10,&NativeRetailGameSession::store_record_word_64ef10_from_source},
            {&NativeRetailGameSession::record_word_64ef20,&NativeRetailGameSession::store_record_word_64ef20_from_source},
            {&NativeRetailGameSession::record_word_64ef44,&NativeRetailGameSession::store_record_word_64ef44_from_source},
            {&NativeRetailGameSession::record_word_64ef60,&NativeRetailGameSession::store_record_word_64ef60_from_source},
            {&NativeRetailGameSession::record_word_64ef6c,&NativeRetailGameSession::store_record_word_64ef6c_from_source},
            {&NativeRetailGameSession::record_word_64ef70,&NativeRetailGameSession::store_record_word_64ef70_from_source},
            {&NativeRetailGameSession::record_word_64ef84,&NativeRetailGameSession::store_record_word_64ef84_from_source},
            {&NativeRetailGameSession::record_word_64f080,&NativeRetailGameSession::store_record_word_64f080_from_source},
            {&NativeRetailGameSession::record_word_64f094,&NativeRetailGameSession::store_record_word_64f094_from_source},
            {&NativeRetailGameSession::record_word_64f098,&NativeRetailGameSession::store_record_word_64f098_from_source},
            {&NativeRetailGameSession::record_word_64f0a8,&NativeRetailGameSession::store_record_word_64f0a8_from_source},
            {&NativeRetailGameSession::record_word_64f140,&NativeRetailGameSession::store_record_word_64f140_from_source},
            {&NativeRetailGameSession::record_word_64f218,&NativeRetailGameSession::store_record_word_64f218_from_source},
            {&NativeRetailGameSession::record_word_64f270,&NativeRetailGameSession::store_record_word_64f270_from_source},
            {&NativeRetailGameSession::record_word_64f3ac,&NativeRetailGameSession::store_record_word_64f3ac_from_source},
            {&NativeRetailGameSession::record_word_64f3b0,&NativeRetailGameSession::store_record_word_64f3b0_from_source},
            {&NativeRetailGameSession::record_word_64f3fc,&NativeRetailGameSession::store_record_word_64f3fc_from_source},
            {&NativeRetailGameSession::record_word_64f400,&NativeRetailGameSession::store_record_word_64f400_from_source},
            {&NativeRetailGameSession::record_word_64f408,&NativeRetailGameSession::store_record_word_64f408_from_source},
        }};
        std::array<std::int32_t,72> expected_scalars{};
        for(const auto& word:scalar_words)check((session.get()->*word.get)(failure)==0,"independent scalar has loader-zero birth");
        for(const auto raw:{0u,1u,0x7fffffffu,0x80000000u,0xffffffffu,0x7fc01234u}){
            for(std::size_t i=0;i<scalar_words.size();++i){
                const auto value=std::bit_cast<std::int32_t>(raw^static_cast<std::uint32_t>(i*0x10204081u));
                check((session.get()->*scalar_words[i].store)(value,failure),"independent scalar boundary store");
                expected_scalars[i]=value;
                for(std::size_t j=0;j<scalar_words.size();++j)
                    check((session.get()->*scalar_words[j].get)(failure)==expected_scalars[j],"native scalar write preserves every other field");
            }
        }
        RetailAuxiliaryTextureFailure auxiliary_failure;
        auto* auxiliary_texture=session->auxiliary_texture(failure);
        check(auxiliary_texture!=nullptr,"actual auxiliary-texture owner");
        for(const auto raw:{0u,1u,0x80000000u,0xffffffffu}){
            check(session->store_record_word_64e860_from_source(std::bit_cast<std::int32_t>(raw),failure),"generated scalar accessor writes actual auxiliary gate");
            const auto observed=auxiliary_texture->observe(auxiliary_failure);
            check(observed&&observed->gate_word==raw,"generated binding shares existing auxiliary gate storage");
            check(auxiliary_texture->store_gate_from_source(raw^0xdeadbeefu,auxiliary_failure),"actual native auxiliary producer writes shared gate");
            const auto got=session->record_word_64e860(failure);
            check(got&&std::bit_cast<std::uint32_t>(*got)==(raw^0xdeadbeefu),"generated binding observes actual auxiliary gate producer");
        }
        // Restore loader-zero input for the later source timer function.
        for(const auto& word:scalar_words)check((session.get()->*word.store)(0,failure),"restore native scalar test input");
        rec->scene_fog.enabled_word = 0x80000000u;
        rec->renderer_notice = 0x12345678u;
        rec->renderer_source_flag = 0xffffffffu;
        check(fn_00125d90(*session,failure), "fn_00125d90 source enable action succeeds");
        check(rec->scene_fog.enabled_word == 1u && rec->renderer_notice == 0x12345678u && rec->renderer_source_flag == 0xffffffffu,
              "fn_00125d90 sets only existing fog enable word to one");
        check(fn_00225da0(*session,failure), "fn_00225da0 source flag action succeeds");
        check(rec->renderer_source_flag == 1u && rec->scene_fog.enabled_word == 1u && rec->renderer_notice == 0x12345678u,
              "fn_00225da0 sets only existing renderer source flag to one");
        RetailGameRecordsFailure records_failure;
        check(reset_retail_scene_fog_125d60(*session,records_failure) && rec->scene_fog.enabled_word == 0u,
              "actual125D60 reset clears fog enable rather than invoking125D90 enable action");
        RetailRendererNotificationFailure notification_failure;
        check(register_retail_renderer_notifications_225d40(session,notification_failure), "actual renderer notification registration");
        check(session->store_record_word_64e500_from_source(1,failure) && poll_retail_renderer_notifications_225d50(session,notification_failure),
              "existing renderer notice consumer uses Session-bound storage");
        check(rec->renderer_notice == 3u, "actual225D50 consumes exact notice one and publishes three");
        check(set_retail_renderer_source_flag_225da0(session,notification_failure) && rec->renderer_source_flag == 1u,
              "actual225DA0 production binding shares generated source flag storage");

        // Original3C3200 calls185CB0, returns its unchanged32-bit mode and
        // writes42F00000 only for mode7, otherwise41600000, at typed fieldAE0.
        // The taken BNEL delay loads41600000; the mode7 branch delay stores42F00000.
        for (const std::int32_t mode : {-1,0,6,7,8,14}) {
            check(fn_00185cc0(*session,failure,std::bit_cast<std::uint32_t>(mode)), "3C3200 vector sets actual mode");
            fn_003c3200_arg4 object{};
            object.f_0ae0 = 0xdeadbeefu;
            const auto result = fn_003c3200(*session,failure,object);
            check(result && *result == std::bit_cast<std::uint32_t>(mode), "fn_003c3200 returns original mode word");
            check(object.f_0ae0 == (mode == 7 ? 0x42f00000u : 0x41600000u), "fn_003c3200 source branch and delay store typed fieldAE0");
        }

        // Cross-thread safety: foreign thread must fail closed without mutating session
        rec->word_64e1f0 = 0xBEEF4321u;
        check(fn_00185cc0(*session, failure, 14u), "set known mode 14");
        rec->scene_fog.enabled_word = 0x80000000u;
        rec->renderer_notice = 0x87654321u;
        rec->renderer_source_flag = 0xffffffffu;
        fn_003c3200_arg4 foreign_object{};
        foreign_object.f_0ae0 = 0xcafef00du;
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
            const auto direct_get = fn_00185cb0(*session,f2);
            const auto direct_store = fn_00185cc0(*session,f3,7u);
            const auto enable = fn_00125d90(*session,f4);
            const auto source_flag = fn_00225da0(*session,f5);
            RetailGameSessionFailure f6;
            const auto object_result = fn_003c3200(*session,f6,foreign_object);
            foreign_refused = foreign_refused && !direct_get && !direct_store && !enable && !source_flag && !object_result &&
                f2.kind == RetailGameSessionError::wrong_thread && f3.kind == RetailGameSessionError::wrong_thread &&
                f4.kind == RetailGameSessionError::wrong_thread && f5.kind == RetailGameSessionError::wrong_thread && f6.kind == RetailGameSessionError::wrong_thread;
            for (const auto& word : words) {
                RetailGameSessionFailure get_failure,store_failure;
                const auto got = (session.get()->*word.get)(get_failure);
                const bool stored = (session.get()->*word.store)(0,store_failure);
                foreign_refused = foreign_refused && !got && !stored && get_failure.kind == RetailGameSessionError::wrong_thread && store_failure.kind == RetailGameSessionError::wrong_thread;
            }
            for(const auto& word:scalar_words){
                RetailGameSessionFailure get_failure,store_failure;
                foreign_refused=foreign_refused&&!(session.get()->*word.get)(get_failure)&&
                    !(session.get()->*word.store)(-1,store_failure)&&
                    get_failure.kind==RetailGameSessionError::wrong_thread&&store_failure.kind==RetailGameSessionError::wrong_thread;
            }
            RetailGameSessionFailure f7, f8;
            fn_001f0540_arg4 foreign_timer{10u};
            foreign_refused = foreign_refused &&
                !fn_00185a90(*session, f7, 1.0f, 2.0f).has_value() &&
                f7.kind == RetailGameSessionError::wrong_thread &&
                !fn_001f0540(*session, f8, foreign_timer).has_value() &&
                f8.kind == RetailGameSessionError::wrong_thread &&
                !session->fx_random_state_word(f7).has_value() &&
                !session->record_word_64deb0(f8).has_value();
        }).join();
        check(foreign_refused, "foreign-thread v2 session calls refuse by wrong_thread");
        const auto kept = fn_00342fb0(*session, failure);
        check(kept.has_value() && *kept == 1u && aux->second == 2u && rec->word_64e1f0 == 0xBEEF4321u,
              "foreign-thread refusal preserved scalar_mode == 14, auxiliary_second == 2, and record_word_64e1f0");
        check(rec->scene_fog.enabled_word == 0x80000000u && rec->renderer_notice == 0x87654321u &&
              rec->renderer_source_flag == 0xffffffffu && foreign_object.f_0ae0 == 0xcafef00du,
              "foreign-thread generated actions and raw accessors preserve all shared words and typed object");

        // Verify newly lifted NativeRetailRandom caller fn_00185a90 shares live Session RNG
        check(session->random_seed_26d8e0(0x12345678u, failure), "seed session random for fn_00185a90");
        const auto rng_val = fn_00185a90(*session, failure, 10.0f, 20.0f);
        check(rng_val.has_value() && *rng_val >= 10.0f && *rng_val <= 20.0f,
              "fn_00185a90 computes bounded float via NativeRetailRandom");

        // Verify live fx_random state sharing (0x0064C808 == ABABABAB birth)
        const auto fx_init = session->fx_random_state_word(failure);
        check(fx_init.has_value() && std::bit_cast<std::uint32_t>(*fx_init) == 0xABABABABu,
              "fx_random_state_word preserves ABABABAB birth");

        // Verify audited loader-zero $gp scalar word (0x0064DEB0) and caller fn_001f0540
        fn_001f0540_arg4 timer_arg{5u};
        const auto before_tick = fn_001f0540(*session, failure, timer_arg);
        check(before_tick.has_value() && *before_tick == 1ull,
              "fn_001f0540 sees loader-zero 0x0064deb0 < 5");
        check(session->store_record_word_64deb0_from_source(5, failure),
              "store audited gp scalar 0x0064deb0");
        const auto at_tick = fn_001f0540(*session, failure, timer_arg);
        check(at_tick.has_value() && *at_tick == 0ull,
              "fn_001f0540 observes updated 0x0064deb0 == 5");

        std::puts("PASS test_native_typed_v2_retail: strict Stage-B + live session scalar_mode/auxiliary/open-frontier checks passed");
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "FAIL test_native_typed_v2_retail: %s\n", e.what());
        return 1;
    }
}
