"""Explicit small publication base for particle scalar; no canonical or reference discovery."""
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE = HERE.parents[1]
PRIOR = Path(r"D:\Codex\work\mkar-retail-scene-reset-20261130")
DEST = "research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/particle-scene-scalar"


def pin(path):
    raw = path.read_bytes()
    return {"path": str(path.resolve()), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def write(name, value):
    path = HERE / name
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")
    return path


def main():
    status = json.loads((PHASE / "model-review/MODEL_STATUS01.json").read_text())
    public_status = write("PUBLIC_MODEL_STATUS01.json", {
        "status": status["status"], "utc": status["utc"], "model": status["model"]["identifier"],
        "queued": status["model"]["queued"], "contextLength": status["model"]["contextLength"],
        "server_status": status["server_status"], "configuration_unchanged": status["configuration_unchanged_after"],
        "inference_requests_this_phase": 0, "loads_unloads_settings_or_reserved_actions": 0,
        "model_configuration_contents_included": False, "reference_following_authorized": False})
    scope = write("PRIOR_ADVISORY_SCOPE01.json", {
        "status": "REUSED_PRIOR_UNBUILT_PROPOSAL_ADVISORY_NO_NEW_INFERENCE",
        "prior_advisory": pin(PRIOR / "model-review/input-owner-review02/PUBLIC_ADVISORY02.json"),
        "reviewed_proposal_hash": "3d6f60e15fb534581e7219a7341a5d5f77c0420d72121a55fb6ff5bbbe8355be",
        "scope": "Prior one-read authorized9B advisory was independently checked only for the supplied raw-bit/thread/Main-lifetime/retained-Session design. Source proof remains authoritative.",
        "current_canonical_freeze_verified": False,
        "current_adoption_build_test_or_baseline_claim": False,
        "wait_condition": "Root supplies canonical freeze before coordinator reads and compares adopted files. Root alone appends final measurement/adoption receipts.",
        "no_model_claim": "No current runtime reachability, actual Scene producer/consumer binding, whole-game admission, original EE equivalence or native credit follows from the prior advisory.",
        "reference_following_authorized": False})
    guidance = write("PUBLICATION_SCHEMA_GUIDANCE01.json", {
        "schema": "mkar.particle-scene-scalar.publication-guidance.v1", "status": "D_ONLY_PATTERN_READY",
        "destination_root_relative_to_fork": DEST,
        "late_manifest_schema": "mkar.particle-scene-scalar.reviewed-publication-additions.v1",
        "late_manifest_status": "EXPLICIT_CONTENT_REVIEWED_ADDITIONS",
        "late_rows": "Explicit source_pin{path,bytes,sha256}, destination_suffix relative POSIX path, reference_following_authorized:false; actual content manually reviewed first.",
        "late_families_root_controls": ["Exact canonical adoption and source freeze hashes", "Focused build/dependency/immutable-fixture receipts", "Positive, failing and strict falsifier/control receipts and logs", "Final baseline/all/headless/negative/gates/prototype/ledger/sync/validation results"],
        "allowed": ["Authored .py/.json/.log", "Source/fixture/artifact hashes and count/range/ABI prose", "Reviewed public projections for mixed private records"],
        "excluded": ["Raw original bytes, ELF/PAK/MKO/textures/states", "Original disassembly/decompiler/instruction or data tables", "Original/reference AOT bodies and numeric vector TSV", "Executables/DLLs/objects/archives/compiler/SDK/captures", "Model configuration, raw reasoning/response/native proposal code quotes"],
        "determinism": "JSON/log always gzip level9 filename='' mtime0 OS255; .py identity; actual stored and uncompressed SHA256 indexed. Fresh D-only stage, full pre/post source pin checks and decompression verification.",
        "strictness": "All manifests independently SHA-pinned; repeated --reviewed-additions accepted. Duplicate destinations, stale hashes and private inline tables refuse. No directory or nested-reference discovery.",
        "git": "Read-only D batch helper is included for root consideration only. Builder never stages, writes objects/index, commits, creates branches or publishes.",
        "reference_following_authorized": False})
    selected = [
        (PRIOR / "model-review/input-owner-review02/PUBLIC_ADVISORY02.json", "prior-advisory/PUBLIC_ADVISORY02.json"),
        (PRIOR / "model-review/input-owner-review02/PUBLIC_MODEL_STATUS02.json", "prior-advisory/PUBLIC_MODEL_STATUS02.json"),
        (PRIOR / "model-review/input-owner-review02/INDEPENDENT_PATCH_REVIEW02.json", "prior-advisory/INDEPENDENT_PATCH_REVIEW02.json"),
        (PRIOR / "model-review/input-owner-review02/REQUEST_STATUS02.json", "prior-advisory/REQUEST_STATUS02.json"),
        (PRIOR / "model-review/publication03/public-projections/input-review/INPUT_PLACEHOLDER_SOURCE_CONTRACT01.json", "public-source/INPUT_PLACEHOLDER_SOURCE_CONTRACT01.json"),
        (PRIOR / "model-review/publication03/public-projections/input-review/ORIGINAL_WORD_JOIN01.json", "public-source/ORIGINAL_WORD_JOIN01.json"),
        (PRIOR / "model-review/verify_git_index_batch01.py", "publication/verify_git_index_batch01.py"),
        (HERE / "build_particle_scalar_package01.py", "publication/build_particle_scalar_package01.py"),
        (Path(__file__).resolve(), "publication/prepare_base_allowlist01.py"),
        (public_status, "publication/PUBLIC_MODEL_STATUS01.json"),
        (scope, "publication/PRIOR_ADVISORY_SCOPE01.json"),
        (guidance, "publication/PUBLICATION_SCHEMA_GUIDANCE01.json"),
    ]
    rows = []
    for source, suffix in selected:
        if source.suffix == ".py":
            ast.parse(source.read_text())
        rows.append({"source_pin": pin(source), "destination_suffix": suffix,
                     "reference_following_authorized": False,
                     "content_review": "Explicit prior public count/hash/ABI/advisory, current config-free idle summary, or authored publication controller. No original payload/body/vector/config/code proposal content."})
    allowlist = write("PUBLICATION_BASE_ALLOWLIST01.json", {
        "schema": "mkar.particle-scene-scalar.explicit-evidence-allowlist.v1",
        "status": "EXPLICIT_REVIEWED_PATTERN_BASE_ONLY_AWAIT_ROOT_MEASUREMENTS",
        "destination_root_relative_to_fork": DEST, "reference_following_authorized": False,
        "rows": rows, "source_count": len(rows), "source_bytes": sum(x["source_pin"]["bytes"] for x in rows),
        "scope": "Historical source/advisory plus current publication pattern; no current adoption/build/final measurement is implicitly included. Late artifacts require root-controlled explicit reviewed additions."})
    print(json.dumps({"allowlist": pin(allowlist), "rows": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
