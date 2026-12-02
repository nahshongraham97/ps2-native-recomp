#include "mka/retail_game_session.hpp"
#include "mka/retail_saved_profile_records.hpp"
#include <new>
#include <utility>
#include <bit>

namespace mka::retail {
NativeRetailGameSession::NativeRetailGameSession(std::shared_ptr<NativeRetailGameControls> controls,
    std::shared_ptr<NativeRetailMainSettings> settings,
    std::unique_ptr<NativeRetailTaskDomain> task_domain) noexcept
    : controls_(std::move(controls)), settings_(std::move(settings)),
      task_domain_(std::move(task_domain)) {}
NativeRetailGameSession::~NativeRetailGameSession() = default;
NativeRetailAuxiliaryTexture* NativeRetailGameSession::auxiliary_texture(RetailGameSessionFailure& failure)noexcept {
 if(!validate_current_thread(failure))return nullptr;return &auxiliary_texture_;
}
std::shared_ptr<NativeRetailGameSession> NativeRetailGameSession::create(RetailGameSessionFailure& failure) noexcept {
    failure = {};
    try {
        auto controls = NativeRetailGameControls::create(failure.controls);
        if (!controls) {
            failure.kind = RetailGameSessionError::controls;
            failure.operation = "native game controls construction";
            return {};
        }
        auto settings = NativeRetailMainSettings::create(controls, failure.settings);
        if (!settings) {
            failure.kind = RetailGameSessionError::settings;
            failure.operation = "native game settings construction";
            return {};
        }
        auto task_domain = NativeRetailTaskDomain::create(controls, failure.task_domain);
        if (!task_domain) {
            failure.kind = RetailGameSessionError::task_domain;
            failure.operation = "native persistent task domain construction";
            return {};
        }
        auto session = std::shared_ptr<NativeRetailGameSession>(new NativeRetailGameSession(
            std::move(controls), std::move(settings), std::move(task_domain)));
        // Complete the persistent BSS-born native record owner before Session
        // publication. It is never a temporary171B10/Main-local transaction.
        session->saved_profile_records_.reset(new NativeRetailSavedProfileRecords(*session));
        return session;
    } catch (const std::bad_alloc&) {
        failure.kind = RetailGameSessionError::allocation;
        failure.operation = "native game session allocation";
    } catch (...) {
        failure.kind = RetailGameSessionError::native_exception;
        failure.operation = "native game session construction";
    }
    return {};
}
bool NativeRetailGameSession::validate_current_thread(RetailGameSessionFailure& failure) const noexcept {
    failure = {};
    if (std::this_thread::get_id() == owner_thread_) return true;
    failure.kind = RetailGameSessionError::wrong_thread;
    failure.operation = "native game session owner thread";
    return false;
}
std::shared_ptr<NativeRetailGameControls> NativeRetailGameSession::controls(RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return controls_;
}
std::shared_ptr<NativeRetailMainSettings> NativeRetailGameSession::settings(RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return settings_;
}
std::optional<std::int32_t> NativeRetailGameSession::scalar_mode(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return scalar_mode_;
}
bool NativeRetailGameSession::store_scalar_mode_from_source(
    std::int32_t mode, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    scalar_mode_ = mode;
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::auxiliary_first(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(auxiliary_.first);
}
bool NativeRetailGameSession::store_auxiliary_first_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    auxiliary_.first = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::auxiliary_second(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(auxiliary_.second);
}
bool NativeRetailGameSession::store_auxiliary_second_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    auxiliary_.second = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e180(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(game_records_values_.word_64e180);
}
bool NativeRetailGameSession::store_record_word_64e180_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    game_records_values_.word_64e180 = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e1f0(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(game_records_values_.word_64e1f0);
}
bool NativeRetailGameSession::store_record_word_64e1f0_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    game_records_values_.word_64e1f0 = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e290(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(game_records_values_.word_64e290);
}
bool NativeRetailGameSession::store_record_word_64e290_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    game_records_values_.word_64e290 = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e2a0(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(game_records_values_.word_64e2a0);
}
bool NativeRetailGameSession::store_record_word_64e2a0_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    game_records_values_.word_64e2a0 = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eac0(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(game_records_values_.word_64eac0);
}
bool NativeRetailGameSession::store_record_word_64eac0_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    game_records_values_.word_64eac0 = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eac4(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(game_records_values_.word_64eac4);
}
bool NativeRetailGameSession::store_record_word_64eac4_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    game_records_values_.word_64eac4 = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64deb8(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(game_records_values_.scene_fog.enabled_word);
}
bool NativeRetailGameSession::store_record_word_64deb8_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    game_records_values_.scene_fog.enabled_word = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e500(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(game_records_values_.renderer_notice);
}
bool NativeRetailGameSession::store_record_word_64e500_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    game_records_values_.renderer_notice = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e0dc(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(game_records_values_.renderer_source_flag);
}
bool NativeRetailGameSession::store_record_word_64e0dc_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    game_records_values_.renderer_source_flag = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<game::MaterialScalarWord> NativeRetailGameSession::current_scene_scalar(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return current_scene_scalar_;
}
bool NativeRetailGameSession::store_current_scene_scalar_from_source(
    game::MaterialScalarWord value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    current_scene_scalar_ = value;
    return true;
}
std::optional<game::MaterialScalarWord> NativeRetailGameSession::published_particle_scene_scalar(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return published_particle_scene_scalar_;
}
bool NativeRetailGameSession::publish_particle_scene_scalar_from_210570(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    // Complete selected210570 ->2E98E0 ->2EA650 path: raw32-bit load/store.
    // No arithmetic, field dispatcher, dynamic output handle or clock sample.
    published_particle_scene_scalar_ = current_scene_scalar_;
    return true;
}
NativeRetailGameOptions* NativeRetailGameSession::game_options(RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &game_options_;
}
NativeRetailRandom* NativeRetailGameSession::random(RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &random_;
}
NativeRetailFxRandom* NativeRetailGameSession::fx_random(RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &fx_random_;
}
std::shared_ptr<game::NativeMaterialGameStep> NativeRetailGameSession::game_step(
    RetailGameSessionFailure& failure) const noexcept {
    if(!validate_current_thread(failure))return {};
    if(game_step_mutation_active_||!game_step_){
        failure.kind=RetailGameSessionError::game_step;
        failure.operation=game_step_mutation_active_?"source game-step mutation active":"source game step not initialized by122740/122AD0";
        return {};
    }
    return game_step_;
}
bool NativeRetailGameSession::refresh_game_step_from_122ad0(RetailGameSessionFailure& failure) noexcept {
    if(!validate_current_thread(failure))return false;
    // Native allocation can reenter caller code and drop its external Session
    // reference. Retain this actual owner until the mutation guard is gone.
    const auto retained=weak_from_this().lock();
    if(!retained){failure.kind=RetailGameSessionError::game_step;failure.operation="source game-step actual Session retention";return false;}
    if(game_step_mutation_active_){failure.kind=RetailGameSessionError::game_step;failure.operation="source game-step refresh reentry";return false;}
    struct Mutation {bool& active;explicit Mutation(bool& flag):active(flag){active=true;}~Mutation(){active=false;}} mutation(game_step_mutation_active_);
    const auto flags=controls_->selection_flags(failure.controls);
    if(!flags){failure.kind=RetailGameSessionError::controls;failure.operation="source game-step selection flags";return false;}
    const auto override_word=settings_->override_word(failure.settings);
    const auto rate=settings_->stored_frame_rate(failure.settings);
    if(!override_word||!rate){failure.kind=RetailGameSessionError::settings;failure.operation="source game-step settings";return false;}
    const game::MaterialGameStepPolicy policy{bool(*flags&1u),*override_word!=0,std::bit_cast<std::int32_t>(*rate)};
    if(game_step_){
        if(game_step_->refresh(policy,failure.game_step))return true;
    }else{
        auto value=game::NativeMaterialGameStep::create_for_session(policy,weak_from_this(),failure.game_step);
        if(value){game_step_=std::move(value);return true;}
    }
    failure.kind=RetailGameSessionError::game_step;failure.operation="source game-step owner refresh";return false;
}
bool NativeRetailGameSession::clear_game_step_from_17a9a0(RetailGameSessionFailure& failure) noexcept {
    auto step=game_step(failure);if(!step)return false;
    if(step->clear_step_from_17a9a0(failure.game_step))return true;
    failure.kind=RetailGameSessionError::game_step;failure.operation="source17A9A0 current step";return false;
}
std::optional<game::MaterialScalarWord> NativeRetailGameSession::apply_zero_game_step_from_122b90(
    game::MaterialScalarWord input,RetailGameSessionFailure& failure) noexcept {
    auto step=game_step(failure);if(!step)return {};
    auto result=step->apply_zero_step_from_122b90(input,failure.game_step);
    if(result)return result;
    failure.kind=RetailGameSessionError::game_step;failure.operation="source122B90 zero branch only; nonzero numeric binding unimplemented";return {};
}
NativeRetailAuxiliaryWords* NativeRetailGameSession::auxiliary_words(RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &auxiliary_;
}
NativeRetailInitialTaskState* NativeRetailGameSession::initial_task_state(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &initial_task_state_;
}
NativeRetailTaskDomain* NativeRetailGameSession::task_domain(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return task_domain_.get();
}
RetailGameRecordResetSnapshot* NativeRetailGameSession::game_record_values(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &game_record_values_;
}
RetailGameRecordsValues* NativeRetailGameSession::game_records_values(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &game_records_values_;
}
NativeRetailProfileResourceIds* NativeRetailGameSession::profile_resource_ids(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &profile_resource_ids_;
}
NativeRetailProfileAggregate* NativeRetailGameSession::profile_aggregate(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &profile_aggregate_;
}
NativeRetailSavedProfileRecords* NativeRetailGameSession::saved_profile_records(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    if (!saved_profile_records_) {
        failure.kind = RetailGameSessionError::profile_records;
        failure.operation = "actual persistent native saved profile records";
        return nullptr;
    }
    return saved_profile_records_.get();
}
NativeRetailSceneReference* NativeRetailGameSession::live_scene_reference(
    RetailGameSessionFailure& failure) noexcept {
    if(!validate_current_thread(failure)) return nullptr;
    return &live_scene_reference_;
}
bool NativeRetailGameSession::ensure_game_task_lists(
    std::shared_ptr<NativeRetailGamePool> pool,
    RetailGameSessionFailure& failure) noexcept {
    if(!validate_current_thread(failure)) return false;
    if(game_task_lists_) {
        if(game_task_lists_->same_pool(pool,failure.task_lists)) return true;
        failure.kind=RetailGameSessionError::task_lists;
        failure.operation="retained source callback heads use another pool";
        return false;
    }
    auto lists=NativeRetailGameTaskLists::create(std::move(pool),failure.task_lists);
    if(!lists) {
        failure.kind=RetailGameSessionError::task_lists;
        failure.operation="retained source callback-head birth";
        return false;
    }
    game_task_lists_=std::move(lists);
    return true;
}
std::shared_ptr<NativeRetailGameTaskLists>
NativeRetailGameSession::game_task_lists(
    RetailGameSessionFailure& failure) const noexcept {
    if(!validate_current_thread(failure)) return {};
    return game_task_lists_;
}
bool NativeRetailGameSession::ensure_initial_game_tasks(
    std::shared_ptr<NativeRetailGamePool> pool,
    RetailGameSessionFailure& failure) noexcept {
    if(!validate_current_thread(failure)) return false;
    if(!game_task_lists_ || !game_task_lists_->same_pool(pool,failure.task_lists)) {
        failure.kind=RetailGameSessionError::task_lists;
        failure.operation="initial game tasks require same-session callback heads";
        return false;
    }
    if(initial_game_tasks_) {
        if(initial_game_tasks_->same_pool(pool,failure.initial_game_tasks) &&
           initial_game_tasks_->same_lists(game_task_lists_,failure.initial_game_tasks))
            return true;
        failure.kind=RetailGameSessionError::initial_game_tasks;
        failure.operation="retained initial task owner uses another pool";
        return false;
    }
    auto tasks=NativeRetailInitialGameTasks::create(
        game_task_lists_,std::move(pool),failure.initial_game_tasks);
    if(!tasks) {
        failure.kind=RetailGameSessionError::initial_game_tasks;
        failure.operation="retained initial game task owner birth";
        return false;
    }
    initial_game_tasks_=std::move(tasks);
    return true;
}
std::shared_ptr<NativeRetailInitialGameTasks>
NativeRetailGameSession::initial_game_tasks(
    RetailGameSessionFailure& failure) const noexcept {
    if(!validate_current_thread(failure)) return {};
    return initial_game_tasks_;
}
bool NativeRetailGameSession::retain_source_task_1588c0(
    std::shared_ptr<NativeRetailTaskObject> task,
    RetailGameSessionFailure& failure) noexcept {
    if(!validate_current_thread(failure)) return false;
    if(!task) {
        failure.kind=RetailGameSessionError::task_domain;
        failure.operation="1588C0 real published task missing";
        return false;
    }
    source_task_1588c0_=std::move(task);
    return true;
}
std::shared_ptr<NativeRetailTaskObject>
NativeRetailGameSession::source_task_1588c0(
    RetailGameSessionFailure& failure) const noexcept {
    if(!validate_current_thread(failure)) return {};
    return source_task_1588c0_;
}
NativeRetailRenderCameras* NativeRetailGameSession::render_cameras(RetailGameSessionFailure& failure) noexcept {
 if(!validate_current_thread(failure))return nullptr;return &render_cameras_;
}
RetailArcadeLadderValues* NativeRetailGameSession::arcade_ladder_values(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &arcade_ladder_values_;
}
std::optional<std::int32_t> NativeRetailGameSession::fx_random_state_word(
    RetailGameSessionFailure& failure) const noexcept {
    if (!validate_current_thread(failure)) return {};
    return std::bit_cast<std::int32_t>(fx_random_.state_);
}
bool NativeRetailGameSession::store_fx_random_state_word_from_source(
    std::int32_t value, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    fx_random_.state_ = std::bit_cast<std::uint32_t>(value);
    return true;
}
std::optional<std::uint32_t> NativeRetailGameSession::random_low16_range_185c30(
    std::uint32_t limit, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return {};
    auto v = random_.low16_range(limit, failure.random);
    if (!v) {
        failure.kind = RetailGameSessionError::wrong_thread;
        failure.operation = failure.random.operation;
        return {};
    }
    return static_cast<std::uint32_t>(*v);
}
std::optional<std::uint32_t> NativeRetailGameSession::random_next_26d4a0(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return {};
    auto v = random_.next(failure.random);
    if (!v) {
        failure.kind = RetailGameSessionError::wrong_thread;
        failure.operation = failure.random.operation;
        return {};
    }
    return *v;
}
bool NativeRetailGameSession::random_seed_26d8e0(
    std::uint32_t seed, RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return false;
    if (!random_.seed(seed, failure.random)) {
        failure.kind = RetailGameSessionError::wrong_thread;
        failure.operation = failure.random.operation;
        return false;
    }
    return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64deb0(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64deb0;
}
bool NativeRetailGameSession::store_record_word_64deb0_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64deb0=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64deb4(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64deb4;
}
bool NativeRetailGameSession::store_record_word_64deb4_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64deb4=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64dfa8(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64dfa8;
}
bool NativeRetailGameSession::store_record_word_64dfa8_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64dfa8=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64dfac(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64dfac;
}
bool NativeRetailGameSession::store_record_word_64dfac_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64dfac=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64dfcc(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64dfcc;
}
bool NativeRetailGameSession::store_record_word_64dfcc_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64dfcc=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64dfd0(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64dfd0;
}
bool NativeRetailGameSession::store_record_word_64dfd0_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64dfd0=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64dfd4(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64dfd4;
}
bool NativeRetailGameSession::store_record_word_64dfd4_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64dfd4=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e09c(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e09c;
}
bool NativeRetailGameSession::store_record_word_64e09c_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e09c=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e0ac(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e0ac;
}
bool NativeRetailGameSession::store_record_word_64e0ac_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e0ac=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e0b4(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e0b4;
}
bool NativeRetailGameSession::store_record_word_64e0b4_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e0b4=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e0bc(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e0bc;
}
bool NativeRetailGameSession::store_record_word_64e0bc_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e0bc=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e0c4(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e0c4;
}
bool NativeRetailGameSession::store_record_word_64e0c4_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e0c4=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e0e0(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e0e0;
}
bool NativeRetailGameSession::store_record_word_64e0e0_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e0e0=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e148(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e148;
}
bool NativeRetailGameSession::store_record_word_64e148_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e148=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e1cc(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e1cc;
}
bool NativeRetailGameSession::store_record_word_64e1cc_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e1cc=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e1d0(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e1d0;
}
bool NativeRetailGameSession::store_record_word_64e1d0_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e1d0=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e1e8(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e1e8;
}
bool NativeRetailGameSession::store_record_word_64e1e8_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e1e8=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e2a4(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e2a4;
}
bool NativeRetailGameSession::store_record_word_64e2a4_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e2a4=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e2a8(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e2a8;
}
bool NativeRetailGameSession::store_record_word_64e2a8_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e2a8=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e2ac(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e2ac;
}
bool NativeRetailGameSession::store_record_word_64e2ac_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e2ac=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e6ac(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e6ac;
}
bool NativeRetailGameSession::store_record_word_64e6ac_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e6ac=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e784(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e784;
}
bool NativeRetailGameSession::store_record_word_64e784_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e784=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e788(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e788;
}
bool NativeRetailGameSession::store_record_word_64e788_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e788=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e78c(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e78c;
}
bool NativeRetailGameSession::store_record_word_64e78c_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e78c=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e790(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e790;
}
bool NativeRetailGameSession::store_record_word_64e790_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e790=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e7a0(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e7a0;
}
bool NativeRetailGameSession::store_record_word_64e7a0_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e7a0=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e7fc(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e7fc;
}
bool NativeRetailGameSession::store_record_word_64e7fc_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e7fc=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e85c(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e85c;
}
bool NativeRetailGameSession::store_record_word_64e85c_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e85c=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e860(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return std::bit_cast<std::int32_t>(auxiliary_texture_.gate_word_);
}
bool NativeRetailGameSession::store_record_word_64e860_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    auxiliary_texture_.gate_word_=std::bit_cast<std::uint32_t>(value);return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e874(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e874;
}
bool NativeRetailGameSession::store_record_word_64e874_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e874=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e878(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e878;
}
bool NativeRetailGameSession::store_record_word_64e878_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e878=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e904(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e904;
}
bool NativeRetailGameSession::store_record_word_64e904_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e904=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e908(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e908;
}
bool NativeRetailGameSession::store_record_word_64e908_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e908=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64e9cc(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64e9cc;
}
bool NativeRetailGameSession::store_record_word_64e9cc_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64e9cc=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ea04(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ea04;
}
bool NativeRetailGameSession::store_record_word_64ea04_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ea04=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ea80(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ea80;
}
bool NativeRetailGameSession::store_record_word_64ea80_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ea80=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eae0(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64eae0;
}
bool NativeRetailGameSession::store_record_word_64eae0_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64eae0=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eb34(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64eb34;
}
bool NativeRetailGameSession::store_record_word_64eb34_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64eb34=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eb54(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64eb54;
}
bool NativeRetailGameSession::store_record_word_64eb54_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64eb54=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eb70(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64eb70;
}
bool NativeRetailGameSession::store_record_word_64eb70_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64eb70=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eb7c(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64eb7c;
}
bool NativeRetailGameSession::store_record_word_64eb7c_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64eb7c=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eb80(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64eb80;
}
bool NativeRetailGameSession::store_record_word_64eb80_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64eb80=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eb84(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64eb84;
}
bool NativeRetailGameSession::store_record_word_64eb84_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64eb84=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eb88(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64eb88;
}
bool NativeRetailGameSession::store_record_word_64eb88_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64eb88=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ecfc(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ecfc;
}
bool NativeRetailGameSession::store_record_word_64ecfc_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ecfc=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ed04(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ed04;
}
bool NativeRetailGameSession::store_record_word_64ed04_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ed04=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ed8c(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ed8c;
}
bool NativeRetailGameSession::store_record_word_64ed8c_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ed8c=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ed98(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ed98;
}
bool NativeRetailGameSession::store_record_word_64ed98_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ed98=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64edf4(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64edf4;
}
bool NativeRetailGameSession::store_record_word_64edf4_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64edf4=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64edfc(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64edfc;
}
bool NativeRetailGameSession::store_record_word_64edfc_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64edfc=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64eee4(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64eee4;
}
bool NativeRetailGameSession::store_record_word_64eee4_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64eee4=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ef04(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ef04;
}
bool NativeRetailGameSession::store_record_word_64ef04_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ef04=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ef08(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ef08;
}
bool NativeRetailGameSession::store_record_word_64ef08_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ef08=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ef10(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ef10;
}
bool NativeRetailGameSession::store_record_word_64ef10_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ef10=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ef20(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ef20;
}
bool NativeRetailGameSession::store_record_word_64ef20_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ef20=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ef44(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ef44;
}
bool NativeRetailGameSession::store_record_word_64ef44_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ef44=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ef60(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ef60;
}
bool NativeRetailGameSession::store_record_word_64ef60_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ef60=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ef6c(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ef6c;
}
bool NativeRetailGameSession::store_record_word_64ef6c_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ef6c=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ef70(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ef70;
}
bool NativeRetailGameSession::store_record_word_64ef70_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ef70=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64ef84(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64ef84;
}
bool NativeRetailGameSession::store_record_word_64ef84_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64ef84=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f080(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f080;
}
bool NativeRetailGameSession::store_record_word_64f080_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f080=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f094(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f094;
}
bool NativeRetailGameSession::store_record_word_64f094_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f094=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f098(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f098;
}
bool NativeRetailGameSession::store_record_word_64f098_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f098=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f0a8(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f0a8;
}
bool NativeRetailGameSession::store_record_word_64f0a8_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f0a8=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f140(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f140;
}
bool NativeRetailGameSession::store_record_word_64f140_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f140=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f218(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f218;
}
bool NativeRetailGameSession::store_record_word_64f218_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f218=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f270(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f270;
}
bool NativeRetailGameSession::store_record_word_64f270_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f270=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f3ac(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f3ac;
}
bool NativeRetailGameSession::store_record_word_64f3ac_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f3ac=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f3b0(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f3b0;
}
bool NativeRetailGameSession::store_record_word_64f3b0_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f3b0=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f3fc(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f3fc;
}
bool NativeRetailGameSession::store_record_word_64f3fc_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f3fc=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f400(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f400;
}
bool NativeRetailGameSession::store_record_word_64f400_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f400=value;return true;
}
std::optional<std::int32_t> NativeRetailGameSession::record_word_64f408(RetailGameSessionFailure& failure)const noexcept {
    if(!validate_current_thread(failure))return {};
    return scalar_values_.word_64f408;
}
bool NativeRetailGameSession::store_record_word_64f408_from_source(std::int32_t value,RetailGameSessionFailure& failure)noexcept {
    if(!validate_current_thread(failure))return false;
    scalar_values_.word_64f408=value;return true;
}
} // namespace mka::retail
