"""Actual Windows source-bound D: output guard positive and negative checks."""
import argparse
import json
from pathlib import Path
from native_build_paths import owned_d_build_child


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    build, output = args.build_dir.resolve(), args.output.resolve()
    if not output.is_relative_to(Path(r"D:\Codex").resolve()) or output.exists():
        raise ValueError("Guard test requires fresh output under D:\\Codex")
    output.mkdir(parents=True)
    cases = {
        "configured_source_child": owned_d_build_child(build / "native-index-selection", root),
        "build_root_refused": not owned_d_build_child(build, root),
        "unowned_sibling_refused": not owned_d_build_child(build.parent / "native-index-selection", root),
        "telemetry_refused": not owned_d_build_child(build / "oracle-telemetry", root),
        "other_source_refused": not owned_d_build_child(build / "native-index-selection", root.parent),
        "outside_D_Codex_refused": not owned_d_build_child(Path(r"D:\outside\native-index-selection"), root),
        "C_outside_refused": not owned_d_build_child(Path(r"C:\outside\native-index-selection"), root),
    }
    fake = output / "synthetic-cache"
    fake.mkdir()
    (fake / "build.ninja").write_text("# synthetic guard fixture only\n", newline="\n")
    fields = {"CMAKE_PROJECT_NAME": "ps2-native-recomp", "CMAKE_GENERATOR": "Ninja",
              "CMAKE_HOME_DIRECTORY": str(root), "CMAKE_CACHEFILE_DIR": str(fake)}
    for key, changed in (("CMAKE_PROJECT_NAME", "other-project"),
                         ("CMAKE_HOME_DIRECTORY", str(root.parent)),
                         ("CMAKE_CACHEFILE_DIR", str(fake.parent))):
        data = fields | {key: changed}
        (fake / "CMakeCache.txt").write_text(
            "".join(f"{name}:INTERNAL={value}\n" for name, value in data.items()), newline="\n")
        cases[key + "_mismatch_refused"] = not owned_d_build_child(fake / "native-index-selection", root)
    okay = all(cases.values())
    (output / "RESULT.json").write_text(json.dumps({"status": "PASS" if okay else "FAIL",
        "cases": cases, "scope": "Output ownership only; no code generation or equivalence claim."}, indent=2) + "\n", newline="\n")
    print("PASS" if okay else "FAIL", len(cases), "source-bound D: output cases")
    return 0 if okay else 1


if __name__ == "__main__":
    raise SystemExit(main())
