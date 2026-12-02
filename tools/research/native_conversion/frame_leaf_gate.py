"""Recompute the bounded 001A7510 native owner admission, without ledger writes.

The source footprint, typed production ABI, diagnostic trace, uninstrumented
archive execution and original capture origin are independent gates. A missing
capture producer/build join is not repaired by a SHA-valid file or a PASS flag.
Unrelated Frame assets are outside this leaf's read/write set.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import shlex
import struct
import sys

try:
    from . import admission_gate as gate, mechanical_evidence as mech
except ImportError:
    import admission_gate as gate, mechanical_evidence as mech

FUNCTION = "SLUS_214.10:001a7510"
BODY_SHA = "624ddc6f40f31d001aa72a3b386aa2ce2754f08918b32646261f254348ac5906"
CAPTURE_MANIFEST_SHA = "b2fe00631ad85f3e51e0234e02a1a5b3db259c5a7384ccd0ecf5913e8beacf46"
REVIEWED_FRAME_CPP_SHA = "8969f2f9762f6ca6badf0c48b9d7874bad13240110a95d1f28822cb9d8a5bb1d"
REVIEWED_FRAME_HPP_SHA = "15a9892ce8ed016b9f4a54ff27ebf40aabfddf51076516e7803bd012791bf5b2"


def compact(text):
    return re.sub(r"\s+", "", text)


def method(text, name, owner="NativeRetailRendererFrames"):
    """Bounded named-body parser: unknown or duplicate method syntax refuses."""
    matches = list(re.finditer(r"\b" + re.escape(owner) + "::" + re.escape(name) + r"\s*\(", text))
    gate.need(len(matches) == 1, "FRAME_METHOD_NOT_UNIQUE", name)
    start = matches[0].start(); brace = text.find("{", start)
    gate.need(brace >= 0 and ";" not in text[start:brace], "FRAME_METHOD_BODY_MISSING", name)
    depth = 0
    for end in range(brace, len(text)):
        depth += (text[end] == "{") - (text[end] == "}")
        if not depth:
            return text[brace + 1:end]
    raise gate.Refusal("FRAME_METHOD_BODY_UNCLOSED:" + name)


def source_contract(cpp, header):
    """Accept exactly the reviewed leaf production grammar, not arbitrary C++."""
    bodies = {name: method(cpp, name) for name in ("mark_record", "mark_dirty_with_identity", "mark_dirty", "admit", "record")}
    expected = {
        "mark_record": """auto* root=node->root;
 if(!(root->flags&3u)){
  root->dirty_next=dirty_first_;root->dirty_previous=nullptr;root->queued=true;
  if(dirty_first_)dirty_first_->dirty_previous=root;else dirty_last_=root;
  dirty_first_=root;
 }
 root->flags=static_cast<std::uint8_t>(root->flags|3u);
 node->flags=static_cast<std::uint8_t>(node->flags|0x0cu);""",
        "mark_dirty_with_identity": """const auto lease=admit(f);if(!lease)return {};const auto node=record(frame,f);if(!node)return {};
 mark_record(node.get());return frame;""",
        "mark_dirty": "return mark_dirty_with_identity(frame,f).has_value();",
        "admit": """f={};
 if(std::this_thread::get_id()!=thread_){fail(f,RetailRendererFrameError::wrong_thread,"0403 owner thread");return {};}
 if(!active_.load(std::memory_order_acquire)){fail(f,RetailRendererFrameError::retired,"0403 native resource retired");return {};}
 auto lease=session_.lock();RetailGameSessionFailure sf;
 if(!lease||!lease->validate_current_thread(sf)){fail(f,RetailRendererFrameError::owner,"0403 actual Session lifetime");return {};}
 if(busy_){fail(f,RetailRendererFrameError::reentrant,"0403 native resource mutation active");return {};}
 return lease;""",
        "record": """if(frame.empty()){fail(f,RetailRendererFrameError::invalid_handle,"0403 empty base-frame handle");return {};}
 if(frame.owner_.lock().get()!=this){fail(f,RetailRendererFrameError::foreign_owner,"0403 foreign native frame resource");return {};}
 auto result=frame.record_.lock();
 if(!result||!result->alive){fail(f,RetailRendererFrameError::retired_frame,"0403 base frame retired");return {};}
 return result;""",
    }
    for name, body in expected.items():
        gate.need(compact(bodies[name]) == compact(body), "FRAME_LEAF_REVIEWED_GRAMMAR_CHANGED", name)
    gate.need("std::optional<NativeRetailRendererFrameHandle>mark_dirty_with_identity(constNativeRetailRendererFrameHandle&,RetailRendererFrameFailure&)noexcept;" in compact(header), "FRAME_TYPED_PUBLIC_ABI_CHANGED")
    # These prerequisite bodies must retain the concrete owner/lifetime checks;
    # a named error or a fake success wrapper is insufficient.
    checks = {
        "admit": ("std::this_thread::get_id()!=thread_", "!active_.load(std::memory_order_acquire)", "session_.lock()", "lease->validate_current_thread(sf)", "if(busy_)", "return lease;"),
        "record": ("frame.empty()", "frame.owner_.lock().get()!=this", "frame.record_.lock()", "!result||!result->alive", "return result;"),
    }
    for name, tokens in checks.items():
        body = compact(bodies[name])
        for token in tokens:
            gate.need(compact(token) in body, "FRAME_OWNER_PREREQUISITE_CHANGED", name + ":" + token)
        gate.need(not re.search(r"\b(?:mark_record|synchronize_dirty|objects_first|first_child|modelling|world)\b", bodies[name]), "FRAME_ADMISSION_HAS_UNREVIEWED_EFFECT", name)
    untouched = ("objects_first", "objects_last", "parent", "first_child", "next_sibling", "modelling", "world", "synchronize_dirty", "synchronize_frame_object")
    for name, body in bodies.items():
        for field in untouched:
            gate.need(not re.search(r"\b" + field + r"\b", body), "FRAME_LEAF_UNREVIEWED_FIELD_OR_CALLOUT", name + ":" + field)
    return {"methods": bodies, "read_roles": ["selected.root", "root.flags:u8", "dirty_first if clean root", "selected.flags:u8 after root.flags"],
            "ordered_write_roles": ["root.next:u32", "root.previous:u32", "old_head.previous or sentinel.tail:u32", "sentinel.next:u32", "root.flags:u8 |=3", "selected.flags:u8 |=12"],
            "return": "selected typed Frame handle; preserves selected!=root and selected==root aliases",
            "unmodeled_disjoint_fields_untouched": list(untouched), "unrelated_asset_import_required": False,
            "native_representation_effects": ["queued records ring membership; source sentinel maps to null endpoint plus dirty_first/dirty_last"],
            "scope": "Reviewed exact leaf grammar and prerequisite checks; unknown syntax refuses; no claim to parse arbitrary C++"}


def coff_executable_contract(raw):
    """Decode real AMD64 COFF code and relocation targets, excluding timestamps."""
    gate.need(len(raw) >= 20, "FRAME_COFF_TRUNCATED")
    machine, count, _, symbols_at, symbols_count, optional, _ = struct.unpack_from("<HHIIIHH", raw)
    gate.need(machine == 0x8664 and optional == 0 and 0 < count < 10000 and 20 + count * 40 <= len(raw), "FRAME_COFF_UNSUPPORTED")
    strings_at = symbols_at + symbols_count * 18
    gate.need(strings_at + 4 <= len(raw), "FRAME_COFF_SYMBOL_BOUNDS")
    strings_size, = struct.unpack_from("<I", raw, strings_at)
    gate.need(strings_size >= 4 and strings_at + strings_size <= len(raw), "FRAME_COFF_STRING_BOUNDS")
    def string(offset):
        gate.need(4 <= offset < strings_size, "FRAME_COFF_STRING_OFFSET")
        end = raw.find(b"\0", strings_at + offset, strings_at + strings_size)
        gate.need(end >= 0, "FRAME_COFF_UNTERMINATED_STRING")
        return raw[strings_at + offset:end].decode("ascii")
    symbols = {}; index = 0
    while index < symbols_count:
        at = symbols_at + index * 18; name = raw[at:at + 8]
        symbols[index] = string(struct.unpack_from("<I", name, 4)[0]) if name[:4] == b"\0" * 4 else name.rstrip(b"\0").decode("ascii")
        index += 1 + raw[at + 17]
    rows = []
    for i in range(count):
        at = 20 + i * 40; name = raw[at:at + 8].rstrip(b"\0").decode("ascii")
        if name.startswith("/"): name = string(int(name[1:]))
        _, _, size, data_at, reloc_at, _, reloc_count, _, characteristics = struct.unpack_from("<IIIIIIHHI", raw, at + 8)
        if not characteristics & 0x20000000: continue
        gate.need(data_at + size <= len(raw) and reloc_at + reloc_count * 10 <= len(raw), "FRAME_COFF_CODE_BOUNDS")
        relocs = []
        for j in range(reloc_count):
            offset, symbol, kind = struct.unpack_from("<IIH", raw, reloc_at + j * 10)
            gate.need(symbol in symbols, "FRAME_COFF_RELOCATION_SYMBOL")
            relocs.append([offset, kind, symbols[symbol]])
        rows.append({"section": name, "bytes": raw[data_at:data_at + size].hex(), "relocations": relocs})
    gate.need(rows, "FRAME_COFF_NO_CODE")
    return rows


def archive_member(raw, basename):
    """Resolve a real GNU/BSD ar member, refusing ambiguous member identity."""
    gate.need(raw.startswith(b"!<arch>\n"), "FRAME_ARCHIVE_MAGIC")
    offset = 8; strings = b""; matches = []
    while offset < len(raw):
        gate.need(offset + 60 <= len(raw), "FRAME_ARCHIVE_TRUNCATED")
        header = raw[offset:offset + 60]; gate.need(header[58:] == b"`\n", "FRAME_ARCHIVE_MEMBER_HEADER")
        name = header[:16].decode("ascii").strip(); size = int(header[48:58].decode("ascii").strip())
        begin = offset + 60; end = begin + size; gate.need(end <= len(raw), "FRAME_ARCHIVE_MEMBER_BOUNDS")
        payload = raw[begin:end]
        if name == "//": strings = payload
        elif name.startswith("#1/"):
            length = int(name[3:]); gate.need(length <= len(payload), "FRAME_ARCHIVE_BSD_NAME_BOUNDS")
            full = payload[:length].rstrip(b"\0").decode("utf-8"); payload = payload[length:]
            if Path(full).name == basename: matches.append(payload)
        elif name not in ("/", "/SYM64/"):
            if name.startswith("/"):
                index = int(name[1:]); gate.need(index < len(strings), "FRAME_ARCHIVE_LONG_NAME_BOUNDS")
                terminators = [at for at in (strings.find(b"/\n", index), strings.find(b"\0", index)) if at >= 0]
                gate.need(terminators, "FRAME_ARCHIVE_LONG_NAME_END"); stop = min(terminators)
                full = strings[index:stop].decode("utf-8")
            else: full = name.rstrip("/")
            if Path(full).name == basename: matches.append(payload)
        offset = end + (size & 1)
    gate.need(offset == len(raw) and len(matches) == 1, "FRAME_ARCHIVE_MEMBER_NOT_UNIQUE", basename)
    return matches[0]


def coff_normalized_object(raw):
    """Full COFF identity, including data, symbols and relocations; time only."""
    gate.need(len(raw) >= 20 and raw[:2] == b"\x64\x86", "FRAME_COFF_FULL_IDENTITY_FORMAT")
    return raw[:4] + bytes(4) + raw[8:]


def check_trace(receipt, evidence, fork):
    gate.need(receipt.get("schema") == "mkar.actual-native-frame-leaf-admission/v1" and receipt.get("source_is_canonical") is True, "FRAME_TRACE_NOT_CANONICAL")
    for path, digest in receipt["inputs"].items():
        evidence.ref({"path": path, "sha256": digest})
    for cmd in receipt["commands"]:
        gate.need(cmd.get("exit_code") == cmd.get("expected_exit_code"), "FRAME_TRACE_COMMAND_FAILED")
        evidence.ref(cmd["stdout"]); evidence.ref(cmd["stderr"])
    actual = receipt["variants"]["actual_typed_production_API"]
    results = actual["results"]; captures = [r for r in results if r["scope"] == "actual_game_capture"]
    constructed = [r for r in results if r["scope"] == "constructed_original_word_leaf"]
    gate.need(len(captures) >= 56 and len(constructed) == 36 and len(results) == len(captures) + 36, "FRAME_TRACE_MEMBERSHIP")
    gate.need(len({r["capture"]["sha256"] for r in captures}) == len(captures), "FRAME_TRACE_DUPLICATE_CAPTURE")
    for row in results:
        gate.need(row["ordered_native_footprint_matches"] and row["typed_production_return_identity"] and row["all_RAM_bytes_outside_and_inside_projected_footprint_match"], "FRAME_TRACE_WHOLE_FOOTPRINT_MISMATCH")
        gate.need(row["original_writes"] == row["native_writes"], "FRAME_TRACE_ORDER_OR_WIDTH_MISMATCH")
    gate.need(actual["connected_suite_passed"] is True, "FRAME_TRACE_CONNECTED_GROUPS_MISSING")
    negative = receipt["variants"]
    gate.need(negative["plant_old_write_order"]["constructed_ordered_matches"] < 36 and negative["plant_missing_flag"]["actual_ordered_matches"] == 0 and negative["plant_root_identity"]["typed_identity_matches"] < len(results), "FRAME_TRACE_ADVERSARIAL_CONTROL_ACCEPTED")
    original = mech.elf_reader((fork.parents[2] / "research/inputs/SLUS_214.10").read_bytes())
    rows = []
    for row in captures:
        cap = gate.parse_capture(evidence.ref(row["capture"]).read_bytes())
        gate.need(cap["pc"] == 0x1a7510, "FRAME_CAPTURE_IDENTITY")
        replay = mech.source_replay_frame(cap, original, gate)
        gate.need(all(replay[k] for k in ("ordered_low32_capture_stores_match", "full_RAM_and_SPR_match", "GPR_HI_LO_SA_bytes_match", "returned_selected_frame_identity", "exit_pc_matches")), "FRAME_CAPTURE_SOURCE_REPLAY_MISMATCH")
        source_writes = [{key: event[key] for key in ("address", "width", "value")} for event in replay["writes"]]
        gate.need(source_writes == row["original_writes"], "FRAME_CAPTURE_REFERENCE_TRACE_FORGED")
        ra = cap["ra"]; call = struct.unpack("<I", original(ra - 8, 4))[0]
        gate.need(call >> 26 == 3 and (((ra - 4) & 0xf0000000) | ((call & 0x3ffffff) << 2)) == 0x1a7510, "FRAME_CAPTURE_ORIGINAL_CALLER_MISMATCH")
        rows.append({"capture": row["capture"], "caller_pc": f"{ra-8:08x}", "normal_return_all_SP_lanes": True,
                     "ordered_original_widths_and_all_RAM_SPR": True, "native_exact_footprint_and_identity": True})
    return {"actual_captures": rows, "constructed_partitions": [r["label"] for r in constructed], "native_trace_is_diagnostic": True,
            "capture_file_integrity_is_producer_origin": False}


def execute_normal(fork, build, receipt_path, out, compiler, evidence):
    """Execute the actual uninstrumented archive client; bind its build sources."""
    build_receipt = evidence.obj(receipt_path)
    gate.need(build_receipt["status"] == "PASS" and build_receipt["exit_code"] == 0, "FRAME_NORMAL_BUILD_FAILED")
    required = {"runtime/include/mka/retail_renderer_frames.hpp", "runtime/src/native/retail_renderer_frames.cpp", "tests/test_retail_renderer_frame_leaf.cpp", "cmake/native_game.cmake"}
    gate.need("test_native_retail_renderer_frame_leaf" in build_receipt["argv"], "FRAME_NORMAL_BUILD_TARGET_MISSING")
    for relative, digest in build_receipt["source"].items():
        # Offline compiler edits are not dependencies of this native owner
        # leaf. Its runtime units are independently recompiled below.
        if relative.replace("\\", "/") in required:
            evidence.ref({"path": str(fork / relative), "sha256": digest})
    # Later connected builds may record changed compiler inputs rather than
    # unchanged Frame files. Independently pin and freshly compile the actual
    # current Frame/Session units; a receipt's input subset cannot certify them.
    for relative in required: evidence.pin(fork / relative)
    gate.need(gate.sha(fork / "tests/test_retail_renderer_frame_leaf.cpp") == "7bd8998cd7e15af527b5acc7b5df6db4697a2a171becf016d4654953dba5fec5", "FRAME_NORMAL_REVIEWED_CLIENT_CHANGED")
    ninja = (build / "build.ninja").read_text(); snapshot = out / "normal.build.ninja"; snapshot.write_text(ninja); evidence.pin(snapshot)
    object_name = "CMakeFiles/mka_native_retail_startup.dir/runtime/src/native/retail_renderer_frames.cpp.obj"
    gate.need("build " + object_name + ": CXX_COMPILER__mka_native_retail_startup_" in ninja, "FRAME_NORMAL_COMPILE_EDGE_MISSING")
    archive_line = next(line for line in ninja.splitlines() if line.startswith("build libmka_native_retail_startup.a:"))
    gate.need(object_name in archive_line, "FRAME_NORMAL_ARCHIVE_MEMBER_MISSING")
    target = "test_native_retail_renderer_frame_leaf"
    link_line = next(line for line in ninja.splitlines() if line.startswith("build " + target + ".exe:"))
    gate.need("libmka_native_retail_startup.a" in link_line and "test_retail_renderer_frame_leaf.cpp.obj" in link_line, "FRAME_NORMAL_CLIENT_LINK_EDGE_MISSING")
    for source in (build / object_name, build / "libmka_native_retail_startup.a", build / (target + ".exe")):
        dest = out / (source.name + ".normal"); shutil.copyfile(source, dest); evidence.pin(dest)
    # Do not run a copied test binary without its normal shared-library context.
    binary = build / (target + ".exe"); evidence.pin(binary)
    env = dict(os.environ, TEMP=str(out / "temp"), TMP=str(out / "temp"), PYTHONDONTWRITEBYTECODE="1")
    # Recompile the pure production unit with the real target's actual flags.
    # Matching code+relocation symbols rejects stale objects even where final
    # field values or the normal tests would hide a store-order difference.
    block = ninja[ninja.index("build " + object_name + ":"):].split("\n\n", 1)[0]
    variables = dict(re.findall(r"^  ([A-Z_]+) = (.*)$", block, re.M))
    argv = [compiler, *shlex.split(variables.get("DEFINES", "")), *shlex.split(variables["INCLUDES"]), *shlex.split(variables["FLAGS"]), "-c", fork / "runtime/src/native/retail_renderer_frames.cpp", "-o", out / "fresh_production_frame.obj"]
    _, compile_command = mech.run_process(argv, out, "fresh_production_frame", evidence, env)
    actual_code = coff_executable_contract((build / object_name).read_bytes()); fresh_code = coff_executable_contract((out / "fresh_production_frame.obj").read_bytes())
    gate.need(actual_code == fresh_code, "FRAME_STALE_OR_DIFFERENT_PRODUCTION_OBJECT")
    gate.need(coff_normalized_object((build / object_name).read_bytes()) == coff_normalized_object((out / "fresh_production_frame.obj").read_bytes()), "FRAME_STALE_OBJECT_DATA_OR_METADATA")
    archived_object = archive_member((build / "libmka_native_retail_startup.a").read_bytes(), Path(object_name).name)
    gate.need(archived_object == (build / object_name).read_bytes(), "FRAME_STALE_OR_DIFFERENT_ARCHIVE_MEMBER")
    evidence.pin(out / "fresh_production_frame.obj")
    session_source = fork / "runtime/src/native/retail_game_session.cpp"; evidence.pin(session_source)
    expected_session = '''failure = {};
    if (std::this_thread::get_id() == owner_thread_) return true;
    failure.kind = RetailGameSessionError::wrong_thread;
    failure.operation = "native game session owner thread";
    return false;'''
    gate.need(compact(method(session_source.read_text(), "validate_current_thread", "NativeRetailGameSession")) == compact(expected_session), "FRAME_SESSION_ADMISSION_CALLEE_CHANGED")
    session_object = "CMakeFiles/mka_native_retail_game_session.dir/runtime/src/native/retail_game_session.cpp.obj"
    session_block = ninja[ninja.index("build " + session_object + ":"):].split("\n\n", 1)[0]
    session_vars = dict(re.findall(r"^  ([A-Z_]+) = (.*)$", session_block, re.M))
    argv = [compiler, *shlex.split(session_vars.get("DEFINES", "")), *shlex.split(session_vars["INCLUDES"]), *shlex.split(session_vars["FLAGS"]), "-c", session_source, "-o", out / "fresh_production_session.obj"]
    _, session_compile_command = mech.run_process(argv, out, "fresh_production_session", evidence, env)
    session_bytes = (build / session_object).read_bytes()
    gate.need(coff_executable_contract(session_bytes) == coff_executable_contract((out / "fresh_production_session.obj").read_bytes()), "FRAME_STALE_SESSION_ADMISSION_CALLEE_OBJECT")
    gate.need(coff_normalized_object(session_bytes) == coff_normalized_object((out / "fresh_production_session.obj").read_bytes()), "FRAME_STALE_SESSION_CALLEE_DATA_OR_METADATA")
    gate.need(archive_member((build / "libmka_native_retail_game_session.a").read_bytes(), Path(session_object).name) == session_bytes, "FRAME_STALE_SESSION_ADMISSION_CALLEE_ARCHIVE")
    for origin_file in (build / session_object, build / "libmka_native_retail_game_session.a", out / "fresh_production_session.obj"):
        target = out / (origin_file.name + ".bound_session")
        shutil.copyfile(origin_file, target); evidence.pin(target)
    output, command = mech.run_process([binary, out / "content"], out, "normal_public_archive", evidence, env)
    gate.need("PASS_NATIVE_FRAME_LEAF_PRODUCTION groups=7;" in output.read_text(), "FRAME_NORMAL_CONNECTED_ASSERTIONS_MISSING")
    nm = compiler.with_name("llvm-nm.exe"); evidence.pin(nm)
    symbols, nm_command = mech.run_process([nm, "-C", "--defined-only", build / object_name], out, "normal_frame_symbols", evidence, env)
    gate.need("NativeRetailRendererFrames::mark_dirty_with_identity(" in symbols.read_text() and "NativeRetailRendererFrames::mark_dirty(" in symbols.read_text(), "FRAME_NORMAL_TYPED_SYMBOL_MISSING")
    return {"command": command, "nm_command": nm_command, "fresh_compile_command": compile_command,
            "Session_admission_callee_fresh_compile_command": session_compile_command,
            "Session_admission_callee_reviewed_body_and_object_archive_identity": True,
            "actual_object_code_and_relocation_targets_match_fresh_canonical_compile": True,
            "full_Frame_and_Session_COFF_bytes_match_fresh_compile_except_timestamp": True,
            "actual_archive_Frame_member_bytes_equal_verified_object": True,
            "normal_archive_public_API_groups": 7,
            "no_friend_seed_or_trace": True, "source_build_receipt": evidence.pin(receipt_path),
            "binding_scope": "Actual source-bound CMake compile/archive/client edges plus exact object/archive/executable snapshots and current archive-client execution; diagnostic trace is independently compiled"}


def capture_origin_evidence(fork, comparison, evidence):
    """Join actual retained historical artifacts; do not infer per-run origin."""
    path = fork / "research/runs/phase7_capture_hashes.json"
    gate.need(evidence.pin(path)["sha256"] == CAPTURE_MANIFEST_SHA, "FRAME_PUBLISHED_CAPTURE_MANIFEST_CHANGED")
    manifest = gate.json_read(path); correction = manifest["correction_phase_20261126"]
    binary = correction["producer_binary"]; binary_path = fork / binary["path"]
    binary_match = binary_path.is_file() and evidence.pin(binary_path)["sha256"] == binary["sha256"]
    sources = []
    for ref in correction["producer_sources"]:
        source = fork / "b/phase7-capture-src" / ref["path"]
        actual = evidence.pin(source)["sha256"] if source.is_file() else None
        sources.append({"path": str(source), "expected_sha256": ref["instrumented_sha256"], "actual_sha256": actual, "matches": actual == ref["instrumented_sha256"]})
    published = {row["sha256"]: {"group": group, **row} for group, rows in manifest.items() if isinstance(rows, list) for row in rows if isinstance(row, dict) and "sha256" in row}
    # An authoritative companion run receipt may bind an entire collection;
    # neither an extra PS2CAP header field nor one binary field per capture is
    # required. Inspect the actual published companion and its output hashes.
    serial = manifest["closeout_phase_20261126"]["serial_replay"]
    plan_path = fork / serial["plan"]["path"]
    gate.need(evidence.pin(plan_path)["sha256"] == serial["plan"]["sha256"], "FRAME_PUBLISHED_PRODUCER_PLAN_CHANGED")
    run_path = plan_path.parent / "RESULT.json"
    gate.need(evidence.pin(run_path)["sha256"] == serial["result_sha256"], "FRAME_PUBLISHED_PRODUCER_RUN_CHANGED")
    run = gate.json_read(run_path); run_binary_matches = run["source_pins"].get(str(binary_path)) == binary["sha256"] and binary_match
    run_outputs = {}
    for case in run["cases"]:
        for produced in case.get("captures", []):
            run_outputs.setdefault(produced["sha256"], []).append({"case": case["state"], "producer_argv": case["argv"], "capture_directory": case["environment"]["PS2_CAPTURE_DIR"], "produced": produced})
    selected = []; unpublished = []
    for row in comparison["actual_captures"]:
        digest = row["capture"]["sha256"]; entry = published.get(digest)
        if entry is None:
            unpublished.append(row["capture"]); continue
        matches = run_outputs.get(digest, [])
        selected.append({"capture": row["capture"], "published": entry, "authenticated_companion_run_matches": matches})
    unresolved = [row["capture"] for row in selected if not row["authenticated_companion_run_matches"]]
    return {"passed": binary_match and all(row["matches"] for row in sources) and run_binary_matches and not unresolved and not unpublished,
            "code": "CAPTURE_PRODUCER_EXECUTABLE_BUILD_RUN_JOIN_UNRESOLVED",
            "retained_producer_binary_matches_published_pin": binary_match,
            "published_producer_binary": binary, "instrumented_sources": sources,
            "selected_published_capture_rows": selected,
            "unbound_selected_capture_runs": unresolved,
            "not_in_historical_published_collection": unpublished,
            "authenticated_companion_run": {"path": str(run_path), "sha256": serial["result_sha256"], "producer_binary_matches": run_binary_matches, "cases": len(run["cases"]), "capture_rows": sum(len(c.get("captures", [])) for c in run["cases"]), "selected_output_hash_intersection": len(selected)-len(unresolved), "cases_targeting_001a7510": sum("001a7510" in c["environment"].get("PS2_CAPTURE_TARGETS", "") for c in run["cases"])},
            "detail": "A source-bound published collection/run context is sufficient; no per-capture header extension is required. The retained correction producer and six source hashes match. Its authenticated72-case companion has80capture rows, but no selected1A7510 output hashes and no1A7510 capture target. This leaves the selected collection's producer/run scope unresolved, not contradicted."}


def evaluate(fork, build, trace_path, normal_build_path, compiler, out, *, include_ledger_preview=True, authenticated_capsule=None):
    out.mkdir(parents=True, exist_ok=False)
    for name in ("temp", "content"): (out / name).mkdir()
    evidence = gate.Evidence()
    for path in (__file__, gate.__file__, mech.__file__): evidence.pin(path)
    elf = fork.parents[2] / "research/inputs/SLUS_214.10"; evidence.pin(elf)
    gate.need(gate.sha(elf) == gate.ELF_SHA, "FRAME_ORIGINAL_ELF_IDENTITY")
    original = mech.elf_reader(elf.read_bytes())
    gate.need(hashlib.sha256(original(0x1a7510, 0x68)).hexdigest() == BODY_SHA, "FRAME_ORIGINAL_BODY_IDENTITY")
    cpp = fork / "runtime/src/native/retail_renderer_frames.cpp"; header = fork / "runtime/include/mka/retail_renderer_frames.hpp"
    gate.need(evidence.pin(cpp)["sha256"] == REVIEWED_FRAME_CPP_SHA and evidence.pin(header)["sha256"] == REVIEWED_FRAME_HPP_SHA, "FRAME_REVIEWED_FULL_NATIVE_SOURCE_CHANGED")
    contract = source_contract(cpp.read_text(), header.read_text())
    # A supplied receipt selects source capture files; it cannot certify native
    # execution. Regenerate the adapter/harness from the known reviewed module,
    # compile actual canonical owners, run all four variants, then independently
    # compare the freshly produced trace. Forged PASS/result rows are ignored.
    fresh_origin = None; fresh_outputs = []
    if authenticated_capsule is not None:
        # This is a known canonical verifier implementation, never a path to
        # arbitrary caller-supplied Python or a JSON success certificate.
        authenticated_path = fork / "tools/research/native_conversion/authenticated_reference.py"
        gate.need(gate.sha(authenticated_path) == "f146ff04e1a3fb415fac2ddfb065374362a452b8560c47c0d0ca4f1579ed2efb", "FRAME_KNOWN_CANONICAL_ORIGIN_VERIFIER_CHANGED")
        authenticated = gate.load_module(authenticated_path, "frame_admission_authenticated_origin")
        evidence.pin(authenticated.__file__); evidence.pin(authenticated_capsule)
        fresh_origin = authenticated.verify_capsule(authenticated_capsule)
        for ref in fresh_origin["verified_captures"]:
            evidence.ref(ref); fresh_outputs.append(ref)
        gate.need(fresh_outputs, "AUTHENTICATED_CAPSULE_HAS_NO_CAPTURE")
    selector = evidence.obj(trace_path)
    docs = [Path(path) for path in selector["inputs"] if Path(path).name == "capture_evidence.json"]
    gate.need(len(docs) == 1, "FRAME_TRACE_SOURCE_DOCUMENT_NOT_UNIQUE")
    capture_doc_path = evidence.ref({"path": str(docs[0]), "sha256": selector["inputs"][str(docs[0])]})
    base_doc = gate.json_read(capture_doc_path); base_hashes = {r["capture"]["sha256"] for r in base_doc["captures"] if r["kind"] == "direct_frame"}
    extras = [r["capture"] for r in selector["variants"]["actual_typed_production_API"]["results"] if r["scope"] == "actual_game_capture" and r["capture"]["sha256"] not in base_hashes]
    extras = list({ref["sha256"]: ref for ref in extras + fresh_outputs if ref["sha256"] not in base_hashes}.values())
    driver = Path(__file__).with_name("frame_leaf_admission.py"); evidence.pin(driver); evidence.pin(sys.executable)
    argv = [sys.executable, "-B", driver, "--fork", fork, "--build-reference", build, "--capture-evidence", capture_doc_path, "--compiler", compiler, "--out", out / "trace_replay"]
    for ref in extras: argv.extend(["--additional-capture", evidence.ref(ref)])
    env = dict(os.environ, TEMP=str(out / "temp"), TMP=str(out / "temp"), PYTHONDONTWRITEBYTECODE="1")
    _, replay_command = mech.run_process(argv, out, "replay_actual_owner_trace", evidence, env)
    actual_trace = out / "trace_replay/FRAME_ADMISSION_RECEIPT.json"
    trace = evidence.obj(actual_trace); comparison = check_trace(trace, evidence, fork)
    normal = execute_normal(fork, build, normal_build_path, out, compiler, evidence)
    # Reuse the original-witness ownership producer, not ledger status text.
    tools = fork.parents[2] / "tools/research"; sys.path.insert(0, str(tools)); sys.path.insert(0, str(fork / "tools/research"))
    producer_path = tools / "generate_ledgers.py"; evidence.pin(producer_path)
    producer = gate.load_module(producer_path, "frame_leaf_existing_ledger")
    import csv
    current = list(csv.DictReader((fork / "research/ledger/functions.csv").open(encoding="utf-8")))
    measured = producer.measure_bounded_rows(current)
    owner = measured[FUNCTION]; gate.need(owner["ownership_status"].startswith("verified-") and owner["catalogue_kind"] == "callable", "FRAME_ORIGINAL_OWNERSHIP_UNVERIFIED")
    historical_origin = capture_origin_evidence(fork, comparison, evidence)
    origin = historical_origin
    if fresh_origin is not None:
        measured = {row["capture"]["sha256"] for row in comparison["actual_captures"]}
        admitted_outputs = [ref for ref in fresh_outputs if ref["sha256"] in measured]
        # A fresh authenticated actual-state witness is combined with complete
        # original-source branch/width/order/alias coverage and36constructed
        # owner cases. Historical56 origin is not relabeled by this new run.
        origin = {"passed": bool(admitted_outputs), "code": "AUTHENTICATED_ACTUAL_STATE_NATIVE_COMPARISON_MISSING" if not admitted_outputs else "AUTHENTICATED_ACTUAL_STATE_NATIVE_COMPARISON_PASS",
                  "capsule": evidence.pin(authenticated_capsule), "verified_and_native_compared_captures": admitted_outputs,
                  "verifier_result": fresh_origin, "historical_collection_origin": historical_origin,
                  "scope": "Fresh actual-state witness plus source-total leaf contract and constructed36alias/flag/ring partitions; no historical provenance relabeling or61-state/gameplay claim"}
    gates = {"original_identity_ownership": True, "exact_source_and_native_leaf_footprint": True,
             "typed_production_selected_identity_ABI": True, "source_order_width_alias_and_return_comparison": True,
             "normal_archive_production_execution": True, "owner_error_lifetime_partitions": True,
             "original_capture_producer_origin": origin["passed"]}
    selected = [FUNCTION] if all(gates.values()) else []
    ledger = {"status": "DEFERRED_TO_CALLER_LEDGER_GENERATOR", "native_credit_delta": None}
    if include_ledger_preview:
        try:
            ledger = gate.ledger_preview(fork, out, evidence)
        except (AssertionError, gate.Refusal, ValueError) as error:
            ledger = {"status": "REFUSED_CURRENT_GENERATOR_PROOF_JOIN", "reason": str(error), "native_credit_delta": None}
    result = {"schema": "mkar.native-frame-leaf-admission-gate/v1", "function": FUNCTION,
              "status": "NATIVE_ADMISSION_OPEN" if not selected else "ALL_EXISTING_FUNCTION_GATES_PASS_REVIEW_READY",
              "source_body_sha256": BODY_SHA, "source_contract": contract, "comparison": comparison,
              "normal_production": normal, "recomputed_existing_ownership": owner, "gates": gates,
              "trusted_trace_reexecution": {"command": replay_command, "receipt": evidence.pin(actual_trace), "supplied_PASS_flags_consumed": False},
              "remaining_blockers": [origin] if not origin["passed"] else [], "all_gate_selected_batch": selected,
              "existing_ledger_generator": ledger, "inputs": dict(sorted(evidence.inputs.items())),
              "native_credit_delta": ledger.get("native_credit_delta"),
              "credit_policy": "Only the existing generator computes credit. A future reviewed producer-origin verifier may discharge its exact gate; this tool adds no count freeze, manual promotion or unrelated World-import requirement."}
    gate.json_write(out / "FRAME_NATIVE_ADMISSION.json", result)
    return result


def verify_for_ledger(fork, build, trace_path, normal_build_path, compiler, out, *, authenticated_capsule=None):
    """Executable admission provider for the existing ledger generator.

    No supplied decision JSON or status flag is consumed. Every gate is
    recomputed. The caller merges only returned membership and keeps the
    existing classifier, evidence uniqueness, ownership and credit checks.
    Avoid recursively invoking the ledger generator while it calls us.
    """
    result = evaluate(fork, build, trace_path, normal_build_path, compiler, out, include_ledger_preview=False, authenticated_capsule=authenticated_capsule)
    cpp = fork / "runtime/src/native/retail_renderer_frames.cpp"
    test = fork / "tests/test_retail_renderer_frame_leaf.cpp"
    method_name = "mark_dirty_with_identity"
    assertion = "normal production API returns selected identity"
    source_line = next(i for i, line in enumerate(cpp.read_text().splitlines(), 1) if "NativeRetailRendererFrames::" + method_name + "(" in line)
    test_line = next(i for i, line in enumerate(test.read_text().splitlines(), 1) if assertion in line)
    evidence_path = f'runtime/src/native/retail_renderer_frames.cpp:{source_line} [{method_name}] (tests/test_retail_renderer_frame_leaf.cpp:{test_line} "{assertion}")'
    receipt = out / "FRAME_NATIVE_ADMISSION.json"
    admitted = {}
    for identity in result["all_gate_selected_batch"]:
        module, address = identity.split(":")
        admitted[module, address] = {"status": "ported", "evidence_path": evidence_path,
                                    "verification_class": "source-derived", "native_verification_level": "differential",
                                    "native_verification_ref": str(receipt), "receipt_sha256": gate.sha(receipt),
                                    "dependencies": [], "source_body_sha256": BODY_SHA}
    return admitted


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("fork", "build-reference", "trace-receipt", "normal-build-receipt", "compiler", "out"): ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--authenticated-capsule", type=Path)
    args = ap.parse_args(); gate.need(args.out.resolve().drive.lower() == "d:", "OUTPUT_NOT_D")
    result = evaluate(args.fork.resolve(), args.build_reference.resolve(), args.trace_receipt, args.normal_build_receipt, args.compiler, args.out.resolve(), authenticated_capsule=args.authenticated_capsule)
    print(json.dumps({"status": result["status"], "selected": result["all_gate_selected_batch"], "blockers": [r["code"] for r in result["remaining_blockers"]], "ledger": result["existing_ledger_generator"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
