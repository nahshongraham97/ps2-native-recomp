"""Read-only SHA256 verification of explicit regular-file index blobs in one batch process.

Input manifest: {"rows":[{"path":"repo/relative", "sha256":"...", "bytes":123}]}.
This helper does not stage, refresh an index, write objects, or establish release admission.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path, PurePosixPath


def need(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def git(repo, *args):
    return subprocess.check_output(["git", "-c", "core.autocrlf=false", *args], cwd=repo)


def index_entries(raw):
    result = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        descriptor, separator, name_raw = item.partition(b"\t")
        need(separator, "malformed NUL index record")
        mode, oid, stage = descriptor.decode("ascii").split(" ")
        name = name_raw.decode("utf-8")
        need(stage == "0", "unmerged index entry refused: " + name)
        need(name not in result, "duplicate index path")
        result[name] = (mode, oid)
    return result


def safe_file(repo, name):
    need(isinstance(name, str) and name and "\\" not in name and ":" not in name and "\0" not in name,
         "relative POSIX source path required")
    parts = name.split("/")
    need(all(part not in {"", ".", "..", ".git"} for part in parts) and not PurePosixPath(name).is_absolute(),
         "source path escapes worktree")
    source = repo.joinpath(*parts)
    need(source.resolve().is_relative_to(repo) and source.is_file() and not source.is_symlink(),
         "regular source file inside worktree required: " + name)
    return source


def file_identity(source, algorithm):
    size = source.stat().st_size
    sha = hashlib.sha256()
    blob = hashlib.new(algorithm)
    blob.update(b"blob " + str(size).encode("ascii") + b"\0")
    consumed = 0
    with source.open("rb") as stream:
        while block := stream.read(1 << 20):
            consumed += len(block)
            sha.update(block)
            blob.update(block)
    need(consumed == size and source.stat().st_size == size, "source changed size during hashing")
    return size, sha.hexdigest(), blob.hexdigest()


def verify(repo, rows, expected_head):
    started = time.perf_counter()
    repo = Path(repo).resolve()
    head_before = git(repo, "rev-parse", "HEAD").decode().strip()
    need(head_before == expected_head, "HEAD differs from explicitly pinned commit")
    algorithm = git(repo, "rev-parse", "--show-object-format").decode().strip()
    need(algorithm in {"sha1", "sha256"}, "unsupported Git object hash algorithm")
    before = git(repo, "ls-files", "--stage", "-z")
    entries = index_entries(before)
    selected = []
    names = set()
    casefold_names = set()
    for row in rows:
        name = row["path"]
        need(name not in names and name.casefold() not in casefold_names, "duplicate/ambiguous manifest path")
        names.add(name)
        casefold_names.add(name.casefold())
        need(name in entries, "selected path missing from actual index: " + name)
        mode, oid = entries[name]
        need(mode in {"100644", "100755"}, "symlink/gitlink/non-file index entry needs separate policy: " + name)
        need(bool(re.fullmatch(r"[0-9a-f]{64}", row["sha256"])), "explicit SHA256 required")
        source = safe_file(repo, name)
        size, sha, worktree_oid = file_identity(source, algorithm)
        need(size == row["bytes"] and sha == row["sha256"], "measured worktree source pin mismatch: " + name)
        need(worktree_oid == oid, "index differs from exact measured worktree bytes: " + name)
        selected.append((name, source, mode, oid, size, sha))
    need(selected, "explicit nonempty selected rows required")
    # One request is flushed and consumed at a time: no stdin/stdout pipe deadlock,
    # no whole-package byte buffer, and no path quoting/protocol ambiguity.
    proc = subprocess.Popen(["git", "cat-file", "--batch"], cwd=repo,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    checked_oids = {}
    total_unique_bytes = 0
    try:
        for name, source, mode, oid, size, sha in selected:
            if oid in checked_oids:
                need(checked_oids[oid] == (size, sha), "same Git object mapped to inconsistent expectations")
                continue
            proc.stdin.write(oid.encode("ascii") + b"\n")
            proc.stdin.flush()
            header = proc.stdout.readline(256)
            fields = header.rstrip(b"\n").split(b" ")
            need(len(fields) == 3 and fields[0].decode("ascii") == oid and fields[1] == b"blob",
                 "unexpected batch object header: " + name)
            need(int(fields[2]) == size, "actual index blob size mismatch: " + name)
            actual_sha = hashlib.sha256()
            actual_oid = hashlib.new(algorithm)
            actual_oid.update(b"blob " + str(size).encode("ascii") + b"\0")
            remaining = size
            while remaining:
                block = proc.stdout.read(min(remaining, 1 << 20))
                need(bool(block), "truncated actual Git blob stream")
                actual_sha.update(block)
                actual_oid.update(block)
                remaining -= len(block)
            need(proc.stdout.read(1) == b"\n", "batch payload delimiter mismatch")
            need(actual_sha.hexdigest() == sha and actual_oid.hexdigest() == oid,
                 "actual stored Git blob content differs from measured SHA256: " + name)
            checked_oids[oid] = (size, sha)
            total_unique_bytes += size
        proc.stdin.close()
        trailing = proc.stdout.read()
        error = proc.stderr.read()
        need(proc.wait() == 0 and not trailing and not error, "cat-file failed or emitted unexpected trailing data")
    finally:
        if not proc.stdin.closed:
            proc.stdin.close()
        proc.stdout.close()
        proc.stderr.close()
        proc.wait()
    # Git index and selected sources must still be the same after blob inspection.
    need(git(repo, "ls-files", "--stage", "-z") == before, "index entries changed during verification")
    need(git(repo, "rev-parse", "HEAD").decode().strip() == head_before, "HEAD changed during verification")
    for name, source, mode, oid, size, sha in selected:
        need(file_identity(source, algorithm) == (size, sha, oid), "source changed during verification: " + name)
    return {"schema": "mkar.git-index.explicit-batch-byte-verification.v1",
            "status": "PASS_SELECTED_INDEX_BLOBS_EQUAL_EXACT_MEASURED_BYTES", "repository": str(repo),
            "head": head_before, "git_object_format": algorithm, "selected_path_count": len(selected),
            "unique_blob_count": len(checked_oids), "unique_blob_bytes_streamed": total_unique_bytes,
            "git_processes": 6, "cat_file_processes": 1, "per_path_git_processes": 0,
            "index_entry_snapshot_sha256": hashlib.sha256(before).hexdigest(),
            "rows": [{"path": name, "mode": mode, "git_blob": oid, "bytes": size, "sha256": sha}
                     for name, source, mode, oid, size, sha in selected],
            "index_entries_unchanged": True, "selected_worktree_bytes_unchanged": True,
            "elapsed_seconds": time.perf_counter() - started,
            "canonical_writes": 0, "index_writes": 0, "object_writes": 0,
            "limits": "Selected regular-file blob byte identity only. Root retains approved staged-set/deletion/gitlink/branch/remote/protection/ledger checks and handles later mutations. Not a clean rebuild, runtime pass or retail ownership proof."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    need(output.drive.upper() == "D:" and not output.exists(), "fresh D-only receipt required")
    raw = args.manifest.read_bytes()
    result = verify(args.repo, json.loads(raw)["rows"], args.expected_head)
    result["input_manifest"] = {"path": str(args.manifest.resolve()), "bytes": len(raw),
                                "sha256": hashlib.sha256(raw).hexdigest()}
    result["driver_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    need(args.manifest.read_bytes() == raw, "manifest changed during verification")
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps({key: value for key, value in result.items() if key != "rows"}, indent=2))


if __name__ == "__main__":
    main()
