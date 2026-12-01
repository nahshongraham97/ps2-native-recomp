"""Seal explicit reviewed authored evidence only; never follow receipt references."""
import ast
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(r"D:\Codex\work\mkar-retail-scene-reset-20261130")
HERE = Path(__file__).resolve().parent
DEST = "research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/scene-reset-fog"

MIXED = [
    "matching01/RESULT.json", "matching02/RESULT.json", "matching03/RESULT.json",
    "source-review/WORD_JOIN_RECEIPT.json", "source-review/SCENE_RESET_SOURCE_REVIEW01.json",
    "source-review/SCENE_RESET_SOURCE_REVIEW01.pre-final.json", "source-review/MANIFEST01.json",
    "fx-review/ORIGINAL_WORD_REJOIN01.json", "fx-review/FX_PRODUCTION_SEAM_REVIEW01.json",
    "fx-torch01/ORIGINAL_WORD_JOIN01.json", "fx-torch01/TORCH_FACTORY50_CONTRACT01.json",
    "fx-torch01/TORCH_RECORD_COMMANDS01.json", "input-review/ORIGINAL_WORD_JOIN01.json",
    "input-review/INPUT_PLACEHOLDER_SOURCE_CONTRACT01.json", "fog-reference01/REFERENCE_RECEIPT.json",
]
OMIT = {"word", "assembly", "instruction", "raw_hex", "original_bytes", "original_le_bytes",
        "word_diff", "birth_fields", "file_backed_rgba_words", "store_journal", "affine_bits",
        "payload_words", "field_codes", "links", "texture_record_words", "emitter_origin_words",
        "size_list_words", "initial_uv_words", "local_position_center", "local_position_spread",
        "velocity_center", "velocity_spread", "rgba", "ordered_builders", "bits", "dirty", "dirty_paths"}
SAFE = [
    "START_RECHECK01.json", "CURRENT_DOC_UPDATE01.json", "WORK_ITEM_UPDATE01.json",
    "run_focused01.py", "run_focused02.py", "prepare_focused02.py", "correct_source_comment01.py",
    "verify_comment_timestamp_join01.py", "run_fog12_falsification01.py", "run_fog12_falsification02.py",
    "focused-build01.log", "fog-falsification02-controller.log", "fog-falsification02-independent-controller.log",
    "source-review/GP_SCAN_RECEIPT.failed-empty.json", "source-review/GP_SCAN_RECEIPT.json",
    "source-review/SCAN_PREPARATION_FAILURE01.json", "source-review/fog-reset-test01/FIXTURE_FREEZE01.json",
    "fx-review/FAILED_CONTIGUITY_ASSUMPTION.json", "source-comment-correction01/RESULT.json",
    "source-comment-correction01/TIMESTAMP_ONLY_JOIN01.json", "source-comment-correction01/build.log",
    "fog-reference01/build.stderr.log", "fog-reference01/build.stdout.log", "fog-reference01/run.stderr.log",
    "fog-reference01/run.stdout.log", "input-review/proposal01/PROPOSAL_RECEIPT01.json",
    "fog-source-plants01/DRIVER_ADOPTION02.json", "fog-source-plants01/FINAL_PREPARATION02.json",
    "fog-source-plants01/FOG_SOURCE_PLANT_PLAN01.json", "fog-source-plants01/FOG_SOURCE_PLANT_PLAN02.json",
    "fog-source-plants01/PREPARATION01.json", "fog-source-plants01/RUNNER_PREPARATION01.json",
    "fog-source-plants01/freeze_fog_falsification02.py", "fog-source-plants01/independent_recheck_fog12.py",
    "fog-source-plants01/prepare_fog_falsification01.py", "fog-source-plants01/prepare_fog_runner01.py",
    "fog-source-plants01/verify_native_ssf_animation.before.py", "fog-source-plants01/verify_native_ssf_animation.py",
]
FOCUSED_NAMES = ["build.stderr.log", "build.stdout.log", "PROGRESS.json", "SOURCES_BEFORE.json",
                 "camera_bootstrap.json", "camera_bootstrap.stderr.log", "camera_bootstrap.stdout.log",
                 "fog_reset.json", "fog_reset.stderr.log", "fog_reset.stdout.log",
                 "game_records_main.stderr.log", "game_records_main.stdout.log",
                 "scene_bootstrap_prefix.json", "scene_bootstrap_prefix.stderr.log", "scene_bootstrap_prefix.stdout.log"]
FALSIFIER_NAMES = ["COMMANDS.json", "FOCUSED_BUILD_RECEIPT.json", "INDEPENDENT_RECHECK.json",
                  "LOCKED_AFTER_DRIVER.json", "LOCKED_BEFORE_DRIVER.json", "PLAN_INPUT.json", "POSITIVE_RESULT.json",
                  "RESULT.json", "SELECTED_COMPILE_RECIPES.json", "SELECTED_LINK_RECIPES.json",
                  "SOURCES_AFTER_ALL.json", "SOURCES_AFTER_BUILD.json", "SOURCES_BEFORE.json", "STATUS.json",
                  "STRICT_DRIVER.py", "driver_falsification.stderr.log", "driver_falsification.stdout.log",
                  "driver_preflight.stderr.log", "driver_preflight.stdout.log", "focused_build.stderr.log",
                  "focused_build.stdout.log", "positive_fog_guard_gpu.stderr.log", "positive_fog_guard_gpu.stdout.log",
                  "positive_fog_reset.stderr.log", "positive_fog_reset.stdout.log",
                  "preflight/DRIVER.py", "preflight/PLAN.json", "preflight/RESULT.json",
                  "plants/DRIVER.py", "plants/PLAN.json", "plants/RESULT.json"]
PLANTS = ["fog_bypass_foreign_thread_guard", "fog_clear_after_suffix", "fog_clear_before_detach",
          "fog_corrupt_file_backed_birth", "fog_drop_auxiliary_word", "fog_drop_blue", "fog_drop_enabled_word",
          "fog_drop_green", "fog_drop_red", "fog_gpu_checks_only_low_bit", "fog_gpu_drops_active_guard",
          "fog_missing_source_call", "positive_fog_guard_gpu", "positive_fog_reset"]


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    raw = path.read_bytes()
    return {"path": str(path.resolve()), "bytes": len(raw), "sha256": sha(raw)}


def write(name, value):
    path = HERE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(encode(value))
    return path


def project(value, omissions, location="", matching=False):
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            at = location + "/" + key
            is_command_sequence = key == "commands" and isinstance(child, list) and any(isinstance(x, dict) and "encoded" in x for x in child)
            original_table = key == "words" and not isinstance(child, (int, float))
            raw_value = (key.endswith("_word") or key.endswith("_words")) and isinstance(child, (str, list))
            if key in OMIT or original_table or raw_value or is_command_sequence or (matching and key in {"stdout", "stderr"}):
                omissions.append({"field": at, "value_type": type(child).__name__,
                                  "element_or_character_count": len(child) if hasattr(child, "__len__") else None,
                                  "canonical_value_sha256": sha(encode(child))})
                if is_command_sequence:
                    result["command_summary"] = {"count": len(child), "unordered_handler_occurrences": dict(sorted(collections.Counter(x.get("target", "UNRESOLVED") for x in child).items()))}
                continue
            result[key] = project(child, omissions, at, matching)
        return result
    if isinstance(value, list):
        return [project(child, omissions, location + "/" + str(i), matching) for i, child in enumerate(value)]
    return value


def main():
    rows = []
    seen = set()
    review_rows = []

    def add(path, suffix, reason):
        assert suffix.casefold() not in seen, suffix
        seen.add(suffix.casefold())
        assert path.suffix in {".json", ".log", ".py"}
        rows.append({"source_pin": pin(path), "destination_suffix": suffix,
                     "reference_following_authorized": False, "content_review": reason})

    for name in MIXED:
        source = ROOT / name
        before = pin(source)
        omissions = []
        original = json.loads(source.read_text())
        projected = project(original, omissions, matching=name.startswith("matching"))
        out = write("public-projections/" + name, {
            "schema": "mkar.scene-reset.public-source-range-count-hash-abi.v1",
            "status": "REVIEWED_PUBLIC_PROJECTION_ORIGINAL_PRIVATE", "original_receipt_pin": before,
            "reference_following_authorized": False, "projection": projected, "omissions": omissions,
            "scope": "Original ranges/counts/hashes/ABI/delay/caller prose retained. No raw instruction/data/command tables, original AOT bodies or vector outputs included. Original source proof remains authority; projection is a later editorial derivative."})
        assert pin(source) == before
        add(out, "public-source/" + name, "Mixed source proof/matching receipt reduced to public provenance, status, count/range/hash and ABI prose; private originals unchanged.")
        review_rows.append({"original": before, "public": pin(out), "omitted_fields": len(omissions)})

    names = list(SAFE)
    for directory in ["focused01", "focused02"]:
        names.extend(directory + "/" + name for name in FOCUSED_NAMES)
    names.extend("focused02/" + name for name in ["RESULT.json", "SOURCES_AFTER.json", "first_scene_pipeline.json", "first_scene_pipeline.stderr.log", "first_scene_pipeline.stdout.log", "game_records_main.json"])
    names.extend("fog-falsification02/" + name for name in FALSIFIER_NAMES)
    for case in PLANTS:
        case_files = ["RESULT.json", "link.log", "run.log"]
        if not case.startswith("positive_"):
            case_files.append("compile.log")
        names.extend("fog-falsification02/plants/" + case + "/" + name for name in case_files)
    for name in names:
        source = ROOT / name
        assert source.is_file(), "explicit selected file absent: " + name
        add(source, name, "Reviewed authored plan/controller/receipt/console log/hash snapshot. Actual payloads/binaries/SDK sources are not selected; nested references are inert.")
    # The proposal is deliberately HASH ONLY: no patch, proposed C++ or fixture body.
    proposal = ROOT / "input-review/proposal01/MINIMAL_210570.patch"
    proposal_receipt = json.loads((ROOT / "input-review/proposal01/PROPOSAL_RECEIPT01.json").read_text())
    proposal_hash = write("UNBUILT_210570_PROPOSAL_HASH_ONLY03.json", {
        "status": "UNBUILT_UNEXECUTED_D_ONLY_PROPOSAL_HASH_ONLY", "patch": pin(proposal),
        "declared_status": proposal_receipt["status"], "patch_or_proposed_source_included": False,
        "proposed_source_and_fixture_pins": proposal_receipt["production_proposals"] + [proposal_receipt["test_proposal"]],
        "reference_following_authorized": False, "builds_or_runs": 0})
    review = write("SOURCE_PROJECTION_REVIEW03.json", {"status": "EXPLICIT_MIXED_RECORD_CONTENT_REVIEW", "rows": review_rows,
        "original_records_unchanged": True, "excluded_original_material": ["ELF/PAK/MKO and texture/state payloads", "raw Ghidra/objdump bodies and word/command tables", "original/reference AOT bodies, matching C sources and vector TSVs", "executables/DLLs/objects/archives/compiler/SDK and captures", "model configuration, raw streamed reasoning and proposal source/patch"],
        "timestamp_join_scope": "Keep failed raw-object comparison and exact four-byte COFF timestamp reconstruction distinct. Code plant is rejected; no hash repin or runtime code equivalence inferred from timestamps alone.",
        "reference_following_authorized": False})
    for path in [proposal_hash, review, HERE / "build_scene_reset_package03.py", Path(__file__).resolve(), ROOT / "model-review/verify_git_index_batch01.py"]:
        ast.parse(path.read_text()) if path.suffix == ".py" else None
        add(path, "publication/" + path.name, "Reviewed authored publication controller/review/hash-only proposal; no original body/payload included.")
    manifest = write("PUBLICATION_ALLOWLIST03.json", {
        "schema": "mkar.scene-reset.explicit-evidence-allowlist.v1", "status": "EXPLICIT_CONTENT_REVIEWED_D_ONLY",
        "destination_root_relative_to_fork": DEST, "reference_following_authorized": False,
        "rows": rows, "counts": {"source_rows": len(rows), "uncompressed_source_bytes": sum(row["source_pin"]["bytes"] for row in rows), "mixed_public_projections": len(MIXED), "measured_source_plants": 12},
        "late_artifacts": "Final baseline/gates/prototypes/ledger/model advisory require separate explicitly reviewed and SHA-pinned addition manifests; never auto-follow references.",
        "measurement_chronology": "focused01 failure, focused02 pass and matching01/02/03 actual results retained without re-pinning. Timestamp-only join is supplementary, with rejected code mutation retained.",
        "claim_limits": "Bounded native scene-fog component/source proof only; reset suffix/globalFX/current-scene producer/consumer and whole-game admission remain OPEN; no new native credit."})
    print(json.dumps({"allowlist": pin(manifest), "counts": json.loads(manifest.read_text())["counts"]}, indent=2))


if __name__ == "__main__":
    main()
