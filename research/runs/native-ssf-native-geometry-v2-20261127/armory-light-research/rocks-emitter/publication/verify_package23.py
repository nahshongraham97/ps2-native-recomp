"""Verify two explicit D stages and named fail-closed builder cases; no repository writes."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / "model01/publication22/PUBLICATION_ALLOWLIST22.json"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    raw = path.read_bytes()
    return {"path": str(path.resolve()), "bytes": len(raw), "sha256": digest(raw)}


def write(name, value):
    path = HERE / name
    with path.open("xb") as stream:
        stream.write((json.dumps(value, sort_keys=True, indent=2) + "\n").encode())
    return path


def main():
    a = Path(r"D:\Codex\work\mkar-package23-a\package")
    b = Path(r"D:\Codex\work\mkar-package23-b\package")
    index_raw = (a / "INDEX.json").read_bytes()
    assert index_raw == (b / "INDEX.json").read_bytes()
    index = json.loads(index_raw)
    for row in index["files"]:
        left = (a / row["package_relative"]).read_bytes()
        right = (b / row["package_relative"]).read_bytes()
        assert left == right
        assert digest(left) == row["sha256"] and len(left) == row["bytes"]
    additions = json.loads((HERE / "REVIEWED_ADDITIONS23.json").read_text())
    negative_results = []
    for name in ["duplicate_destination", "stale_source_hash"]:
        manifest = {key: value for key, value in additions.items() if key != "rows"}
        base_row = json.loads(BASE.read_text())["rows"][0]
        if name == "duplicate_destination":
            manifest["rows"] = [base_row]
            expected = "destination collision; no silent override/re-pin"
        else:
            row = dict(additions["rows"][0])
            row["source_pin"] = dict(row["source_pin"], sha256="0" * 64)
            manifest["rows"] = [row]
            expected = "source pin mismatch:"
        input_path = write("negative-inputs/" + name + ".json", manifest)
        args = [sys.executable, str(HERE / "build_package23.py"), "--allowlist", str(BASE),
                "--reviewed-additions", str(input_path) + "=" + pin(input_path)["sha256"], "--verify-only"]
        result = subprocess.run(args, capture_output=True, text=True)
        log = HERE / (name + ".log")
        with log.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(result.stdout + result.stderr)
        assert result.returncode != 0 and expected in result.stderr
        negative_results.append({"name": name, "exit_code": result.returncode, "expected_refusal": expected,
                                 "actual_log": pin(log), "input": pin(input_path), "status": "EXPECTED_REFUSAL"})
    out = write("PACKAGE_VERIFICATION23.json", {
        "schema": "mkar.rocks-emitter.d-only-package-verification.v1", "status": "PASS_TWO_IDENTICAL_STAGES_AND_TWO_REFUSALS",
        "reviewed_builder": pin(HERE / "build_package23.py"), "package_index": pin(a / "INDEX.json"),
        "source_count": len(index["files"]), "file_count_with_index": len(index["files"]) + 1,
        "gzip_file_count": sum(row["encoding"] == "gzip" for row in index["files"]),
        "identity_file_count": sum(row["encoding"] == "identity" for row in index["files"]),
        "stored_bytes_without_index": sum(row["bytes"] for row in index["files"]),
        "stored_bytes_with_index": sum(row["bytes"] for row in index["files"]) + len(index_raw),
        "uncompressed_source_bytes": sum(row["uncompressed_bytes"] for row in index["files"]),
        "two_stage_all_bytes_equal": True, "negative_cases": negative_results,
        "reference_following_authorized": False, "canonical_writes": 0, "publication": False,
        "source_word_proof": "Existing sealed allowlist22 public joins retain original ranges/hash/count/ABI/delay prose; metadata projections do not replace source joins.",
        "limits": "Packaging verification only; no new runtime/whole-game/original-VU equivalence claim. Root final gates and late receipts need separate explicitly pinned reviewed additions."})
    print(json.dumps(pin(out), indent=2))


if __name__ == "__main__":
    (HERE / "negative-inputs").mkdir(exist_ok=True)
    main()
