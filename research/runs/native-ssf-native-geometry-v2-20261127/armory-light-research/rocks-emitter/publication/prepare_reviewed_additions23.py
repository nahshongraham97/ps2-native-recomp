"""Project five specifically reviewed private metadata receipts, without following references."""
import ast
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(r"D:\Codex\work\mkar-armory-rocks-emitter-20261130")
HERE = ROOT / "model01/publication23"
BASE = ROOT / "model01/publication22/PUBLICATION_ALLOWLIST22.json"
DESTINATION = "research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/rocks-emitter"
INPUTS = [
    "emitter01/BACKGROUND_103_104_MATERIAL_METADATA.json",
    "emitter01/BACKGROUND_SELECTOR10_FRAME_ALIAS.json",
    "model01/SMOKE_ASSET_INGRESS06.json",
    "model01/SMOKE_FIXED_PROGRAM_TARGETS02.json",
    "render-owner01/AUTHENTIC_ROCK_METADATA.json",
]
# Original numeric/transform/command tables are represented only by count/hash.
OMIT = {
    "raw_hex", "signature", "catalogue_original_hex", "descriptor_original_hex",
    "header_words", "texture_wrapper_words", "rw_header_words", "words", "links",
    "field_codes", "payload_words", "raw_words", "affine_bits", "extensions",
    "atomic_plugin_words", "stored_rgba", "surface_bits", "sampler_word",
    "scalar04_bits", "scalar0c_bits", "scalar10_bits", "vector_bits", "color_word",
    "tail_word", "control_bits",
}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    raw = path.read_bytes()
    return {"path": str(path.resolve()), "bytes": len(raw), "sha256": digest(raw)}


def write(name, value):
    path = HERE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(encoded(value))
    return path


def project(value, omissions, location=""):
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            child_location = location + "/" + key
            if key in OMIT:
                omissions.append({"field": child_location, "type": type(child).__name__,
                                  "elements_or_characters": len(child) if hasattr(child, "__len__") else None,
                                  "canonical_value_sha256": digest(encoded(child))})
            else:
                result[key] = project(child, omissions, child_location)
        return result
    if isinstance(value, list):
        return [project(child, omissions, location + "/" + str(index)) for index, child in enumerate(value)]
    return value


def main():
    ast.parse((HERE / "build_package23.py").read_text())
    originals = {name: pin(ROOT / name) for name in INPUTS}
    asset = json.loads((ROOT / INPUTS[2]).read_text())
    function_ranges = {row["name"]: {key: row["code"][key] for key in ["offset", "bytes", "sha256"]}
                       for row in asset["selected_functions"]}
    public_paths = []
    reviews = []
    for name in INPUTS:
        original = json.loads((ROOT / name).read_text())
        omitted = []
        if name.endswith("SMOKE_FIXED_PROGRAM_TARGETS02.json"):
            # Preserve aggregate handler identities, never original command order/arguments.
            data = {"module_sha256": original["module_sha256"], "elf_sha256": original["elf_sha256"], "programs": []}
            for program in original["programs"]:
                commands = program["commands"]
                targets = collections.Counter(row["target"] for row in commands)
                data["programs"].append({"function": program["function"], "command_count": len(commands),
                                         "code_range": function_ranges[program["function"]],
                                         "unordered_handler_occurrences": dict(sorted(targets.items()))})
                omitted.append({"field": "/programs/" + program["function"] + "/commands",
                                "elements_or_characters": len(commands), "type": "list",
                                "canonical_value_sha256": digest(encoded(commands))})
        else:
            data = project(original, omitted)
        result = {"schema": "mkar.reviewed-metadata.public-count-range-hash-projection.v1",
                  "status": "PUBLIC_PROJECTION_ORIGINAL_REMAINS_PRIVATE", "original_receipt_pin": originals[name],
                  "reference_following_authorized": False, "projection": data, "omitted_original_fields": omitted,
                  "limits": ["No original payload, instruction/command sequence, transform table or vector values is reproduced.",
                             "Original resource ranges/hashes, typed identities/counts and source orientation remain evidence; references are inert.",
                             "This projection does not execute original VU/raster math or establish whole-game admission.",
                             "MKO eight-word header is actual layout, with no invented magic/version; full private header remains pinned."]}
        out = write("public-projections/" + name.replace(".json", ".PUBLIC23.json"), result)
        public_paths.append(out)
        reviews.append({"source_pin": originals[name], "public_projection_pin": pin(out),
                        "omitted_field_count": len(omitted), "original_unchanged": pin(ROOT / name) == originals[name]})
    review = write("METADATA_PROJECTION_REVIEW23.json", {
        "schema": "mkar.rocks-emitter.metadata-publication-review.v1", "status": "FIVE_EXPLICIT_PROJECTIONS_REVIEWED",
        "rows": reviews, "original_receipts_included": False, "reference_following_authorized": False,
        "source_join_proof_preservation": "Existing sealed allowlist22 public join projections retain ranges/hash/counts/ABI/delay prose. These five additional projections preserve asset/resource ranges and hashes without instruction/payload tables.",
        "chronology": "Original metadata and sealed allowlist22 are preserved. These public projections are later editorial derivatives, not new independent source references."})
    old_root = Path(r"D:\Codex\work\mkar-armory-rocks-native-20261130")
    pattern = write("PRIOR_PACKAGING_PATTERN_REVIEW23.json", {
        "schema": "mkar.rocks-emitter.prior-package-pattern-review.v1", "status": "READ_ONLY_REVIEW",
        "reviewed_scripts": [pin(old_root / name) for name in ["package_evidence01.py", "publish_checkpoint.py"]],
        "retained_pattern": ["Explicit source allowlist and hash checks", "Fresh destination", "Stored and uncompressed hash index", "Exact decompression verification"],
        "changes": ["D-only staging; no canonical writes or run-record changes", "Every JSON/log uses deterministic gzip, independent of size", "No ledger totals copied", "Explicit separately pinned late-addition manifests; no reference following or destination override"],
        "publication_action": "Root separately reviews/copies approved staging to existing work record; builder performs no git or publication.",
        "reference_following_authorized": False})
    rows = []
    for path in public_paths + [review, pattern, HERE / "build_package23.py", Path(__file__).resolve(), BASE]:
        suffix = "publication/" + path.name
        if path in public_paths:
            suffix = "publication/public-projections/" + path.relative_to(HERE / "public-projections").as_posix()
        rows.append({"source_pin": pin(path), "destination_suffix": suffix, "reference_following_authorized": False,
                     "content_review": "Explicit authored controller/review or five safe metadata projections; no original payload/listing tables."})
    additions = write("REVIEWED_ADDITIONS23.json", {
        "schema": "mkar.rocks-emitter.reviewed-publication-additions.v1", "status": "EXPLICIT_CONTENT_REVIEWED_ADDITIONS",
        "destination_root_relative_to_fork": DESTINATION, "reference_following_authorized": False, "rows": rows,
        "late_additions": "Root can pass further explicit manifests using repeated --reviewed-additions PATH=SHA256. Every row must be independently reviewed and pinned; collisions/stale pins fail; earlier failures stay immutable."})
    assert all(pin(ROOT / name) == original_pin for name, original_pin in originals.items())
    print(json.dumps({"status": "PASS_FIVE_PROJECTED_ORIGINALS_UNCHANGED", "additions": pin(additions),
                      "rows": len(rows), "review": pin(review)}, indent=2))


if __name__ == "__main__":
    main()
