"""Offline checks of canonical native admission membership and classification.

Reads the published Git baseline and canonical current tools. These tests never
execute a producer, native comparator, game, ledger writer or proof refresh.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
sys.dont_write_bytecode = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path)
    parser.add_argument("--fork", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    checkout = Path(__file__).resolve().parents[3]
    parent = (args.parent or (checkout.parents[2] if (checkout / "runtime/include/mka").is_dir() else checkout)).resolve()
    fork = (args.fork or parent / "external/forks/ps2-native-recomp").resolve()
    out = args.out.resolve()
    assert out.drive.lower() == "d:", "Native ledger test output must be on D:"
    out.mkdir(parents=True, exist_ok=False)
    sys.path[:0] = [str(parent / "tools/research"), str(fork / "tools/research")]
    producer_path = parent / "tools/research/generate_ledgers.py"
    spec = importlib.util.spec_from_file_location("canonical_native_ledger_test_subject", producer_path)
    module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    assert module.REPO.resolve() == parent, "Expected the actual canonical parent ledger generator"
    catalogue = fork / "research/ledger/functions.csv"
    with catalogue.open(encoding="utf-8-sig", newline="") as stream: rows = list(csv.DictReader(stream))
    classification = parent / "research/ledger/function_classification_inventory.json"
    published = json.loads(classification.read_text()); computed = module.recompute_function_classification(rows)
    fields = ("total_catalog", "in_scope_total", "credited_total", "catalog_3way_partition", "in_scope_3way_partition", "credited_breakdown", "role_by_status_matrix")
    assert all(computed[key] == published[key] for key in fields), "Current canonical classifier does not reproduce actual ledger rows"
    controls = [{"name": "actual_full_current_classifier_reproduced", "status": "PASS"}]
    prior_env = os.environ.get("MKAR_NATIVE_ADMISSION_CONFIG")
    prior_state = module._NATIVE_ADMISSION_STATE
    try:
        def reject(name, config, reason):
            path = out / (name + ".json"); path.write_text(json.dumps(config) + "\n")
            os.environ["MKAR_NATIVE_ADMISSION_CONFIG"] = str(path); module._NATIVE_ADMISSION_STATE = None
            try: module.verified_native_admission_state()
            except AssertionError as error:
                assert reason in str(error), (name, str(error))
                controls.append({"name": name, "status": "REJECTED", "reason": str(error)})
            else: raise AssertionError("Accepted negative native admission request: " + name)
        reject("forged_PASS_config", {"schema": "mkar.native-admission-ledger-request/v1", "status": "PASS"}, "unsupported fields")
        request = {"schema": "mkar.native-admission-ledger-request/v1", "sources": {}, "build": str(out), "compiler": {}, "trace_selector": {}, "normal_build_receipt": {}, "authenticated_capsule": {}, "work_root": str(out)}
        reject("omitted_verifier_sources", request, "closure incomplete")
        request["sources"] = {name: "0" * 64 for name in ("admission_gate.py", "mechanical_evidence.py", "frame_leaf_admission.py", "frame_leaf_gate.py", "authenticated_reference.py")}
        reject("stale_verifier_source_pin", request, "input/source changed")
        # Empty test-only provider state keeps these membership checks offline.
        # The positive admission provider is never replaced by a supplied flag.
        module._NATIVE_ADMISSION_STATE = {"members": {}, "integrated_receipts": {}, "config_ref": None}
        legacy = module.legacy_native_membership()
        assert module.expected_ported_membership() == legacy["ported"]
        controls.append({"name": "published_Git_legacy_membership_reproduced", "status": "PASS"})
        normalized = [dict(row) for row in rows]
        for row in normalized:
            if (row["module"], row["address"]) in module.AUTOMATED_NATIVE_KEYS: row["status"] = "open"
        module.validate_native_membership(normalized)
        planted = [dict(row) for row in normalized]
        target = next(row for row in planted if row["status"] == "open" and row.get("catalogue_kind") == "callable" and (row["module"], row["address"]) not in module.AUTOMATED_NATIVE_KEYS)
        target["status"] = "ported"
        try: module.validate_native_membership(planted)
        except AssertionError as error:
            assert "membership differs" in str(error)
            controls.append({"name": "arbitrary_new_ported_row_cannot_be_grandfathered", "status": "REJECTED", "reason": str(error)})
        else: raise AssertionError("Editable current CSV widened the published legacy membership")
        row = dict(next(row for row in rows if (row["module"], row["address"]) in module.AUTOMATED_NATIVE_KEYS))
        row["status"] = "ported"
        module.apply_verified_native_admissions([row], {})
        assert row["status"] == "open" and row["verification_level"] == "none"
        controls.append({"name": "machine_admission_never_becomes_grandfathered_legacy", "status": "REJECTED"})
    finally:
        module._NATIVE_ADMISSION_STATE = prior_state
        if prior_env is None: os.environ.pop("MKAR_NATIVE_ADMISSION_CONFIG", None)
        else: os.environ["MKAR_NATIVE_ADMISSION_CONFIG"] = prior_env
    pins = {str(path.resolve()): hashlib.sha256(path.read_bytes()).hexdigest() for path in (Path(__file__), producer_path, catalogue, classification, parent / "research/ledger/native_module_classification.json")}
    result = {"schema": "mkar.native-admission-ledger-tests/v1", "status": "PASS", "controls": controls,
              "published_legacy_baseline": {"commit": "8b49006a97a816c06b02ca82e84d44a79005d6d1", "path": "research/ledger/functions.csv", "sha256": "65d9304d70bbaa767e74e2f3e024714e69a8a7b6f600bdbf200ca45c469bf116"},
              "inputs": pins, "native_credit_delta": 0,
              "scope": "Actual canonical classifier and immutable legacy set plus negative config/membership checks; no positive native-credit fixture or runtime execution"}
    (out / "TESTS.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"status": "PASS", "controls": len(controls)}))
    return 0


if __name__ == "__main__": raise SystemExit(main())
