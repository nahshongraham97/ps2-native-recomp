"""Measure callable catalogue entries in build-time generated AOT output.

Unit address ranges include untranslated words. Only a nonzero entry-map
element whose switch target is that exact address establishes static coverage.
This measures generation, not semantic equivalence or native transformation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import struct
import copy
import tempfile


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified_nonfunction_catalogue_addresses(repo: Path, rows: list[dict]) -> set[int]:
    """Authenticate the specific descriptor-data contradiction without crediting code.

    Raw catalogue rows and denominators are retained. This exception can only
    explain an uncallable data address; it never creates a generated entry.
    """
    inventory = json.loads((repo / "research/ledger/aot_coverage_inventory.json").read_text(encoding="utf-8"))
    records = inventory.get("nonfunction_catalogue_records", [])
    if not records:
        return set()
    if len(records) != 1 or records[0].get("proof_id") != "SLUS-descriptor-005bf218-v1":
        raise AssertionError("Unknown catalogue data exception requires independent source audit")
    record = records[0]
    if record.get("module") != "SLUS_214.10" or record.get("address") != "005bf218":
        raise AssertionError("Catalogue descriptor address mismatch")
    source = inventory["sources"]["pinned_elf"]
    relative = Path(source["rel_path"])
    if relative.is_absolute() or ".." in relative.parts:
        raise AssertionError("Original ELF source path is not repository-relative")
    original = next((base / relative for base in [repo, *repo.parents] if (base / relative).is_file()), None)
    if original is None:
        raise AssertionError("Original ELF required to verify catalogue data exception")
    raw = original.read_bytes()
    if hashlib.sha256(raw).hexdigest() != source["sha256"] or source["sha256"] != record["elf_sha256"]:
        raise AssertionError("Catalogue data original ELF hash mismatch")
    if raw[:7] != b"\x7fELF\x01\x01\x01":
        raise AssertionError("Catalogue data proof requires original ELF32 little endian")
    phoff = struct.unpack_from("<I", raw, 28)[0]
    phsize, phcount = struct.unpack_from("<HH", raw, 42)
    segments = []
    for index in range(phcount):
        kind, offset, address, _, extent, _, _, _ = struct.unpack_from("<8I", raw, phoff + index * phsize)
        if kind == 1:
            segments.append((address, extent, offset))
    def word(address):
        for start, extent, offset in segments:
            if start <= address and address + 4 <= start + extent:
                return struct.unpack_from("<I", raw, offset + address - start)[0]
        raise AssertionError(f"Unmapped catalogue proof word: {address:08x}")
    for mapping in (record["descriptor_words"], record["producer_words"]):
        for address, expected in mapping.items():
            if word(int(address, 16)) != int(expected, 16):
                raise AssertionError("Catalogue data instruction/descriptor witness changed")
    # Positive original dataflow: form the node address in a1, link +0x1c,
    # load and call its +8 callback, then traverse the next-node field.
    required = {0x2966F0: 0x3C05005C, 0x29670C: 0x24A5F218,
                0x296744: 0xACA6001C, 0x296748: 0xAC45001C,
                0x296774: 0x8E220008, 0x296780: 0x0040F809,
                0x2967C0: 0x8E31001C}
    if any(word(address) != expected for address, expected in required.items()):
        raise AssertionError("Catalogue descriptor producer/callback dataflow mismatch")
    immediate = word(0x29670C) & 0xffff
    formed = ((word(0x2966F0) & 0xffff) << 16) + (immediate if immediate < 0x8000 else immediate - 0x10000)
    address = int(record["address"], 16)
    callback = word(address + 8)
    if formed != address or word(address) != 0x1c or callback != int(record["callback_address"], 16):
        raise AssertionError("Catalogue data node/callback identity mismatch")
    catalogue = {int(row["address"], 16) for row in rows if row["module"] == "SLUS_214.10"}
    if address not in catalogue or callback not in catalogue or callback == address:
        raise AssertionError("Catalogue descriptor/callback rows missing")
    return {address}


def verify_vu_snapshot_measurement(repo: Path, vu: dict) -> dict:
    evidence = vu.get("snapshot_verification")
    if not evidence:
        return {}
    root = repo / "external/forks/ps2-native-recomp"
    if not root.is_dir():
        root = repo
    raw = root / "build/oracle-telemetry"
    recorded_pairs = {"phase4-fixed-verify.json": "phase4-fixed-compiled-source.json",
                      "phase4-clean-source-verify.json": "phase4-clean-source-compiled-source.json"}
    if "receipt_path" in evidence or "source_manifest_path" in evidence:
        def admitted_vu_evidence(key):
            path = (root / evidence[key]).resolve()
            if not path.is_relative_to(raw.resolve()) or not path.is_file():
                raise AssertionError("VU evidence path missing or escaped telemetry")
            return path
        receipt = admitted_vu_evidence("receipt_path")
        manifest = admitted_vu_evidence("source_manifest_path")
        if sha(receipt) != evidence["receipt_sha256"]:
            raise AssertionError("VU snapshot execution receipt changed")
    else:
        receipt = next((raw / name for name in recorded_pairs if (raw / name).is_file()
                        and sha(raw / name) == evidence["receipt_sha256"]), None)
        manifest = raw / recorded_pairs[receipt.name] if receipt is not None else None
    if receipt is None:
        raise AssertionError("VU snapshot execution receipt missing or changed")
    measured = json.loads(receipt.read_text(encoding="utf-8"))
    if not manifest.is_file() or sha(manifest) != measured["source_manifest_sha256"]:
        raise AssertionError("VU compiled-source manifest missing or changed")
    sources = json.loads(manifest.read_text(encoding="utf-8"))
    required_sources = ["recomp/vurecomp_gen.cpp", "tests/test_phase4_aot_equivalence.cpp",
                        "tests/phase4_vu_reference.hpp"]
    required_sources += [name for name in sources if name.startswith("build/generated-aot/vu1/")]
    for relative in required_sources:
        if relative not in sources or sha(root / relative) != sources[relative]:
            raise AssertionError("VU measured source changed: " + relative)
    if sha(root / "b/test_phase4_aot_equivalence.exe") != measured["binary_sha256"]:
        raise AssertionError("VU measured executable changed")
    checks = {item["name"]: item for item in measured["checks"]}
    if measured["status"] != "PASS" or any(item["status"] != "PASS" for item in checks.values()):
        raise AssertionError("VU snapshot comparison is not passing")
    if checks["states"]["exit_code"] != 0 or checks["planted-packet"]["exit_code"] != 1:
        raise AssertionError("VU positive/negative comparison outcomes changed")
    summary = checks["states"]["tail"][-1]
    fields = {name: int(value) for name, value in re.findall(r"(\w+)=(\d+)", summary)}
    required = ("oracle_states", "vu1_independent_snapshot_replays", "gamer_complete_leaf_references")
    if not fields.get("oracle_states") or len({fields.get(key) for key in required}) != 1 or not fields.get("vu1_packet_bytes"):
        raise AssertionError("VU/EE state comparison counts are incomplete")
    if "exact ordered GIF path and output packet bytes" not in "\n".join(checks["planted-packet"]["tail"]):
        raise AssertionError("VU packet corruption did not reach the intended rejection")
    return {"states": fields["oracle_states"], "packet_bytes": fields["vu1_packet_bytes"],
            "gamer_boundaries": fields["gamer_complete_leaf_references"],
            "scope": "Independent snapshot-seeded replay; historical invocation and general hardware parity unverified"}


def transform_measurement_files(root: Path, measurement: dict):
    """Resolve measured files without changing their hash/semantic admission.

    An opted-in D: build is bound to this exact checkout by its actual CMake
    cache and Ninja project/work directory. Only legacy b/ artifact aliases
    move there. Repository sources and originals retain their existing paths;
    absolute D: paths are admitted only for explicit proof/receipt arguments.
    """
    root = root.resolve()
    external = measurement.get("external_build_dir")
    build = None
    storage = Path("D:/Codex").resolve()

    def checked_path(value):
        if not isinstance(value, str) or not value or "\x00" in value:
            raise AssertionError("Transform storage path must be nonempty text")
        path = Path(value)
        if ".." in path.parts or (path.drive and not path.is_absolute()) or (path.root and not path.is_absolute()):
            raise AssertionError("Transform storage path traversal or partial root refused")
        return path

    if external is not None:
        candidate = checked_path(external)
        if (not candidate.is_absolute() or candidate.drive.upper() != "D:"
            or storage.drive.upper() != "D:"):
            raise AssertionError("Transform external build must be absolute D:/Codex storage")
        build = candidate.resolve()
        if build == storage or not build.is_relative_to(storage) or not build.is_dir():
            raise AssertionError("Transform external build escaped D:/Codex or is missing")
        cache_path = build / "CMakeCache.txt"
        ninja_path = build / "build.ninja"
        rules_path = build / "CMakeFiles/rules.ninja"
        if not all(path.is_file() for path in (cache_path, ninja_path, rules_path)):
            raise AssertionError("Transform external build requires actual CMake/Ninja files")
        cache = cache_path.read_text(encoding="utf-8")

        def cache_value(key):
            values = re.findall(r"^" + re.escape(key) + r":[^=\r\n]+=(.*)$", cache, re.M)
            if len(values) != 1:
                raise AssertionError("Transform external CMake cache field missing/ambiguous: " + key)
            return values[0]

        if cache_value("CMAKE_PROJECT_NAME") != "ps2-native-recomp" or cache_value("CMAKE_GENERATOR") != "Ninja":
            raise AssertionError("Transform external CMake project/generator mismatch")
        for key, expected in (("CMAKE_HOME_DIRECTORY", root), ("ps2-native-recomp_SOURCE_DIR", root),
                              ("CMAKE_CACHEFILE_DIR", build), ("ps2-native-recomp_BINARY_DIR", build)):
            actual = checked_path(cache_value(key))
            if not actual.is_absolute() or actual.resolve() != expected:
                raise AssertionError("Transform external CMake source/build identity mismatch: " + key)
        ninja = ninja_path.read_text(encoding="utf-8")
        rules = rules_path.read_text(encoding="utf-8")
        for text in (ninja, rules):
            if not text.startswith("# CMAKE generated file: DO NOT EDIT!") or not re.search(r"^# Project: ps2-native-recomp$", text, re.M):
                raise AssertionError("Transform external Ninja project identity mismatch")
        workdirs = re.findall(r"^cmake_ninja_workdir = (.*)$", ninja, re.M)
        if len(workdirs) != 1:
            raise AssertionError("Transform external Ninja work directory missing/ambiguous")
        workdir = re.sub(r"\$([$: ])", lambda match: match[1], workdirs[0])
        workdir_path = checked_path(workdir)
        if not workdir_path.is_absolute() or workdir_path.resolve() != build:
            raise AssertionError("Transform external Ninja work directory mismatch")

    def admitted_file(value: str, *, evidence: bool = False) -> Path:
        supplied = checked_path(value)
        if supplied.is_absolute():
            path = supplied.resolve()
            if (build is None or not evidence or supplied.drive.upper() != "D:"
                or not path.is_relative_to(storage)):
                raise AssertionError("Transform absolute path is not an admitted D:/Codex proof/receipt")
            boundary = storage
        elif build is not None and supplied.parts and supplied.parts[0].casefold() == "b":
            path = build.joinpath(*supplied.parts[1:]).resolve()
            boundary = build
        else:
            path = (root / supplied).resolve()
            boundary = root
        if not path.is_relative_to(boundary) or not path.is_file():
            raise AssertionError("Transform measurement missing or escaped admitted storage")
        return path

    return admitted_file


def verify_transformed_functions(repo: Path, inventory: dict, rows: list[dict]) -> list[dict]:
    """Count authenticated generated-unit transformations, never an editable scalar.

    Compiled prototype credit is separate from production integration. The
    measurement joins its actual generated inputs, native outputs, source,
    binary and differential results. A hand-entered count cannot supply any
    missing link in that chain.
    """
    transform = inventory.get("memory_abi_transform", {})
    functions = transform.get("functions", [])
    if transform.get("transformed_count", 0) != len(functions):
        raise AssertionError("Unmeasured/mismatched transformed function count")
    if not functions:
        return []
    identities = [(item["module"], item["address"].lower()) for item in functions]
    catalogue = {(row["module"], row["address"].lower()) for row in rows}
    if len(identities) != len(set(identities)) or not set(identities) <= catalogue:
        raise AssertionError("Transformed function identities are duplicated or uncatalogued")
    root = repo / "external/forks/ps2-native-recomp"
    if not root.is_dir():
        root = repo
    root = root.resolve()
    additional = transform.get("additional_measurements", [])
    extra_functions = [item for group in additional for item in group["functions"]]
    extra_identities = [(item["module"], item["address"].lower()) for item in extra_functions]
    if len(extra_identities) != len(set(extra_identities)) or not set(extra_identities) <= set(identities):
        raise AssertionError("Additional transform groups overlap or are not credited functions")
    all_functions = functions
    functions = [item for item in functions if (item["module"], item["address"].lower()) not in extra_identities]
    measurement = transform.get("measurement", {})
    admitted_file = transform_measurement_files(root, measurement)
    proof_path = admitted_file(measurement["proof_path"], evidence=True)
    receipt_path = admitted_file(measurement["receipt_path"], evidence=True)
    if sha(proof_path) != measurement["proof_sha256"] or sha(receipt_path) != measurement["receipt_sha256"]:
        raise AssertionError("Transform proof/measurement changed")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt["status"] != "PASS" or receipt["proof_sha256"] != sha(proof_path):
        raise AssertionError("Transform execution is not passing for this proof")
    if receipt["functions"] != functions:
        raise AssertionError("Transform catalogue credit differs from executed functions")
    required_sources = {"tools/research/transform_generated_units.py", "recomp/overlay_initializer_contract.json",
                        "tests/test_phase5_generated_transform.cpp", "tests/test_phase4_aot_equivalence.cpp",
                        "b/native-overlay-initializers/native_overlay_initializers.cpp",
                        "b/native-overlay-initializers/native_overlay_initializers.hpp"}
    if not required_sources <= receipt["source_sha256"].keys():
        raise AssertionError("Transform source manifest omits required frontend/test/native output")
    for relative, expected in receipt["source_sha256"].items():
        if sha(admitted_file(relative)) != expected:
            raise AssertionError("Measured transform source/output changed: " + relative)
    if sha(admitted_file(receipt["binary_path"])) != receipt["binary_sha256"]:
        raise AssertionError("Measured transform binary changed")
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    if proof["tool_sha256"] != receipt["source_sha256"]["tools/research/transform_generated_units.py"] or proof["contract_sha256"] != receipt["source_sha256"]["recomp/overlay_initializer_contract.json"]:
        raise AssertionError("Transform proof frontend/contract source identity differs")
    for name, expected in proof["outputs"].items():
        relative = "b/native-overlay-initializers/" + name
        if receipt["source_sha256"].get(relative) != expected:
            raise AssertionError("Transform proof native output differs from compiled source")
    if proof["native_audit"]["status"] != "PASS" or proof["self_tests"]["status"] != "PASS":
        raise AssertionError("Transform semantic audit/self-tests are incomplete")
    generated = {(item["module"], item["source_entry"].lower(), item["native_name"])
                 for item in proof["functions"]}
    credited = {(item["module"], item["address"].lower(), item["native_name"]) for item in functions}
    if generated != credited:
        raise AssertionError("Native transform proof differs from credited generated entries")
    checks = {item["name"]: item for item in receipt["checks"]}
    required = {"build", "differential", "native-audit", "renamed-accessor", "native-object"}
    if not required <= checks.keys() or any(checks[key]["status"] != "PASS" for key in required):
        raise AssertionError("Missing transform differential/structural/object checks")
    if checks["differential"]["exit_code"] or not checks["differential"]["states"]:
        raise AssertionError("Transform differential did not cover saved states")
    original_manifest = repo / "launchers/oracle_original_manifest.json"
    if not original_manifest.is_file():
        original_manifest = root.parents[2] / "launchers/oracle_original_manifest.json"
    if not original_manifest.is_file() or sha(original_manifest) != receipt["input_manifest_sha256"]:
        raise AssertionError("Transform oracle input manifest missing or changed")
    originals = json.loads(original_manifest.read_text(encoding="utf-8"))
    states = [name for name in originals if name.startswith("games/mkarmageddon/disc/states/") and name.endswith(".state")]
    if checks["differential"]["states"] != len(states) or checks["differential"]["generated_typed_comparisons"] != len(states) * len(functions):
        raise AssertionError("Transform differential count differs from authenticated saved inputs/functions")
    if checks["renamed-accessor"]["exit_code"] == 0:
        raise AssertionError("Renamed accessor was not rejected")
    if checks["native-object"]["archive_sha256"] != sha(admitted_file("b/libmka_transformed_overlay_initializers.a")) or checks["native-object"]["undefined_symbols"]:
        raise AssertionError("Transformed native archive changed or has runtime dependencies")
    for group in additional:
        schema = group.get("schema")
        if schema == "relative_receiver_measurement_v1":
            verify_relative_receiver_measurement(root, admitted_file, group, originals, sha(original_manifest))
        elif schema == "native_typed_v2_stage_b_v1":
            verify_native_typed_v2_measurement(admitted_file, group, originals, sha(original_manifest), rows)
        elif schema == "native_typed_v2_stage_b_overlay_v1":
            from native_conversion.overlay_proof import verify_overlay_measurement
            verify_overlay_measurement(admitted_file, group, originals, sha(original_manifest), rows)
        else:
            raise AssertionError("Unsupported additional transform ABI/function identity")
    return all_functions


def verify_native_typed_v2_measurement(admitted_file, group, originals, input_manifest_sha256, rows):
    """Fail-closed verifier for strict Stage-B native_typed_v2 C++ outputs and differential/object receipts."""
    if group.get("schema") != "native_typed_v2_stage_b_v1" or not group.get("functions"):
        raise AssertionError("Unsupported/empty native_typed_v2_stage_b_v1 group")
    proof_path, receipt_path = (admitted_file(group[key], evidence=True) for key in ("proof_path", "receipt_path"))
    if sha(proof_path) != group["proof_sha256"] or sha(receipt_path) != group["receipt_sha256"]:
        raise AssertionError("Stage-B v2 transform proof/receipt changed")
    proof, receipt = (json.loads(path.read_text(encoding="utf-8")) for path in (proof_path, receipt_path))
    if (receipt.get("status") != "PASS" or receipt.get("proof_sha256") != sha(proof_path)
        or receipt.get("functions") != group["functions"]
        or receipt.get("input_manifest_sha256") != input_manifest_sha256):
        raise AssertionError("Stage-B v2 receipt does not pass for credited functions/inputs")
    expected_elf_sha = originals["games/mkarmageddon/disc/SLUS_214.10"]["sha256"]
    if (proof.get("schema") != "native_typed_v2_stage_b_proof_v1" or proof.get("status") != "PASS"
        or proof.get("elf_sha256") != expected_elf_sha or receipt.get("elf_sha256") != expected_elf_sha
        or proof.get("functions") != group["functions"]):
        raise AssertionError("Stage-B v2 proof schema, ELF identity, or function list mismatch")
    sources = receipt["source_sha256"]
    v2_dir = proof["v2_output_dir"]
    required_sources = {
        'CMakeLists.txt',
        'cmake/native_typed_regression.cmake',
        'cmake/native_typed_catalogue.cmake',
        'cmake/native_typed_definite_assignment.cmake',
        'tests/native_typed_v2/make_definite_assignment_fixtures.py',
        'tests/test_native_typed_v2_definite_assignment.cpp',
        'tests/test_native_typed_v2_entry.cpp',
        'cmake/native_typed_width.cmake',
        'tests/native_typed_v2/width_cases.json',
        'tests/native_typed_v2/make_width_fixtures.py',
        'tests/native_typed_v2/emit_width_cases.cpp',
        'tests/test_native_typed_v2_width.cpp',
        'tests/test_native_typed_v2_definite_state.cpp',
        'tests/native_typed_v2/emit_true64_cases.cpp',
        'tests/native_typed_v2/test_e2_true64.py',
        'tools/research/native_conversion/e2.py',
        'runtime/include/ps2/mmi.hpp',
        'tests/native_typed_v2/make_constructed_fixtures.py',
        'tests/native_typed_v2/emit_alias_cases.cpp',
        'tests/native_typed_v2/emit_branch_cases.cpp',
        'tests/test_native_typed_v2_alias.cpp',
        'tests/test_native_typed_v2_branch.cpp',
        'tests/test_native_typed_v2_field_lifetime.cpp',
        'tests/test_native_typed_v2_source_roles.cpp',
        'recomp/native_source_boundary_contracts.hpp',
        'runtime/src/memory.cpp',
        'runtime/include/ps2/memory.hpp',
        'tools/research/native_conversion/overlay_source_memory_audit.py',
        "recomp/native_typed_v2.hpp", "recomp/native_typed_v2.cpp", "recomp/native_typed_v2_main.cpp",
        "cmake/native_typed.cmake", "tests/test_native_typed_v2.cpp",
        "tests/test_native_typed_v2_e2.cpp", "tests/test_native_typed_v2_retail.cpp",
        "runtime/include/mka/retail_game_session.hpp", "runtime/src/native/retail_game_session.cpp",
        "tools/research/verify_native_typed_v2.py", "runtime/include/mka/retail_scalar_values.hpp",
        "runtime/include/mka/retail_auxiliary_texture.hpp", "runtime/src/native/retail_auxiliary_texture.cpp",
        v2_dir + "/native_typed_retail_v2.hpp", v2_dir + "/native_typed_retail_v2.cpp", v2_dir + "/e2_dispatch.inc",
        "tools/research/native_conversion/__init__.py",
        "tools/research/native_conversion/evidence.py",
        "tools/research/native_conversion/source_memory_audit.py",
        "tools/research/native_conversion/audit_native_readonly.py",
        "tools/research/native_conversion/native_storage_contracts.py",
        "recomp/native_closure_codegen.hpp",
        "recomp/native_closure_codegen.cpp",
        "recomp/native_typed_ir.hpp",
        "recomp/native_typed_codegen.hpp",
        "recomp/r5900.hpp",
        "recomp/r5900.cpp",
        "recomp/snr2.hpp",
        "recomp/snr2.cpp",
        "recomp/elf.hpp",
        "recomp/elf.cpp",
        "runtime/include/ps2/os.hpp",
        "runtime/include/ps2/fpu.hpp",
        "recomp/native_typed_v2_overlay_main.cpp",
        "runtime/src/dmac.cpp",
    }
    if not required_sources <= sources.keys():
        raise AssertionError("Stage-B v2 source manifest omits required compiler/test/session/generated files")
    for relative, expected in sources.items():
        if sha(admitted_file(relative)) != expected:
            raise AssertionError("Stage-B v2 measured source/output changed: " + relative)
    for name, expected in proof["outputs"].items():
        if sources.get(v2_dir + "/" + name) != expected:
            raise AssertionError("Stage-B v2 proof output digest differs from compiled source: " + name)
    from native_conversion.source_memory_audit import require_generated_files, NATIVE_FIELD_REF_ERROR_UNDEFS, inspect_field_ref
    image_candidates = [ancestor / "research/inputs/SLUS_214.10" for ancestor in Path(__file__).resolve().parents]
    pinned_image = next((path for path in image_candidates if path.is_file() and sha(path) == expected_elf_sha), None)
    if pinned_image is None:
        raise AssertionError("Stage-B semantic audit requires the pinned original image")
    semantic_audit = require_generated_files(admitted_file(v2_dir + "/native_typed_retail_v2.cpp"), admitted_file(v2_dir + "/native_typed_retail_v2.hpp"), pinned_image, admitted_file("recomp/native_typed_v2_main.cpp"), admitted_file("runtime/src/dmac.cpp"))
    hpp_text = admitted_file(v2_dir + "/native_typed_retail_v2.hpp").read_text(encoding="utf-8")
    cpp_text = admitted_file(v2_dir + "/native_typed_retail_v2.cpp").read_text(encoding="utf-8")
    inc_text = admitted_file(v2_dir + "/e2_dispatch.inc").read_text(encoding="utf-8")
    forbidden = (
        "MemSpan", "ConstMemSpan", "buf_ld", "buf_st", "buf_lwl", "buf_swl",
        "frame.data()", "alignas(16) std::array<std::uint8_t", "0x10000000",
        "std::memcpy", "g_ram", "g_spr", "c.r[", "ld32(", "st32(",
    )
    for token in forbidden:
        if token in hpp_text or token in cpp_text:
            raise AssertionError("Stage-B v2 zero-emulation token leak: " + token)
    decls = sorted(set(re.findall(r"\bfn_([0-9a-f]{8})\(", hpp_text)))
    defs = sorted(set(re.findall(r"^[^\s/][^\n]*\bfn_([0-9a-f]{8})\(", cpp_text, re.M)))
    e2_addrs = sorted(set(re.findall(r"\{0x([0-9a-f]{8})u,\s*\"fn_[0-9a-f]{8}\"", inc_text)))
    expected_addrs = sorted(item["address"].lower() for item in group["functions"])
    if len(expected_addrs) != len(set(expected_addrs)) or decls != expected_addrs or defs != expected_addrs:
        raise AssertionError("Stage-B v2 credited list does not match generated declarations/definitions")
    if [item.get("module") for item in group["functions"]].count("SLUS_214.10") != len(group["functions"]):
        raise AssertionError("Stage-B v2 group contains non-SLUS module entry")
    if any(item.get("native_name") != "fn_" + item["address"].lower() for item in group["functions"]):
        raise AssertionError("Stage-B v2 group has noncanonical native function name")
    in_scope_slus = {r["address"].lower() for r in rows if r["module"] == "SLUS_214.10" and r["status"] != "out-of-scope-stubbed"}
    if not set(expected_addrs) <= in_scope_slus:
        raise AssertionError("Stage-B v2 credited function is excluded/uncatalogued")
    e2_expected = sorted(name.removeprefix("fn_") for name in proof.get("e2_functions", []))
    sess_expected = sorted(name.removeprefix("fn_") for name in proof.get("session_functions", []))
    if e2_addrs != e2_expected or sorted(set(decls) - set(e2_addrs)) != sess_expected:
        raise AssertionError("Stage-B v2 E2/session partition differs from generated dispatch table")
    checks = {item["name"]: item for item in receipt.get("checks", [])}
    required_checks = {"v2-unit", "v2-e2", "v2-e2-heldout64", "v2-true64-controls", "v2-retail", "native-object", "native-scalar-storage", "native-semantic", "v2-alias", "v2-branch", "v2-field_lifetime", "v2-source_roles", "v2-definite-assignment", "v2-entry", "v2-width-analysis", "v2-width", "v2-definite_state"}
    if not required_checks <= checks.keys() or any(checks[key].get("status") != "PASS" for key in required_checks):
        raise AssertionError("Stage-B v2 verification checks incomplete")
    for key, bin_path in (("v2-alias", "b/test_native_typed_v2_alias.exe"),
                          ("v2-branch", "b/test_native_typed_v2_branch.exe"),
                          ("v2-field_lifetime", "b/test_native_typed_v2_field_lifetime.exe"),
                          ("v2-source_roles", "b/test_native_typed_v2_source_roles.exe"),
                          ("v2-unit", "b/test_native_typed_v2.exe"),
                          ("v2-e2", "b/test_native_typed_v2_e2.exe"),
                          ("v2-e2-heldout64", "b/test_native_typed_v2_e2.exe"),
                          ("v2-retail", "b/test_native_typed_v2_retail.exe")):
        if checks[key].get("exit_code") != 0 or checks[key].get("binary_sha256") != sha(admitted_file(bin_path)):
            raise AssertionError("Stage-B v2 test executable changed or failed: " + key)
    if checks["v2-entry"].get("exit_code") != 0 or checks["v2-entry"].get("binary_sha256") != sha(admitted_file("b/test_native_typed_v2_entry.exe")):
        raise AssertionError("Native declared-entry executable changed or failed")
    for check, binary in (("v2-width-analysis", "emit_native_typed_v2_width_cases.exe"),
                          ("v2-width", "test_native_typed_v2_width.exe"),
                          ("v2-definite_state", "test_native_typed_v2_definite_state.exe")):
        if checks[check].get("exit_code") != 0 or checks[check].get("binary_sha256") != sha(admitted_file("b/" + binary)):
            raise AssertionError("Native width/hidden-state executable changed: " + check)
    for name in ("width.elf", "width.sha256", "functions.txt", "generated/native_typed_retail_v2.hpp", "generated/native_typed_retail_v2.cpp"):
        relative = "b/native-typed-v2-width/" + name
        if relative not in sources or sources[relative] != sha(admitted_file(relative)):
            raise AssertionError("Width compiler/runtime fixture changed")
    definite = checks["v2-definite-assignment"]
    if definite.get("exit_code") != 0 or definite.get("binary_sha256") != sha(admitted_file("b/test_native_typed_v2_definite_assignment.exe")):
        raise AssertionError("Definite-assignment compiler executable changed or failed")
    for name in ("joins.elf", "joins.sha256", "functions.txt", "FIXTURES.json"):
        relative = "b/native-typed-v2-definite-assignment/" + name
        if relative not in sources or sources[relative] != sha(admitted_file(relative)):
            raise AssertionError("Definite-assignment compiler fixture changed")
    storage = checks["native-scalar-storage"]
    if (storage.get("independent_fields") != 71 or storage.get("shared_existing_owners") != 1
        or storage.get("runtime_slot_apis") != 0):
        raise AssertionError("Stage-B native storage must use proved fields and the shared auxiliary owner")
    e2_chk = checks["v2-e2"]
    if (e2_chk.get("total") != len(e2_addrs) or e2_chk.get("passed") != len(e2_addrs)
        or e2_chk.get("mismatches") != 0 or e2_chk.get("timeouts") != 0
        or e2_chk.get("planted_defects") != "REJECTED"):
        raise AssertionError("Stage-B v2 E2 differential summary incomplete or mismatched")
    heldout = checks["v2-e2-heldout64"]
    if (heldout.get("total") != len(e2_addrs) or heldout.get("passed") != len(e2_addrs)
        or heldout.get("mismatches") != 0 or heldout.get("timeouts") != 0
        or heldout.get("planted_defects") != "REJECTED" or heldout.get("heldout_full64") is not True):
        raise AssertionError("Full-width held-out Stage-B comparisons missing")
    true64 = checks["v2-true64-controls"]
    path = true64.get("receipt_path","")
    if (true64.get("exit_code") != 0 or true64.get("constructed_functions") != 5 or true64.get("commands") != 11
        or true64.get("retail_functions_measured") != 0 or path not in sources
        or sources[path] != true64.get("receipt_sha256") or sha(admitted_file(path)) != sources[path]):
        raise AssertionError("Full-width constructed falsification receipt missing")
    semantic_check = checks["native-semantic"].get("audit", {})
    if semantic_check.get("passed") is not True or semantic_check.get("issues") or not semantic_audit["passed"]:
        raise AssertionError("Stage-B semantic memory/ABI proof missing or refused")
    obj = checks["native-object"]
    native_error_support = NATIVE_FIELD_REF_ERROR_UNDEFS if inspect_field_ref(hpp_text)["error_support_allowed"] else frozenset()
    if set(obj.get("native_field_ref_error_support_symbols", [])) - native_error_support:
        raise AssertionError("Stage-B archive used unproved native error-support symbols")
    if (obj.get("archive_sha256") != sha(admitted_file("b/libmka_native_typed_v2_retail.a"))
        or obj.get("defined_function_count") != len(expected_addrs)
        or obj.get("disallowed_undefined_symbols")):
        raise AssertionError("Stage-B v2 static library changed or has disallowed runtime dependencies")


def verify_relative_receiver_measurement(root, admitted_file, group, originals, input_manifest_sha256):
    """Separate signed-index prototype gate; constructed cases never replace E2.

    This intentionally admits only the currently bounded generated leaf. A new
    ABI requires a new verifier, not an editable count or generic RAM adapter.
    """
    expected_functions = [{"module": "SLUS_214.10", "address": "0014de80", "native_name": "invalidate_index"}]
    if group.get("schema") != "relative_receiver_measurement_v1" or group.get("functions") != expected_functions:
        raise AssertionError("Unsupported additional transform ABI/function identity")
    proof_path, receipt_path = (admitted_file(group[key], evidence=True) for key in ("proof_path", "receipt_path"))
    if sha(proof_path) != group["proof_sha256"] or sha(receipt_path) != group["receipt_sha256"]:
        raise AssertionError("Relative transform proof/receipt changed")
    proof, receipt = (json.loads(path.read_text(encoding="utf-8")) for path in (proof_path, receipt_path))
    if receipt["status"] != "PASS" or receipt["proof_sha256"] != sha(proof_path) or receipt["functions"] != expected_functions:
        raise AssertionError("Relative transform has no passing executed proof")
    sources = receipt["source_sha256"]
    if receipt["input_manifest_sha256"] != input_manifest_sha256:
        raise AssertionError("Relative transform original input manifest changed")
    required = {"tools/research/transform_generated_units.py", "recomp/index_selection_contract.json",
                "tests/test_phase5_index_transform.cpp", "tests/test_phase4_aot_equivalence.cpp",
                "b/native-index-selection/native_index_selection.cpp", "b/native-index-selection/native_index_selection.hpp",
                "build/generated-aot/phase4-all/unit_0013.cpp"}
    if not required <= sources.keys():
        raise AssertionError("Relative transform omits frontend/test/native source")
    for relative, expected in sources.items():
        if sha(admitted_file(relative)) != expected:
            raise AssertionError("Relative transform source changed: " + relative)
    if sha(admitted_file(receipt["binary_path"])) != receipt["binary_sha256"]:
        raise AssertionError("Relative transform binary changed")
    if (proof["schema"] != "actual_generated_cpp_relative_receiver_transform_v1" or proof["status"] != "PASS"
        or proof["tool_sha256"] != sources["tools/research/transform_generated_units.py"]
        or proof["contract_sha256"] != sources["recomp/index_selection_contract.json"]
        or proof["native_audit"]["status"] != "PASS" or proof["self_tests"]["status"] != "PASS"):
        raise AssertionError("Relative transform semantic proof/audit missing")
    if [(f["module"], f["source_entry"], f["native_name"], f["selected_entry_case"]) for f in proof["functions"]] != [("SLUS_214.10", "0014de80", "invalidate_index", 103)]:
        raise AssertionError("Relative transform generated entry changed")
    contract = json.loads(admitted_file("recomp/index_selection_contract.json").read_text(encoding="utf-8"))
    original = (root / contract["original_caller"]["elf_path"]).resolve()
    if (sha(original) != contract["original_caller"]["elf_sha256"]
        or proof["functions"][0]["original_module_sha256"] != sha(original)
        or proof["functions"][0]["source_unit_sha256"] != sources["build/generated-aot/phase4-all/unit_0013.cpp"]):
        raise AssertionError("Relative transform generated/original input pin changed")
    for name, expected in proof["outputs"].items():
        if sources.get("b/native-index-selection/" + name) != expected:
            raise AssertionError("Relative compiled output is not the proved output")
    checks = {item["name"]: item for item in receipt["checks"]}
    required_checks = {"build", "differential", "native-audit", "native-object", "wrong-value", "wrong-field"}
    if not required_checks <= checks.keys() or any(checks[key]["status"] != "PASS" for key in required_checks):
        raise AssertionError("Relative transform checks incomplete")
    differential = checks["differential"]
    states = {name.rsplit("/", 1)[-1] for name in originals if name.startswith("games/mkarmageddon/disc/states/") and name.endswith(".state")}
    admissions = differential["state_admission"]
    if len(admissions) != len(states) or {item["file"] for item in admissions} != states:
        raise AssertionError("Relative transform saved-state admission census differs")
    admitted = [item for item in admissions if item["status"] == "ADMITTED"]
    if any(item["status"] not in ("ADMITTED", "INAPPLICABLE") for item in admissions):
        raise AssertionError("Unknown saved-state admission result")
    for item in admitted:
        receiver = int(item["receiver"], 16)
        if item["gp"] != "006540f0" or not receiver or receiver & 3 or receiver > 33554432-0xca8-8:
            raise AssertionError("Illegal original saved-state receiver")
    if (not admitted or differential["exit_code"] != 0 or differential["states"] != len(states)
        or differential["admitted"] != len(admitted) or differential["inapplicable"] != len(states)-len(admitted)
        or differential["generated_typed_comparisons"] != len(admitted) or differential["synthetic_comparisons"] != 18):
        raise AssertionError("Constructed-only or incomplete relative E2 cannot earn credit")
    for name in ("wrong-value", "wrong-field"):
        if checks[name]["exit_code"] != 1:
            raise AssertionError("Relative semantic mutation was not rejected")
    native = checks["native-object"]
    if native["archive_sha256"] != sha(admitted_file("b/libmka_transformed_index_selection.a")) or native["undefined_symbols"]:
        raise AssertionError("Relative native archive changed or has runtime dependencies")


def relative_measurement_self_tests(repo: Path, candidate_path: Path) -> dict:
    """Replay real-source refusal controls without changing generated outputs."""
    root = (repo / "external/forks/ps2-native-recomp").resolve()
    if not root.is_dir():
        root = repo.resolve()
    parent = repo if (repo / "launchers/oracle_original_manifest.json").is_file() else root.parents[2]
    manifest = parent / "launchers/oracle_original_manifest.json"
    originals = json.loads(manifest.read_text(encoding="utf-8"))
    candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
    differential = next(item for item in candidate["checks"] if item["name"] == "differential")
    if differential["admitted"] != 0 or differential["inapplicable"] != 61:
        raise AssertionError("Control requires the measured zero-admission corpus receipt")
    proof = root / "b/native-index-selection/index_transform_proof.json"
    outcomes = []
    with tempfile.TemporaryDirectory(prefix="relative-admission-control-", dir=root / "build/oracle-telemetry") as temporary:
        planted_path = Path(temporary) / "planted.json"
        def admitted(relative, *, evidence=False):
            path = (root / relative).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise AssertionError("Control input escaped checkout")
            return path
        forged = copy.deepcopy(candidate)
        forged["status"] = "PASS"
        check = next(item for item in forged["checks"] if item["name"] == "differential")
        check.update(status="PASS", exit_code=0)
        changed = copy.deepcopy(forged)
        changed["source_sha256"]["b/native-index-selection/native_index_selection.cpp"] = "0" * 64
        for label, receipt, rejection in (
            ("forged PASS with zero actual saved-state admissions", forged, "Constructed-only or incomplete relative E2 cannot earn credit"),
            ("changed generated native output digest", changed, "Relative transform source changed: b/native-index-selection/native_index_selection.cpp"),
        ):
            planted_path.write_text(json.dumps(receipt), encoding="utf-8")
            group = {"schema": "relative_receiver_measurement_v1", "functions": candidate["functions"],
                     "proof_path": proof.relative_to(root).as_posix(), "proof_sha256": sha(proof),
                     "receipt_path": planted_path.relative_to(root).as_posix(), "receipt_sha256": sha(planted_path)}
            try:
                verify_relative_receiver_measurement(root, admitted, group, originals, sha(manifest))
            except AssertionError as error:
                if str(error) != rejection:
                    raise AssertionError("Control failed at an unintended gate: " + str(error)) from error
                outcomes.append({"plant": label, "status": "PASS", "rejection": str(error)})
            else:
                raise AssertionError("Relative measurement admitted " + label)
    return {"status": "PASS", "candidate_receipt_sha256": sha(candidate_path),
            "verifier_sha256": sha(Path(__file__)), "controls": outcomes, "credit_added": 0}


def classify_vu_inputs(actual: dict, legacy: dict, rejected: dict) -> tuple[dict, dict]:
    """Admit measured legacy bytes, never arbitrary files found in a directory."""
    if set(legacy) & set(rejected):
        raise AssertionError("VU capture cannot be both admitted and rejected")
    unknown = set(actual) - set(legacy) - set(rejected)
    missing = (set(legacy) | set(rejected)) - set(actual)
    if unknown or missing:
        raise AssertionError(f"Unknown/missing VU capture inputs: unknown={sorted(unknown)}, missing={sorted(missing)}")
    for name, expected in {**legacy, **rejected}.items():
        if not re.fullmatch(r"[0-9A-Fa-f]{16}_[0-9A-Fa-f]{4}\.bin", name):
            raise AssertionError(f"Noncanonical VU capture name: {name}")
        if actual[name] != {"bytes": expected["bytes"], "sha256": expected["sha256"]}:
            raise AssertionError(f"VU capture source hash/extent mismatch: {name}")
    return ({name: actual[name] for name in sorted(legacy)},
            {name: actual[name] for name in sorted(rejected)})


def stage_vu_inputs(repo: Path, fork: Path, destination: Path) -> dict:
    inventory = json.loads((repo / "research/ledger/aot_coverage_inventory.json").read_text(encoding="utf-8"))
    source = inventory["sources"]["vu_corpus_strict"]
    receipt = repo / source["rel_path"]
    if sha(receipt) != source["sha256"]:
        raise AssertionError("Measured legacy VU capture receipt changed")
    legacy = {}
    for path, item in json.loads(receipt.read_text(encoding="utf-8"))["captures"].items():
        name = Path(path).name
        if name in legacy:
            raise AssertionError(f"Duplicate legacy VU capture basename: {name}")
        legacy[name] = item
    rejected = inventory["vu_microprograms"]["rejected_captures"]
    original = repo / "private-inputs/mkarmageddon-aot-inputs/vu1"
    contents = {path.name: path.read_bytes() for path in original.glob("*.bin")}
    actual = {name: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
              for name, raw in contents.items()}
    admitted, excluded = classify_vu_inputs(actual, legacy, rejected)
    target = destination.resolve()
    if not target.is_relative_to(fork.resolve()) or target == fork.resolve():
        raise AssertionError("VU capture staging escaped the active checkout")
    # Validate every original before creating an output. Protected inputs are
    # never renamed, overwritten or deleted, including the mis-extraction.
    target.mkdir(parents=True, exist_ok=False)
    for name in admitted:
        with (target / name).open("xb") as stream:
            stream.write(contents[name])
    return {"legacy_receipt_sha256": source["sha256"], "admitted": admitted,
            "excluded": excluded, "original_inputs_modified": False}


def measure_entries(output: Path, rows: list[dict]) -> dict:
    table_path = output / "table.cpp"
    table = table_path.read_text(encoding="utf-8")
    module_bases = {"kUnits": ("SLUS_214.10", 0)}
    declared_modules = re.findall(
        r'\{"([^"]+)",\s*0x([0-9a-fA-F]+)u,\s*0x([0-9a-fA-F]+)u,\s*\w+,\s*\d+u,\s*(\w+),\s*(\d+)u\}', table)
    dynamic_groups = {}
    for name, base, span, units, count in declared_modules:
        module_bases[units] = (name + ".ovl", int(base, 16))
        if re.fullmatch(r"[0-9a-fA-F]{8}_[0-9a-fA-F]{8}", name):
            dynamic_groups[units] = {"name": name, "base_addr": int(base, 16),
                                     "span_bytes": int(span, 16), "declared_units": int(count)}
    modules = {}
    sources = {}
    total_units = 0
    dynamic_windows = []
    for group, body in re.findall(r"const ps2::UnitInfo (\w+)\[\] = \{(.*?)\};", table, re.S):
        if group not in module_bases:
            raise AssertionError("Unregistered generated module unit group: " + group)
        entries = re.findall(r"\{0x([0-9a-fA-F]+)u,\s*(\d+)u,\s*&(\w+),\s*(\w+)\}", body)
        total_units += len(entries)
        module, fixed_base = module_bases.get(group, ("", 0))
        catalogue = {int(r["address"], 16) for r in rows if r["module"] == module}
        translated = set()
        ranges = []
        for base, size, function, entry_name in entries:
            source = output / (function + ".cpp")
            text = source.read_text(encoding="utf-8")
            sources[source.name] = sha(source)
            start, size = fixed_base + int(base, 16), int(size)
            array = re.search(r"const std::uint16_t " + re.escape(entry_name) + r"\[(\d+)\] = \{(.*?)\};", text, re.S)
            if array is None:
                raise AssertionError(f"Missing static entry map: {source.name}:{entry_name}")
            values = [int(v.strip().removesuffix("u")) for v in array[2].split(",") if v.strip()]
            if len(values) != int(array[1]) or len(values) * 4 != size:
                raise AssertionError(f"Static entry map extent mismatch: {source.name}")
            targets = {int(i): int(pc, 16) for i, pc in re.findall(r"case (\d+)u: goto L_([0-9a-fA-F]+);", text)}
            for offset, entry in enumerate(values):
                pc = start + offset * 4
                if entry:
                    if targets.get(entry) != pc:
                        raise AssertionError(f"Static entry target mismatch: {source.name}:{pc:08x}")
                    translated.add(pc)
            ranges.append({"start": start, "size": size})
        if group in dynamic_groups:
            item = dynamic_groups[group]
            if item["declared_units"] != len(entries):
                raise AssertionError("Dynamic window declared/measured unit count mismatch")
            dynamic_windows.append({key: item[key] for key in ("name", "base_addr", "span_bytes")} |
                                   {"unit_count": len(entries), "callable_entries": len(translated)})
        if catalogue:
            covered = catalogue & translated
            modules[module] = {
                "callable_catalogue_entries": [f"{pc:08x}" for pc in sorted(covered)],
                "missing_catalogue_entries": [f"{pc:08x}" for pc in sorted(catalogue - covered)],
                "unit_ranges": ranges,
            }
    for required in ("SLUS_214.10", "MOVIER.ovl", "GAMER.ovl"):
        if required not in modules:
            raise AssertionError(f"Missing generated static module: {required}")
    return {"modules": modules, "table_sha256": sha(table_path),
            "source_sha256": sources, "total_units": total_units,
            "dynamic_windows": sorted(dynamic_windows, key=lambda item: item["name"])}


def verify_entries(repo: Path, inventory: dict, rows: list[dict]) -> None:
    root = repo / "external/forks/ps2-native-recomp"
    if not root.is_dir():
        root = repo
    output = root / "build/generated-aot/phase4-all"
    if not (output / "table.cpp").is_file():
        raise AssertionError("Measured static AOT output missing; reproduce the pipeline before claiming coverage")
    actual = measure_entries(output, rows)
    expected_windows = {(item["name"], int(item["base_addr"], 16), item["span_bytes"])
                        for item in inventory["dynamic_overlay_windows_kModules"]}
    actual_windows = {(item["name"], item["base_addr"], item["span_bytes"])
                      for item in actual["dynamic_windows"]}
    if expected_windows != actual_windows or any(not item["unit_count"] or not item["callable_entries"]
                                                 for item in actual["dynamic_windows"]):
        raise AssertionError("Dynamic window input/generated module inventory mismatch")
    recorded = inventory.get("entry_measurement", {})
    for key in ("table_sha256", "source_sha256", "total_units", "dynamic_windows"):
        if recorded.get(key) != actual[key]:
            raise AssertionError(f"Static AOT measurement mismatch: {key}")
    for module, measured in actual["modules"].items():
        for key, value in measured.items():
            if inventory["modules"][module].get(key) != value:
                raise AssertionError(f"Static AOT callable entry mismatch: {module}:{key}")


def update_inventory(repo: Path, output: Path) -> dict:
    rows = list(csv.DictReader((repo / "research/ledger/functions.csv").open(encoding="utf-8", newline="")))
    measured = measure_entries(output, rows)
    path = repo / "research/ledger/aot_coverage_inventory.json"
    inventory = json.loads(path.read_text(encoding="utf-8"))
    inventory["entry_measurement"] = {
        "method": "Nonzero generated entry-map element and exact switch target; never unit-range membership",
        **{key: measured[key] for key in ("table_sha256", "source_sha256", "total_units", "dynamic_windows")},
        "catalogue_sha256": sha(repo / "research/ledger/functions.csv"),
    }
    for module, result in measured["modules"].items():
        item = inventory["modules"][module]
        item.update(result)
        item["static_aot_count"] = len(result["callable_catalogue_entries"])
        covered = set(result["callable_catalogue_entries"])
        item["in_scope_static_aot_count"] = sum(
            r["address"] in covered and r["status"] != "out-of-scope-stubbed"
            for r in rows if r["module"] == module
        )
        item["static_units"] = len(result["unit_ranges"])
        item["note"] = "Callable catalogue coverage only; semantic equivalence and native transformation are separate OPEN gates."
        if module != "SLUS_214.10":
            prefix = "m_" + module.removesuffix(".ovl") + "_unit_"
            item["static_overlay_sources"] = ["build/generated-aot/phase4-all/" + n
                                               for n in sorted(measured["source_sha256"]) if n.startswith(prefix)]
    inventory["active_fork_build_generated_units"] = measured["total_units"]
    inventory["active_fork_status"] = "Static generation measured by actual callable entries and dynamic windows; independent execution evidence and memory/ABI transformation are recorded separately."
    reproduced = inventory["sources"]["reproduced_table_cpp"]
    reproduced["sha256"] = measured["table_sha256"]
    reproduced["static_unit_count"] = measured["total_units"]
    for name, field in [("SLUS_214.10", "slus_unit_count"), ("MOVIER.ovl", "movier_unit_count"), ("GAMER.ovl", "gamer_unit_count")]:
        reproduced[field] = inventory["modules"][name]["static_units"]
    reproduced["dynamic_window_unit_count"] = measured["total_units"] - sum(len(m["unit_ranges"]) for m in measured["modules"].values())
    seed = output.parent / "catalogue_entries.txt"
    if seed.exists():
        seed_source = inventory["sources"].get("catalogue_entry_seeds", {})
        seed_source.update({"rel_path": "build/generated-aot/catalogue_entries.txt", "sha256": sha(seed)})
        inventory["sources"]["catalogue_entry_seeds"] = seed_source
    path.write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8", newline="\n")
    return measured


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--relative-self-test", type=Path)
    args = parser.parse_args()
    if args.relative_self_test:
        active = (args.repo / "external/forks/ps2-native-recomp").resolve()
        if not active.is_dir():
            active = args.repo.resolve()
        target = args.output.resolve()
        if target.exists() or not target.is_relative_to(active / "build/oracle-telemetry"):
            raise AssertionError("Control output must be a new ignored telemetry file")
        result = relative_measurement_self_tests(args.repo, args.relative_self_test)
        target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps(result))
        raise SystemExit(0)
    result = update_inventory(args.repo, args.output)
    print(json.dumps({name: {"callable": len(value["callable_catalogue_entries"]),
                            "missing": len(value["missing_catalogue_entries"])}
                      for name, value in result["modules"].items()}))
