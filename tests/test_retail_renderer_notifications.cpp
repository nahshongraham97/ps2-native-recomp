#include "mka/retail_renderer_notifications.hpp"
#include "mka/retail_game_records_values.hpp"

#include <array>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <thread>
#include <tuple>

using namespace mka::retail;
namespace {
unsigned checks{};
void check(bool value,const char* message) {
    ++checks;
    if(!value)throw std::runtime_error(message);
}

// Observe named native values, never padding or a guest record layout.
constexpr std::array game_words{
    &RetailGameRecordsValues::word_660098,
    &RetailGameRecordsValues::word_6602e4,&RetailGameRecordsValues::word_6602e8,&RetailGameRecordsValues::word_6600a4,
    &RetailGameRecordsValues::word_64eac0,&RetailGameRecordsValues::word_64eac4,
    &RetailGameRecordsValues::word_6602ac,&RetailGameRecordsValues::word_6602c4,&RetailGameRecordsValues::word_6602b0,
    &RetailGameRecordsValues::word_6602b4,&RetailGameRecordsValues::word_6602b8,&RetailGameRecordsValues::word_6602bc,
    &RetailGameRecordsValues::word_6602c0,&RetailGameRecordsValues::word_64e1f0,&RetailGameRecordsValues::word_64debc,
    &RetailGameRecordsValues::word_64e2a0,&RetailGameRecordsValues::word_64e01c,&RetailGameRecordsValues::word_64e000,
    &RetailGameRecordsValues::word_64dff4,&RetailGameRecordsValues::word_64dff0,&RetailGameRecordsValues::word_64dffc,
    &RetailGameRecordsValues::word_64dff8,&RetailGameRecordsValues::word_64e018,&RetailGameRecordsValues::word_64e014,
    &RetailGameRecordsValues::word_64e010,&RetailGameRecordsValues::word_64e00c,&RetailGameRecordsValues::word_64e008,
    &RetailGameRecordsValues::word_64e004,&RetailGameRecordsValues::word_64dfec,&RetailGameRecordsValues::word_64dfe8,
    &RetailGameRecordsValues::word_64e180,&RetailGameRecordsValues::word_64e290
};
constexpr std::array preference_words{
    &RetailProfilePreferenceValues::word_14,&RetailProfilePreferenceValues::word_18,
    &RetailProfilePreferenceValues::word_1c,&RetailProfilePreferenceValues::word_20,
    &RetailProfilePreferenceValues::word_24,&RetailProfilePreferenceValues::word_28,
    &RetailProfilePreferenceValues::word_2c,&RetailProfilePreferenceValues::word_30,
    &RetailProfilePreferenceValues::word_34,&RetailProfilePreferenceValues::word_38,
    &RetailProfilePreferenceValues::word_3c,&RetailProfilePreferenceValues::word_40,
    &RetailProfilePreferenceValues::word_44,&RetailProfilePreferenceValues::word_48,
    &RetailProfilePreferenceValues::word_4c,&RetailProfilePreferenceValues::word_50,
    &RetailProfilePreferenceValues::word_54
};
auto unrelated(const RetailGameRecordsValues& state) {
    std::array<std::uint32_t,game_words.size()> words{};
    for(std::size_t i=0;i<words.size();++i)words[i]=state.*game_words[i];
    std::array<std::uint32_t,preference_words.size()> preferences{};
    for(std::size_t i=0;i<preferences.size();++i)preferences[i]=state.profile_preferences.*preference_words[i];
    std::array<std::uint32_t,5> levels{};
    for(std::size_t i=0;i<levels.size();++i)levels[i]=std::bit_cast<std::uint32_t>(state.profile_preferences.levels[i]);
    const auto& fog=state.scene_fog;
    return std::tuple{words,preferences,levels,state.word_64e318,
        std::array{std::bit_cast<std::uint32_t>(fog.red),std::bit_cast<std::uint32_t>(fog.green),
            std::bit_cast<std::uint32_t>(fog.blue),fog.auxiliary_word,fog.enabled_word}};
}
void seed_unrelated(RetailGameRecordsValues& state) {
    for(std::size_t i=0;i<game_words.size();++i)state.*game_words[i]=0xa5c30000u+static_cast<std::uint32_t>(i);
    for(std::size_t i=0;i<preference_words.size();++i)state.profile_preferences.*preference_words[i]=0x5a7e0000u+static_cast<std::uint32_t>(i);
    for(std::size_t i=0;i<5;++i)state.profile_preferences.levels[i]=static_cast<float>(i)+0.25f;
    state.word_64e318=0x123456789abcdef0ull;
    state.scene_fog={1.25f,2.5f,3.75f,0x87654321u,0x13579bdfu};
}
auto notification(const RetailGameRecordsValues& state) {
    return std::tuple{state.renderer_notification_registration,state.renderer_source_flag,state.renderer_notice};
}
}

int main(int argc,char**)try {
    std::puts("NATIVE_RENDERER_NOTIFICATIONS_READY");std::fflush(stdout);
    check(argc==1,"notification component takes no asset or device arguments");
    RetailGameSessionFailure sf;
    const auto session=NativeRetailGameSession::create(sf);
    check(session&&sf.kind==RetailGameSessionError::none,"actual native Session birth");
    auto* state=session->game_records_values(sf);
    check(state&&sf.kind==RetailGameSessionError::none,"actual Session-owned game records");
    check(state->renderer_notification_registration==RetailRendererNotificationRegistration::none&&
          state->renderer_source_flag==0&&state->renderer_notice==0,"source BSS registration, flag and notice all birth zero");
    seed_unrelated(*state);const auto protected_values=unrelated(*state);
    RetailRendererNotificationFailure f;
    check(!poll_retail_renderer_notifications_225d50(session,f)&&f.kind==RetailRendererNotificationError::unregistered,
          "known callback dispatch requires actual registration first");
    check(notification(*state)==std::tuple{RetailRendererNotificationRegistration::none,0u,0u}&&unrelated(*state)==protected_values,
          "unregistered dispatch refuses without state mutation");

    state->renderer_source_flag=0x80000001u;state->renderer_notice=0x76543210u;
    check(register_retail_renderer_notifications_225d40(session,f)&&f.kind==RetailRendererNotificationError::none,
          "actual225D40 publishes closed native callback identity");
    check(state->renderer_notification_registration==RetailRendererNotificationRegistration::scene_poll_225d50&&
          state->renderer_source_flag==0x80000001u&&state->renderer_notice==0x76543210u&&unrelated(*state)==protected_values,
          "registration preserves notice, source flag and all other game records");
    for(const auto initial:std::array{0u,1u,2u,0xffffffffu,0x80000001u}) {
        state->renderer_source_flag=initial;
        check(set_retail_renderer_source_flag_225da0(session,f)&&f.kind==RetailRendererNotificationError::none,
              "actual225DA0 full-word source flag store");
        check(state->renderer_source_flag==1u&&state->renderer_notice==0x76543210u&&
              state->renderer_notification_registration==RetailRendererNotificationRegistration::scene_poll_225d50&&unrelated(*state)==protected_values,
              "225DA0 writes exactly1 to flag and preserves every other field");
    }

    // Independent goldens:225D60 BNEL compares the complete loaded word to1;
    // only the equal arm reaches225D68 ORI2 /225D70 SW.163CC0 is JR/NOP.
    // No original execution or GPU/completion equivalence is claimed here.
    struct Vector {std::uint32_t input,output;};
    constexpr std::array<Vector,7> fixed{{{0,0},{1,3},{2,2},{3,3},
        {0xffffffffu,0xffffffffu},{0x80000001u,0x80000001u},{0x80000000u,0x80000000u}}};
    unsigned vectors{};
    const auto run=[&](Vector row) {
        state->renderer_notice=row.input;state->renderer_source_flag=0xa55a3cc3u;
        check(poll_retail_renderer_notifications_225d50(session,f)&&f.kind==RetailRendererNotificationError::none,
              "registered known callback dispatch succeeds");
        check(state->renderer_notice==row.output,"source-derived complete-word notice golden");
        check(state->renderer_source_flag==0xa55a3cc3u&&
              state->renderer_notification_registration==RetailRendererNotificationRegistration::scene_poll_225d50&&unrelated(*state)==protected_values,
              "poll preserves registration, flag and every unrelated game value");
        ++vectors;
    };
    for(const auto row:fixed)run(row);
    for(unsigned bit=0;bit<32;++bit) {
        const auto mask=std::uint32_t{1}<<bit;
        // Every single-bit neighbor of1 is unequal, including toggling bit0.
        run({1u^mask,1u^mask});
        // These complement controls remain unequal even when bit0 is clear.
        run({0xffffffffu^mask,0xffffffffu^mask});
    }
    run({1,3});run({3,3});
    check(vectors==73,"complete fixed and all32-bit-toggle notice cohort");

    for(const auto unknown:std::array{2u,0x80000000u,0xffffffffu}) {
        state->renderer_notification_registration=static_cast<RetailRendererNotificationRegistration>(unknown);
        state->renderer_notice=1u;const auto before=notification(*state);
        check(!poll_retail_renderer_notifications_225d50(session,f)&&f.kind==RetailRendererNotificationError::unsupported_registration,
              "unsupported native registration refuses by name");
        check(notification(*state)==before&&unrelated(*state)==protected_values,"unsupported identity leaves all records unchanged");
    }
    check(register_retail_renderer_notifications_225d40(session,f)&&state->renderer_notice==1u,
          "actual registration replaces identity without applying poll effects");
    const auto before=notification(*state);
    const std::shared_ptr<NativeRetailGameSession> absent;
    check(!register_retail_renderer_notifications_225d40(absent,f)&&f.kind==RetailRendererNotificationError::missing_session,"null Session registration refuses");
    check(!set_retail_renderer_source_flag_225da0(absent,f)&&f.kind==RetailRendererNotificationError::missing_session,"null Session flag store refuses");
    check(!poll_retail_renderer_notifications_225d50(absent,f)&&f.kind==RetailRendererNotificationError::missing_session,"null Session poll refuses");
    check(notification(*state)==before&&unrelated(*state)==protected_values,"null owner calls cannot mutate actual Session");

    std::array<bool,3> foreign_refused{};
    std::thread foreign([&]{
        RetailRendererNotificationFailure other;
        foreign_refused[0]=!register_retail_renderer_notifications_225d40(session,other)&&other.kind==RetailRendererNotificationError::session&&other.session.kind==RetailGameSessionError::wrong_thread;
        foreign_refused[1]=!set_retail_renderer_source_flag_225da0(session,other)&&other.kind==RetailRendererNotificationError::session&&other.session.kind==RetailGameSessionError::wrong_thread;
        foreign_refused[2]=!poll_retail_renderer_notifications_225d50(session,other)&&other.kind==RetailRendererNotificationError::session&&other.session.kind==RetailGameSessionError::wrong_thread;
    });foreign.join();
    check(foreign_refused==std::array{true,true,true},"each helper rejects actual foreign thread through Session affinity");
    check(notification(*state)==before&&unrelated(*state)==protected_values,"foreign-thread calls preserve all game records");
    check(poll_retail_renderer_notifications_225d50(session,f)&&f.kind==RetailRendererNotificationError::none&&state->renderer_notice==3u,
          "owner-thread retry clears failure and applies pending notice once");

    const auto other=NativeRetailGameSession::create(sf);auto* other_state=other?other->game_records_values(sf):nullptr;
    check(other_state&&other_state->renderer_notification_registration==RetailRendererNotificationRegistration::none&&
          other_state->renderer_source_flag==0&&other_state->renderer_notice==0,"separate actual Session has independent BSS notification birth");
    check(unrelated(*state)==protected_values,"whole component preserves all unrelated game records");
    std::printf("PASS_NATIVE_RENDERER_NOTIFICATIONS %u checks; %u constructed source-derived vectors; no GPU or completion claim\n",checks,vectors);
    return 0;
}catch(const std::exception& failure){
    std::fprintf(stderr,"FAIL native renderer notifications: %s\n",failure.what());return 1;
}
