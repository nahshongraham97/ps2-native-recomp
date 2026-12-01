"""Build explicit reviewed text evidence into fresh D-only staging; never publish."""
from __future__ import annotations

import argparse
import ast
import gzip
import hashlib
import json
import re
import shutil
import sys
import zlib
from pathlib import Path, PurePosixPath

DESTINATION = "research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/particle-scene-scalar"
ALLOWED_EXTENSIONS = {".py", ".json", ".log"}


def need(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    path = Path(path).resolve()
    raw = path.read_bytes()
    return {"path": str(path), "bytes": len(raw), "sha256": sha_bytes(raw)}


def canonical_json(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


def checked_json(path, expected):
    raw = path.read_bytes()
    need(sha_bytes(raw) == expected.lower(), "reviewed manifest hash mismatch: " + str(path))
    return json.loads(raw), {"path": str(path.resolve()), "bytes": len(raw), "sha256": sha_bytes(raw)}


def safe_suffix(value):
    need(isinstance(value, str) and value and "\\" not in value and ":" not in value,
         "plain relative POSIX destination suffix required")
    suffix = PurePosixPath(value)
    need(not suffix.is_absolute() and all(part not in {"", ".", ".."} for part in suffix.parts),
         "destination must stay inside the named work record")
    need(all(part == part.rstrip(" .") for part in suffix.parts), "ambiguous Windows destination component")
    return suffix.as_posix()


def inspect_text(path, raw):
    text = raw.decode("utf-8-sig")
    need("\x00" not in text, "binary/NUL content is not reviewed authored text: " + str(path))
    if path.suffix.lower() == ".json":
        value = json.loads(text)
        forbidden = {"raw_hex", "bytes_hex", "payload_first32_hex", "raw_words", "micro_words",
                     "birth_fields", "table_raw_words", "raster_fields", "texture_definition_words",
                     "affine_bits", "position_bits", "ordered_origins", "original_bytes", "original_le_bytes", "encoded", "word_diff"}

        def visit(item, location=""):
            if isinstance(item, dict):
                for key, child in item.items():
                    need(not (key in forbidden and child), "inline private payload/word metadata: " + location + "/" + key)
                    need(not (key in {"words", "instructions"} and isinstance(child, list) and child),
                         "inline original instruction/data array: " + location + "/" + key)
                    need(not (key in {"word", "instruction", "assembly", "asm"} and isinstance(child, str) and child),
                         "inline original instruction word/assembly: " + location + "/" + key)
                    need(not (key == "code" and "function" in item and isinstance(child, str)), "raw decompiler output")
                    visit(child, location + "/" + key)
            elif isinstance(item, list):
                for index, child in enumerate(item):
                    visit(child, location + "/" + str(index))

        visit(value)
    elif path.suffix.lower() == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError:
            # Explicitly reviewed failed authoring controllers are history.
            tree = None
        if tree is not None:
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    labels = re.search(r"(?m)^L_[0-9A-F]{8}:\s*$", node.value)
                    need(not labels or bool(re.fullmatch(r"L_[0-9A-F]{8}:", node.value)),
                         "original generated body embedded in controller")
    if path.suffix.lower() == ".log":
        need(not re.search(r"(?m)^\s*(?:0x)?[0-9a-fA-F]{6,8}:\s+[0-9a-fA-F]{8}\s+", text),
             "raw original disassembly in log")
        private_source = ".aot.private.inc:" in text or "reference.private.cpp:" in text
        need(not (private_source and re.search(r"(?m)^\s*\d+\s*\|", text)),
             "original/private reference source printed by compiler")


def load_rows(base_path, additions, expected_base):
    base, base_pin = checked_json(base_path, expected_base)
    need(base.get("schema") == "mkar.particle-scene-scalar.explicit-evidence-allowlist.v1", "sealed base allowlist schema")
    need(base.get("destination_root_relative_to_fork") == DESTINATION, "existing work-record destination identity")
    need(base.get("reference_following_authorized") is False, "base must prohibit reference following")
    rows = list(base["rows"])
    manifests = [base_pin]
    for specification in additions:
        name, separator, expected = specification.rpartition("=")
        need(bool(separator) and bool(re.fullmatch(r"[0-9a-fA-F]{64}", expected)),
             "reviewed additions argument must be JSON_PATH=SHA256")
        manifest, manifest_pin = checked_json(Path(name).resolve(), expected)
        need(manifest.get("schema") == "mkar.particle-scene-scalar.reviewed-publication-additions.v1", "reviewed additions schema")
        need(manifest.get("status") == "EXPLICIT_CONTENT_REVIEWED_ADDITIONS", "late additions require explicit content review")
        need(manifest.get("reference_following_authorized") is False, "addition manifest must prohibit following references")
        need(manifest.get("destination_root_relative_to_fork") == DESTINATION, "addition destination identity")
        need(isinstance(manifest.get("rows"), list), "explicit late addition rows required")
        rows.extend(manifest["rows"])
        manifests.append(manifest_pin)
    checked = []
    seen = set()
    for row in rows:
        need(row.get("reference_following_authorized") is False, "every row must prohibit reference following")
        source_pin = row["source_pin"]
        source = Path(source_pin["path"]).resolve()
        need(source.is_file() and source.suffix.lower() in ALLOWED_EXTENSIONS, "authored text source required")
        need(".private." not in source.name.lower(), "private metadata/reference source is not eligible")
        suffix = safe_suffix(row["destination_suffix"])
        need(PurePosixPath(suffix).suffix.lower() == source.suffix.lower(), "source/destination text type must agree")
        need(suffix.casefold() not in seen, "destination collision; no silent override/re-pin: " + suffix)
        seen.add(suffix.casefold())
        raw = source.read_bytes()
        need(len(raw) == source_pin["bytes"] and sha_bytes(raw) == source_pin["sha256"], "source pin mismatch: " + str(source))
        inspect_text(source, raw)
        checked.append((suffix, source, source_pin))
    return sorted(checked), manifests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allowlist", type=Path, required=True)
    parser.add_argument("--allowlist-sha256", required=True)
    parser.add_argument("--reviewed-additions", action="append", default=[], metavar="JSON_PATH=SHA256")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only", action="store_true")
    mode.add_argument("--stage-root", type=Path)
    args = parser.parse_args()
    rows, manifests = load_rows(args.allowlist.resolve(), args.reviewed_additions, args.allowlist_sha256)
    if args.verify_only:
        print(json.dumps({"status": "PASS_EXPLICIT_INPUT_PREFLIGHT_ONLY", "rows": len(rows),
                          "manifests": manifests, "referenced_files_followed": 0, "canonical_writes": 0}, indent=2))
        return 0
    stage = args.stage_root.resolve()
    need(stage.drive.upper() == "D:", "only D: staging is permitted; canonical publication is a separate root action")
    need(not stage.exists(), "fresh D: staging required; existing packages are never overwritten")
    need(shutil.disk_usage(stage.anchor).free >= 12 * (1 << 30), "preserve at least12GiB free on D:")
    need(all(not source.is_relative_to(stage) for _, source, _ in rows), "staging cannot contain any reviewed source")
    stage.mkdir(parents=True)
    package = stage / "package"
    package.mkdir()
    output_rows = []
    for suffix, source, source_pin in rows:
        need(shutil.disk_usage(stage.anchor).free >= 12 * (1 << 30), "D: minimum free space reached")
        raw = source.read_bytes()
        need(len(raw) == source_pin["bytes"] and sha_bytes(raw) == source_pin["sha256"], "source changed after preflight")
        compress = source.suffix.lower() in {".json", ".log"}
        stored_suffix = suffix + ".gz" if compress else suffix
        destination = package / Path(stored_suffix)
        need(destination.resolve().is_relative_to(package.resolve()), "staged destination escaped package")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if compress:
            with destination.open("xb") as target:
                with gzip.GzipFile(filename="", mode="wb", fileobj=target, compresslevel=9, mtime=0) as zipped:
                    zipped.write(raw)
            stored = destination.read_bytes()
            need(stored[:4] == b"\x1f\x8b\x08\x00" and stored[4:8] == b"\x00\x00\x00\x00" and stored[9] == 255,
                 "gzip header must omit filename/time/platform variability")
            need(gzip.decompress(stored) == raw, "stored gzip did not round-trip exact reviewed bytes")
        else:
            with destination.open("xb") as target:
                target.write(raw)
            stored = destination.read_bytes()
            need(stored == raw, "identity source copy mismatch")
        need(pin(source) == source_pin, "source changed while packaging")
        output_rows.append({"path": DESTINATION + "/" + stored_suffix, "package_relative": stored_suffix,
                            "bytes": len(stored), "sha256": sha_bytes(stored),
                            "encoding": "gzip" if compress else "identity",
                            "uncompressed_bytes": len(raw), "uncompressed_sha256": source_pin["sha256"],
                            "source_pin": source_pin, "reference_following_authorized": False})
    index = {"schema": "mkar.native-particle-scene-scalar.authored-evidence.v1",
             "status": "PINNED_AUTHORED_COMPONENT_EVIDENCE_ONLY", "destination_root_relative_to_fork": DESTINATION,
             "files": output_rows, "reviewed_input_manifests": manifests,
             "compression": "All JSON/log sources use gzip level9, filename='',mtime0,OS255; Python controllers remain exact identity text.",
             "compression_runtime": {"python": sys.version.split()[0], "zlib": zlib.ZLIB_RUNTIME_VERSION},
             "determinism_scope": "Identical reviewed inputs, builder and Python/zlib implementation yield identical package bytes and INDEX.",
             "source_content_changed": False, "reference_following_authorized": False,
             "raw_assets_original_listings_private_vectors_original_AOT_binaries_compiler_objects_GPU_captures_included": False,
             "native_credit_added": 0, "whole_game_acceptance": "OPEN"}
    index_path = package / "INDEX.json"
    with index_path.open("xb") as target:
        target.write(canonical_json(index))
    for _, source, source_pin in rows:
        need(pin(source) == source_pin, "reviewed input changed during package build")
    report = {"status": "PASS_D_ONLY_STAGE_AND_BYTE_REVERSIBLE_PACKAGE", "source_count": len(rows),
              "stored_bytes": sum(row["bytes"] for row in output_rows),
              "uncompressed_bytes": sum(row["uncompressed_bytes"] for row in output_rows),
              "package_root": str(package), "index": pin(index_path), "canonical_package_writes": 0,
              "staging_or_commits": False, "publication": False, "referenced_files_followed": 0}
    with (stage / "STAGE_RESULT.json").open("xb") as target:
        target.write(canonical_json(report))
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
