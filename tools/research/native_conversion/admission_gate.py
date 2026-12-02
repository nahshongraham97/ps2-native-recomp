"""Fail-closed admission of source-bound native conversion candidates.

The catalogue and existing ledger generator are authorities for identity,
ownership and credit. Component receipts are checked, never promoted into
whole-function or production receipts. No canonical file is written.

`run` recomputes the complete inventory and emits exact per-function blockers,
the maximal batch satisfying all available gates, and a D-only ledger preview.
`test` runs adversarial checks of evidence binding and the whole-observation
comparator. The positive comparator fixture is constructed and earns no credit.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import struct
import sys
from collections import Counter

sys.dont_write_bytecode = True
SCHEMA = "mkar.native-admission-run/v1"
OBSERVATION_SCHEMA = "mkar.native-whole-observation/v1"
ELF_SHA = "a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f"
FORBIDDEN = re.compile(r"\b(?:g_ram|g_spr|MemSpan|ConstMemSpan|guest_address|guest_memory|gp_scalar_word|audited_gp_scalar|scalar_slot|scalar_slots|reinterpret_cast)\b|\bc\s*\.\s*r\s*\[|\b(?:buf_ld|buf_st|ld32|st32)\s*\(")


class Refusal(ValueError):
    pass


def need(condition, code, detail=""):
    if not condition:
        raise Refusal(code + (":" + detail if detail else ""))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def json_read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def json_write(path, obj):
    path = Path(path).resolve()
    need(path.drive.lower() == "d:", "OUTPUT_NOT_D", str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


class Evidence:
    def __init__(self):
        self.inputs = {}

    def pin(self, path):
        path = Path(path).resolve()
        actual = sha(path)
        need(self.inputs.get(str(path), actual) == actual, "INPUT_CHANGED_DURING_RUN", str(path))
        self.inputs[str(path)] = actual
        return {"path": str(path), "sha256": actual}

    def ref(self, ref):
        need(isinstance(ref, dict) and isinstance(ref.get("path"), str), "MISSING_EVIDENCE_REF")
        need(re.fullmatch("[0-9a-f]{64}", ref.get("sha256", "")), "INVALID_EVIDENCE_HASH", ref["path"])
        actual = self.pin(ref["path"])
        need(actual["sha256"] == ref["sha256"], "STALE_EVIDENCE", ref["path"])
        return Path(actual["path"])

    def obj(self, path):
        self.pin(path)
        return json_read(path)


def check_receipt(evidence, path, schema):
    """Verify actual input/output/log identities; status text alone cannot pass."""
    value = evidence.obj(path)
    need(value.get("schema") == schema, "RECEIPT_SCHEMA", str(path))
    need(value.get("status") == "PASS", "RECEIPT_NOT_PASS", str(path))
    for name in ("inputs", "outputs"):
        need(isinstance(value.get(name), dict) and value[name], "RECEIPT_MISSING_" + name.upper())
        for source, digest in value[name].items():
            evidence.ref({"path": source, "sha256": digest})
    need(bool(value.get("commands")), "RECEIPT_NO_COMMANDS")
    for command in value["commands"]:
        need(command.get("exit_code") == command.get("expected_exit_code"), "RECEIPT_FAILED_COMMAND", command.get("name", "?"))
        digest = command.get("log_sha256", command.get("sha256"))
        evidence.ref({"path": command["log"], "sha256": digest})
        need(isinstance(command.get("argv"), list) and command["argv"], "RECEIPT_NO_ARGV")
    for filename, digest in value.get("artifact_seal", {}).get("files", {}).items():
        evidence.ref({"path": filename, "sha256": digest})
    return value


def parse_capture(raw):
    """Read complete PS2CAP01 state and authenticate ordinary completion.

    Hash validity is separate from origin/caller identity. All four SP lanes,
    not just the low word, must match. Store entries have no width/PC, which is
    explicitly insufficient for a width/order proof without source tracing.
    """
    need(len(raw) >= 72, "CAPTURE_TRUNCATED")
    need(raw[:8] == b"PS2CAP01", "CAPTURE_MAGIC")
    need(hashlib.sha256(raw[:-32]).digest() == raw[-32:], "CAPTURE_SHA")
    pc, entry, frame, cpu_size, ram_size, spr_size = struct.unpack_from("<IIQIII", raw, 8)
    need((cpu_size, ram_size, spr_size) == (1456, 32 << 20, 16 << 10), "CAPTURE_SERIALIZED_ABI")
    pos = 36
    size = cpu_size + ram_size + spr_size
    need(len(raw) >= pos + size * 2 + 4 + 32, "CAPTURE_TRUNCATED_STATE")
    before, after = {}, {}
    for target in (before, after):
        for region, count in (("cpu", cpu_size), ("ram", ram_size), ("spr", spr_size)):
            target[region] = raw[pos:pos + count]
            pos += count
    count, = struct.unpack_from("<I", raw, pos)
    pos += 4
    need(pos + count * 8 + 32 == len(raw), "CAPTURE_STORE_LENGTH")
    entry_pc, = struct.unpack_from("<I", before["cpu"], 548)
    exit_pc, = struct.unpack_from("<I", after["cpu"], 548)
    ra, = struct.unpack_from("<I", before["cpu"], 31 * 16)
    need(ra & 3 == 0, "CAPTURE_SAVED_RA_UNALIGNED")
    # The preserved Scope snapshots Cpu before the generated unit assigns its
    # entry PC. Its saved pc can still identify the caller. The target comes
    # from the serialized target selector and must be joined to original
    # caller/code separately; forcing equality would reject authentic captures.
    need(exit_pc == ra, "CAPTURE_SUSPENDED_OR_TRANSFERRED")
    need(before["cpu"][29 * 16:30 * 16] == after["cpu"][29 * 16:30 * 16], "CAPTURE_SP_LANES_DIFFER")
    return {"pc": pc, "entry_cpu_pc": entry_pc, "entry": entry, "frame": frame, "ra": ra,
            "before": before, "after": after,
            "stores": [struct.unpack_from("<II", raw, pos + i * 8) for i in range(count)]}


def bytes_hex(value):
    need(isinstance(value, str) and re.fullmatch("(?:[0-9a-f]{2})*", value) is not None, "MALFORMED_BYTES")
    return bytes.fromhex(value)


def compare_observation(obs):
    """Compare a complete normalized native/source observation, without credit.

    Source authority, capture binding, source/ABI/alias proofs and executable
    provenance are separate admission gates. This comparator never infers any
    of them from matching values. It refuses projection/omission and partial
    endpoints even if `status:PASS` was planted in an input document.
    """
    need(obs.get("schema") == OBSERVATION_SCHEMA, "OBSERVATION_SCHEMA")
    need(obs.get("scope") in {"actual-game-state", "constructed"}, "OBSERVATION_SCOPE")
    source, native = obs.get("source", {}), obs.get("native", {})
    for side, value in (("source", source), ("native", native)):
        need(value.get("endpoint") == "ordinary_return", "OBSERVATION_SUSPENDED", side)
        need(value.get("graph_unmapped") == [], "OBSERVATION_UNMAPPED_GRAPH", side)
        need(value.get("effects_unmapped") == [], "OBSERVATION_UNMAPPED_EFFECT", side)
        need(value.get("exceptions_unmapped") == [], "OBSERVATION_UNMAPPED_EXCEPTION", side)
        need(value.get("coverage", {}).get("relevant_region_ids") is not None, "OBSERVATION_MISSING_COVERAGE", side)
        regions = value.get("regions", [])
        need(regions, "OBSERVATION_EMPTY_REGIONS", side)
        ids = [region.get("id") for region in regions]
        need(len(ids) == len(set(ids)), "OBSERVATION_DUPLICATE_REGION", side)
        need(sorted(ids) == sorted(value["coverage"]["relevant_region_ids"]), "OBSERVATION_OMITTED_REGION", side)
        for region in regions:
            before, after = bytes_hex(region["before"]), bytes_hex(region["after"])
            need(len(before) == len(after) == region.get("size"), "OBSERVATION_REGION_SIZE", region["id"])
        aliases = value.get("alias_relations")
        need(isinstance(aliases, list), "OBSERVATION_UNBOUND_ALIAS", side)
        need(sorted(value["coverage"].get("required_alias_ids", [])) == sorted(a.get("id") for a in aliases), "OBSERVATION_UNBOUND_ALIAS", side)
        need(isinstance(value.get("writes"), list) and isinstance(value.get("reads"), list), "OBSERVATION_NO_ACCESS_TRACE", side)
        region_map = {r["id"]: r for r in regions}
        for event in value["writes"] + value["reads"]:
            need(set(event) == {"region", "offset", "width", "bytes", "sequence", "source_pc"}, "OBSERVATION_ACCESS_SCHEMA", side)
            need(event["region"] in region_map, "OBSERVATION_UNBOUND_ACCESS", event["region"])
            need(event["width"] in (1, 2, 4, 8, 16) and len(bytes_hex(event["bytes"])) == event["width"], "OBSERVATION_ACCESS_WIDTH", side)
            need(0 <= event["offset"] <= region_map[event["region"]]["size"] - event["width"], "OBSERVATION_ACCESS_BOUNDS", side)
        # Each write must account for the full changed-state image; a matching
        # post-state cannot hide dropped/restored or reordered writes.
        replay = {r["id"]: bytearray(bytes_hex(r["before"])) for r in regions}
        for event in value["writes"]:
            replay[event["region"]][event["offset"]:event["offset"] + event["width"]] = bytes_hex(event["bytes"])
        for region in regions:
            need(bytes(replay[region["id"]]) == bytes_hex(region["after"]), "OBSERVATION_WRITES_INCOMPLETE", side + "/" + region["id"])
        for kind in ("return", "context", "errors", "lifetime", "callbacks", "arithmetic_contract", "width_contract"):
            need(kind in value, "OBSERVATION_MISSING_CONTRACT", side + "/" + kind)
    # Deliberately exact: no set conversion of writes, host pointer truncation,
    # float epsilon, byte-width normalization, or return-to-bool coercion.
    for field in ("coverage", "regions", "alias_relations", "reads", "writes", "return", "context", "errors", "lifetime", "callbacks", "arithmetic_contract", "width_contract"):
        need(source[field] == native[field], "OBSERVATION_DIFFERENCE", field)
    return {"status": "MECHANICAL_OBSERVATION_MATCH", "scope": obs["scope"],
            "native_admission": False, "reason": "Source authority and actual production closure are independently required"}


def audit_production_bundle(evidence, fork, candidate):
    """Check a claimed compiled production closure, then refuse unknown proof.

    A user-provided JSON receipt is not an authority. No current canonical
    verifier authenticates a complete native production ABI/whole-state proof.
    Existing verifier types have explicitly narrower scopes. New proof types
    require a reviewed verifier implementation, not setting receipt booleans.
    """
    bundle_ref = candidate.get("production_bundle")
    need(bundle_ref is not None, "PRODUCTION_BUNDLE_MISSING")
    bundle = json_read(evidence.ref(bundle_ref))
    need(bundle.get("schema") == "mkar.native-production-bundle/v1", "PRODUCTION_BUNDLE_SCHEMA")
    sources = bundle.get("sources", [])
    need(sources, "PRODUCTION_SOURCES_MISSING")
    production_root = (fork / "runtime/src/native").resolve()
    canonical_count = 0
    for ref in sources:
        path = evidence.ref(ref)
        need(path.is_relative_to(production_root), "TEST_ONLY_OR_NONCANONICAL_IMPLEMENTATION", str(path))
        canonical_count += 1
        text = path.read_text(encoding="utf-8-sig")
        need(FORBIDDEN.search(text) is None, "PRODUCTION_FORBIDDEN_MEMORY_MODEL", str(path))
    need(canonical_count, "PRODUCTION_SOURCES_MISSING")
    objects = bundle.get("objects", [])
    need(objects, "PRODUCTION_OBJECTS_MISSING")
    for ref in objects:
        evidence.ref(ref)
    for ref in bundle.get("headers", []):
        evidence.ref(ref)
    need(bundle.get("transitive_sources_complete") is True, "PRODUCTION_TRANSITIVE_SOURCE_CLOSURE_MISSING")
    need(bundle.get("production_call_edges"), "PRODUCTION_CALL_CLOSURE_MISSING")
    for edge in bundle["production_call_edges"]:
        path = evidence.ref(edge.get("source_ref"))
        need(path.is_relative_to(production_root), "TEST_ONLY_CALLER")
        text = path.read_text(encoding="utf-8-sig")
        need(edge.get("callee") and edge["callee"] in text, "PRODUCTION_CALLEE_NOT_IN_SOURCE")
    # This final refusal is intentional and named. Source/nm presence does
    # not prove execution or a recovered typed ABI; token scans are a negative
    # filter only and cannot authenticate a renamed hidden memory model.
    raise Refusal("NO_AUTHENTICATED_COMPLETE_PRODUCTION_ABI_VERIFIER:source/object presence is insufficient")


def ledger_preview(fork, out, evidence):
    """Use existing ledger generator's actual functions, never its writing main."""
    tools = fork.parents[2] / "tools/research"
    sys.path.insert(0, str(tools))
    producer_path = tools / "generate_ledgers.py"
    evidence.pin(producer_path)
    module = load_module(producer_path, "native_admission_existing_ledger_generator")
    scan_path = module.REPO / "research/runs/pointer-and-imm-scan-20261123/POINTER_SCAN_EVIDENCE.json"
    data = evidence.obj(scan_path)
    ledger, _ = module.build_ps2_ledger_and_map(set(data["pointer_scan_proven_addrs"]), set(data["indirect_tbd_addrs"]))
    measured = module.apply_bounded_ownership(ledger)
    fields = ["module", "address", "symbol", "status", "verification_level", "evidence_path", "donor", "embedded_in", "notes", "legacy_verification_level", "transform_prototype_level"]
    if any("native_verification_ref" in row for row in ledger):
        fields.append("native_verification_ref")
    fields += module.OWNERSHIP_FIELDS
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(ledger)
    path = out / "generated_functions_preview.csv"
    path.write_bytes(buf.getvalue().encode())
    before = list(csv.DictReader((fork / "research/ledger/functions.csv").open(encoding="utf-8")))
    old, new = ({r["module"] + ":" + r["address"]: r for r in rows} for rows in (before, ledger))
    need(set(old) == set(new), "LEDGER_CATALOGUE_CHANGED")
    credit = {"ported", "host-replaced"}
    additions = sorted(k for k in new if new[k]["status"] in credit and old[k]["status"] not in credit)
    removals = sorted(k for k in old if old[k]["status"] in credit and new[k]["status"] not in credit)
    return {"generator": evidence.pin(producer_path), "preview": evidence.pin(path),
            "operation": "build_ps2_ledger_and_map + apply_bounded_ownership; no generator.main or canonical writes",
            "verified_owners": len([r for r in measured.values() if r["ownership_status"].startswith("verified-")]),
            "transformed": len([r for r in ledger if r["transform_prototype_level"] == "differential"]),
            "credited_native": len([r for r in ledger if r["status"] in credit]),
            "native_credit_additions": additions, "native_credit_removals": removals,
            "native_credit_delta": len(additions) - len(removals)}


def canonical_component_receipt(fork, build, evidence):
    """Execute the real canonical Tier3 verifier, without writing its receipts.

    No supplied PASS/certificate can substitute for this call. Tier4 remains
    separate even when every component function passes the Tier3 rule.
    """
    tool_path=fork/"tools/research/verify_native_typed_v2.py"
    evidence.pin(tool_path)
    tool=load_module(tool_path,"native_admission_canonical_component_verifier")
    proof,receipt=tool.build_and_verify(build,False)
    need(proof.get("native_semantic_audit",{}).get("passed")is True,"CANONICAL_VERIFIER_LACKS_REQUIRED_SEMANTIC_MEMORY_GATE")
    cache=(build/"CMakeCache.txt").read_text()
    compiler=tool.find_compiler_bin(cache,"clang++.exe")
    inputs={str(compiler):sha(compiler)}
    for relative,digest in receipt["source_sha256"].items():
        path=(build/relative[2:])if relative.startswith("b/")else(fork/relative)
        evidence.ref({"path":str(path),"sha256":digest});inputs[str(path)]=digest
    generated=build/proof["v2_output_dir"].removeprefix("b/")
    outputs={str(generated/name):digest for name,digest in proof["outputs"].items()}
    artifacts={str(build/name):sha(build/name)for name in ("libmka_native_typed_v2_retail.a","test_native_typed_v2.exe","test_native_typed_v2_e2.exe","test_native_typed_v2_retail.exe")}
    return {"schema":"mkar.executed-canonical-component-adapter/v1","status":"PASS","scope":"Real canonical strict Tier3 component verifier executed; no Tier4 admission", "inputs":inputs,"outputs":outputs,"artifact_seal":{"files":artifacts},"canonical_proof":proof,"canonical_receipt":receipt}


def blockers_for(row, storage, source_bindings, external_candidates, evidence, fork,
                 compiler_result=None, automatic=None, capture_result=None):
    key = row["identity"]
    blockers, gates = [], {}
    def gate(name, passed, code, detail=None):
        gates[name] = "PASS" if passed else "OPEN"
        if not passed:
            item = {"gate": name, "code": code}
            if detail is not None:
                item["detail"] = detail
            blockers.append(item)
    if row["scope"] != "in_scope" or row["catalogue_kind"] != "callable":
        return {"identity": key, "disposition": "EXCLUDED_OR_NONFUNCTION", "gates": {}, "blockers": [], "selected": False, "credit_delta": 0}
    gate("identity_and_aot", row["aot"]["status"] == "exact_generated_entry", "EXACT_GENERATED_ENTRY_MISSING")
    gate("ownership", row["ownership"]["status"].startswith("verified-") and row["ownership"].get("recomputed_from_original_witnesses") is True,
         "OWNERSHIP_WITNESS_UNRESOLVED", row["ownership"]["evidence_ref"])
    typed = row["typed_v2"]
    # Candidate emission is an independent component measurement. A proved
    # handwritten native service need not use this particular compiler route.
    abi = (compiler_result or {}).get("native_function_abis", {}).get("fn_" + row["address"])
    linked = [r["artifact"]["path"] for r in (compiler_result or {}).get("compiled_artifacts", [])
              if "fn_" + row["address"] in r["defined_native_functions"]]
    storage_blockers = []
    for binding in row["native_storage"]["direct_gp_bindings"]:
        binding_id = binding["binding_id"]
        owner = storage[source_bindings[binding_id]["owner_id"]]
        role, closure = owner.get("role", {}), owner.get("access_closure", {})
        if not role.get("source_wide_proved"):
            storage_blockers.append({"binding_id": binding_id, "code": "SOURCE_WIDE_ROLE_UNPROVED"})
        if not closure.get("proved"):
            storage_blockers.append({"binding_id": binding_id, "code": "SOURCE_ACCESS_ALIAS_CLOSURE_UNPROVED", "unresolved": closure.get("unresolved", [])})
    for offset in row["native_storage"]["unbound_gp_offsets"]:
        storage_blockers.append({"gp_offset": offset, "code": "UNBOUND_SOURCE_STORAGE"})
    # A successful scalar registry join says nothing about non-gp structures,
    # indirect effects, overlays, pointers, or hidden storage in callees.
    candidate = external_candidates.get(key, {})
    gate("source_wide_storage_alias", False, "FUNCTION_MEMORY_EFFECT_CLOSURE_NOT_AUTHENTICATED", storage_blockers or "No complete source-wide function memory/alias proof")
    gate("typed_production_abi", False, "ACTUAL_TYPED_PRODUCTION_ABI_NOT_AUTHENTICATED")
    gate("semantic_structure_no_hidden_memory", False, "SEMANTIC_NO_MEMORY_MODEL_PROOF_MISSING")
    gate("source_bound_compilation", False, "PRODUCTION_OBJECT_SOURCE_CLOSURE_NOT_AUTHENTICATED")
    gate("whole_function_comparison", False, "ACTUAL_GAME_STATE_WHOLE_FUNCTION_PROOF_MISSING",
         {"recorded_scope": row["recorded_verification"].get("differential_scope", row["recorded_verification"]["status"]),
          "required": ["complete graph and aliases", "arithmetic/access widths", "ordered writes including restored values", "return identity and full context contract", "ordinary endpoint and all SP lanes", "independent actual-state + constructed cases"]})
    gate("actual_production_call_closure", False, "ACTUAL_PRODUCTION_EXECUTION_CLOSURE_MISSING", row["runtime_binding"]["actual_execution"])
    if candidate:
        try:
            audit_production_bundle(evidence, fork, candidate)
        except (Refusal, OSError, KeyError) as error:
            blockers.append({"gate": "supplied_production_evidence", "code": "SUPPLIED_EVIDENCE_REFUSED", "detail": str(error)})
        for ref in candidate.get("observations", []):
            try:
                observation = json_read(evidence.ref(ref))
                result = compare_observation(observation)
                blockers.append({"gate": "whole_function_comparison", "code": "MATCHING_OBSERVATION_NOT_AUTHORITY", "detail": result})
            except (Refusal, OSError, KeyError) as error:
                blockers.append({"gate": "whole_function_comparison", "code": "SUPPLIED_OBSERVATION_REFUSED", "detail": str(error)})
    calls = [e for e in (compiler_result or {}).get("direct_production_call_edges", []) if e["name"] == "fn_" + row["address"]]
    bindings = []
    for binding in row["native_storage"]["direct_gp_bindings"]:
        address = source_bindings[binding["binding_id"]]["source"]["address"]
        facts = (automatic or {}).get(address)
        if facts:
            bindings.append({"binding_id": binding["binding_id"], "automatic_obligations": facts["automatic_obligations"], "remaining_obligations": facts.get("remaining_obligations")})
    captures = [r for r in (capture_result or {}).get("captures", []) if (r["kind"] == "direct_frame" and key == "SLUS_214.10:001a7510") or (r["kind"] == "camera_window" and key == "SLUS_214.10:001a64a0")]
    facts = {"candidate_emission": typed.get("status"), "compiler_candidate_abi": abi, "linked_verification_artifacts": linked,
             "compiler_resolved_direct_production_call_edges": calls,
             "production_execution": "OPEN; static compiler edges prove binding, not reachability/execution",
             "automatic_storage_obligations": bindings,
             "actual_captures_mechanically_inspected": len(captures),
             "captures_normal_return_full_SP": sum(r.get("ordinary_return_all_SP_lanes", False) for r in captures),
             "capture_effect_graphs_byte_resolved": sum(r.get("effect_graph", {}).get("effect_graph_byte_resolved", False) for r in captures),
             "capture_native_owner_graphs_imported": 0}
    return {"identity": key, "disposition": "ADMISSION_OPEN", "gates": gates, "blockers": blockers, "mechanical_facts": facts,
            "emitted_candidate": typed.get("status") == "emitted", "existing_owner": row["ownership"]["status"],
            "selected": all(v == "PASS" for v in gates.values()), "credit_delta": 0}


def run(args):
    out = args.out.resolve()
    need(out.drive.lower() == "d:", "OUTPUT_NOT_D")
    out.mkdir(parents=True, exist_ok=False)
    temp = out / "temp"
    temp.mkdir()
    for var in ("TEMP", "TMP", "TMPDIR", "PYTHONPYCACHEPREFIX"):
        os.environ[var] = str(temp)
    evidence = Evidence()
    fork = args.fork.resolve()
    inventory_path = args.inventory.resolve() / "conversion_inventory.json"
    document = evidence.obj(inventory_path)
    inventory_tool = Path(document["producer"]["path"])
    evidence.ref(document["producer"])
    inv = load_module(inventory_tool, "native_admission_inventory")
    for path, digest in document["inputs"].items():
        evidence.ref({"path": path, "sha256": digest})
    for path, digest in document["outputs"].items():
        evidence.ref({"path": path, "sha256": digest})
    rows = [json.loads(s) for s in (args.inventory / "conversion_rows.jsonl").read_text().splitlines()]
    families = [json.loads(s) for s in (args.inventory / "generated_family_obligations.jsonl").read_text().splitlines()]
    # Do not trust a valid file hash plus a planted PASS: rederive from pinned
    # source words, actual generated bodies, existing ownership witnesses.
    expected = inv.compute(fork, document["census_receipt"], args.storage_registry)
    inv.verify_document(document, rows, families, *expected)
    print("inventory recomputed", len(rows), "catalogue rows", flush=True)
    registry = evidence.obj(args.storage_registry)
    storage_tool = args.storage_validator or Path(__file__).with_name("native_storage_contracts.py")
    evidence.pin(storage_tool)
    storage_module = load_module(storage_tool, "native_admission_storage")
    validation = storage_module.validate_registry(registry, check_pins=True)
    need(validation["valid"], "STORAGE_REGISTRY_INVALID", canonical(validation["issues"]))
    for ref in registry["inputs"]:
        evidence.ref(ref)
    lowering = canonical_component_receipt(fork,args.build_reference,evidence) if args.build_reference else (check_receipt(evidence, args.lowering_receipt, "mkar.native-field-view-validation/v1") if args.lowering_receipt else None)
    mechanical = load_module(Path(__file__).with_name("mechanical_evidence.py"), "native_admission_mechanical")
    evidence.pin(Path(__file__).with_name("mechanical_evidence.py"))
    compiler_result = mechanical.compiler_evidence(fork, args.lowering_receipt, lowering, out, evidence, sys.modules[__name__]) if lowering else None
    if compiler_result:
        discovered_call_sources = {str(Path(ref["path"]).resolve()) for row in rows for ref in row["runtime_binding"]["references"]
                                   if Path(ref["path"]).suffix == ".cpp"}
        need(discovered_call_sources <= set(compiler_result["ast_scanned_sources"]), "UNSCANNED_PRODUCTION_DIRECT_REFERENCE", canonical(sorted(discovered_call_sources - set(compiler_result["ast_scanned_sources"]))))
        compiler_result["inventory_direct_reference_sources_all_compiler_scanned"] = True
        json_write(out / "compiler_evidence.json", compiler_result)
    owner_delivery, automatic = None, {}
    if args.owner_delivery:
        owner_delivery = evidence.obj(args.owner_delivery)
        need(owner_delivery.get("schema") == "mkar.native-storage-toolchain-delivery/v1", "OWNER_DELIVERY_SCHEMA")
        for ref in owner_delivery["artifacts"]:
            evidence.ref(ref)
        auto_path = args.owner_delivery.parent / "automatic_role_inference.json"
        auto_doc = evidence.obj(auto_path)
        for ref in auto_doc["inputs"]:
            evidence.ref(ref)
        automatic = {f["address"]: f for f in auto_doc["fields"]}
        # These source-bound automatic facts are narrower than native function
        # admission. Do not freeze a future correctly proved closure to false.
    audit = evidence.obj(args.native_credit_audit)
    capture_result = mechanical.capture_evidence(fork, audit, compiler_result, out, evidence, sys.modules[__name__]) if compiler_result else None
    if capture_result:
        json_write(out / "capture_evidence.json", capture_result)
    native_graph = None
    if args.native_graph_receipt:
        native_graph = evidence.obj(args.native_graph_receipt)
        need(native_graph.get("schema") == "mkar.native-frame-owner-graph-comparison/v1" and native_graph.get("status") == "BOUNDED_NATIVE_EFFECT_GRAPH_COMPONENT_PASS", "NATIVE_GRAPH_RECEIPT_SCHEMA_OR_STATUS")
        need(native_graph.get("whole_function_native_admission") is False and native_graph.get("credit_delta") == 0, "NATIVE_GRAPH_COMPONENT_FALSE_ADMISSION")
        for path, digest in native_graph["inputs"].items():
            evidence.ref({"path": path, "sha256": digest})
        for command in native_graph["commands"]:
            need(command["exit_code"] == 0, "NATIVE_GRAPH_COMMAND_FAILED")
            evidence.ref(command["stdout"]);evidence.ref(command["stderr"])
    extra = evidence.obj(args.candidates) if args.candidates else {"schema": "mkar.native-admission-candidates/v1", "functions": []}
    need(extra.get("schema") == "mkar.native-admission-candidates/v1", "CANDIDATE_MANIFEST_SCHEMA")
    candidates = {r["identity"]: r for r in extra["functions"]}
    need(len(candidates) == len(extra["functions"]), "DUPLICATE_CANDIDATE")
    need(set(candidates) <= {r["identity"] for r in rows}, "UNKNOWN_CANDIDATE_IDENTITY")
    storage = {r["id"]: r for r in registry["owners"]}
    source_bindings = {r["id"]: r for r in registry["bindings"]}
    decisions = [blockers_for(r, storage, source_bindings, candidates, evidence, fork, compiler_result, automatic, capture_result) for r in rows]
    audited = {r["key"]: r for r in audit["candidate_decisions"]}
    for decision in decisions:
        if decision["identity"] in audited:
            decision["prior_independent_admission_audit"] = {"source": evidence.pin(args.native_credit_audit),
               "blockers": audited[decision["identity"]]["smallest_gaps"], "scope": "historical bounded audit; not a new source proof"}
        if native_graph and decision["identity"] == "SLUS_214.10:001a7510":
            decision["native_effect_graph_component"] = {
                "receipt": evidence.pin(args.native_graph_receipt), "native_admission": False,
                "scope": native_graph["scope"],
                "variants": {name: {k: v for k, v in result.items() if k != "results"} for name, result in native_graph["variants"].items()},
                "remaining": native_graph["remaining"]}
    # Keep the 001A7510 falsification at the exact body and current source hash.
    frame_path = fork / "runtime/src/native/retail_renderer_frames.cpp"
    frame_header = fork / "runtime/include/mka/retail_renderer_frames.hpp"
    text = frame_path.read_text(encoding="utf-8-sig")
    match = re.search(r"bool NativeRetailRendererFrames::mark_dirty\([\s\S]*?\n}\n", text)
    identity_method = re.search(r"std::optional<NativeRetailRendererFrameHandle> NativeRetailRendererFrames::mark_dirty_with_identity\([\s\S]*?\n}\n", text)
    regression = {"identity": "SLUS_214.10:001a7510", "source": evidence.pin(frame_path), "header": evidence.pin(frame_header),
                  "bool_convenience_wrapper_present": match is not None,
                  "typed_selected_identity_method_present": identity_method is not None,
                  "required_source_contract": "selected Frame identity; exact source-proved footprint and ordered logical writes; unrelated objects are outside this leaf",
                  "audit_blockers": audited["SLUS_214.10:001a7510"]["smallest_gaps"],
                  "decision": "REFUSED_PARTIAL_PROJECTION"}
    if compiler_result:
        mark_dirty = next(f for f in compiler_result["functions"] if f["name"] == "mark_dirty" and f["source"] == str(frame_path))
        mark_record = next(f for f in compiler_result["functions"] if f["name"] == "mark_record" and f["source"] == str(frame_path))
        regression["actual_compiler_abi"] = {"mangled_name": mark_dirty["mangled_name"], "type": mark_dirty["type"], "parameters": mark_dirty["parameters"]}
        regression["actual_source_assignment_order"] = mark_record["source_assignment_order"]
        regression["source_native_return_contract_match"] = "Requires current source-bound Frame leaf verifier; a bool wrapper alone is insufficient"
        regression["exact_return_obligation"] = "Original DADDU v0,a0,zero at001A7560 returns selected Frame identity, including distinct selected/root"
        regression["source_first_list_write_pcs_in_order"] = ["001a7530:root.next:u32", "001a7538:root.previous:u32"]
        regression["native_source_first_list_assignments"] = [r for r in mark_record["source_assignment_order"] if r["members"] and r["members"][0] in {"dirty_previous", "dirty_next"}][:2]
        regression["exact_order_obligation"] = "Source logical effects require next before previous, old_head.previous before sentinel.next, then both byte flag stores including unchanged values. A current traced component receipt and source-bound normal archive execution are separate."
    if match:
        regression["body_sha256"] = hashlib.sha256(match[0].encode()).hexdigest()
        regression["body"] = match[0]
    ledger = ledger_preview(fork, out, evidence)
    selected = sorted(r["identity"] for r in decisions if r["selected"])
    need(not ledger["native_credit_additions"] or set(ledger["native_credit_additions"]) <= set(selected), "LEDGER_GENERATOR_UNGATED_ADDITION")
    path = out / "function_admission.jsonl"
    path.write_text("\n".join(canonical(r) for r in decisions) + "\n", encoding="utf-8")
    json_write(out / "mark_dirty_regression.json", regression)
    ranked = sorted([r for r in decisions if r["disposition"] != "EXCLUDED_OR_NONFUNCTION" and
                     (r.get("emitted_candidate") or r.get("existing_owner", "").startswith("verified-") or r.get("mechanical_facts", {}).get("actual_captures_mechanically_inspected"))],
                    key=lambda r: (-int(r["existing_owner"].startswith("verified-")),
                                   -r["mechanical_facts"]["actual_captures_mechanically_inspected"],
                                   -len(r["mechanical_facts"]["compiler_resolved_direct_production_call_edges"]),
                                   -sum(v == "PASS" for v in r["gates"].values()), r["identity"]))
    json_write(out / "ranked_actionable_candidates.json", {"scope": "Investigation priority only; no partial-score admission", "functions": ranked})
    receipt = {"schema": SCHEMA, "status": "ACCOUNTING_VERIFIED_ADMISSION_OPEN" if not selected else "BATCH_REVIEW_READY",
       "producer": evidence.pin(__file__), "inventory": evidence.pin(inventory_path),
       "storage_registry": evidence.pin(args.storage_registry), "storage_validation": validation,
       "lowering_receipt": evidence.pin(args.lowering_receipt) if args.lowering_receipt else None,
       "canonical_component_build":str(args.build_reference)if args.build_reference else None,
       "Tier3_component_membership":[row["module"]+":"+row["address"]for row in lowering.get("canonical_proof",{}).get("functions",[])]if lowering else [],
       "lowering_scope": lowering.get("scope") if lowering else "not supplied",
       "lowering_is_production_admission": False,
       "compiler_evidence": evidence.pin(out / "compiler_evidence.json") if compiler_result else None,
       "capture_evidence": evidence.pin(out / "capture_evidence.json") if capture_result else None,
       "owner_delivery": evidence.pin(args.owner_delivery) if args.owner_delivery else None,
       "automatic_owner_counts": owner_delivery.get("automatic_counts") if owner_delivery else None,
       "compiler_abi_functions": len(compiler_result["native_function_abis"]) if compiler_result else 0,
       "direct_production_call_edges": compiler_result["direct_production_call_edges"] if compiler_result else [],
       "capture_counts": capture_result["counts"] if capture_result else {},
       "native_effect_graph_component": evidence.pin(args.native_graph_receipt) if args.native_graph_receipt else None,
       "decisions": evidence.pin(path), "regression": evidence.pin(out / "mark_dirty_regression.json"),
       "catalogue_rows": len(decisions), "in_scope_callable": sum(r["disposition"] != "EXCLUDED_OR_NONFUNCTION" for r in decisions),
       "all_gate_selected_batch": selected, "all_gate_selected_count": len(selected),
       "selection": "Maximal complete set whose every independent gate passes; no partial-score ranking is admission",
       "blocker_counts": dict(sorted(Counter(b["code"] for r in decisions for b in r["blockers"]).items())),
       "existing_ledger_generator": ledger, "native_acceptance": "OPEN", "credit_delta": ledger["native_credit_delta"],
       "unsupported_authority": "Generic component observations do not supply missing per-function gates. The separate frame_leaf_gate executes the actual native owner slice and names its exact remaining prerequisites.",
       "inputs": dict(sorted(evidence.inputs.items()))}
    json_write(out / "ADMISSION_RECEIPT.json", receipt)
    print(canonical({"status": receipt["status"], "selected": len(selected), "credit_delta": receipt["credit_delta"], "ledger": ledger}))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="action", required=True)
    runp = sub.add_parser("run")
    runp.add_argument("--fork", required=True, type=Path)
    runp.add_argument("--inventory", required=True, type=Path)
    runp.add_argument("--storage-registry", required=True, type=Path)
    runp.add_argument("--storage-validator", type=Path)
    runp.add_argument("--build-reference", type=Path,help="Execute the real canonical strict Tier3 verifier; separate from Tier4 admission")
    runp.add_argument("--lowering-receipt", type=Path)
    runp.add_argument("--owner-delivery", type=Path)
    runp.add_argument("--native-graph-receipt", type=Path)
    runp.add_argument("--native-credit-audit", required=True, type=Path)
    runp.add_argument("--candidates", type=Path)
    runp.add_argument("--out", required=True, type=Path)
    sub.add_parser("test").add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    if args.action == "test":
        tests = load_module(Path(__file__).with_name("test_admission_gate.py"), "admission_gate_tests")
        return tests.run_tests(args.out)
    return run(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (Refusal, AssertionError, OSError, KeyError) as error:
        print("REFUSED: " + str(error), file=sys.stderr)
        raise SystemExit(2)
