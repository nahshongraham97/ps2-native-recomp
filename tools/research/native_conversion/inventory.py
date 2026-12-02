"""Exhaustive, source-pinned retail conversion accounting and refusal worklist.

`build` joins every catalogue row to actual AOT maps, strict-v2 census,
recorded verification, ownership, and source-visible production bindings.
`verify` recomputes the join, rejecting missing/duplicated/changed identities,
stale inputs and changed statuses. `--require-native-complete` is a separate
fail-closed gate: inventory accounting itself grants no native credit.
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
SCHEMA = "mkar.conversion-inventory/v1"
EXPECTED = {"catalogue_raw": 17510, "in_scope_raw": 15670,
            "in_scope_callable": 15669, "descriptor": 1, "excluded": 1840}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha(path):
    return digest(Path(path).read_bytes())


def identity(row):
    return row["module"] + ":" + row["address"].lower()


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Inputs:
    def __init__(self):
        self.pins = {}

    def read(self, path):
        path = Path(path).resolve()
        data = path.read_bytes()
        actual = digest(data)
        require(self.pins.get(str(path), actual) == actual, "Input changed while reading: " + str(path))
        self.pins[str(path)] = actual
        return data

    def text(self, path):
        return self.read(path).decode("utf-8-sig")

    def obj(self, path):
        return json.loads(self.text(path))

    def reference(self, path, fragment=""):
        path = Path(path).resolve()
        if str(path) not in self.pins:
            self.read(path)
        return {"path": str(path), "sha256": self.pins[str(path)], "fragment": fragment}


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scan_aot(root, catalogue, inv, inputs):
    """Exact nonzero entry-map AND exact selected switch target, never ranges."""
    directory = root / "build/generated-aot/phase4-all"
    table_path = directory / "table.cpp"
    table = inputs.text(table_path)
    require(sha(table_path) == inv["entry_measurement"]["table_sha256"], "Stale pinned AOT table")
    groups = {"kUnits": ("SLUS_214.10", 0)}
    dynamic_specs = {r["name"]: r for r in inv["entry_measurement"]["dynamic_window_inputs"]}
    dynamic = {}
    for name, base, span, group, count in re.findall(
            r'\{"([^"\n]+)",\s*0x([0-9a-fA-F]+)u,\s*0x([0-9a-fA-F]+)u,\s*\w+,\s*\d+u,\s*(\w+),\s*(\d+)u\}', table):
        require(group not in groups, "Duplicate AOT group " + group)
        groups[group] = (name + ".ovl", int(base, 16))
        if re.fullmatch(r"[0-9a-fA-F]{8}_[0-9a-fA-F]{8}", name):
            require(name in dynamic_specs, "Unpinned dynamic AOT family " + name)
            dynamic[group] = dict(dynamic_specs[name], declared_units=int(count))
    wanted = {identity(r) for r in catalogue}
    refs, generated, families, unit_count, sources = {}, {}, [], 0, {}
    family_counts = []
    for group, body in re.findall(r"const ps2::UnitInfo (\w+)\[\] = \{(.*?)\};", table, re.S):
        require(group in groups, "Unregistered AOT unit group " + group)
        module, fixed = groups[group]
        units = re.findall(r"\{0x([0-9a-fA-F]+)u,\s*(\d+)u,\s*&(\w+),\s*(\w+)\}", body)
        unit_count += len(units)
        measured = set()
        for base, size, function, entry_name in units:
            source = directory / (function + ".cpp")
            text = inputs.text(source)
            source_absolute = str(source)
            sources[source.name] = inputs.pins[source_absolute]
            require(inv["entry_measurement"]["source_sha256"].get(source.name) == sources[source.name],
                    "Stale pinned AOT unit " + source.name)
            start, size = fixed + int(base, 16), int(size)
            arr = re.search(r"const std::uint16_t " + re.escape(entry_name) + r"\[(\d+)\] = \{(.*?)\};", text, re.S)
            require(arr is not None, "Missing AOT map " + entry_name)
            values = [int(v.strip().removesuffix("u")) for v in arr[2].split(",") if v.strip()]
            require(len(values) == int(arr[1]) and 4 * len(values) == size, "AOT map extent mismatch")
            pairs = re.findall(r"case (\d+)u: goto L_([0-9a-fA-F]+);", text)
            targets = {int(case): int(pc, 16) for case, pc in pairs}
            require(len(pairs) == len(targets), "Duplicate AOT switch case in " + source.name)
            for offset, case in enumerate(values):
                if not case:
                    continue
                pc = start + 4 * offset
                require(targets.get(case) == pc, "Wrong AOT map/switch target " + source.name)
                require(pc not in measured, "Duplicate AOT callable start " + module + f":{pc:08x}")
                measured.add(pc)
                key = module + f":{pc:08x}"
                if key not in wanted and group not in dynamic:
                    continue
                entry = {"source": source_absolute, "source_sha256": sources[source.name],
                         "entry_map": entry_name, "map_index": offset,
                         "switch_case": case, "target": f"L_{pc:08x}"}
                if key in wanted:
                    require(key not in refs, "Duplicate catalogue AOT binding " + key)
                    refs[key] = entry
                if group in dynamic:
                    family = dynamic[group]
                    families.append({"kind": "EE_dynamic_family", "family": family["name"],
                        "image_sha256": family["sha256"], "address": f"{pc:08x}",
                        "conversion_status": "refused_dynamic_identity_ownership_abi_and_binding_unproved",
                        "native_complete": False, "aot_entry": entry})
        generated[module] = measured
        if group in dynamic:
            family = dynamic[group]
            require(len(units) == family["declared_units"], "Dynamic family unit denominator mismatch")
            family_counts.append({"name": family["name"], "base_addr": family["base_addr"],
                                  "span_bytes": family["span_bytes"], "unit_count": len(units),
                                  "callable_entries": len(measured)})
    require(sources == inv["entry_measurement"]["source_sha256"], "AOT source set mismatch")
    require(unit_count == inv["entry_measurement"]["total_units"], "AOT unit denominator mismatch")
    require(sorted(family_counts, key=lambda x: x["name"]) == inv["entry_measurement"]["dynamic_windows"],
            "Dynamic family denominator mismatch")
    for module in ("SLUS_214.10", "MOVIER.ovl", "GAMER.ovl"):
        require(module in generated, "Missing AOT module " + module)
        expected = sorted(r["address"].lower() for r in catalogue if r["module"] == module
                          and int(r["address"], 16) in generated[module])
        require(expected == inv["modules"][module]["callable_catalogue_entries"], "Wrong-module AOT join " + module)
    return refs, families, {"units": unit_count, "dynamic": sorted(family_counts, key=lambda x: x["name"])}


def scan_runtime(root, inputs):
    refs, paths = {}, []
    for base in (root / "runtime/src/native", root / "runtime/include/mka"):
        paths += [p for p in base.rglob("*") if p.suffix in (".cpp", ".hpp", ".h")]
    paths += [root / "cmake/native_typed.cmake"]
    for path in sorted(paths):
        text = inputs.text(path)
        for lineno, line in enumerate(text.splitlines(), 1):
            if line.lstrip().startswith(("//", "*")):
                continue
            for address in re.findall(r"\b(?:generated_v2::)?fn_([0-9a-f]{8})\s*\(", line):
                refs.setdefault("SLUS_214.10:" + address, []).append(
                    inputs.reference(path, f"line={lineno};source-reference-only") | {"line": line.strip()})
    return refs


def scan_census(path, root, catalogue, inputs):
    receipt = inputs.obj(path)
    require(receipt.get("schema") == "mkar.typed-v2-census/v1" and receipt.get("status") == "OBSERVATIONS_COMPLETE",
            "Missing complete typed-v2 census")
    require(Path(receipt["fork"]).resolve() == root, "Wrong census fork")
    for section in ("inputs", "outputs"):
        for name, expected in receipt[section].items():
            require(digest(inputs.read(name)) == expected, "Stale census " + section + ": " + name)
    for path_key, hash_key in (("instrumenter_path", "instrumenter_sha256"),
                               ("instrumented_main_path", "instrumented_main_sha256"),
                               ("binary_path", "binary_sha256")):
        require(digest(inputs.read(receipt[path_key])) == receipt[hash_key], "Changed census producer " + path_key)
    require(all(c["exit_code"] == 0 and sha(c["log_path"]) == c["log_sha256"] for c in receipt["commands"]),
            "Census command failed or log changed")
    for command in receipt["commands"]:
        inputs.read(command["log_path"])
    census_path = next(Path(p) for p in receipt["outputs"] if p.endswith("conversion_census.jsonl"))
    records = [json.loads(line) for line in inputs.text(census_path).splitlines()]
    census = {}
    for number, row in enumerate(records, 1):
        key = identity(row)
        require(key not in census, "Duplicate typed-v2 census entry " + key)
        require(row["module"] == "SLUS_214.10", "Wrong-module typed-v2 census entry " + key)
        require(row["status"] in ("emitted", "refused"), "Missing explicit typed-v2 status")
        require(1 <= row["final_wave"] <= 12, "Wrong typed-v2 wave bound")
        if row["status"] == "refused":
            require(row.get("error_kind") and row.get("detail") and re.fullmatch(r"[0-9a-f]{8}", row.get("pc", "")),
                    "Incomplete typed-v2 refusal " + key)
        census[key] = dict(row, evidence=inputs.reference(census_path, f"line={number}"))
    expected = {identity(r) for r in catalogue if r["module"] == "SLUS_214.10"}
    require(set(census) == expected, "Typed-v2 census omission or extra entry")
    directory = census_path.parent
    header, cpp, inc = (inputs.text(directory / name) for name in
                        ("native_typed_retail_v2.hpp", "native_typed_retail_v2.cpp", "e2_dispatch.inc"))
    declared = re.findall(r"\bfn_([0-9a-f]{8})\(", header)
    defined = re.findall(r"^[^\s/][^\n]*\bfn_([0-9a-f]{8})\(", cpp, re.M)
    emitted = sorted(r["address"] for r in census.values() if r["status"] == "emitted")
    require(len(set(declared)) == len(declared) and len(set(defined)) == len(defined), "Duplicate typed-v2 declaration/definition")
    require(sorted(declared) == sorted(defined) == emitted, "Typed-v2 emitted/census identity mismatch")
    pure = sorted(re.findall(r'\{0x([0-9a-f]{8})u,\s*"fn_[0-9a-f]{8}"', inc))
    require(pure == sorted(r["address"] for r in census.values() if r["status"] == "emitted" and not r["needs_session"]),
            "Typed-v2 E2/Session census partition mismatch")
    emitted_rows = [r for r in census.values() if r["status"] == "emitted"]
    by_address = {r["address"]: r for r in emitted_rows}
    sites = []
    for row in emitted_rows:
        for callee in row.get("referenced_callees", []):
            target = by_address.get(callee)
            struct_params = [p for p in target.get("params", []) if p["kind"] in (5, 6)] if target else []
            if struct_params:
                sites.append({"caller": row["address"], "callee": callee, "callee_struct_params": struct_params})
    summary = dict(receipt["summary"],
                   output_sha256={name: sha(directory / name) for name in
                       ("native_typed_retail_v2.hpp", "native_typed_retail_v2.cpp", "e2_dispatch.inc")},
                   struct_parameter_functions=sum(any(p["kind"] in (5, 6) for p in r.get("params", [])) for r in emitted_rows),
                   struct_parameters=sum(p["kind"] in (5, 6) for r in emitted_rows for p in r.get("params", [])),
                   typed_struct_callee_sites=sites,
                   refusal_kinds=dict(sorted(Counter(r.get("error_kind") for r in census.values() if r["status"] == "refused").items())))
    return census, summary


def recorded_stages(root, parent, inv, catalogue, inputs, audit, candidate_output_hashes):
    """Existing authority decides admission; accounting cannot loosen its gates."""
    transform = inv["memory_abi_transform"]
    results = {}
    additional_keys = {identity(f) for group in transform.get("additional_measurements", []) for f in group["functions"]}
    legacy = [f for f in transform["functions"] if identity(f) not in additional_keys]
    if legacy:
        errors = []
        admitted = audit.transform_measurement_files(root, transform.get("measurement", {}))
        proof_path, receipt_path = (admitted(transform["measurement"][key], evidence=True)
                                    for key in ("proof_path", "receipt_path"))
        inputs.read(proof_path)
        receipt = inputs.obj(receipt_path)
        for name, expected in receipt.get("source_sha256", {}).items():
            try:
                path = admitted(name)
                if digest(inputs.read(path)) != expected:
                    errors.append("legacy_compiled_source_changed:" + name)
            except (AssertionError, FileNotFoundError, KeyError) as error:
                errors.append("missing_legacy_compiled_source:" + name + ":" + str(error))
        try:
            inputs.read(admitted(receipt["binary_path"]))
        except (AssertionError, FileNotFoundError, KeyError) as error:
            errors.append("missing_legacy_compiled_binary:" + str(error))
        try:
            audit.verify_transformed_functions(root, inv, catalogue)
        except (AssertionError, FileNotFoundError, KeyError) as error:
            errors.append("canonical_legacy_measurement_verifier:" + str(error))
        for function in legacy:
            results[identity(function)] = {"status": "recorded_evidence_stale" if errors else "canonical_legacy_component_receipt_verified",
                "proof": inputs.reference(proof_path), "receipt": inputs.reference(receipt_path),
                "errors": errors, "compiled": not errors,
                "differential_scope": "historical_snapshot_boundary_plus_constructed_component; production admission separate",
                "original_criterion_native_admission": False}
    for group in transform.get("additional_measurements", []):
        def resolve(value):
            path = Path(value)
            return path if path.is_absolute() else root / path
        proof_path, receipt_path = (resolve(group[k]) for k in ("proof_path", "receipt_path"))
        proof, receipt = inputs.obj(proof_path), inputs.obj(receipt_path)
        errors = []
        if sha(proof_path) != group["proof_sha256"] or sha(receipt_path) != group["receipt_sha256"]:
            errors.append("recorded_proof_or_receipt_hash_stale")
        candidate_matches_compiled = proof.get("outputs") == candidate_output_hashes
        if not candidate_matches_compiled:
            errors.append("current_census_outputs_differ_from_recorded_compiled_outputs")
        admitted = audit.transform_measurement_files(root, transform.get("measurement", {}))
        for name, expected in receipt.get("source_sha256", {}).items():
            try:
                actual = admitted(name)
                if digest(inputs.read(actual)) != expected:
                    errors.append("compiled_source_changed:" + name)
            except (AssertionError, FileNotFoundError, KeyError) as error:
                errors.append("missing_compiled_source:" + name + ":" + str(error))
        # Run the canonical existing Stage-B verifier, read-only, with actual
        # original manifest and paths. Do not reinterpret a failed receipt.
        original_manifest = parent / "launchers/oracle_original_manifest.json"
        originals = inputs.obj(original_manifest)
        try:
            if group["schema"] != "native_typed_v2_stage_b_v1":
                raise AssertionError("Unsupported recorded measurement schema")
            audit.verify_native_typed_v2_measurement(admitted, group, originals, sha(original_manifest), catalogue)
        except (AssertionError, FileNotFoundError, KeyError) as error:
            errors.append("canonical_measurement_verifier:" + str(error))
        # Binary checks are separate from mere emitted-source identity.
        for check in receipt.get("checks", []):
            if check.get("binary_sha256"):
                path = admitted("b/" + {"v2-unit": "test_native_typed_v2.exe", "v2-e2": "test_native_typed_v2_e2.exe",
                                       "v2-retail": "test_native_typed_v2_retail.exe"}[check["name"]])
                inputs.read(path)
        for function in group["functions"]:
            key = identity(function)
            require(key not in results, "Duplicate recorded strict native function " + key)
            results[key] = {"status": "recorded_evidence_stale" if errors else "canonical_component_receipt_verified",
                "proof": inputs.reference(proof_path, "functions/" + function["address"]),
                "receipt": inputs.reference(receipt_path), "errors": errors,
                "compiled": not errors,
                "census_outputs_byte_identical_to_compiled": candidate_matches_compiled,
                "differential_scope": "constructed_reference_E2_or_Session_component; original_game_state_gate_separate",
                "original_criterion_native_admission": False}
    return results


def compute(fork, census_receipt, storage_registry=None):
    root, inputs = Path(fork).resolve(), Inputs()
    parent = root.parents[2]
    inv_path = root / "research/ledger/aot_coverage_inventory.json"
    inv = inputs.obj(inv_path)
    catalogue_path = root / "research/ledger/functions.csv"
    reader = csv.DictReader(io.StringIO(inputs.text(catalogue_path), newline=""))
    catalogue, row_refs = [], {}
    for row in reader:
        key = identity(row)
        require(key not in row_refs, "Duplicate catalogue entry " + key)
        require(row["address"] == row["address"].lower() and re.fullmatch(r"[0-9a-f]{8}", row["address"]),
                "Noncanonical catalogue identity " + key)
        row_refs[key] = inputs.reference(catalogue_path, f"csv-line={reader.line_num}")
        catalogue.append(row)
    actual = {"catalogue_raw": len(catalogue),
              "in_scope_raw": sum(r["status"] != "out-of-scope-stubbed" for r in catalogue),
              "in_scope_callable": sum(r["status"] != "out-of-scope-stubbed" and r["catalogue_kind"] == "callable" for r in catalogue),
              "descriptor": sum(r["catalogue_kind"] == "descriptor" for r in catalogue),
              "excluded": sum(r["status"] == "out-of-scope-stubbed" for r in catalogue)}
    require(actual == EXPECTED, "Full catalogue denominator changed: " + canonical(actual))
    tools = root / "tools/research"
    sys.path.insert(0, str(tools))
    for name in ("aot_inventory.py", "bounded_ownership.py"):
        inputs.read(tools / name)
    audit = load_module(tools / "aot_inventory.py", "conversion_authoritative_aot")
    ownership = load_module(tools / "bounded_ownership.py", "conversion_authoritative_ownership")
    ownership.validate_ledger_rows(catalogue)
    # Reuse the existing read-only census authority and rejoin its measured
    # witnesses to every ledger row. Formal labels alone are insufficient.
    inputs.read(tools / "measure_renderer_scope.py")
    scope_module = load_module(tools / "measure_renderer_scope.py", "conversion_authoritative_scope")
    scope = scope_module.measure_scope(parent, root, ledger_rows=catalogue, bounded=True)
    ownership.validate_ledger_rows(catalogue, scope["bounded_ownership"]["rows"])
    require(not scope["missing_engine_callables"] and not scope["missing_source_proved_callables_outside_raw_catalogue"],
            "Authoritative bounded ownership census has missing actual AOT callables")
    for name, record in scope["pins"].items():
        prefix, relative = name.split("/", 1)
        path = (root if prefix == "fork" else parent) / relative
        require(digest(inputs.read(path)) == record["sha256"], "Ownership source changed while measuring " + name)
    inputs.read(root / "research/runs/renderer-scope.json")
    descriptor = audit.verified_nonfunction_catalogue_addresses(root, catalogue)
    require(descriptor == {0x005BF218}, "Descriptor proof missing or changed")
    elf = parent / "research/inputs/SLUS_214.10"
    require(sha(elf) == inv["sources"]["pinned_elf"]["sha256"], "Pinned ELF changed")
    module_images = {"SLUS_214.10": inputs.reference(elf)}
    service_tool = Path(__file__).with_name("services.py")
    inputs.read(service_tool)
    service_module = load_module(service_tool, "conversion_native_service_obligations")
    native_services = service_module.collect(root, parent, inputs)
    for module in ("MOVIER.ovl", "GAMER.ovl"):
        path = parent / "private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon" / module
        require(sha(path) == inv["modules"][module]["source_ovl_sha256"], "Pinned overlay image changed " + module)
        module_images[module] = inputs.reference(path)
    inputs.read(root / "recomp/overlays/OVERLAY-MAP-MANIFEST.json")
    for spec in inv["entry_measurement"]["dynamic_window_inputs"]:
        path = parent / "private-inputs/mkarmageddon-aot-inputs/overlays" / (spec["name"] + ".bin")
        require(digest(inputs.read(path)) == spec["sha256"], "Pinned dynamic family input changed")
    aot, families, aot_summary = scan_aot(root, catalogue, inv, inputs)
    census, census_summary = scan_census(census_receipt, root, catalogue, inputs)
    runtime = scan_runtime(root, inputs)
    stages = recorded_stages(root, parent, inv, catalogue, inputs, audit, census_summary["output_sha256"])
    storage_validation, storage_bindings = None, {}
    if storage_registry:
        storage_path = Path(storage_registry).resolve()
        storage = inputs.obj(storage_path)
        validator_path = storage_path.with_name("native_storage_contracts.py")
        inputs.read(validator_path)
        validator = load_module(validator_path, "conversion_authoritative_storage")
        storage_validation = validator.validate_registry(storage, check_pins=True)
        require(storage_validation["valid"], "Native storage registry invalid or stale: " + canonical(storage_validation["issues"]))
        for pin in storage["inputs"]:
            require(digest(inputs.read(pin["path"])) == pin["sha256"], "Native storage input changed " + pin["path"])
        storage_bindings = {b["id"]: b for b in storage["bindings"]}
    ported_path = root / "research/ledger/ported_function_evidence.json"
    ported = inputs.obj(ported_path)
    for path in (parent / "research/decisions/DECISION_ONLINE_OUT_OF_SCOPE.json",
                 root / "recomp/native_typed_v2_main.cpp", root / "cmake/native_typed.cmake"):
        if path.is_file():
            inputs.read(path)
    # VU static keys are a separate reference family, never callable/native credit.
    vu_path = root / "build/generated-aot/vu1/vu1_table.cpp"
    vu_text = inputs.text(vu_path)
    require(sha(vu_path) == inv["sources"]["reproduced_vu1_table_cpp"]["sha256"], "Pinned VU table changed")
    vu_keys = re.findall(r"\{0x([0-9a-fA-F]{16})ull,", vu_text)
    require(len(vu_keys) == len(set(vu_keys)) == inv["sources"]["reproduced_vu1_table_cpp"]["keys"], "VU family key denominator mismatch")
    for key in vu_keys:
        families.append({"kind": "VU_static_program", "family": key.lower(),
                         "conversion_status": "refused_native_abi_ownership_and_runtime_binding_unproved",
                         "native_complete": False, "evidence": inputs.reference(vu_path, "key=" + key)})
    records = []
    for row in catalogue:
        key = identity(row)
        excluded, is_descriptor = row["status"] == "out-of-scope-stubbed", row["catalogue_kind"] == "descriptor"
        decision = census.get(key)
        if excluded:
            status, refusal = "excluded_retail_offline_owner_decision", "Online functions explicitly excluded; no credit"
        elif is_descriptor:
            status, refusal = "refused_nonfunction_descriptor", "Authenticated descriptor data is not callable code"
        elif stages.get(key, {}).get("status") == "canonical_legacy_component_receipt_verified":
            status, refusal = "legacy_generated_transform_admission_open", "Existing generated-C++ transform component proof; whole-game native admission remains open"
        elif decision and decision["status"] == "emitted":
            status, refusal = "emitted_native_candidate_admission_open", "Ownership, original-criterion equivalence and production admission remain separately gated"
        elif decision:
            status, refusal = "refused_strict_v2", decision["error_kind"] + ":" + decision["detail"]
        else:
            status, refusal = "refused_v2_module_not_supported", "Exact current native_typed_v2 CLI selects SLUS_214.10 only"
        require(not is_descriptor or key not in aot, "Descriptor incorrectly credited as AOT code")
        if not excluded and not is_descriptor:
            require(key in aot, "In-scope callable has no exact AOT map binding " + key)
        declared = ported.get(row["address"]) if row["module"] == "SLUS_214.10" else None
        observed_bindings, unbound_offsets = [], []
        if storage_registry and decision:
            for offset in decision.get("referenced_gp_offsets", []):
                binding_id = f"SLUS_214.10:global:{(0x006540F0 + offset) & 0xFFFFFFFF:08x}"
                if binding_id in storage_bindings:
                    observed_bindings.append({"binding_id": binding_id,
                        "registry_evidence": inputs.reference(storage_registry, "bindings/" + binding_id),
                        "scope": "analyzer reference only; access direction and source-wide role/alias closure separate"})
                else:
                    unbound_offsets.append(offset)
        records.append({"identity": key, "module": row["module"], "address": row["address"],
            "symbol": row["symbol"], "scope": "excluded" if excluded else "in_scope",
            "catalogue_kind": row["catalogue_kind"], "catalogue_evidence": row_refs[key],
            "original_image": module_images.get(row["module"]),
            "conversion_status": status, "refusal": refusal, "native_complete": False,
            "aot": {"status": "exact_generated_entry" if key in aot else "not_callable_or_excluded",
                    "entry": aot.get(key)},
            "typed_v2": decision or {"status": "not_attempted_unsupported_module", "evidence": inputs.reference(root / "recomp/native_typed_v2_main.cpp", "load_slus_addrs")},
            "ownership": {"status": row["ownership_status"], "evidence_kinds": row["ownership_evidence_kinds"],
                          "evidence_ref": row["ownership_evidence_ref"], "source": row_refs[key],
                          "recomputed_from_original_witnesses": True},
            "recorded_verification": stages.get(key, {"status": "no_strict_v2_component_receipt"}),
            "native_storage": {"status": "role_alias_admission_open" if storage_registry else "registry_not_supplied",
                               "direct_gp_bindings": observed_bindings,
                               "unbound_gp_offsets": unbound_offsets},
            "runtime_binding": {"status": "source_reference_only" if key in runtime else "no_direct_generated_source_reference_found",
                                "references": runtime.get(key, []),
                                "actual_execution": "not_established_by_inventory"},
            "prior_native_ledger": {"status": row["status"], "verification_level": row["verification_level"],
                                    "legacy_verification_level": row.get("legacy_verification_level"),
                                    "evidence_path": row["evidence_path"], "declared_mapping": declared,
                                    "mapping_source": inputs.reference(ported_path, row["address"]) if declared else None},
            "credit_added": 0})
    records.sort(key=lambda r: r["identity"])
    families.sort(key=lambda r: (r["kind"], r["family"], r.get("address", "")))
    summary = {"denominators": actual, "aot": aot_summary, "typed_v2": census_summary,
               "aot_exact_in_scope_callable_entries": sum(r["scope"] == "in_scope" and r["catalogue_kind"] == "callable" and r["aot"]["status"] == "exact_generated_entry" for r in records),
               "conversion_statuses": dict(sorted(Counter(r["conversion_status"] for r in records).items())),
               "ownership_statuses": dict(sorted(Counter(r["ownership"]["status"] for r in records if r["scope"] == "in_scope").items())),
               "generated_family_obligations": len(families), "vu_program_keys": len(vu_keys),
               "unresolved_generated_family_obligations": sum(not r["native_complete"] for r in families),
               "dynamic_ee_entries": sum(x["callable_entries"] for x in aot_summary["dynamic"]),
               "strict_runtime_source_referenced_functions": sum(bool(r["runtime_binding"]["references"]) for r in records),
               "native_complete_callable": 0, "native_acceptance": "OPEN", "credit_added": 0}
    summary["prior_credited_native_ledger_entries"] = sum(r["status"] in ("ported", "host-replaced") for r in catalogue)
    summary["prior_canonical_transformed_entries"] = inv["memory_abi_transform"]["transformed_count"]
    summary["native_storage_registry_validation"] = storage_validation
    summary["native_service_closure"] = native_services
    summary["full_native_closure"] = 0
    # Automatic work ordering is based on observed blocked callers only. A
    # high fan-in is an investigation target, never proof of a safe lowering.
    worklist = Counter()
    for row in records:
        if row["scope"] != "in_scope" or row["catalogue_kind"] != "callable":
            continue
        decision = row["typed_v2"]
        if decision.get("status") == "refused":
            worklist[(decision["error_kind"], decision["detail"])] += 1
        else:
            worklist[(row["conversion_status"], row["refusal"])] += 1
    summary["worklist_groups"] = [{"status_or_error": kind, "detail": detail, "catalogue_entries": count}
                                  for (kind, detail), count in sorted(worklist.items(), key=lambda item: (-item[1], item[0]))]
    return {"schema": SCHEMA, "fork": str(root), "census_receipt": str(Path(census_receipt).resolve()),
            "source_heads_observed": {"fork": subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip(),
                                      "parent": subprocess.check_output(["git", "-C", str(parent), "rev-parse", "HEAD"], text=True).strip()},
            "head_binding": "Exact source hashes govern evidence; later source-identical publication does not repin evidence",
            "storage_registry": str(Path(storage_registry).resolve()) if storage_registry else None,
            "scope": "Exhaustive catalogue accounting; no conversion/admission credit from inventory",
            "summary": summary, "inputs": dict(sorted(inputs.pins.items()))}, records, families


def jsonl_bytes(records):
    return ("\n".join(canonical(row) for row in records) + "\n").encode("utf-8")


def output_files(directory):
    return directory / "conversion_inventory.json", directory / "conversion_rows.jsonl", directory / "generated_family_obligations.jsonl"


def validate_rows(actual, expected, label):
    def key(row):
        return row.get("identity") if label == "catalogue" else (row.get("kind"), row.get("family"), row.get("address", ""))
    keys = [key(row) for row in actual]
    require(len(keys) == len(set(keys)), label + " duplicate identity")
    required_keys = [key(row) for row in expected]
    require(set(keys) == set(required_keys), label + " omission/extra/wrong-module identity")
    actual_map = {key(row): row for row in actual}
    for row in expected:
        require(actual_map[key(row)] == row, label + " status/evidence differs from recomputed inputs: " + str(key(row)))


def verify_document(document, records, families, expected_document, expected_records, expected_families):
    require(document["schema"] == SCHEMA, "Unknown inventory schema")
    require(document["inputs"] == expected_document["inputs"], "Stale inventory inputs or input set")
    require(document["summary"] == expected_document["summary"], "Inventory summary differs from source-derived measurements")
    validate_rows(records, expected_records, "catalogue")
    validate_rows(families, expected_families, "generated-family")


def self_test(document, records, families):
    outcomes = []
    def reject(name, mutate, expected_message):
        doc, rows, fam = copy.deepcopy(document), copy.deepcopy(records), copy.deepcopy(families)
        mutate(doc, rows, fam)
        try:
            verify_document(doc, rows, fam, document, records, families)
        except ValueError as error:
            require(expected_message in str(error), "Plant rejected at unintended gate: " + name + ":" + str(error))
            outcomes.append({"plant": name, "result": "REJECTED", "reason": str(error)})
        else:
            raise ValueError("Plant incorrectly accepted " + name)
    reject("omitted_unplayed_callable", lambda d,r,f: r.pop(next(i for i,x in enumerate(r) if x["scope"] == "in_scope" and x["catalogue_kind"] == "callable" and not x["runtime_binding"]["references"])), "omission")
    reject("duplicate_callable", lambda d,r,f: r.append(copy.deepcopy(r[0])), "duplicate")
    reject("wrong_module_same_address", lambda d,r,f: r[0].update(module="OTHER.ovl", identity="OTHER.ovl:" + r[0]["address"]), "wrong-module")
    reject("stale_source_digest", lambda d,r,f: d["inputs"].update({next(iter(d["inputs"])): "0" * 64}), "Stale")
    reject("omitted_dynamic_family_entry", lambda d,r,f: f.pop(0), "omission")
    reject("descriptor_false_credit", lambda d,r,f: next(x for x in r if x["catalogue_kind"] == "descriptor").update(native_complete=True), "differs")
    reject("forged_conversion_status", lambda d,r,f: r[0].update(conversion_status="native_complete", native_complete=True), "differs")
    reject("malformed_missing_status", lambda d,r,f: r[0].pop("conversion_status"), "differs")
    reject("native_IOP_SIF_service_closure_forged", lambda d,r,f: d["summary"]["native_service_closure"].update(
        inventory_completeness="COMPLETE_PROVED", native_interface_closure="COMPLETE_PROVED",
        all_required_producers_and_consumers_identified=True), "summary differs")
    return outcomes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("build", "verify", "self-test"))
    ap.add_argument("--fork", type=Path)
    ap.add_argument("--census-receipt", type=Path)
    ap.add_argument("--storage-registry", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--require-native-complete", action="store_true")
    args = ap.parse_args()
    out = args.out.resolve()
    require(out.drive.lower() == "d:", "All new inventory output must be on D:")
    manifest_path, rows_path, family_path = output_files(out)
    if args.action == "build":
        require(args.fork and args.census_receipt, "Build requires --fork and --census-receipt")
        producer_sha = sha(__file__)
        document, records, families = compute(args.fork, args.census_receipt, args.storage_registry)
        require(sha(__file__) == producer_sha, "Inventory producer changed during build; rerun")
        out.mkdir(parents=True, exist_ok=True)
        for path, data in ((rows_path, jsonl_bytes(records)), (family_path, jsonl_bytes(families))):
            path.write_bytes(data)
        document["outputs"] = {str(path): sha(path) for path in (rows_path, family_path)}
        document["producer"] = {"path": str(Path(__file__).resolve()), "sha256": sha(__file__)}
        manifest_path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({k: v for k, v in document["summary"].items() if k != "worklist_groups"}, sort_keys=True))
    else:
        document = json.loads(manifest_path.read_text(encoding="utf-8"))
        for path, expected in document["inputs"].items():
            require(sha(path) == expected, "Stale inventory input: " + path)
        require(document["producer"]["sha256"] == sha(__file__), "Inventory producer changed; rebuild")
        for path, expected in document["outputs"].items():
            require(sha(path) == expected, "Inventory output digest changed: " + path)
        records = [json.loads(line) for line in rows_path.read_text().splitlines()]
        families = [json.loads(line) for line in family_path.read_text().splitlines()]
        expected = compute(document["fork"], document["census_receipt"], document.get("storage_registry"))
        verify_document(document, records, families, *expected)
        if args.action == "self-test":
            tests = self_test(document, records, families)
            receipt = {"schema": "mkar.conversion-inventory-tests/v1", "accounting": "VERIFIED",
                       "inventory_sha256": sha(manifest_path), "producer_sha256": sha(__file__),
                       "plants": tests, "credit_added": 0, "native_acceptance": "OPEN"}
            (out / "inventory_test_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"accounting": "VERIFIED", "plants_rejected": len(tests), "native_acceptance": "OPEN"}))
        else:
            print(json.dumps({"accounting": "VERIFIED", "rows": len(records), "family_obligations": len(families), "native_acceptance": "OPEN"}))
    if args.require_native_complete:
        require(document["summary"]["native_complete_callable"] == EXPECTED["in_scope_callable"]
                and document["summary"]["unresolved_generated_family_obligations"] == 0
                and document["summary"]["native_service_closure"]["inventory_completeness"] == "COMPLETE_PROVED"
                and document["summary"]["native_service_closure"]["native_interface_closure"] == "COMPLETE_PROVED"
                and document["summary"]["native_service_closure"]["all_required_producers_and_consumers_identified"]
                and all(row["native_complete"] for row in document["summary"]["native_service_closure"]["obligations"]),
                "NATIVE_COMPLETION_OPEN: catalogue dispositions, generated families, native service/API boundaries and required producers remain open")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, AssertionError, FileNotFoundError, KeyError) as error:
        print("REFUSED: " + str(error), file=sys.stderr)
        raise SystemExit(2)
