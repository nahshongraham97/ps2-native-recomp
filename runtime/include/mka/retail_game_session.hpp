#pragma once
#include "mka/retail_auxiliary_words.hpp"
#include "mka/retail_initial_task_state.hpp"
#include "mka/retail_game_controls.hpp"
#include "mka/retail_game_options.hpp"
#include "mka/retail_game_record_values.hpp"
#include "mka/retail_game_records_values.hpp"
#include "mka/retail_game_task_lists.hpp"
#include "mka/retail_initial_game_tasks.hpp"
#include "mka/retail_main_settings.hpp"
#include "mka/retail_random.hpp"
#include "mka/retail_fx_random.hpp"
#include "mka/retail_task_domain.hpp"
#include "mka/retail_profile_resource_ids.hpp"
#include "mka/retail_profile_aggregate.hpp"
#include "mka/retail_live_scene_reference.hpp"
#include "mka/retail_camera_world.hpp"
#include "mka/retail_auxiliary_texture.hpp"
#include "mka/retail_arcade_ladder.hpp"
#include "mka/material_maintenance.hpp"
#include <array>
#include <cstdint>
#include <memory>
#include <optional>
#include <stdexcept>
#include <thread>

namespace mka::retail {
enum class RetailGameSessionError { none, wrong_thread, allocation, controls, settings, native_exception, task_domain, task_lists, initial_game_tasks, options, profile_records, game_step };
struct RetailGameSessionFailure {
    RetailGameSessionError kind{RetailGameSessionError::none};
    const char* operation{""};
    RetailGameControlsFailure controls;
    RetailGameOptionsFailure options;
    RetailMainSettingsFailure settings;
    RetailRandomFailure random;
    RetailTaskDomainFailure task_domain;
    RetailGameTaskListFailure task_lists;
    RetailInitialGameTaskFailure initial_game_tasks;
    game::MaterialMaintenanceFailure game_step;
};
// Native game globals outlive an individual main/frame-control object. This
// owner has no guest address map, register state or platform device model.
// Controls model only proven game-info state, not a complete registry value.
class NativeRetailRendererCore;
class NativeRetailSavedProfileRecords;
class NativeRetailLoadedSystemArt;
class NativeRetailGameSession final : public std::enable_shared_from_this<NativeRetailGameSession> {
public:
    static std::shared_ptr<NativeRetailGameSession> create(RetailGameSessionFailure&) noexcept;
    ~NativeRetailGameSession();
    NativeRetailGameSession(const NativeRetailGameSession&) = delete;
    NativeRetailGameSession& operator=(const NativeRetailGameSession&) = delete;
    bool validate_current_thread(RetailGameSessionFailure&) const noexcept;
    std::shared_ptr<NativeRetailGameControls> controls(RetailGameSessionFailure&) const noexcept;
    std::shared_ptr<NativeRetailMainSettings> settings(RetailGameSessionFailure&) const noexcept;
    // 185CB0/185CC0 scalar game mode; distinct from history, reentry and profile.
    std::optional<std::int32_t> scalar_mode(RetailGameSessionFailure&) const noexcept;
    bool store_scalar_mode_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    // 26F1E0/26ED50 native auxiliary words stored cleanly on NativeRetailAuxiliaryWords.
    std::optional<std::int32_t> auxiliary_first(RetailGameSessionFailure&) const noexcept;
    bool store_auxiliary_first_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> auxiliary_second(RetailGameSessionFailure&) const noexcept;
    bool store_auxiliary_second_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    // Verified RetailGameRecordsValues scalar globals bound for Stage-B functions.
    std::optional<std::int32_t> record_word_64e180(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e180_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e1f0(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e1f0_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e290(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e290_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e2a0(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e2a0_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eac0(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eac0_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eac4(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eac4_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    // Raw32 source words share the actual fog/notification state owners. These
    // accessors preserve every bit; nonzero enable values are not normalized.
    std::optional<std::int32_t> record_word_64deb8(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64deb8_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e500(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e500_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e0dc(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e0dc_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    // Distinct raw source values: the current scene scalar and its explicit
    // particle publication. Neither is the material/physics game-step delta.
    std::optional<game::MaterialScalarWord> current_scene_scalar(
        RetailGameSessionFailure&) const noexcept;
    // Storage leaf only. The actual scene producer must supply its own proved
    // mode/index gates and required animation/camera effects before calling.
    bool store_current_scene_scalar_from_source(
        game::MaterialScalarWord, RetailGameSessionFailure&) noexcept;
    std::optional<game::MaterialScalarWord> published_particle_scene_scalar(
        RetailGameSessionFailure&) const noexcept;
    bool publish_particle_scene_scalar_from_210570(
        RetailGameSessionFailure&) noexcept;
    // Borrowed values require this retained session to span the call.
    NativeRetailGameOptions* game_options(RetailGameSessionFailure&) noexcept;
    NativeRetailRandom* random(RetailGameSessionFailure&) noexcept;
    // One separate shared particle stream; never reseeded at Armory birth.
    NativeRetailFxRandom* fx_random(RetailGameSessionFailure&) noexcept;
    // Live FX LCG state word (0x0064C808, ABABABAB birth) & audited loader-zero
    // Stage-B scalar globals, plus 26D4A0/26D8E0/185C30 RNG session bindings.
    std::optional<std::int32_t> fx_random_state_word(RetailGameSessionFailure&) const noexcept;
    bool store_fx_random_state_word_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::uint32_t> random_low16_range_185c30(std::uint32_t limit, RetailGameSessionFailure&) noexcept;
    std::optional<std::uint32_t> random_next_26d4a0(RetailGameSessionFailure&) noexcept;
    bool random_seed_26d8e0(std::uint32_t seed, RetailGameSessionFailure&) noexcept;

    static constexpr std::array<std::uint32_t, 72> kAuditedGpScalarAddresses{
        0x0064deb0u, 0x0064deb4u, 0x0064dfa8u, 0x0064dfacu, 0x0064dfccu, 0x0064dfd0u,
        0x0064dfd4u, 0x0064e09cu, 0x0064e0acu, 0x0064e0b4u, 0x0064e0bcu, 0x0064e0c4u,
        0x0064e0e0u, 0x0064e148u, 0x0064e1ccu, 0x0064e1d0u, 0x0064e1e8u, 0x0064e2a4u,
        0x0064e2a8u, 0x0064e2acu, 0x0064e6acu, 0x0064e784u, 0x0064e788u, 0x0064e78cu,
        0x0064e790u, 0x0064e7a0u, 0x0064e7fcu, 0x0064e85cu, 0x0064e860u, 0x0064e874u,
        0x0064e878u, 0x0064e904u, 0x0064e908u, 0x0064e9ccu, 0x0064ea04u, 0x0064ea80u,
        0x0064eae0u, 0x0064eb34u, 0x0064eb54u, 0x0064eb70u, 0x0064eb7cu, 0x0064eb80u,
        0x0064eb84u, 0x0064eb88u, 0x0064ecfcu, 0x0064ed04u, 0x0064ed8cu, 0x0064ed98u,
        0x0064edf4u, 0x0064edfcu, 0x0064eee4u, 0x0064ef04u, 0x0064ef08u, 0x0064ef10u,
        0x0064ef20u, 0x0064ef44u, 0x0064ef60u, 0x0064ef6cu, 0x0064ef70u, 0x0064ef84u,
        0x0064f080u, 0x0064f094u, 0x0064f098u, 0x0064f0a8u, 0x0064f140u, 0x0064f218u,
        0x0064f270u, 0x0064f3acu, 0x0064f3b0u, 0x0064f3fcu, 0x0064f400u, 0x0064f408u
    };
    static consteval std::uint32_t audited_gp_scalar_slot(std::uint32_t addr) {
        for (std::uint32_t i = 0; i < kAuditedGpScalarAddresses.size(); ++i) {
            if (kAuditedGpScalarAddresses[i] == addr) return i;
        }
        throw std::logic_error("un-audited $gp scalar address");
    }
    std::optional<std::int32_t> audited_gp_scalar_word(std::uint32_t slot, RetailGameSessionFailure&) const noexcept;
    bool store_audited_gp_scalar_word_from_source(std::uint32_t slot, std::int32_t value, RetailGameSessionFailure&) noexcept;
    template<std::uint32_t SourceAddress>
    std::optional<std::int32_t> gp_scalar_word(RetailGameSessionFailure& f) const noexcept {
        return audited_gp_scalar_word(audited_gp_scalar_slot(SourceAddress), f);
    }
    template<std::uint32_t SourceAddress>
    bool store_gp_scalar_word_from_source(std::int32_t value, RetailGameSessionFailure& f) noexcept {
        return store_audited_gp_scalar_word_from_source(audited_gp_scalar_slot(SourceAddress), value, f);
    }
    // One current source-step owner shared by Main/materials/effects. Reads do
    // not refresh. Before the actual source initialization it refuses by name.
    std::shared_ptr<game::NativeMaterialGameStep> game_step(RetailGameSessionFailure&) const noexcept;
    bool refresh_game_step_from_122ad0(RetailGameSessionFailure&) noexcept;
    bool clear_game_step_from_17a9a0(RetailGameSessionFailure&) noexcept;
    std::optional<game::MaterialScalarWord> apply_zero_game_step_from_122b90(
        game::MaterialScalarWord,RetailGameSessionFailure&) noexcept;
    NativeRetailAuxiliaryWords* auxiliary_words(RetailGameSessionFailure&) noexcept;
    NativeRetailInitialTaskState* initial_task_state(RetailGameSessionFailure&) noexcept;
    NativeRetailTaskDomain* task_domain(RetailGameSessionFailure&) noexcept;
    RetailGameRecordResetSnapshot* game_record_values(RetailGameSessionFailure&) noexcept;
    RetailGameRecordsValues* game_records_values(RetailGameSessionFailure&) noexcept;
    NativeRetailRenderCameras* render_cameras(RetailGameSessionFailure&) noexcept;
    NativeRetailAuxiliaryTexture* auxiliary_texture(RetailGameSessionFailure&) noexcept;
    RetailArcadeLadderValues* arcade_ladder_values(RetailGameSessionFailure&) noexcept;
    NativeRetailProfileResourceIds* profile_resource_ids(RetailGameSessionFailure&) noexcept;
    NativeRetailProfileAggregate* profile_aggregate(RetailGameSessionFailure&) noexcept;
    NativeRetailSavedProfileRecords* saved_profile_records(RetailGameSessionFailure&) noexcept;
    std::shared_ptr<NativeRetailLoadedSystemArt> loaded_system_art(RetailGameSessionFailure&) const noexcept;
    std::shared_ptr<NativeRetailRendererCore> renderer_core(RetailGameSessionFailure&) const noexcept;
    NativeRetailSceneReference* live_scene_reference(RetailGameSessionFailure&) noexcept;
    bool ensure_game_task_lists(std::shared_ptr<NativeRetailGamePool>,
        RetailGameSessionFailure&) noexcept;
    std::shared_ptr<NativeRetailGameTaskLists> game_task_lists(
        RetailGameSessionFailure&) const noexcept;
    bool ensure_initial_game_tasks(std::shared_ptr<NativeRetailGamePool>,
        RetailGameSessionFailure&) noexcept;
    std::shared_ptr<NativeRetailInitialGameTasks> initial_game_tasks(
        RetailGameSessionFailure&) const noexcept;
    bool retain_source_task_1588c0(std::shared_ptr<NativeRetailTaskObject>,
        RetailGameSessionFailure&) noexcept;
    std::shared_ptr<NativeRetailTaskObject> source_task_1588c0(
        RetailGameSessionFailure&) const noexcept;
private:
    friend class NativeRetailRendererCore;
    friend class NativeRetailLoadedSystemArt;
    std::shared_ptr<NativeRetailLoadedSystemArt> system_art_;
    std::shared_ptr<NativeRetailRendererCore> renderer_core_;
    NativeRetailGameSession(std::shared_ptr<NativeRetailGameControls>,
        std::shared_ptr<NativeRetailMainSettings>,
        std::unique_ptr<NativeRetailTaskDomain>) noexcept;
    std::shared_ptr<NativeRetailGameControls> controls_;
    std::shared_ptr<NativeRetailMainSettings> settings_;
    std::unique_ptr<NativeRetailTaskDomain> task_domain_;
    NativeRetailGameOptions game_options_;
    NativeRetailRandom random_;
    NativeRetailFxRandom fx_random_;
    std::shared_ptr<game::NativeMaterialGameStep> game_step_;
    bool game_step_mutation_active_{};
    NativeRetailAuxiliaryWords auxiliary_;
    NativeRetailInitialTaskState initial_task_state_;
    RetailGameRecordResetSnapshot game_record_values_;
    RetailGameRecordsValues game_records_values_;
    NativeRetailRenderCameras render_cameras_{*this};
    NativeRetailAuxiliaryTexture auxiliary_texture_{*this};
    RetailArcadeLadderValues arcade_ladder_values_;
    NativeRetailProfileResourceIds profile_resource_ids_{*this};
    NativeRetailProfileAggregate profile_aggregate_;
    std::unique_ptr<NativeRetailSavedProfileRecords> saved_profile_records_;
    NativeRetailSceneReference live_scene_reference_{*this};
    std::shared_ptr<NativeRetailGameTaskLists> game_task_lists_;
    std::shared_ptr<NativeRetailInitialGameTasks> initial_game_tasks_;
    std::shared_ptr<NativeRetailTaskObject> source_task_1588c0_;
    std::int32_t scalar_mode_{}; // Source scalar has BSS zero birth, no guest storage.
    // Separate loader-zero births; later scene writes do not alter an already
    // published particle value until the next explicit210570 call.
    game::MaterialScalarWord current_scene_scalar_{0};
    game::MaterialScalarWord published_particle_scene_scalar_{0};
    std::array<std::int32_t, kAuditedGpScalarAddresses.size()> audited_gp_scalars_{};
    const std::thread::id owner_thread_{std::this_thread::get_id()};
};

namespace generated_v2 {
inline std::optional<std::uint32_t> retail_random_low16_range_185c30(
    NativeRetailGameSession& session, RetailGameSessionFailure& failure, std::uint32_t limit) noexcept {
    return session.random_low16_range_185c30(limit, failure);
}
inline std::optional<std::uint32_t> retail_random_next_26d4a0(
    NativeRetailGameSession& session, RetailGameSessionFailure& failure) noexcept {
    return session.random_next_26d4a0(failure);
}
inline bool retail_random_seed_26d8e0(
    NativeRetailGameSession& session, RetailGameSessionFailure& failure, std::uint32_t seed) noexcept {
    return session.random_seed_26d8e0(seed, failure);
}
} // namespace generated_v2
} // namespace mka::retail
