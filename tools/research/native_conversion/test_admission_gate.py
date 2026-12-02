"""Independent event/capture/admission falsification controls, D-only artifacts."""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys


def module():
    path = Path(__file__).with_name("admission_gate.py")
    spec = importlib.util.spec_from_file_location("admission_test_subject", path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = result
    spec.loader.exec_module(result)
    return result


def observation():
    # An independently specified 32-bit aliased location is written twice,
    # ending at its original value. A final-state-only comparator would miss
    # omitted intermediate side effects; the event contract must reject them.
    side = {"endpoint": "ordinary_return", "graph_unmapped": [], "effects_unmapped": [], "exceptions_unmapped": [],
            "coverage": {"relevant_region_ids": ["owner.field"], "required_alias_ids": ["a0_equals_a1"]},
            "regions": [{"id": "owner.field", "size": 4, "before": "01000000", "after": "01000000"}],
            "alias_relations": [{"id": "a0_equals_a1", "left": "a0", "right": "a1", "same_native_object": True}],
            "reads": [{"region": "owner.field", "offset": 0, "width": 4, "bytes": "01000000", "sequence": 0, "source_pc": "00100000"}],
            "writes": [{"region": "owner.field", "offset": 0, "width": 4, "bytes": "02000000", "sequence": 1, "source_pc": "00100004"},
                       {"region": "owner.field", "offset": 0, "width": 4, "bytes": "01000000", "sequence": 2, "source_pc": "00100008"}],
            "return": {"kind": "typed_host_identity", "value": "selected_frame_7"},
            "context": {"preserved": ["session_identity", "thread_identity"], "error": None},
            "errors": [], "lifetime": [{"owner": "frame_7", "alive_before": True, "alive_after": True}],
            "callbacks": [], "arithmetic_contract": [{"operation": "add", "bits": 32, "overflow": "wrap"}],
            "width_contract": [{"read": 4, "write": 4, "extension": "sign32_to64"}]}
    return {"schema": "mkar.native-whole-observation/v1", "scope": "constructed", "source": side, "native": copy.deepcopy(side)}


def capture():
    # PS2CAP01's fixed serialized sections, derived from the real producer's
    # write_hash sequence. Sparse all-zero memory keeps this control simple.
    cpu = bytearray(1456)
    struct.pack_into("<I", cpu, 548, 0x1a7510)
    struct.pack_into("<I", cpu, 31 * 16, 0x100008)
    cpu[29 * 16:30 * 16] = bytes(range(16))
    exit_cpu = bytearray(cpu)
    struct.pack_into("<I", exit_cpu, 548, 0x100008)
    raw = bytearray(b"PS2CAP01" + struct.pack("<IIQIII", 0x1a7510, 265, 7, 1456, 32 << 20, 16 << 10))
    for state in (cpu, exit_cpu):
        raw.extend(state)
        raw.extend(bytes(32 << 20))
        raw.extend(bytes(16 << 10))
    raw.extend(struct.pack("<I", 0))
    raw.extend(hashlib.sha256(raw).digest())
    return raw


def reseal(raw):
    raw[-32:] = hashlib.sha256(raw[:-32]).digest()
    return raw


def run_tests(out):
    subject = module()
    out = out.resolve()
    subject.need(out.drive.lower() == "d:", "OUTPUT_NOT_D")
    out.mkdir(parents=True, exist_ok=False)
    results = []
    def reject(name, thunk, message):
        try:
            thunk()
        except (subject.Refusal, KeyError, FileNotFoundError) as error:
            subject.need(message in str(error), "WRONG_REJECTION", name + ":" + str(error))
            results.append({"name": name, "status": "REJECTED", "reason": str(error)})
        else:
            raise AssertionError("negative plant accepted:" + name)
    def mutation(name, change, reason):
        obs = observation()
        change(obs)
        reject(name, lambda: subject.compare_observation(obs), reason)
    positive = subject.compare_observation(observation())
    subject.need(positive["native_admission"] is False, "CONSTRUCTED_CONTROL_EARNED_CREDIT")
    mutation("omitted_restored_writes_same_final_state", lambda x: x["native"].update(writes=[]), "OBSERVATION_DIFFERENCE:writes")
    mutation("reversed_source_store_order", lambda x: x["native"]["writes"].reverse(), "OBSERVATION_WRITES_INCOMPLETE")
    mutation("wrong_write_width", lambda x: x["native"]["writes"][0].update(width=8), "OBSERVATION_ACCESS_WIDTH")
    mutation("bool_return_instead_of_frame_identity", lambda x: x["native"].update({"return": {"kind": "bool", "value": True}}), "OBSERVATION_DIFFERENCE:return")
    mutation("unbound_alias", lambda x: x["native"].update(alias_relations=[]), "OBSERVATION_UNBOUND_ALIAS")
    mutation("unmapped_external_dirty_tail", lambda x: x["native"].update(graph_unmapped=["dirty_tail_25"]), "OBSERVATION_UNMAPPED_GRAPH")
    mutation("omitted_region", lambda x: x["native"]["regions"].clear(), "OBSERVATION_EMPTY_REGIONS")
    mutation("duplicated_region", lambda x: x["native"]["regions"].append(copy.deepcopy(x["native"]["regions"][0])), "OBSERVATION_DUPLICATE_REGION")
    mutation("missing_context_contract", lambda x: x["native"].pop("context"), "OBSERVATION_MISSING_CONTRACT")
    mutation("different_context_preservation", lambda x: x["native"]["context"].update(preserved=[]), "OBSERVATION_DIFFERENCE:context")
    mutation("missing_width_extension_contract", lambda x: x["native"].pop("width_contract"), "OBSERVATION_MISSING_CONTRACT")
    mutation("floating_policy_or_width_drift", lambda x: x["native"]["width_contract"][0].update(extension="zero32_to64"), "OBSERVATION_DIFFERENCE:width_contract")
    mutation("lost_lifetime", lambda x: x["native"]["lifetime"][0].update(alive_after=False), "OBSERVATION_DIFFERENCE:lifetime")
    mutation("callback_reordering", lambda x: x["native"].update(callbacks=["unexpected_success"]), "OBSERVATION_DIFFERENCE:callbacks")
    mutation("missing_effects", lambda x: x["native"].update(effects_unmapped=["global_write"]), "OBSERVATION_UNMAPPED_EFFECT")
    mutation("suspended_observation", lambda x: x["source"].update(endpoint="suspended"), "OBSERVATION_SUSPENDED")
    mutation("forged_pass_text_is_not_schema", lambda x: x.update(status="PASS", schema="fake"), "OBSERVATION_SCHEMA")
    data = out / "object.bin"
    data.write_bytes(b"stale object")
    ev = subject.Evidence()
    reject("stale_object_digest", lambda: ev.ref({"path": str(data), "sha256": "0" * 64}), "STALE_EVIDENCE")
    fake_source = out / "test_only.cpp"
    fake_source.write_text("bool fn_001a7510(){return true;}\n")
    bundle = out / "test_only_bundle.json"
    bundle.write_text(json.dumps({"schema": "mkar.native-production-bundle/v1", "sources": [ev.pin(fake_source)], "passed": True, "ownership": "verified", "whole_function": True}))
    reject("test_only_implementation_forged_native_receipt", lambda: subject.audit_production_bundle(ev, out / "fake_fork", {"production_bundle": ev.pin(bundle)}), "TEST_ONLY_OR_NONCANONICAL_IMPLEMENTATION")
    fake_receipt = out / "forged_compile_receipt.json"
    fake_receipt.write_text(json.dumps({"schema": "mkar.native-field-view-validation/v1", "status": "PASS", "inputs": {}, "outputs": {}, "commands": [{"exit_code": 0}]}))
    reject("forged_compile_receipt_without_bound_sources", lambda: subject.check_receipt(ev, fake_receipt, "mkar.native-field-view-validation/v1"), "RECEIPT_MISSING_INPUTS")
    raw = capture()
    subject.parse_capture(raw)
    exit_start = 36 + 1456 + (32 << 20) + (16 << 10)
    corrupt = bytearray(raw)
    struct.pack_into("<I", corrupt, exit_start + 548, 0x1a7540)
    reject("SHA_valid_suspended_capture", lambda: subject.parse_capture(reseal(corrupt)), "CAPTURE_SUSPENDED_OR_TRANSFERRED")
    corrupt = bytearray(raw)
    corrupt[exit_start + 29 * 16 + 15] ^= 128
    reject("SHA_valid_SP_upper_lane_corruption", lambda: subject.parse_capture(reseal(corrupt)), "CAPTURE_SP_LANES_DIFFER")
    corrupt = bytearray(raw)
    corrupt[1000] ^= 1
    reject("unsealed_capture_corruption", lambda: subject.parse_capture(corrupt), "CAPTURE_SHA")
    corrupt = bytearray(raw)
    struct.pack_into("<I", corrupt, 24, 1460)
    reject("SHA_valid_wrong_serialized_ABI", lambda: subject.parse_capture(reseal(corrupt)), "CAPTURE_SERIALIZED_ABI")
    corrupt = bytearray(raw)
    struct.pack_into("<I", corrupt, len(corrupt) - 36, 1)
    reject("SHA_valid_omitted_store_table", lambda: subject.parse_capture(reseal(corrupt)), "CAPTURE_STORE_LENGTH")
    mechanical = subject.load_module(Path(__file__).with_name("mechanical_evidence.py"), "admission_memory_analysis_test")
    # Semantic nodes contain no forbidden identifier. The analyzer must still
    # expose a disguised indexed-memory shim and integer/pointer round trip.
    disguised = {"kind": "CompoundStmt", "inner": [
        {"kind": "ArraySubscriptExpr", "type": {"qualType": "unsigned char"}, "inner": [{"kind": "DeclRefExpr", "referencedDecl": {"name": "healthy_owner"}}]},
        {"kind": "CStyleCastExpr", "castKind": "IntegralToPointer", "type": {"qualType": "unsigned char *"}}]}
    codes = {x["code"] for x in mechanical.semantic_memory_obligations(disguised)}
    subject.need(codes == {"INDEXED_STORAGE_REQUIRES_TYPED_EXTENT_AND_ALIAS_PROOF", "POINTER_REPRESENTATION_CAST_REQUIRES_PROOF"}, "RENAMED_MEMORY_SHIM_NOT_DETECTED")
    results.append({"name": "renamed_indexed_memory_and_integer_pointer_shim", "status": "REJECTED", "reason": sorted(codes)})
    result = {"schema": "mkar.native-admission-negative-tests/v1", "status": "PASS", "positive_constructed_comparison": positive,
              "plants_rejected": len(results), "tests": results, "credit_delta": 0, "native_acceptance": "OPEN",
              "producer_sha256": subject.sha(Path(__file__).with_name("admission_gate.py")), "test_sha256": subject.sha(__file__)}
    subject.json_write(out / "TEST_RECEIPT.json", result)
    print(json.dumps({"status": "PASS", "plants_rejected": len(results), "credit_delta": 0}))
    return 0


if __name__ == "__main__":
    raise SystemExit(run_tests(Path(sys.argv[1])))
