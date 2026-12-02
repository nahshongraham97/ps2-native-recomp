#include "mka/retail_world_plugins.hpp"
#include "mka/retail_skin_plugins.hpp"
#include "native_retail_startup.hpp"
#include "mka/retail_movie_controller.hpp"
#include "mka/content_volume.hpp"
#include "mka/retail_game_records_values.hpp"
#include "mka/retail_render_definitions.hpp"
#include "mka/retail_auxiliary_texture.hpp"
#include <optional>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <string>
#include <string_view>
#include <vector>
#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#undef near
#undef far
#include <GL/gl.h>
#include <bcrypt.h>
#endif

auto* volatile required_native_entry = &mka::retail::run_native_retail;

int main(int argc, char** argv) {
    std::printf("=== Headless Offscreen Full-Entry Run (Zero Visible Windows, Zero Audio Endpoints) ===\n");
    std::printf("TASK_BOARD.md row 10 compliance: offscreen SDL_WINDOW_HIDDEN context only.\n\n");

    if (argc != 1) {
        std::fprintf(stderr, "FAIL: headless full-entry accepts no arguments; movie corruption plant belongs to test_native_retail_display_movie_presentation.\n");
        return 1;
    }
    (void)argv;

    // Set bounded iteration count for headless diagnostic observation
    if (!std::getenv("MKA_HEADLESS_MAX_FRAMES")) {
#ifdef _WIN32
        _putenv("MKA_HEADLESS_MAX_FRAMES=60");
#else
        setenv("MKA_HEADLESS_MAX_FRAMES", "60", 1);
#endif
    }
    const char* frame_limit_str = std::getenv("MKA_HEADLESS_MAX_FRAMES");
    std::printf("[headless-setup] Frame limit bounded by MKA_HEADLESS_MAX_FRAMES = %s\n",
        frame_limit_str ? frame_limit_str : "unbounded");

    // Create disposable offscreen content volume fixture
    const auto fixture_root = std::filesystem::temp_directory_path() / "mka_headless_retail_fixture";
    std::error_code ec;
    std::filesystem::remove_all(fixture_root, ec);
    std::filesystem::create_directories(fixture_root / "MODULES", ec);
    std::filesystem::create_directories(fixture_root / "art", ec);
    std::filesystem::create_directories(fixture_root / "sndsps2", ec);

    {
        std::ofstream dnas(fixture_root / "MODULES" / "DNAS310.IMG", std::ios::binary);
        dnas << "owned-native-startup-fixture";
    }
    {
        std::ofstream slus(fixture_root / "SLUS_214.10", std::ios::binary);
        slus << "slus-fixture";
    }
    {
        std::ofstream dummy_art(fixture_root / "art" / "font.art", std::ios::binary);
        dummy_art << "art-data-stream";
    }

    // Stage authentic gameart.ssf required by 19B530 loaded system art
    const std::filesystem::path art_candidates[] = {
        "../../../../private-inputs/native-ps2-loose-20261121/art/gameart.ssf",
        "../../../private-inputs/native-ps2-loose-20261121/art/gameart.ssf",
        "../../private-inputs/native-ps2-loose-20261121/art/gameart.ssf",
        "private-inputs/native-ps2-loose-20261121/art/gameart.ssf"
    };
    for (const auto& ac : art_candidates) {
        if (std::filesystem::exists(ac)) {
            std::filesystem::create_hard_link(ac, fixture_root / "art" / "gameart.ssf", ec);
            if (ec) {
                ec.clear();
                std::filesystem::copy_file(ac, fixture_root / "art" / "gameart.ssf",
                    std::filesystem::copy_options::overwrite_existing, ec);
            }
            break;
        }
    }

    // Stage authentic GAMER.OVL (384-byte module required by 3DDA60)
    const std::filesystem::path gamer_candidates[] = {
        "../../../research/inputs/modules/GAMER.ovl",
        "../../research/inputs/modules/GAMER.ovl",
        "research/inputs/modules/GAMER.ovl",
        "../../../../research/inputs/modules/GAMER.ovl",
        "../../ps2-native-recomp/games/mkarmageddon/disc-files/GAMER.OVL",
        "../ps2-native-recomp/games/mkarmageddon/disc-files/GAMER.OVL"
    };
    bool gamer_staged = false;
    for (const auto& c : gamer_candidates) {
        if (std::filesystem::exists(c)) {
            std::filesystem::copy_file(c, fixture_root / "GAMER.OVL",
                std::filesystem::copy_options::overwrite_existing, ec);
            gamer_staged = true;
            break;
        }
    }
    if (!gamer_staged) {
        std::vector<std::uint8_t> gamer(384, 0);
        auto put_u32 = [&](std::size_t offset, std::uint32_t val) {
            gamer[offset + 0] = static_cast<std::uint8_t>(val & 0xff);
            gamer[offset + 1] = static_cast<std::uint8_t>((val >> 8) & 0xff);
            gamer[offset + 2] = static_cast<std::uint8_t>((val >> 16) & 0xff);
            gamer[offset + 3] = static_cast<std::uint8_t>((val >> 24) & 0xff);
        };
        put_u32(0x00, 0x336f574d);
        put_u32(0x04, 2);
        put_u32(0x08, 0x007c4880);
        put_u32(0x18, 0x007c4880 + 0x110);
        put_u32(0x1c, 0x007c4880 + 0x114);
        put_u32(0x100, 0x24030001);
        put_u32(0x104, 0x03e00008);
        put_u32(0x108, 0xaf83b0b0);
        put_u32(0x110, 0x007c4980);
        std::ofstream gamer_out(fixture_root / "GAMER.OVL", std::ios::binary);
        gamer_out.write(reinterpret_cast<const char*>(gamer.data()), gamer.size());
    }

    // Stage authentic MSLASSET.MS2 and MSLASSET.MS4 required by 23D4D0 sound bank jobs
    const std::filesystem::path sound_candidates[] = {
        "../../../../private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon/sndsps2",
        "../../../private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon/sndsps2",
        "../../private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon/sndsps2"
    };
    for (const auto& sc : sound_candidates) {
        if (std::filesystem::exists(sc / "MSLASSET.MS2")) {
            std::filesystem::create_hard_link(sc / "MSLASSET.MS2", fixture_root / "sndsps2" / "MSLASSET.MS2", ec);
            if (ec) {
                ec.clear();
                std::filesystem::copy_file(sc / "MSLASSET.MS2", fixture_root / "sndsps2" / "MSLASSET.MS2",
                    std::filesystem::copy_options::overwrite_existing, ec);
            }
            if (std::filesystem::exists(sc / "MSLASSET.MS4")) {
                std::filesystem::create_hard_link(sc / "MSLASSET.MS4", fixture_root / "sndsps2" / "MSLASSET.MS4", ec);
                if (ec) {
                    ec.clear();
                    std::filesystem::copy_file(sc / "MSLASSET.MS4", fixture_root / "sndsps2" / "MSLASSET.MS4",
                        std::filesystem::copy_options::overwrite_existing, ec);
                }
            }
            break;
        }
    }

    std::printf("[headless-setup] Content volume root: %s\n", fixture_root.string().c_str());

    mka::content::ContentVolumeFailure cvf;
    auto volume = mka::content::NativeContentVolume::open(fixture_root, cvf);
    if (!volume) {
        std::fprintf(stderr, "FAIL: Could not create NativeContentVolume: %s\n", cvf.host_error.message().c_str());
        return 1;
    }

    // Initialize startup state
    mka::retail::NativeRetailStartupState state(std::move(*volume), {"cdrom0:\\SLUS_214.10"});
    mka::retail::StartupFailure f;

    // Clear telemetry log prior to run
    mka::retail::clear_placeholder_telemetry();

    std::printf("[headless-run] Calling run_native_retail...\n");
    auto result = mka::retail::run_native_retail(state, f);

    // Retrieve recorded placeholder telemetry
    const auto& log = mka::retail::placeholder_telemetry_log();
    std::printf("\n=== Headless Run Execution Telemetry ===\n");
    if (result) {
        std::printf("  run_native_retail returned: exit code %lld\n", static_cast<long long>(*result));
    } else {
        std::printf("  run_native_retail returned: no value (inspect exact StartupFailure below)\n");
    }
    std::printf("  StartupFailure kind: %d, operation: %s\n", static_cast<int>(f.kind), f.operation ? f.operation : "(none)");
    std::printf("  Total placeholder invocations recorded: %zu\n\n", log.size());

    std::printf("--- Ordered Sequence of Placeholders Hit ---\n");
    std::map<std::uint32_t, std::uint32_t> hit_counts;
    std::vector<std::string> ordered_distinct;
    std::set<std::uint32_t> seen_ids;

    for (std::size_t i = 0; i < log.size(); ++i) {
        const auto& rec = log[i];
        hit_counts[rec.placeholder_id]++;
        if (seen_ids.insert(rec.placeholder_id).second) {
            ordered_distinct.push_back(rec.name);
            std::printf("  [%zu] First hit at frame %llu: #%u %s\n",
                ordered_distinct.size(),
                static_cast<unsigned long long>(rec.frame_hit),
                rec.placeholder_id,
                rec.name);
        }
    }

    std::printf("\n--- Distinct Placeholders Encountered (%zu of 25 registered) ---\n", seen_ids.size());
    for (const auto& [id, count] : hit_counts) {
        std::printf("  Placeholder #%u: called %u time(s)\n", id, count);
    }

    // This is a required-source-boundary test, not a completed game/frame run.
    constexpr std::string_view expected_operation =
        "126420: native Specskin plugin 218FA0 and later engine effects are unbound";
    const bool expected_stop = !result &&
        f.kind == mka::retail::StartupError::memory_owners && f.operation &&
        std::string_view(f.operation) == expected_operation;
    bool no_game_frames = true;
    for (const auto& rec : log) no_game_frames = no_game_frames && rec.frame_hit == 0;
    const auto movie = mka::retail::last_movie_presentation_telemetry();
    const bool no_movie_work = movie.gl_draw_calls == 0 && movie.presents == 0 &&
        movie.frame_readbacks == 0 && movie.diagnostic_readbacks == 0;
    mka::retail::RetailGameSessionFailure sf;
    const auto session = state.game_session;
    auto* words = session ? session->game_records_values(sf) : nullptr;
    // Original Main calls127260 before1861B0. The required2DFD70 stop must
    // retain225D40/225DA0 effects and leave later1861C0/125D60 effects absent.
    // Independent birth goldens:64E2A0/64E290/64E500 are BSS zero;
    // file-backed59B560..56C are four0x3f800000 words (including auxiliary).
    const bool source_prefix_effects = words && words->word_64e2a0 == 0 &&
        words->word_64e290 == 0 &&
        std::bit_cast<std::uint32_t>(words->scene_fog.red) == 0x3f800000u &&
        std::bit_cast<std::uint32_t>(words->scene_fog.green) == 0x3f800000u &&
        std::bit_cast<std::uint32_t>(words->scene_fog.blue) == 0x3f800000u &&
        words->scene_fog.auxiliary_word == 0x3f800000u && words->scene_fog.enabled_word == 0 &&
        words->renderer_notification_registration == mka::retail::RetailRendererNotificationRegistration::scene_poll_225d50 &&
        words->renderer_source_flag == 1 && words->renderer_notice == 0;
    mka::retail::RetailCameraWorldFailure camera_failure;
    auto* cameras = session ? session->render_cameras(sf) : nullptr;
    const auto camera_state = cameras ? cameras->observe(camera_failure) :
        std::optional<mka::retail::RetailRenderCameraObservation>{};
    const bool actual_first_scene_count = camera_state && camera_state->count_producer_admitted && camera_state->count == 1;
    // Actual126420 has now installed131 and copied all five pending source
    // definitions. No native pipeline factory or stream-rights assignment ran.
    mka::retail::RetailRendererCoreFailure core_failure;
    const auto core = session ? session->renderer_core(sf) : nullptr;
    const auto definitions = core ? core->game_render_definitions(core_failure) : nullptr;
    mka::retail::RetailRenderDefinitionsFailure definition_failure;
    const auto pending = definitions ? definitions->observe(definition_failure) :
        std::optional<mka::retail::RetailRenderDefinitionsObservation>{};
    using Kind=mka::retail::RetailRenderDefinitionKind;
    using Recipe=mka::retail::RetailRenderDefinitionTemplate;
    const std::vector<mka::retail::RetailPendingRenderDefinition> source_rows{
        {2,0,Kind::source_kind_two,Recipe::startup_a},
        {0x10026,0,Kind::source_kind_one,Recipe::startup_b},
        {0x10006,0,Kind::source_kind_one,Recipe::startup_c},
        {0x1001,0,Kind::source_kind_one,Recipe::startup_d},
        {1,0,Kind::source_kind_one,Recipe::startup_d}};
    const auto registrations = core ? core->registered(core_failure) :
        std::optional<std::vector<mka::retail::RetailRendererPluginSpec>>{};
    const bool actual_game_definitions = pending && pending->definitions==source_rows &&
        registrations && registrations->size()==28 && (*registrations)[14]==mka::retail::RetailRendererPluginSpec{0x131,0} &&
        (*registrations)[27]==mka::retail::RetailRendererPluginSpec{0xff,0} &&
        (*registrations)[23]==mka::retail::RetailRendererPluginSpec{0x509,12} &&
        (*registrations)[24]==mka::retail::RetailRendererPluginSpec{0x116,0} &&
        (*registrations)[25]==mka::retail::RetailRendererPluginSpec{0x1b7,0} &&
        (*registrations)[26]==mka::retail::RetailRendererPluginSpec{0x11e,0} &&
        !core->native_plugins_constructed() && !core->diagnostic_services_constructed();
    const auto world_definitions=core?core->world_plugins(core_failure):nullptr;
    mka::retail::RetailWorldPluginFailure world_failure;
    const auto world_registration=world_definitions?world_definitions->observe(world_failure):
        std::optional<mka::retail::RetailWorldPluginObservation>{};
    const bool actual_world_definitions=world_registration && world_registration->core_profiles.size()==9 &&
        world_registration->object_profiles.size()==17 && world_registration->source_registration_operations==35 &&
        world_registration->source_no_effect_stream_setters==4;
    const auto skin=core?core->skin_plugins(core_failure):nullptr;
    mka::retail::RetailSkinPluginFailure skin_failure;
    const auto skin_registration=skin?skin->observe(skin_failure):
        std::optional<mka::retail::RetailSkinPluginObservation>{};
    const bool actual_skin_definition=skin_registration&&skin_registration->source_registration_operations==7&&
        !skin->resources(skin_failure)&&skin_failure.kind==mka::retail::RetailSkinPluginError::engine_required;
    const bool actual_required_call = log.size() == 1 && log.front().placeholder_id == 0 &&
        log.front().frame_hit == 0 && std::string_view(log.front().name) == "continue_first_scene_at_218fa0";
    // Read the one actual Session-owned auxiliary owner. Missing owner or
    // failed observation is a failure, not inferred source absence.
    auto* auxiliary = session ? session->auxiliary_texture(sf) : nullptr;
    mka::retail::RetailAuxiliaryTextureFailure auxiliary_failure;
    const auto auxiliary_state = auxiliary ? auxiliary->observe(auxiliary_failure) :
        std::optional<mka::retail::RetailAuxiliaryTextureObservation>{};
    const bool auxiliary_prefix_effects = auxiliary_state &&
        auxiliary_state->gate_word == 0 && !auxiliary_state->has_texture &&
        !auxiliary_state->has_cached_raster && !auxiliary_state->residency_retained &&
        !auxiliary_state->clearing;
    // Untouched BSS-null owner assertions do not prove live-alias cleanup;
    // that remains the connected real Texture/Raster resource-owner fixture.
    if (!fixture_root.empty()) std::filesystem::remove_all(fixture_root, ec);
    if (!expected_stop || !no_game_frames || !no_movie_work || !source_prefix_effects || !auxiliary_prefix_effects || !actual_first_scene_count || !actual_required_call || !actual_game_definitions || !actual_world_definitions || !actual_skin_definition) {
        std::fprintf(stderr, "FAIL: Headless required 218FA0 source frontier mismatch!\n");
        std::fprintf(stderr, "  Expected: no result, memory_owners, exact 218FA0 operation, actual 28 registrations including Skin/1B7/HAnim/Specular, registration/flag/count prefix, untouched later reset state and actual auxiliary null state, no game/movie frames\n");
        std::fprintf(stderr, "  Observed: kind=%d operation=%s prefix=%d auxiliary=%d no_game_frames=%d no_movie_work=%d placeholders=%zu distinct/%zu calls\n",
            static_cast<int>(f.kind), f.operation ? f.operation : "(none)",
            source_prefix_effects, auxiliary_prefix_effects, no_game_frames, no_movie_work, seen_ids.size(), log.size());
        return 1;
    }
    std::printf("[headless-gate] PASS_REQUIRED_218FA0_STOP: exact source boundary; registration/flag/count plus five pending definitions, World/Skin/1B7/HAnim/Specular registration; engine construction and later reset not reached; zero game/movie frames; %zu distinct placeholders/%zu calls (observed, not whole-game acceptance).\n",
        seen_ids.size(), log.size());
    return 0;
}
