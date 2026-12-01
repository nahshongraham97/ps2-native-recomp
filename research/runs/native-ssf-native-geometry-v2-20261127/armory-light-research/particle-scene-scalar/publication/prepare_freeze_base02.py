"""Append explicitly reviewed freeze/reference evidence in a new immutable base version."""
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEST = "research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/particle-scene-scalar"
MIXED = ["input-source-review/SOURCE_REVALIDATION01.json",
         "input-source-review/reference01/BEFORE_EXECUTION.json",
         "input-source-review/reference01/BEFORE_EXECUTION02.json"]
SAFE = ["ADOPTION01.json", "DRIVER_ADOPTION01.json",
        "input-source-review/COMPILER_MATRIX_SUMMARY01.json", "input-source-review/REFERENCE_SUMMARY01.json",
        "input-source-review/matching_driver.py", "input-source-review/CW_PREP_LAUNCH_FAILURE01.json",
        "input-source-review/reference01/REFERENCE_RESULT.json", "input-source-review/reference01/COMPILE.json",
        "input-source-review/reference01/COMPILE02.json", "input-source-review/reference01/RUN02.json",
        "input-source-review/reference01/compile02.stdout.log", "input-source-review/reference01/compile02.stderr.log",
        "input-source-review/reference01/run02.stdout.log", "input-source-review/reference01/run02.stderr.log",
        "focused01/RESULT.json", "focused01/scalar.stdout.log", "focused01/scalar.stderr.log",
        "focused01/headless-prior-pin.stdout.log", "focused01/headless-prior-pin.stderr.log",
        "focused02/RESULT.json", "focused02/build.stdout.log", "focused02/build.stderr.log",
        "focused02/scalar.stdout.log", "focused02/scalar.stderr.log", "focused02/headless.stdout.log",
        "focused02/headless.stderr.log", "model-review/freeze-review02/FROZEN_SOURCE_FIXTURE_REVIEW02.json"]


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def pin(path):
    raw = path.read_bytes()
    return {"path": str(path.resolve()), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def write(name, value):
    path = HERE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as target:
        target.write(encode(value))
    return path


def project(value, omissions, location=""):
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            at = location + "/" + key
            private = (key == "words" and isinstance(child, list)) or key.endswith("_exact")
            private = private or key in {"raw_hex", "original_bytes", "original_le_bytes", "assembly", "instruction"}
            if private:
                summary = {"field": at, "canonical_value_sha256": hashlib.sha256(encode(child)).hexdigest(),
                           "element_or_character_count": len(child) if hasattr(child, "__len__") else None}
                omissions.append(summary)
                if key == "words" and isinstance(child, list):
                    summary = dict(summary)
                    addresses = [row["address"] for row in child if isinstance(row, dict) and "address" in row]
                    if addresses:
                        summary["first_address"] = addresses[0]
                        summary["last_address"] = addresses[-1]
                    result["private_instruction_table_projection"] = summary
                continue
            result[key] = project(child, omissions, at)
        return result
    if isinstance(value, list):
        return [project(child, omissions, location + "/" + str(i)) for i, child in enumerate(value)]
    return value


def main():
    old_path = HERE / "PUBLICATION_BASE_ALLOWLIST01.json"
    old_pin = pin(old_path)
    assert old_pin["sha256"] == "9ab7f05385d7150d63a73d1d0f3b69d5cbc3bac6b7d6c54a7cfa40448ce48ed3"
    old = json.loads(old_path.read_text())
    rows = list(old["rows"])
    seen = {row["destination_suffix"].casefold() for row in rows}
    reviews = []

    def add(path, suffix, reason):
        assert suffix.casefold() not in seen
        seen.add(suffix.casefold())
        if path.suffix == ".py":
            ast.parse(path.read_text())
        rows.append({"source_pin": pin(path), "destination_suffix": suffix,
                     "reference_following_authorized": False, "content_review": reason})

    for name in MIXED:
        source = ROOT / name
        original_pin = pin(source)
        omissions = []
        data = project(json.loads(source.read_text()), omissions)
        public = write("public-projections02/" + name, {
            "schema": "mkar.particle-scalar.public-source-reference-projection.v1",
            "status": "REVIEWED_COUNT_RANGE_HASH_ABI_PROJECTION", "original_private_receipt": original_pin,
            "projection": data, "omissions": omissions, "reference_following_authorized": False,
            "limits": "Original word/disassembly tables and exact generated-helper/dispatch code omitted; actual ranges/hashes/counts/ABI/A1-A8/chronology retained. No original source/payloads or vector rows reproduced."})
        assert pin(source) == original_pin
        add(public, "public-source-current/" + name, "Reviewed projection; original instruction and generated source fragments remain private.")
        reviews.append({"private_original": original_pin, "public_projection": pin(public), "omitted_fields": len(omissions)})
    for name in SAFE:
        add(ROOT / name, name, "Explicitly reviewed metadata/controller/console log; original word/source/vector/binary/config references are inert and never followed.")

    failed_log = ROOT / "input-source-review/reference01/compile.stderr.log"
    failure = write("REFERENCE_COMPILE_FAILURE_PUBLIC02.json", {
        "status": "PRESERVED_PRIVATE_REFERENCE_COMPILE_FAILURE_PUBLIC_SUMMARY",
        "compile_receipt": pin(ROOT / "input-source-review/reference01/COMPILE.json"),
        "private_stderr": pin(failed_log), "exit_code": 1, "error_kind": "undeclared_identifier_preempt",
        "reason": "Included unselected full-resolver branch required a test harness declaration. Later test-only fail-closed declaration added outside unchanged original AOT slices; selected source path unchanged.",
        "original_source_diagnostic_lines_included": False, "reference_following_authorized": False})
    status = json.loads((ROOT / "model-review/freeze-review02/MODEL_STATUS02.json").read_text())
    public_status = write("PUBLIC_MODEL_STATUS02.json", {
        "status": status["status"], "utc": status["utc"], "model": status["model"]["identifier"],
        "queued": status["model"]["queued"], "contextLength": status["model"]["contextLength"],
        "configuration_unchanged": status["configuration_unchanged_after"], "model_configuration_included": False,
        "new_inference_requests": 0, "load_unload_settings_reserved_actions": 0, "reference_following_authorized": False})
    review = write("PUBLICATION_CONTENT_REVIEW02.json", {
        "status": "REVIEWED_SOURCE_AGENT_SELECTION_WITH_EXPLICIT_PRIVACY_EXCEPTIONS",
        "source_agent_result": pin(ROOT / "input-source-review/RESULT.json"), "projections": reviews,
        "source_agent_sixth_allow_entry": "TSV deliberately excluded: caller explicitly requires private vectors despite source-agent publicable label. SHA/count only in reference summaries/review.",
        "source_agent_first_allow_entry": "SOURCE_REVALIDATION01.json contained original instruction tables; public projection replaces raw proposed row.",
        "additional_private_material": ["compile.stderr.log embeds original AOT source; summary/hash only", "BEFORE_EXECUTION*.json exact source fields are projected", "private C/CPP/AOT slices/binary/TSV/compiler/SDK/config never selected", "prepare_reference/prepare01/seal controllers that may embed original bodies are not selected"],
        "prior_model_scope": "Prior model advisory remains historical unbuilt source review. Current exact byte adoption, root focused measurements and current independent read-only review are separate evidence.",
        "current_measurements": "Root focused02 reports32057 checks/2128 constructed retained-AOT rows, headless12 distinct309invocations. Compiler12/12 exact cells are capability, not admission. No current13-plant result is claimed here.",
        "reference_chronology": "Reference freeze explicitly AFTER native proposal; candidate not included in expected reference. No claim it predates authored candidate.",
        "native_credit_added": 0, "physical_EE_and_whole_game": "OPEN", "reference_following_authorized": False})
    for source in [failure, public_status, review, Path(__file__).resolve()]:
        add(source, "publication/" + source.name, "Authored review/controller/config-free status or count/hash-only failure summary; no private source/data.")
    out = write("PUBLICATION_BASE_ALLOWLIST02.json", {
        "schema": old["schema"], "status": "EXPLICIT_REVIEWED_FROZEN_SOURCE_REFERENCE_BASE_AWAIT_ROOT_FINAL_RESULTS",
        "destination_root_relative_to_fork": DEST, "reference_following_authorized": False,
        "prior_base_preserved": old_pin, "prior_base_rows_unchanged": True, "rows": rows,
        "source_count": len(rows), "source_bytes": sum(row["source_pin"]["bytes"] for row in rows),
        "late_additions": "Root-only explicit reviewed/pinned final baseline/gates/ledger/prototypes/strict13 plant results. No directory or nested reference discovery.",
        "limits": "Bounded actual scalar component; actual Scene producers/particle consumer ingress, original physicalEE/gameplay/ownership/admission remain OPEN; credit0."})
    assert pin(old_path) == old_pin
    print(json.dumps({"allowlist": pin(out), "source_count": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
