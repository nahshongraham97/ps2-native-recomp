#include "mka/retail_game_controls.hpp"
#include "mka/retail_main_settings.hpp"
#include "mka/retail_game_session.hpp"

#include <cstdio>
#include <cstdlib>
#include <memory>
#include <new>
#include <stdexcept>
#include <thread>
#include <functional>
#include <utility>

using namespace mka::retail;
namespace {
bool fail_allocation = false;
std::size_t allocation_cut=0,allocation_ordinal=0;
std::function<void()>* allocation_probe=nullptr;
void check(bool value, const char* message) {
    if (!value) throw std::runtime_error(message);
}
} // namespace

void* operator new(std::size_t size) {
    if (fail_allocation) throw std::bad_alloc();
    if(allocation_cut&&++allocation_ordinal==allocation_cut)throw std::bad_alloc();
    if(auto* probe=std::exchange(allocation_probe,nullptr))(*probe)();
    if (void* value = std::malloc(size ? size : 1)) return value;
    throw std::bad_alloc();
}
void operator delete(void* value) noexcept { std::free(value); }
void operator delete(void* value, std::size_t) noexcept { std::free(value); }

void shared_source_step() {
    RetailGameSessionFailure sf;RetailMainSettingsFailure mf;RetailGameControlsFailure cf;
    {
        auto changing_owner=NativeRetailGameSession::create(sf);
        check(bool(changing_owner),"Session for allocation lifetime control");
        const std::weak_ptr<NativeRetailGameSession> identity=changing_owner;
        auto* const actual=changing_owner.get();
        bool retained_during_allocation=false;
        std::function<void()> drop=[&]{changing_owner.reset();retained_during_allocation=!identity.expired();};
        allocation_probe=&drop;
        const bool refreshed=actual->refresh_game_step_from_122ad0(sf);
        check(refreshed&&retained_during_allocation&&identity.expired(),"direct Session refresh retains owner through allocation and guard release, without a cycle");
    }
    auto session=NativeRetailGameSession::create(sf);
    check(bool(session),"Session for shared source-step test");
    check(!session->game_step(sf)&&sf.kind==RetailGameSessionError::game_step,"uninitialized source step refuses; no guessed default clock");
    fail_allocation=true;
    const bool created=session->refresh_game_step_from_122ad0(sf);
    fail_allocation=false;
    check(!created&&sf.kind==RetailGameSessionError::game_step&&sf.game_step.kind==mka::game::MaterialMaintenanceError::allocation,
        "source step allocation failure has no published owner");
    check(!session->game_step(sf),"failed step allocation leaves initialization pending");
    for(const auto cut:{std::size_t{1},std::size_t{2}}){
        allocation_cut=cut;allocation_ordinal=0;
        const bool result=session->refresh_game_step_from_122ad0(sf);
        allocation_cut=0;
        check(!result&&allocation_ordinal==cut&&!session->game_step(sf),"both object/control-block allocation cuts leave no source-step publication");
    }
    bool nested_refresh=false,nested_zero=false,nested_read=false;
    std::function<void()> probe=[&]{RetailGameSessionFailure local;
        nested_refresh=!session->refresh_game_step_from_122ad0(local)&&local.kind==RetailGameSessionError::game_step;
        nested_zero=!session->clear_game_step_from_17a9a0(local)&&local.kind==RetailGameSessionError::game_step;
        nested_read=!session->game_step(local)&&local.kind==RetailGameSessionError::game_step;
    };
    allocation_probe=&probe;
    check(session->refresh_game_step_from_122ad0(sf)&&nested_refresh&&nested_zero&&nested_read,
        "step allocation callout cannot refresh, zero or read partial publication");
    auto owner=session->game_step(sf);check(bool(owner),"actual Session step owner");
    mka::game::MaterialMaintenanceFailure why;
    auto snap=owner->snapshot(why);
    check(snap&&snap->material.value.bits==0x3f800000&&snap->companion_a.bits==0x3f800000&&snap->companion_b.bits==0x3f800000,
        "actual initialized60 selection factor tuple");
    auto settings=session->settings(sf);auto controls=session->controls(sf);
    check(settings->store_video_rate_from_220460(0,mf),"set source50 selection");
    check(owner->snapshot(why)->material.value.bits==0x3f800000,"snapshot does not refresh settings or use a host rate");
    check(session->refresh_game_step_from_122ad0(sf)&&session->game_step(sf)==owner,"source refresh retains one factor identity");
    snap=owner->snapshot(why);
    check(snap&&snap->material.value.bits==0x3f99999a&&snap->companion_a.bits==0x3f555555&&snap->companion_b.bits==0x3f8c378c,
        "source50 literal tuple through shared owner");
    check(session->clear_game_step_from_17a9a0(sf),"17A9A0 scalar clear");
    snap=owner->snapshot(why);
    check(snap&&snap->material.value.bits==0&&snap->companion_a.bits==0x3f555555&&snap->companion_b.bits==0x3f8c378c&&snap->origin==mka::game::MaterialGameStepOrigin::step_only_zero_17a9a0,
        "17A9A0 only zeros step; no reciprocal/root recalculation");
    check(controls->task_dispatch_inhibited_bit5(cf)==false,"zero step is not task inhibition");
    for(const auto bits:{0u,0x80000000u}){
        auto returned=session->apply_zero_game_step_from_122b90({bits},sf);snap=owner->snapshot(why);
        check(returned&&returned->bits==bits&&snap&&snap->material.value.bits==bits&&snap->companion_a.bits==0x4e6e6b28&&snap->companion_b.bits==0&&snap->origin==mka::game::MaterialGameStepOrigin::zero_setter_122b90,
            "122B90 zero branch preserves input/return sign and writes distinct zero companions");
    }
    for(const auto bits:{0x3f800000u,0xbf800000u,1u,0x7f800000u,0x7fc01234u}){
        const auto before=owner->snapshot(why);
        check(!session->apply_zero_game_step_from_122b90({bits},sf)&&sf.kind==RetailGameSessionError::game_step,
            "unproved nonzero122B90 numeric policy refuses before any write");
        snap=owner->snapshot(why);
        check(snap->material.value==before->material.value&&snap->companion_a==before->companion_a&&snap->companion_b==before->companion_b&&snap->origin==before->origin,
            "unbound setter preserves every current factor");
    }
    check(session->clear_game_step_from_17a9a0(sf),"zero-only after setter");snap=owner->snapshot(why);
    check(snap->material.value.bits==0&&snap->companion_a.bits==0x4e6e6b28&&snap->companion_b.bits==0,"zero-only preserves latest companions, not normal-policy defaults");
    bool rejected=false;std::thread other([&]{RetailGameSessionFailure local;
        rejected=!session->game_step(local)&&local.kind==RetailGameSessionError::wrong_thread&&
            !session->refresh_game_step_from_122ad0(local)&&local.kind==RetailGameSessionError::wrong_thread&&
            !session->clear_game_step_from_17a9a0(local)&&local.kind==RetailGameSessionError::wrong_thread;
    });other.join();check(rejected,"shared source-step methods refuse foreign thread");
    check(session->refresh_game_step_from_122ad0(sf)&&session->game_step(sf)==owner&&owner->snapshot(why)->material.value.bits==0x3f99999a,
        "actual source refresh restores tuple after zero without replacing consumers");
    const std::weak_ptr<NativeRetailGameSession> session_identity=session;
    session.reset();
    check(session_identity.expired(),"retained step has weak Session linkage, not a lifetime cycle");
    check(!owner->snapshot(why)&&why.kind==mka::game::MaterialMaintenanceError::expired_target,
        "retained shared step refuses after actual Session expiry");
    check(!owner->refresh({false,false,60},why)&&why.kind==mka::game::MaterialMaintenanceError::expired_target&&
        !owner->clear_step_from_17a9a0(why)&&why.kind==mka::game::MaterialMaintenanceError::expired_target&&
        !owner->apply_zero_step_from_122b90({0},why)&&why.kind==mka::game::MaterialMaintenanceError::expired_target,
        "all public bound-step writes validate the actual weak Session lifetime");
    std::puts("PASS_NATIVE_SHARED_SOURCE_STEP allocation/reentry/identity/explicit-writes/thread/unknown-numeric");
}

int main() {
    try {
        std::puts("SOURCE_SHARED_GAME_STEP_READY");
        shared_source_step();
        RetailGameControlsFailure controls_failure;
        RetailMainSettingsFailure settings_failure;
        fail_allocation = true;
        auto failed_controls = NativeRetailGameControls::create(controls_failure);
        fail_allocation = false;
        check(!failed_controls && controls_failure.kind == RetailGameControlsError::allocation,
            "game-control creation allocation failure");
        auto controls = NativeRetailGameControls::create(controls_failure);
        check(bool(controls) && controls_failure.kind == RetailGameControlsError::none,
            "source game-control owner creation");
        check(!NativeRetailMainSettings::create({}, settings_failure) &&
            settings_failure.kind == RetailMainSettingsError::invalid_owner,
            "settings reject missing shared game-control owner");
        fail_allocation = true;
        auto failed_settings = NativeRetailMainSettings::create(controls, settings_failure);
        fail_allocation = false;
        check(!failed_settings && settings_failure.kind == RetailMainSettingsError::allocation,
            "settings allocation failure does not publish owner");
        auto settings = NativeRetailMainSettings::create(controls, settings_failure);
        check(bool(settings) && settings_failure.kind == RetailMainSettingsError::none,
            "settings owner shares real game-control owner");
        check(controls->selection_flags(controls_failure) == 0 &&
            controls->selection_state_word(controls_failure) == 0 &&
            settings->profile_selector(settings_failure) == 13 &&
            settings->stored_frame_rate(settings_failure) == 60 &&
            settings->override_word(settings_failure) == 0 &&
            settings->timing_override_active(settings_failure) == false &&
            settings->effective_frame_rate(settings_failure) == 60,
            "original ELF and BSS initial scalar values");

        check(settings->store_profile_selector_from_1225d0(2, settings_failure) &&
            settings->profile_selector(settings_failure) == 2 &&
            settings->store_profile_selector_from_1225d0(0xffffffffu, settings_failure) &&
            settings->profile_selector(settings_failure) == 0xffffffffu,
            "transition selector store retains full source word");
        check(settings->store_video_rate_from_220460(0, settings_failure) &&
            settings->stored_frame_rate(settings_failure) == 50 &&
            settings->effective_frame_rate(settings_failure) == 50,
            "source video mode zero stores 50");
        check(settings->store_override_word_from_source(7, settings_failure) &&
            controls->store_selection_flags_from_source(2, controls_failure) &&
            settings->timing_override_active(settings_failure) == false &&
            settings->effective_frame_rate(settings_failure) == 50,
            "override word alone and other flag bits do not force 60");
        check(controls->store_selection_flags_from_source(3, controls_failure) &&
            controls->selection_state_word(controls_failure) == 3 &&
            settings->timing_override_active(settings_failure) == true &&
            settings->effective_frame_rate(settings_failure) == 60,
            "same live game-control low bit and override word force 60");
        check(settings->store_override_word_from_source(0, settings_failure) &&
            settings->timing_override_active(settings_failure) == false &&
            settings->effective_frame_rate(settings_failure) == 50,
            "temporary override word clear restores stored source rate");
        check(controls->store_selection_flags_from_source(0xff, controls_failure) &&
            controls->clear_selection_state_from_1303f0(controls_failure) &&
            controls->selection_state_word(controls_failure) == 0 &&
            settings->timing_override_active(settings_failure) == false,
            "1303F0 clears whole known 32-bit state word");
        check(settings->store_video_rate_from_220460(1, settings_failure) &&
            settings->stored_frame_rate(settings_failure) == 60 &&
            settings->store_video_rate_from_220460(2, settings_failure) &&
            settings->stored_frame_rate(settings_failure) == 60,
            "source video modes one and two store 60");
        check(!settings->store_video_rate_from_220460(3, settings_failure) &&
            settings_failure.kind == RetailMainSettingsError::invalid_video_mode &&
            settings->stored_frame_rate(settings_failure) == 60 &&
            settings_failure.kind == RetailMainSettingsError::none,
            "unknown video mode fails without mutating source rate; success clears stale error");

        bool wrong_thread = false;
        std::thread worker([&] {
            RetailGameControlsFailure other_controls;
            RetailMainSettingsFailure other_settings;
            const auto cross_created = NativeRetailMainSettings::create(controls, other_settings);
            wrong_thread = !controls->selection_state_word(other_controls) &&
                other_controls.kind == RetailGameControlsError::wrong_thread &&
                !controls->store_selection_flags_from_source(1, other_controls) &&
                other_controls.kind == RetailGameControlsError::wrong_thread &&
                !settings->effective_frame_rate(other_settings) &&
                other_settings.kind == RetailMainSettingsError::wrong_thread &&
                !settings->store_profile_selector_from_1225d0(0, other_settings) &&
                other_settings.kind == RetailMainSettingsError::wrong_thread &&
                !cross_created && other_settings.kind == RetailMainSettingsError::wrong_thread;
        });
        worker.join();
        check(wrong_thread && settings->profile_selector(settings_failure) == 0xffffffffu &&
            controls->selection_flags(controls_failure) == 0,
            "owner-thread refusal leaves source scalar state unchanged");

        std::weak_ptr<NativeRetailGameControls> retained = controls;
        controls.reset();
        check(!retained.expired(), "settings retains same game-control owner");
        auto same_controls = retained.lock();
        check(same_controls && same_controls->store_selection_flags_from_source(1, controls_failure) &&
            settings->store_override_word_from_source(1, settings_failure) &&
            settings->timing_override_active(settings_failure) == true,
            "retained owner remains the live source flag producer");
        same_controls.reset();
        settings.reset();
        check(retained.expired(), "settings retirement releases shared game-control owner");
        std::puts("PASS native main scalar settings and shared game-control flag; game and endpoints open");
        return 0;
    } catch (const std::exception& error) {
        fail_allocation = false;
        std::fprintf(stderr, "FAIL native main settings: %s\n", error.what());
        return 1;
    }
}
