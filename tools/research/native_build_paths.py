"""Admit an owned generated child of a source-bound native Windows D: build."""
from pathlib import Path
import os


def owned_d_build_child(output, checkout):
    output, checkout = Path(output).resolve(), Path(checkout).resolve()
    base = Path(r"D:\Codex").resolve()
    if os.name != "nt" or not output.is_relative_to(base) or output == base:
        return False
    if any("telemetry" in part.lower() for part in output.relative_to(base).parts):
        return False
    build = output.parent
    cache = build / "CMakeCache.txt"
    if not cache.is_file() or not (build / "build.ninja").is_file():
        return False
    fields = {}
    for line in cache.read_text(encoding="utf-8").splitlines():
        if "=" in line and ":" in line.split("=", 1)[0]:
            key, value = line.split("=", 1)
            fields[key.split(":", 1)[0]] = value
    try:
        return (fields.get("CMAKE_PROJECT_NAME") == "ps2-native-recomp"
                and fields.get("CMAKE_GENERATOR") == "Ninja"
                and Path(fields["CMAKE_HOME_DIRECTORY"]).resolve() == checkout
                and Path(fields["CMAKE_CACHEFILE_DIR"]).resolve() == build)
    except KeyError:
        return False
