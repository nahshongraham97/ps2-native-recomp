"""D-only instrumentation of the exact retail native_typed_v2 CLI.

Adds observational per-entry receipts to the original twelve-wave driver. It
does not change analysis, lowering, accepted specifications, or output bodies.
The generated functions are experimental outputs, never admission or credit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

SOURCE_FILES = (
    "recomp/native_typed_v2_main.cpp", "recomp/native_typed_v2.cpp",
    "recomp/native_typed_v2.hpp", "recomp/native_typed_ir.hpp",
    "recomp/native_source_boundary_contracts.hpp", "runtime/src/memory.cpp", "runtime/include/ps2/memory.hpp", "runtime/src/dmac.cpp",
    "recomp/native_closure_codegen.cpp", "recomp/native_closure_codegen.hpp",
    "recomp/r5900.cpp", "recomp/r5900.hpp", "recomp/native_typed_codegen.hpp", "recomp/snr2.hpp", "recomp/snr2.cpp",
    "recomp/elf.hpp", "recomp/elf.cpp", "runtime/include/ps2/os.hpp",
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def checked_d(path):
    path = Path(path).resolve()
    if path.drive.lower() != "d:":
        raise ValueError("New outputs must be on D:")
    return path


def replace_one(text, before, after):
    if text.count(before) != 1:
        raise ValueError("Generator source shape changed; instrument explicitly: " + before[:100])
    return text.replace(before, after, 1)


def instrument(original):
    text = replace_one(original,
        "std::map<std::uint32_t, AnalyzedFunction> lifted_by_entry;",
        "std::map<std::uint32_t, AnalyzedFunction> lifted_by_entry;\n"
        "        std::map<std::uint32_t, FailureV2> census_failures;\n"
        "        std::map<std::uint32_t, int> census_waves;\n"
        "        int census_final_wave = 0;")
    text = replace_one(text,
        "for (int wave = 1; wave <= 12; ++wave) {",
        "for (int wave = 1; wave <= 12; ++wave) {\n            census_final_wave = wave;")
    text = replace_one(text,
        "if (a) wave_new.push_back(*a);",
        "if (a) { wave_new.push_back(*a); census_waves[va] = wave; }\n"
        "                else { census_failures[va] = f; }")
    # Insert after successful emission and publication. No new acceptance path.
    before = "        std::printf(\"native_typed_v2_recomp: emitted %zu functions (strict_stage_b=%d)\\n\","
    extra = r'''
        // Inventory-only observations; do not alter original generator decisions.
        auto json_string = [](const std::string& s) {
            std::ostringstream o; o << '"';
            for (const unsigned char c : s) {
                switch (c) {
                case '"': o << "\\\""; break;
                case '\\': o << "\\\\"; break;
                case '\n': o << "\\n"; break;
                case '\r': o << "\\r"; break;
                case '\t': o << "\\t"; break;
                default:
                    if (c < 32u) o << std::format("\\u{:04x}", unsigned(c));
                    else o << char(c);
                }
            }
            o << '"'; return o.str();
        };
        std::map<std::uint32_t, AnalyzedFunction> census_emitted;
        for (const auto& a : sources->analyzed) census_emitted.emplace(a.source_entry, a);
        std::ostringstream census;
        for (const auto va : addrs) {
            census << "{\"module\":\"SLUS_214.10\",\"address\":\""
                   << std::format("{:08x}",va) << "\",\"final_wave\":" << census_final_wave;
            const auto emitted = census_emitted.find(va);
            if (emitted != census_emitted.end()) {
                const auto& a = emitted->second;
                census << ",\"status\":\"emitted\",\"accepted_wave\":" << census_waves.at(va)
                       << ",\"needs_session\":" << (a.needs_session ? "true" : "false")
                       << ",\"return_kind\":" << int(a.ret)
                       << ",\"return_memory_parameter_register\":" << unsigned(a.ret_mem_param_reg)
                       << ",\"stack_frame_size\":" << a.stack_frame_size
                       << ",\"block_count\":" << a.block_count << ",\"instruction_count\":" << a.insn_count
                       << ",\"params\":[";
                for (std::size_t pi=0;pi<a.params.size();++pi) {
                    if (pi) census << ',';
                    const auto& p=a.params[pi];
                    census << "{\"register\":" << unsigned(p.reg_index) << ",\"kind\":" << int(p.kind)
                           << ",\"nullable\":" << (p.nullable ? "true" : "false") << ",\"struct_fields\":[";
                    for (std::size_t fi=0;fi<p.struct_fields.size();++fi) {
                        if (fi) census << ',';
                        const auto& f=p.struct_fields[fi];
                        census << "{\"offset\":" << f.offset << ",\"type\":" << int(f.type) << '}';
                    }
                    census << "]}";
                }
                census << "],\"referenced_gp_offsets\":[";
                for (std::size_t gi=0;gi<a.referenced_gp_offsets.size();++gi) {
                    if (gi) census << ',';
                    census << a.referenced_gp_offsets[gi];
                }
                census << "],\"referenced_callees\":[";
                for (std::size_t ci=0;ci<a.referenced_callees.size();++ci) {
                    if (ci) census << ',';
                    census << '"' << std::format("{:08x}",a.referenced_callees[ci]) << '"';
                }
                census << ']';
            } else {
                const auto& f = census_failures.at(va);
                census << ",\"status\":\"refused\",\"error_kind\":" << json_string(error_kind_name(f.kind))
                       << ",\"pc\":\"" << std::format("{:08x}", f.pc)
                       << "\",\"detail\":" << json_string(f.detail);
            }
            census << "}\n";
        }
        publish(out_dir / "conversion_census.jsonl", census.str());
'''
    return replace_one(text, before, extra + "\n" + before)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fork", required=True, type=Path)
    ap.add_argument("--build-reference", required=True, type=Path)
    ap.add_argument("--compiler-source-root", type=Path,
                    help="Explicit compiler variant root; defaults to the selected fork")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    root, out = args.fork.resolve(), checked_d(args.out)
    source_root = args.compiler_source_root.resolve() if args.compiler_source_root else root
    out.mkdir(parents=True, exist_ok=True)
    temp = out / "temp"
    temp.mkdir(exist_ok=True)
    env = dict(os.environ, TMP=str(temp), TEMP=str(temp), TMPDIR=str(temp),
               PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=str(temp / "pycache"))
    cache = (args.build_reference / "CMakeCache.txt").read_text(encoding="utf-8")
    compiler = Path(re.search(r"^CMAKE_CXX_COMPILER:[^=]+=(.+)$", cache, re.M)[1])
    env["PATH"] = str(compiler.parent) + os.pathsep + env.get("PATH", "")
    elf = root.parents[2] / "research/inputs/SLUS_214.10"
    catalogue = root / "research/ledger/functions.csv"
    pins = {str(source_root / rel): sha(source_root / rel) for rel in SOURCE_FILES}
    canonical_main = root / SOURCE_FILES[0]
    pins[str(canonical_main)] = sha(canonical_main)
    require_same_main = sha(source_root / SOURCE_FILES[0]) == sha(canonical_main)
    if not require_same_main:
        raise ValueError("Explicit compiler variant must retain the actual canonical generator main")
    pins.update({str(elf): sha(elf), str(catalogue): sha(catalogue), str(compiler): sha(compiler)})
    adapted = out / "native_typed_v2_census_main.cpp"
    original = (source_root / SOURCE_FILES[0]).read_text(encoding="utf-8")
    adapted.write_text(instrument(original), encoding="utf-8", newline="\n")
    binary = out / "native_typed_v2_census.exe"
    compile_command = [str(compiler), "-std=c++23", "-O1", "-static", "-Wall", "-Wextra", "-Werror",
                       "-I", str(source_root / "recomp"), "-I", str(root / "runtime/include"), str(adapted),
                       *[str(source_root / rel) for rel in
                         ("recomp/native_typed_v2.cpp", "recomp/native_closure_codegen.cpp", "recomp/r5900.cpp", "recomp/snr2.cpp", "recomp/elf.cpp")],
                       "-o", str(binary)]
    generated = out / "generated"
    command = [str(binary), str(elf), str(catalogue), str(generated), pins[str(elf)],
               "--strict-stage-b", "--with-session-gp"]
    commands = []
    for label, argv in (("compile", compile_command), ("census", command)):
        result = subprocess.run(argv, cwd=out, env=env, capture_output=True, text=True)
        log = out / (label + ".log")
        log.write_text(result.stdout + result.stderr, encoding="utf-8")
        commands.append({"name": label, "argv": argv, "exit_code": result.returncode,
                         "log_path": str(log), "log_sha256": sha(log)})
        if result.returncode:
            write_json(out / "census_receipt.json", {"status": "FAILED", "commands": commands, "inputs": pins})
            sys.stderr.write(result.stdout + result.stderr)
            return result.returncode
    for path, expected in pins.items():
        if sha(path) != expected:
            raise ValueError("Source changed during census; rerun: " + path)
    records = [json.loads(line) for line in (generated / "conversion_census.jsonl").read_text().splitlines()]
    identities = [(row["module"], row["address"]) for row in records]
    if len(set(identities)) != len(identities):
        raise ValueError("Census duplicate entry")
    receipt = {"schema": "mkar.typed-v2-census/v1", "status": "OBSERVATIONS_COMPLETE",
               "scope": "Exact offline generator decisions only; no admission, equivalence or credit",
               "fork": str(root), "compiler_source_root": str(source_root),
               "canonical_main_sha256": sha(canonical_main), "compiled_main_same_as_canonical": require_same_main,
               "inputs": pins, "commands": commands,
               "instrumenter_path": str(Path(__file__).resolve()), "instrumenter_sha256": sha(__file__),
               "instrumented_main_path": str(adapted), "instrumented_main_sha256": sha(adapted),
               "binary_path": str(binary), "binary_sha256": sha(binary),
               "outputs": {str(p): sha(p) for p in sorted(generated.iterdir()) if p.is_file()},
               "summary": {"SLUS_raw": len(records), "emitted": sum(r["status"] == "emitted" for r in records),
                           "refused": sum(r["status"] == "refused" for r in records)}}
    write_json(out / "census_receipt.json", receipt)
    print(json.dumps(receipt["summary"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
