"""Recover pinned storage/use contracts without guessing native owners.

This offline producer never changes ledgers or production memory. Structural
mapping, per-use role evidence and complete native admission remain separate.
Unknown CFGs, aliases, callees and lifetimes keep native completion refused.
"""
from __future__ import annotations

import argparse
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

if __package__:
    from . import native_storage_contracts as contracts
    from . import infer_storage_roles as roles
    from . import affine_storage_roles as affine
    from . import import_existing_storage_evidence as historical
    from . import test_native_storage_contracts as storage_tests
    from . import test_infer_storage_roles as role_tests
    from . import test_affine_storage_roles as affine_tests
    from . import test_native_readonly as readonly_tests
else:
    import native_storage_contracts as contracts
    import infer_storage_roles as roles
    import affine_storage_roles as affine
    import import_existing_storage_evidence as historical
    import test_native_storage_contracts as storage_tests
    import test_infer_storage_roles as role_tests
    import test_affine_storage_roles as affine_tests
    import test_native_readonly as readonly_tests


def require_reserve(out: Path) -> None:
    contracts.require(out.drive.lower() == "d:", "output_not_on_D_drive")
    contracts.require(shutil.disk_usage(out.anchor).free >= 12 * 1024**3,
                      "disk_reserve_below_12_GiB")


def authenticate_census(census: Path, receipt: Path, fork: Path) -> dict:
    data = json.loads(receipt.read_text(encoding="utf-8"))
    contracts.require(data.get("status") == "OBSERVATIONS_COMPLETE",
                      "typed_census_not_complete")
    for path, expected in data["inputs"].items():
        contracts.require(contracts.pin(path)["sha256"] == expected,
                          "stale_census_input:" + path)
    digest = contracts.pin(census)["sha256"]

    def has_digest(value):
        if isinstance(value, dict):
            return any(has_digest(v) for v in value.values())
        if isinstance(value, list):
            return any(has_digest(v) for v in value)
        return value == digest

    contracts.require(has_digest(data["outputs"]), "census_output_not_pinned")
    current_main = contracts.pin(fork / "recomp/native_typed_v2_main.cpp")
    contracts.require(data["inputs"].get(current_main["path"]) == current_main["sha256"],
                      "census_not_current_generator")
    return {"census": contracts.pin(census), "receipt": contracts.pin(receipt)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", required=True, type=Path)
    parser.add_argument("--census", required=True, type=Path)
    parser.add_argument("--census-receipt", required=True, type=Path)
    parser.add_argument("--existing-proof", type=Path)
    parser.add_argument("--existing-receipt", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-native-complete", action="store_true",
                        help="Require complete storage-owner evidence; never whole-game acceptance")
    args = parser.parse_args()
    out = args.out.resolve()
    require_reserve(out)
    out.mkdir(parents=True, exist_ok=False)
    temp = out / "temp"
    temp.mkdir()
    os.environ.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp),
                      PYTHONDONTWRITEBYTECODE="1")
    parent = args.parent.resolve()
    fork = parent / "external/forks/ps2-native-recomp"
    here = Path(__file__).resolve().parent
    # Pin the actual storage producer/import closure. Unrelated conversion
    # tools do not participate in this measurement or invalidate its results.
    storage_sources = [Path(__file__), here / "__init__.py", here / "export_storage_cfg.py",
                       here / "audit_native_readonly.py"]
    storage_sources += [Path(module.__file__) for module in
                        (contracts, roles, affine, historical, storage_tests,
                         role_tests, affine_tests, readonly_tests)]
    source_pins = [contracts.pin(p) for p in sorted(set(storage_sources))]
    scalar_auditor = fork / "tools/research/audit_native_scalar_identity.py"
    source_pins.append(contracts.pin(scalar_auditor))
    result = {"schema": "mkar.native-storage-driver/v1", "status": "RUNNING",
              "inputs": source_pins, "commands": [], "native_credit_added": 0,
              "native_admission": "OPEN"}

    def publish():
        contracts.write_json(out / "STORAGE_RECEIPT.json", result)

    def run(name, command):
        require_reserve(out)
        proc = subprocess.run([str(x) for x in command], cwd=out,
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace")
        log = out / (name + ".log")
        log.write_text(proc.stdout + proc.stderr, encoding="utf-8", newline="\n")
        result["commands"].append({"name": name, "argv": [str(x) for x in command],
                                   "exit_code": proc.returncode,
                                   "log": contracts.pin(log)})
        publish()
        contracts.require(proc.returncode == 0, name + "_refused")

    publish()
    try:
        result["census_identity"] = authenticate_census(
            args.census.resolve(), args.census_receipt.resolve(), fork)
        audit = out / "bounded_scalar_audit.json"
        run("bounded_scalar_identity", [sys.executable, scalar_auditor,
                                        "--parent", parent, "--out", audit])
        registry = contracts.build_registry(parent, audit)
        contracts.write_json(out / "native_storage_registry.json", registry)
        corpus = contracts.corpus_report(registry)
        contracts.write_json(out / "native_storage_corpus_report.json", corpus)
        contracts.require(corpus["registry_validation"]["valid"], "registry_structure_invalid")
        run("source_CFG", [sys.executable, here / "export_storage_cfg.py",
                           "--parent", parent, "--out", out / "cfg"])
        cfg = out / "cfg/storage_cfg.jsonl"
        inference = roles.infer(registry, cfg, args.census, out)
        prior = {"schema": "mkar.native-storage-established-evidence/v1", "records": [],
                 "status": "NO_HISTORICAL_PROOF_SUPPLIED", "native_credit_added": 0}
        contracts.require(bool(args.existing_proof) == bool(args.existing_receipt),
                          "historical_proof_and_receipt_must_be_paired")
        if args.existing_proof:
            prior = historical.import_evidence(parent, registry, args.census,
                                               args.existing_proof, args.existing_receipt)
        prior_path = out / "established_storage_evidence.json"
        contracts.write_json(prior_path, prior)
        require_reserve(out)
        affine_result = affine.build_and_analyze(
            registry, cfg, args.census,
            contracts.elf_segments((parent / "research/inputs/SLUS_214.10").read_bytes()),
            prior_path, out)
        result.update(status="MEASURED_SCOPE_PASS_NATIVE_COMPLETION_OPEN",
                      registry_counts=corpus["counts"], use_counts=inference["counts"],
                      affine_counts=affine_result["counts"])
        if args.self_test:
            # Tests mutate disposable copies only, never this checkout.
            storage_tests.HERE = temp
            storage_tests.PARENT = parent
            storage_tests.FORK = fork

            class CurrentStorageContracts(storage_tests.StorageContracts):
                @classmethod
                def setUpClass(cls):
                    cls.registry = registry

            suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls)
                                       for cls in (CurrentStorageContracts, role_tests.RoleInference,
                                                   affine_tests.AffineRoleTests, readonly_tests.ReadonlyTests))
            stream = io.StringIO()
            tests = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
            log = out / "tests.log"
            log.write_text(stream.getvalue(), encoding="utf-8", newline="\n")
            result["tests"] = {"tests_run": tests.testsRun, "passed": tests.wasSuccessful(),
                               "failures": len(tests.failures), "errors": len(tests.errors),
                               "log": contracts.pin(log)}
            contracts.require(tests.wasSuccessful(), "storage_negative_controls_failed")
        for pin in source_pins:
            contracts.require(contracts.pin(pin["path"])["sha256"] == pin["sha256"],
                              "producer_changed_during_run")
        result["outputs"] = [contracts.pin(p) for p in sorted(out.glob("*.json"))
                             if p.name != "STORAGE_RECEIPT.json"]
        publish()
        print(json.dumps({k: result[k] for k in ("status", "registry_counts", "affine_counts")}))
        unclosed = [owner["id"] for owner in registry["owners"]
                    if not owner["role"].get("source_wide_proved")
                    or not owner["access_closure"].get("proved")]
        result["storage_owner_closure"] = {
            "unclosed_owner_ids": unclosed,
            "refused_source_CFGs": affine_result["counts"]["cfg_refused"],
            "unclosed_call_aliases": affine_result["counts"]["concrete_call_alias_obligations_open"],
            "complete": not unclosed and affine_result["counts"]["cfg_refused"] == 0
                        and affine_result["counts"]["concrete_call_alias_obligations_open"] == 0,
            "scope": "Storage/alias evidence only, never whole-game or Tier4 admission"}
        publish()
        if args.require_native_complete and not result["storage_owner_closure"]["complete"]:
            result["completion_refusal"] = "NATIVE_COMPLETION_OPEN: storage ownership, alias and lifetime proofs incomplete"
            publish()
            print(result["completion_refusal"], file=sys.stderr)
            return 2
        return 0
    except (OSError, ValueError, KeyError, AssertionError) as exc:
        result.update(status="REFUSED", error=str(exc))
        publish()
        print("REFUSED:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
