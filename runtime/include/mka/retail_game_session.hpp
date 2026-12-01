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
#include <cstdint>
#include <memory>
#include <optional>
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
    const std::thread::id owner_thread_{std::this_thread::get_id()};
};
} // namespace mka::retail
