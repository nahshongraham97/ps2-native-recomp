"""Mechanically derive compiler, source/call, and PS2CAP01 obligations.

No process here runs the game/oracle. Compilers are private, sequential, pinned
to affinity mask32, and write only beneath the supplied D: output directory.
Original capture bytes are read in place. Proof scopes remain separate.
"""
from __future__ import annotations
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import time
from collections import Counter


def run_process(argv, out, name, evidence, env, expected_exit=0):
    stdout, stderr = out / (name + ".out"), out / (name + ".err")
    start = time.monotonic()
    with stdout.open("wb") as so, stderr.open("wb") as se:
        process = subprocess.Popen(list(map(str, argv)), stdout=so, stderr=se, env=env,
                                   cwd=out, creationflags=subprocess.CREATE_NO_WINDOW)
        if not ctypes.windll.kernel32.SetProcessAffinityMask(int(process._handle), 32):
            raise RuntimeError("affinity32 could not be applied")
        code = process.wait()
    record = {"argv": list(map(str, argv)), "exit_code": code, "expected_exit_code": expected_exit,
              "seconds": round(time.monotonic() - start, 3), "affinity_mask": 32,
              "stdout": evidence.pin(stdout), "stderr": evidence.pin(stderr)}
    if code != expected_exit:
        raise RuntimeError(name + ":" + stderr.read_text(errors="replace")[-2500:])
    return stdout, record


def decode_json_stream(text):
    decoder, position = json.JSONDecoder(), 0
    while position < len(text):
        while position < len(text) and text[position].isspace():
            position += 1
        if position < len(text):
            value, position = decoder.raw_decode(text, position)
            yield value


def descendants(node):
    yield node
    for child in node.get("inner", []):
        yield from descendants(child)


def semantic_memory_obligations(node):
    """Name structural memory hazards independently of identifier spelling.

    These are conservative obligations, not a general C++ safety proof. Even
    legitimate read-only tables need a separately proved immutable extent;
    unknown indices, erased pointers and pointer casts cannot be hidden by
    renaming g_ram or calling it an owner field.
    """
    found = []
    for child in descendants(node):
        kind = child.get("kind")
        reason = None
        if kind == "ArraySubscriptExpr":
            reason = "INDEXED_STORAGE_REQUIRES_TYPED_EXTENT_AND_ALIAS_PROOF"
        elif kind == "CXXReinterpretCastExpr" or child.get("castKind") in {"IntegralToPointer", "PointerToIntegral", "BitCast"}:
            reason = "POINTER_REPRESENTATION_CAST_REQUIRES_PROOF"
        elif kind == "UnaryOperator" and child.get("opcode") == "*":
            reason = "POINTER_DEREFERENCE_REQUIRES_BOUND_OWNER_PROOF"
        elif kind in {"GCCAsmStmt", "MSAsmStmt", "AsmStmt"}:
            reason = "OPAQUE_ASSEMBLY_EFFECTS"
        if reason:
            found.append({"code": reason, "kind": kind, "type": child.get("type", {}).get("qualType"), "range": child.get("range")})
    return found


def analyze_ast(objects, source):
    """Use compiler-resolved declarations/types, not textual call matching."""
    functions, by_decl = [], {}
    nodes = [n for obj in objects for n in descendants(obj)]
    for node in nodes:
        if node.get("kind") in {"FunctionDecl", "CXXMethodDecl", "CXXConstructorDecl", "CXXDestructorDecl"}:
            by_decl[node["id"]] = node
    for node in nodes:
        if node.get("kind") not in {"FunctionDecl", "CXXMethodDecl", "CXXConstructorDecl", "CXXDestructorDecl"}:
            continue
        body = next((n for n in node.get("inner", []) if n.get("kind") == "CompoundStmt"), None)
        if body is None:
            continue
        calls, unresolved = [], []
        for call in descendants(body):
            if call.get("kind") not in {"CallExpr", "CXXMemberCallExpr", "CXXOperatorCallExpr"}:
                continue
            child = next(iter(call.get("inner", [])), {})
            refs = [n for n in descendants(child) if n.get("kind") in {"DeclRefExpr", "MemberExpr"}]
            targets = []
            for ref in refs:
                declared = ref.get("referencedDecl", {})
                if not declared and ref.get("referencedMemberDecl"):
                    declared = by_decl.get(ref["referencedMemberDecl"], {"id": ref["referencedMemberDecl"], "name": ref.get("name"), "kind": "member_decl_external_dump"})
                if declared.get("kind") in {"FunctionDecl", "CXXMethodDecl", "CXXConstructorDecl", "CXXDestructorDecl", "member_decl_external_dump"}:
                    targets.append({"name": declared.get("name"), "type": declared.get("type", {}).get("qualType"),
                                    "decl_id": declared.get("id"), "range": call.get("range")})
            if targets:
                calls.extend(targets)
            else:
                unresolved.append({"kind": call["kind"], "range": call.get("range"), "reason": "indirect or callable object; no direct function declaration in filtered AST"})
        functions.append({"name": node.get("name"), "mangled_name": node.get("mangledName"),
                          "type": node.get("type", {}).get("qualType"),
                          "parameters": [{"name": p.get("name"), "type": p.get("type", {}).get("qualType")} for p in node.get("inner", []) if p.get("kind") == "ParmVarDecl"],
                          "source": str(source), "range": node.get("range"), "calls": calls,
                          "unresolved_calls": unresolved,
                          "memory_effect_obligations": semantic_memory_obligations(body),
                          "source_assignment_order": [{"opcode": n.get("opcode"),
                              "members": [c.get("name") for c in descendants(next(iter(n.get("inner", [])), {})) if c.get("kind") == "MemberExpr"],
                              "range": n.get("range")} for n in descendants(body)
                              if n.get("kind") in {"BinaryOperator", "CompoundAssignOperator"} and n.get("opcode") in {"=", "|=", "&=", "+=", "-="}],
                          "negative_memory_nodes": [{"kind": n["kind"], "range": n.get("range")} for n in descendants(body) if n.get("kind") in {"CXXReinterpretCastExpr", "AsmStmt"}]})
    # A filtered class dump can repeat the same definition through declarations.
    unique = {(f.get("mangled_name"), json.dumps(f["range"], sort_keys=True)): f for f in functions}
    return list(unique.values())


def compiler_evidence(fork, lowering_path, receipt, out, evidence, gate):
    compiler = next(Path(k) for k in receipt["inputs"] if Path(k).name.lower() == "clang++.exe")
    nm = compiler.with_name("llvm-nm.exe")
    evidence.pin(compiler)
    evidence.pin(nm)
    temp = out / "temp"
    env = dict(os.environ, TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp),
               CLANG_MODULE_CACHE_PATH=str(temp / "modules"), PYTHONDONTWRITEBYTECODE="1")
    generated_dirs = {Path(p).parent for p in receipt["outputs"] if Path(p).name == "native_typed_retail_v2.cpp"}
    gate.need(len(generated_dirs) == 1, "GENERATED_SOURCE_DIRECTORY_AMBIGUOUS")
    generated = next(iter(generated_dirs))
    commands, all_functions = [], []
    specs = [(generated / "native_typed_retail_v2.cpp", "fn_", "generated"),
             (fork / "runtime/src/native/retail_game_records.cpp", "retail_game_records", "game_records"),
             (fork / "runtime/src/native/retail_renderer_notifications.cpp", "retail_renderer_", "notifications"),
             (fork / "runtime/src/native/retail_renderer_frames.cpp", "NativeRetailRendererFrames", "frames")]
    # Full -MD includes system and generated dependencies. These identities are
    # pinned separately from receipt status, making a changed header visible.
    dependencies = set()
    for source, filter_, name in specs:
        evidence.pin(source)
        depfile = out / (name + ".d")
        argv = [compiler, "-std=c++20", "-fsyntax-only", "-MD", "-MF", depfile,
                "-I", generated, "-I", fork / "runtime/include", "-Xclang", "-ast-dump=json",
                "-Xclang", "-ast-dump-filter=" + filter_, source]
        output, record = run_process(argv, out, "ast_" + name, evidence, env)
        commands.append(record)
        objects = list(decode_json_stream(output.read_text(encoding="utf-8")))
        functions = analyze_ast(objects, source)
        all_functions.extend(functions)
        # Clang's Make depfile quotes Windows paths with escaped spaces and
        # backslashes. Parse continuations before unescaping literal characters.
        deptext = depfile.read_text().replace("\\\n", " ")
        # Only split at the target delimiter; drive-colons are not separators.
        deptext = deptext.split(": ", 1)[1]
        parts = re.findall(r"(?:\\.|[^\s])+", deptext)
        for part in parts:
            path = Path(re.sub(r"\\([ #:$\\])", r"\1", part))
            if path.is_file():
                dependencies.add(path.resolve())
        print("compiler AST", name, len(functions), "definitions", flush=True)
    for path in sorted(dependencies):
        evidence.pin(path)
    # Independently inspect actual linked binaries, including every sealed
    # executable. nm is evidence of compiled identity, never executed gameplay.
    sealed = receipt.get("artifact_seal", {}).get("files", {})
    gate.need(sealed, "LOWERING_ARTIFACT_SEAL_MISSING")
    artifact_rows = []
    for filename, digest in sealed.items():
        path = evidence.ref({"path": filename, "sha256": digest})
        if path.name not in {"retail_after_same.exe", "retail_after_heldout.exe", "session_component.exe", "libmka_native_typed_v2_retail.a", "test_native_typed_v2_e2.exe", "test_native_typed_v2_retail.exe"}:
            continue
        output, record = run_process([nm, "--defined-only", "--demangle", path], out, "nm_" + path.stem, evidence, env)
        commands.append(record)
        text = output.read_text(errors="replace")
        symbols = re.findall(r"mka::retail::generated_v2::(fn_[0-9a-f]{8})\(", text)
        artifact_rows.append({"artifact": evidence.pin(path), "defined_native_functions": sorted(set(symbols)),
                              "symbol_count": len(set(symbols)), "symbol_dump": evidence.pin(output),
                              "scope": "linked bounded verification executable; no actual game-route execution"})
    # Recover the CPU serialization ABI from the same native compiler rather
    # than subtracting section sizes or reusing a guessed saved-state offset.
    probe = out / "capture_abi_probe.cpp"
    probe.write_text('#include "ps2/cpu.hpp"\n#include <cstddef>\n#include <cstdio>\nint main(){std::printf("{\\"cpu_size\\":%zu,\\"reg128_size\\":%zu,\\"r_offset\\":%zu,\\"pc_offset\\":%zu}\\n",sizeof(ps2::Cpu),sizeof(ps2::Reg128),offsetof(ps2::Cpu,r),offsetof(ps2::Cpu,pc));}\n')
    exe = out / "capture_abi_probe.exe"
    _, command = run_process([compiler, "-std=c++20", "-I", fork / "runtime/include", probe, "-o", exe], out, "compile_capture_abi", evidence, env)
    commands.append(command)
    output, command = run_process([exe], out, "capture_abi", evidence, env)
    commands.append(command)
    abi = json.loads(output.read_text())
    gate.need(abi == {"cpu_size": 1456, "reg128_size": 16, "r_offset": 0, "pc_offset": 548}, "CAPTURE_COMPILER_ABI_CHANGED")
    evidence.pin(probe)
    evidence.pin(exe)
    by_name = {r["name"]: r for r in all_functions if re.fullmatch("fn_[0-9a-f]{8}", r.get("name", ""))}
    expected_names = set(re.findall(r"\bfn_[0-9a-f]{8}\(", (generated / "native_typed_retail_v2.hpp").read_text()))
    expected_names = {name[:-1] for name in expected_names}
    gate.need(set(by_name) == expected_names, "COMPILED_ABI_MEMBERSHIP_DIFFERS_FROM_SOURCE_BOUND_GENERATED_HEADER")
    direct_production_edges = []
    for function in all_functions:
        if not Path(function["source"]).is_relative_to(fork / "runtime/src/native"):
            continue
        for call in function["calls"]:
            if re.fullmatch("fn_[0-9a-f]{8}", call.get("name", "")):
                direct_production_edges.append({"caller": function["name"], "source": function["source"], "caller_mangled": function["mangled_name"], **call})
    return {"schema": "mkar.native-mechanical-compiler-evidence/v1", "commands": commands,
            "compiler": evidence.pin(compiler), "dependencies": [evidence.pin(p) for p in sorted(dependencies)],
            "functions": all_functions, "native_function_abis": by_name,
            "compiled_artifacts": artifact_rows, "capture_serialized_abi": abi,
            "direct_production_call_edges": direct_production_edges,
            "ast_scanned_sources": [str(s) for s, _, _ in specs],
            "call_closure_scope": "Compiler-resolved direct source call edges. Indirect calls and unscanned callers remain explicit; execution closure is OPEN.",
            "native_credit": 0}


def elf_reader(raw):
    phoff, = struct.unpack_from("<I", raw, 28)
    entsize, count = struct.unpack_from("<HH", raw, 42)
    segments = [struct.unpack_from("<8I", raw, phoff + i * entsize) for i in range(count)]
    def read(address, size):
        for typ, offset, vaddr, _, filesz, _, _, _ in segments:
            if typ == 1 and vaddr <= address and size <= filesz - (address - vaddr):
                return raw[offset + address - vaddr:offset + address - vaddr + size]
        raise ValueError("ELF file-backed range not mapped:" + hex(address))
    return read


def source_replay_frame(cap, read_word, gate):
    """Diagnostic independent 26-word fixed-body semantic replay.

    It is neither a general compiler nor emitted/native code and earns no
    transformed credit. Its exact supported original words are hash checked.
    It reveals access widths/order omitted by the capture's low32 store table.
    """
    expected = "624ddc6f40f31d001aa72a3b386aa2ce2754f08918b32646261f254348ac5906"
    body = read_word(0x1a7510, 0x68)
    gate.need(hashlib.sha256(body).hexdigest() == expected, "FRAME_SOURCE_BODY_CHANGED")
    cpu = bytearray(cap["before"]["cpu"])
    ram = bytearray(cap["before"]["ram"])
    def reg(i):
        return struct.unpack_from("<Q", cpu, i * 16)[0] if i else 0
    def put(i, value):
        if i:
            struct.pack_into("<Q", cpu, i * 16, value & 0xffffffffffffffff)
    def sext32(x):
        return x if x < 0x80000000 else x - 0x100000000
    reads, writes, pcs = [], [], []
    pc, steps, delayed = 0x1a7510, 0, None
    while 0x1a7510 <= pc < 0x1a7578:
        steps += 1
        gate.need(steps <= 26, "FRAME_REPLAY_LOOP")
        pcs.append(pc)
        word, = struct.unpack("<I", read_word(pc, 4))
        op, rs, rt, rd, fn = word >> 26, word >> 21 & 31, word >> 16 & 31, word >> 11 & 31, word & 63
        immediate = word & 65535
        signed = immediate if immediate < 32768 else immediate - 65536
        prior = delayed
        delayed = None
        next_pc = pc + 4
        if op in (0x23, 0x24, 0x28, 0x2b):
            address = (reg(rs) + signed) & 0xffffffff
            width = 4 if op in (0x23, 0x2b) else 1
            gate.need(address <= len(ram) - width, "FRAME_REPLAY_MEMORY_BOUNDS")
            if op in (0x23, 0x24):
                value = int.from_bytes(ram[address:address + width], "little")
                reads.append({"pc": f"{pc:08x}", "address": address, "width": width, "value": value})
                put(rt, sext32(value) if width == 4 else value)
            else:
                value = reg(rt) & ((1 << (width * 8)) - 1)
                writes.append({"pc": f"{pc:08x}", "address": address, "width": width, "value": value})
                ram[address:address + width] = value.to_bytes(width, "little")
        elif op == 0xc:
            put(rt, reg(rs) & immediate)
        elif op == 0xd:
            put(rt, reg(rs) | immediate)
        elif op == 0xf:
            put(rt, sext32(immediate << 16))
        elif op == 0x9:
            put(rt, sext32((reg(rs) + signed) & 0xffffffff))
        elif op == 0x15:  # BNEL: a false branch annuls its delay slot.
            if reg(rs) != reg(rt):
                delayed = pc + 4 + signed * 4
            else:
                next_pc = pc + 8
        elif op == 0 and fn == 0x2d:
            put(rd, reg(rs) + reg(rt))
        elif op == 0 and fn == 8:
            delayed = reg(rs) & 0xffffffff
        else:
            raise gate.Refusal("FRAME_REPLAY_UNSUPPORTED_WORD:" + hex(word))
        if prior is not None:
            next_pc = prior
        pc = next_pc
    # This leaf writes no SP/stack. Budget/base/pc are execution harness state;
    # compare every actual architectural register byte separately, without
    # labelling excluded harness fields full-Cpu equivalence.
    memory_match = bytes(ram) == cap["after"]["ram"] and cap["before"]["spr"] == cap["after"]["spr"]
    reg_match = bytes(cpu[:548]) == cap["after"]["cpu"][:548]
    actual_pairs = [(w["address"], w["value"]) for w in writes]
    capture_pairs = [(a, b) for a, b in cap["stores"]]
    return {"pcs": [f"{p:08x}" for p in pcs], "reads": reads, "writes": writes,
            "ordered_low32_capture_stores_match": actual_pairs == capture_pairs,
            "full_RAM_and_SPR_match": memory_match, "GPR_HI_LO_SA_bytes_match": reg_match,
            "returned_selected_frame_identity": reg(2) == struct.unpack_from("<Q", cap["before"]["cpu"], 4 * 16)[0],
            "captured_v0": struct.unpack_from("<Q", cap["after"]["cpu"], 2 * 16)[0],
            "exit_pc_matches": pc == struct.unpack_from("<I", cap["after"]["cpu"], 548)[0],
            "scope": "original-word diagnostic replay; no native implementation comparison"}


def frame_effect_graph(cap, frame, gate):
    """Walk complete dirty ring and exact original effect operands, bounded.

    Byte reachability does not establish a native owner/lifetime constructor.
    Unrelated attached objects/plugins remain separate importer obligations.
    """
    ram = cap["before"]["ram"]
    def rd(address):
        gate.need(0 <= address <= len(ram) - 4, "GRAPH_READ_BOUNDS", hex(address))
        return struct.unpack_from("<I", ram, address)[0]
    gate.need(0 < frame <= len(ram) - 176, "GRAPH_FRAME_RANGE")
    root, sentinel = rd(frame + 160), 0x69f34c
    gate.need(0 < root <= len(ram) - 176, "GRAPH_ROOT_RANGE")
    nodes, previous, node = [], sentinel, rd(sentinel)
    while node != sentinel:
        gate.need(node not in nodes and len(nodes) < 10000, "GRAPH_DIRTY_RING_CYCLE")
        gate.need(8 <= node <= len(ram) - 8, "GRAPH_DIRTY_NODE_RANGE")
        gate.need(rd(node + 4) == previous, "GRAPH_DIRTY_BACKLINK", hex(node))
        nodes.append(node)
        previous, node = node, rd(node)
    gate.need(rd(sentinel + 4) == previous, "GRAPH_DIRTY_SENTINEL_TAIL")
    selected_flags, root_flags = ram[frame + 3], ram[root + 3]
    dirty_frames = [n - 8 for n in nodes]
    records = []
    for address in sorted({frame, root, *dirty_frames}):
        gate.need(0 < address <= len(ram) - 176, "GRAPH_FRAME_RANGE")
        records.append({"address": f"{address:08x}", "flags": ram[address + 3],
                        "root": f"{rd(address + 160):08x}",
                        "object_head": f"{rd(address + 144):08x}", "object_tail": f"{rd(address + 148):08x}",
                        "base_record_sha256": hashlib.sha256(ram[address:address + 176]).hexdigest()})
    # Exact native importer still requires object/plugin constructors and
    # current flag/queue seeding through proved production APIs. A resolved
    # byte graph is not silently called a fully imported native graph.
    return {"selected_frame": f"{frame:08x}", "root": f"{root:08x}", "self_root": frame == root,
            "selected_flags": selected_flags, "root_flags": root_flags,
            "dirty_frame_count": len(dirty_frames), "dirty_frames_in_order": [f"{n:08x}" for n in dirty_frames],
            "effect_graph_byte_resolved": True, "native_owner_graph_imported": False,
            "records": records,
            "single_selected_dirty_root": dirty_frames == [frame],
            "remaining_owner_import_obligations": ["original frame/object/plugin concrete constructors and lifetimes", "all dirty neighbors bound to native handles", "exact existing flag/queue state through proved production seeding", "full return/context ABI", "actual native ordered effect trace"]}


def capture_evidence(fork, audit, compiler_result, out, evidence, gate):
    parent = fork.parents[2]
    elf = parent / "research/inputs/SLUS_214.10"
    evidence.pin(elf)
    gate.need(gate.sha(elf) == gate.ELF_SHA, "ORIGINAL_ELF_CHANGED")
    original = elf_reader(elf.read_bytes())
    # Authenticate exact serialized field order from the preserved producer,
    # and exact Cpu layout from a freshly compiled layout probe.
    patch = fork / "research/runs/phase7_capture_instrumentation.patch"
    text = patch.read_text()
    serializer = re.search(r"\+    write_hash\(magic, 8\);([\s\S]*?)\+    auto digest = sha.finish\(\);", text)
    gate.need(serializer is not None, "CAPTURE_SERIALIZER_NOT_FOUND")
    expressions = re.findall(r"write_hash\(([^\n]+)\);", serializer[0])
    expected = ["magic, 8", "&pc, 4", "&entry, 4", "&fr, 8", "&cpu_sz, 4", "&ram_sz, 4", "&spr_sz, 4",
                "g_entry_cpu.data(), cpu_sz", "g_entry_ram.data(), ram_sz", "g_entry_spr.data(), spr_sz", "&c, cpu_sz", "ps2::g_ram, ram_sz", "ps2::g_spr, spr_sz", "&scount, 4", "g_stores.data(), scount * sizeof(StoreRec)"]
    gate.need(expressions == expected, "CAPTURE_SERIALIZER_ORDER_CHANGED")
    gate.need(re.search(r"struct StoreRec \{\s*\+    std::uint32_t addr;\s*\+    std::uint32_t val;\s*\+\};", text), "CAPTURE_STORE_SERIALIZER_CHANGED")
    manifest_path = evidence.ref(audit["published_capture_manifest"])
    manifest = json.loads(manifest_path.read_text())
    root = fork / "b/phase7-capture-run"
    sources = []
    for group in ("captures_cam", "captures_cam_s60", "captures_cam_multi", "captures_q1"):
        for row in manifest.get(group, []):
            if Path(row["path"]).name.startswith("cap_001a7510_"):
                sources.append(("direct_frame", group, row))
            if group != "captures_q1" and Path(row["path"]).name.startswith("cap_001a64a0_"):
                sources.append(("camera_window", group, row))
    captures = []
    for index, (kind, group, row) in enumerate(sources):
        path = root / row["path"]
        evidence.ref({"path": str(path), "sha256": row["sha256"]})
        record = {"kind": kind, "group": group, "capture": {"path": str(path), "sha256": row["sha256"]}, "blockers": []}
        try:
            raw = path.read_bytes()
            gate.need(len(raw) == row["bytes"], "CAPTURE_FILE_LENGTH")
            cap = gate.parse_capture(raw)
            gate.need(cap["pc"] == (0x1a7510 if kind == "direct_frame" else 0x1a64a0), "CAPTURE_IDENTITY")
            caller_pc = cap["ra"] - 8
            caller_word, = struct.unpack("<I", original(caller_pc, 4))
            expected_jal = 0xc000000 | (cap["pc"] >> 2)
            source_end = 0x1a7578 if kind == "direct_frame" else 0x1a650c
            body_bytes = original(cap["pc"], source_end - cap["pc"])
            code_match = cap["before"]["ram"][cap["pc"]:source_end] == body_bytes
            caller_match = cap["before"]["ram"][caller_pc:caller_pc + 8] == original(caller_pc, 8)
            record.update({"ordinary_return_all_SP_lanes": True, "caller_pc": f"{caller_pc:08x}",
                           "saved_entry_cpu_pc": f"{cap['entry_cpu_pc']:08x}", "target_selector_entry_ordinal": cap["entry"],
                           "captured_body_equals_original_ELF": code_match,
                           "captured_caller_and_delay_equals_original_ELF": caller_match,
                           "caller_original_word": f"{caller_word:08x}", "caller_direct_JAL_matches": caller_word == expected_jal,
                           "store_count": len(cap["stores"])})
            if caller_word != expected_jal:
                record["blockers"].append("ACTUAL_CALLER_NOT_DIRECT_JAL_TO_CAPTURED_ENTRY")
            if not code_match or not caller_match:
                record["blockers"].append("CAPTURED_CODE_OR_CALLER_DIFFERS_FROM_ORIGINAL_ELF")
            selected = struct.unpack_from("<I", cap["before"]["cpu"], 4 * 16)[0]
            if kind == "camera_window":
                selected = struct.unpack_from("<I", cap["before"]["ram"], selected + 4)[0]
            record["effect_graph"] = frame_effect_graph(cap, selected, gate)
            if kind == "direct_frame":
                replay = source_replay_frame(cap, original, gate)
                record["original_word_replay"] = replay
                if not all(replay.get(k) for k in ("ordered_low32_capture_stores_match", "full_RAM_and_SPR_match", "GPR_HI_LO_SA_bytes_match", "returned_selected_frame_identity", "exit_pc_matches")):
                    record["blockers"].append("ORIGINAL_WORD_REPLAY_DOES_NOT_MATCH_CAPTURE")
            record["blockers"].extend(["NATIVE_OWNER_GRAPH_IMPORTER_NOT_IMPLEMENTED", "NATIVE_ORDERED_WRITE_TRACE_MISSING", "NATIVE_RETURN_IDENTITY_ABI_MISSING", "CAPTURE_PRODUCER_BINARY_ORIGIN_NOT_REAUTHENTICATED_BY_FORMAT_CHECK"])
        except (gate.Refusal, ValueError, struct.error) as error:
            record["blockers"].append(str(error))
        captures.append(record)
        if (index + 1) % 12 == 0:
            print("capture evidence", index + 1, "/", len(sources), flush=True)
    for kind in ("direct_frame", "camera_window"):
        found = [r for r in captures if r["kind"] == kind]
        print(kind, len(found), "captures inspected", flush=True)
    counts = {"captures": len(captures), "direct_frame": sum(r["kind"] == "direct_frame" for r in captures),
              "camera_window": sum(r["kind"] == "camera_window" for r in captures),
              "ordinary_return_full_SP": sum(r.get("ordinary_return_all_SP_lanes", False) for r in captures),
              "direct_original_callers_joined": sum(r.get("caller_direct_JAL_matches", False) for r in captures),
              "captured_bodies_and_callers_original_ELF_joined": sum(r.get("captured_body_equals_original_ELF", False) and r.get("captured_caller_and_delay_equals_original_ELF", False) for r in captures),
              "effect_graphs_byte_resolved": sum(r.get("effect_graph", {}).get("effect_graph_byte_resolved", False) for r in captures),
              "native_owner_graphs_imported": 0,
              "camera_single_selected_dirty_root": sum(r["kind"] == "camera_window" and r.get("effect_graph", {}).get("single_selected_dirty_root", False) for r in captures),
              "camera_external_dirty_neighbors": sum(r["kind"] == "camera_window" and not r.get("effect_graph", {}).get("single_selected_dirty_root", True) for r in captures),
              "direct_source_replay_full_RAM_SPR_and_order": sum(r["kind"] == "direct_frame" and r.get("original_word_replay", {}).get("full_RAM_and_SPR_match", False) and r.get("original_word_replay", {}).get("ordered_low32_capture_stores_match", False) for r in captures)}
    return {"schema": "mkar.native-admission-capture-evidence/v1", "producer_patch": evidence.pin(patch),
            "serialized_field_order": expressions, "compiler_layout": compiler_result["capture_serialized_abi"],
            "counts": counts, "captures": captures,
            "producer_origin": "Format/order/ABI authenticated from preserved serializer and native layout; original producer binary/source-build origin remains separate OPEN gate",
            "native_credit": 0}
