#pragma once
#include "mka/retail_scalar_values.hpp"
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

    std::optional<std::int32_t> record_word_64deb0(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64deb0_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64deb4(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64deb4_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64dfa8(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64dfa8_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64dfac(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64dfac_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64dfcc(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64dfcc_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64dfd0(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64dfd0_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64dfd4(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64dfd4_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e09c(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e09c_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e0ac(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e0ac_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e0b4(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e0b4_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e0bc(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e0bc_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e0c4(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e0c4_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e0e0(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e0e0_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e148(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e148_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e1cc(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e1cc_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e1d0(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e1d0_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e1e8(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e1e8_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e2a4(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e2a4_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e2a8(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e2a8_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e2ac(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e2ac_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e6ac(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e6ac_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e784(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e784_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e788(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e788_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e78c(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e78c_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e790(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e790_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e7a0(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e7a0_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e7fc(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e7fc_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e85c(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e85c_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e860(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e860_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e874(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e874_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e878(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e878_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e904(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e904_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e908(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e908_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64e9cc(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64e9cc_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ea04(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ea04_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ea80(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ea80_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eae0(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eae0_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eb34(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eb34_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eb54(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eb54_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eb70(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eb70_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eb7c(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eb7c_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eb80(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eb80_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eb84(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eb84_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eb88(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eb88_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ecfc(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ecfc_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ed04(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ed04_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ed8c(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ed8c_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ed98(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ed98_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64edf4(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64edf4_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64edfc(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64edfc_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64eee4(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64eee4_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ef04(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ef04_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ef08(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ef08_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ef10(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ef10_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ef20(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ef20_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ef44(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ef44_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ef60(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ef60_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ef6c(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ef6c_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ef70(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ef70_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64ef84(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64ef84_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f080(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f080_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f094(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f094_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f098(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f098_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f0a8(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f0a8_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f140(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f140_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f218(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f218_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f270(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f270_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f3ac(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f3ac_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f3b0(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f3b0_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f3fc(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f3fc_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f400(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f400_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
    std::optional<std::int32_t> record_word_64f408(RetailGameSessionFailure&) const noexcept;
    bool store_record_word_64f408_from_source(std::int32_t, RetailGameSessionFailure&) noexcept;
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
    RetailScalarValues scalar_values_;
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
