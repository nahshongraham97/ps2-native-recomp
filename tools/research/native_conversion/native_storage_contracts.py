"""Build-time native storage identity registry and fail-closed emission gate.

This module never interprets an address as host storage. Source identity keys
are compiler evidence only. A validated candidate projects only typed API names.
The production importer supports deliberately bounded C++ syntax and refuses
unknown syntax. It does not infer pointer roles from LW/SW or member names.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

SCHEMA = "mkar.native-storage-registry/v1"
CANDIDATE_SCHEMA = "mkar.native-storage-candidate/v1"
ELF_SHA = "a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f"
NUMERIC = {f"std::{s}int{b}_t": (b // 8, s != "u") for b in (8, 16, 32, 64) for s in ("", "u")}
NUMERIC.update({"float": (4, None), "double": (8, None)})
SYMBOL = re.compile(r"[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*\Z")
MEMBER = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\Z")


class ContractError(ValueError):
    pass


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def pin(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": sha_bytes(path.read_bytes())}


def require(condition, message):
    if not condition:
        raise ContractError(message)


def write_json(path, value):
    path = Path(path).resolve()
    # New artifacts always use the owner-selected drive, including arbitrary CLI outputs.
    require(path.drive.lower() == "d:", "output_not_on_D_drive")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def issue(code, subject, detail=None):
    result = {"code": code, "subject": subject}
    if detail is not None:
        result["detail"] = detail
    return result


def verified_pins(registry):
    failures = []
    pins = registry.get("inputs", [])
    if not pins:
        failures.append(issue("missing_input_pins", "registry"))
    for p in pins:
        try:
            if not re.fullmatch("[0-9a-f]{64}", p.get("sha256", "")):
                failures.append(issue("invalid_input_pin", p.get("path", "?")))
            elif sha_bytes(Path(p["path"]).read_bytes()) != p["sha256"]:
                failures.append(issue("stale_input_pin", p["path"]))
        except (OSError, KeyError):
            failures.append(issue("missing_pinned_input", p.get("path", "?")))
    return failures


def evidence_issues(registry):
    """Authenticate every referenced artifact/span against the pinned inputs."""
    problems=[]
    pins={p.get('path'):p.get('sha256') for p in registry.get('inputs',[])}
    texts={}
    def visit(value,subject='registry'):
        if isinstance(value,dict):
            for key,child in value.items():
                if key in {'evidence_refs','declaration_refs'}:
                    if not isinstance(child,list):
                        problems.append(issue('malformed_evidence_refs',subject))
                        continue
                    for ref in child:
                        if not isinstance(ref,dict) or ref.get('path') not in pins:
                            problems.append(issue('unpinned_evidence_reference',subject))
                            continue
                        if 'span_sha256' in ref:
                            try:
                                path=ref['path']
                                if path not in texts:texts[path]=Path(path).read_text(encoding='utf-8')
                                start,end=ref['char_start'],ref['char_end']
                                if not (isinstance(start,int) and isinstance(end,int) and 0<=start<end<=len(texts[path])):
                                    raise ValueError('invalid span')
                                if sha_bytes(texts[path][start:end].encode()) != ref['span_sha256']:
                                    problems.append(issue('evidence_span_identity_mismatch',subject))
                            except (KeyError,OSError,ValueError,TypeError):
                                problems.append(issue('evidence_span_unreadable',subject))
                        elif ref.get('sha256') != pins[ref['path']]:
                            problems.append(issue('evidence_artifact_identity_mismatch',subject))
                else:
                    visit(child,value.get('id',subject))
        elif isinstance(value,list):
            for child in value:visit(child,subject)
    visit(registry)
    return problems


def coordinate(source):
    require(isinstance(source, dict), "source_not_object")
    require(re.fullmatch("[0-9a-f]{64}", source.get("image_sha256", "")), "invalid_source_image_identity")
    require(bool(source.get("module")), "missing_source_module")
    kind = source.get("kind")
    require(kind in {"global", "struct"}, "unsupported_source_identity_kind")
    width = source.get("width_bytes")
    require(isinstance(width, int) and not isinstance(width, bool) and width in {1, 2, 4, 8, 16}, "unsupported_source_width")
    if kind == "global":
        require(re.fullmatch("[0-9a-f]{8}", source.get("address", "")), "invalid_global_identity")
        start = int(source["address"], 16)
        require(start + width <= 2**32, "source_range_overflow")
        space = (source["image_sha256"], source["module"], "global")
    else:
        require(bool(source.get("structure_identity")), "missing_structure_identity")
        start = source.get("offset_bytes")
        require(isinstance(start, int) and not isinstance(start, bool) and start >= 0, "invalid_struct_offset")
        space = (source["image_sha256"], source["module"], "struct", source["structure_identity"])
    return space, start, start + width


def source_key(source):
    space, start, end = coordinate(source)
    return ":".join(map(str, space)) + f":{start:08x}+{end-start}"


def validate_registry(registry, check_pins=True):
    """Structural correctness is separate from permission to emit.

    Unclosed semantics are recorded on rows and rejected by validate_candidate;
    their presence does not prevent an honest unresolved inventory from existing.
    """
    problems = []
    if registry.get("schema") != SCHEMA:
        problems.append(issue("wrong_registry_schema", "registry"))
    if check_pins:
        problems.extend(verified_pins(registry))
        problems.extend(evidence_issues(registry))
    image_pins = {p.get("sha256") for p in registry.get("inputs", [])}
    owners, spans, native_storage = {}, [], {}
    for owner in registry.get("owners", []):
        oid = owner.get("id", "<missing>")
        if oid in owners:
            problems.append(issue("duplicate_owner_id", oid))
        owners[oid] = owner
        try:
            space, start, end = coordinate(owner.get("source"))
            spans.append((space, start, end, oid))
            if owner["source"]["image_sha256"] not in image_pins:
                problems.append(issue("unpinned_source_identity", oid))
        except ContractError as e:
            problems.append(issue(str(e), oid))
        n = owner.get("native", {})
        if not SYMBOL.fullmatch(n.get("owner_type", "")) or not MEMBER.fullmatch(n.get("member_path", "")):
            problems.append(issue("unsupported_native_storage_expression", oid))
        key = (n.get("root_owner_type"), n.get("member_path"))
        if key in native_storage:
            problems.append(issue("native_storage_multiple_source_identities", oid, native_storage[key]))
        native_storage[key] = oid
        if n.get("width_bytes") != owner.get("source", {}).get("width_bytes"):
            problems.append(issue("native_source_width_mismatch", oid))
        if n.get('cpp_type') not in NUMERIC or NUMERIC.get(n.get('cpp_type'),(None,None))[0] != n.get('width_bytes'):
            problems.append(issue('native_type_width_unproved',oid))
        if not n.get("declaration_refs"):
            problems.append(issue("missing_native_declaration_evidence", oid))
        birth = owner.get("birth", {})
        if birth.get("kind") not in {"pt_load_zero_fill", "file_backed", "verified_constructor"} or not birth.get("evidence_refs"):
            problems.append(issue("missing_birth_evidence", oid))
        if not owner.get("mapping", {}).get("evidence_refs"):
            problems.append(issue("missing_owner_mapping_evidence", oid))
        if owner.get('width_conflicts'):
            problems.append(issue('observed_source_access_width_conflict',oid))
    spans.sort(key=lambda s: (s[0], s[1], s[2], s[3]))
    for i, (space, start, end, oid) in enumerate(spans):
        for other_space, other_start, other_end, other_id in spans[i + 1:]:
            if other_space != space or other_start >= end:
                break
            if start < other_end:
                code = "duplicate_source_owner" if (start, end) == (other_start, other_end) else "overlapping_source_widths"
                problems.append(issue(code, oid, other_id))
    binding_ids = set()
    for binding in registry.get("bindings", []):
        bid = binding.get("id", "<missing>")
        if bid in binding_ids:
            problems.append(issue("duplicate_binding_id", bid))
        binding_ids.add(bid)
        owner = owners.get(binding.get("owner_id"))
        if not owner:
            problems.append(issue("binding_owner_missing", bid))
            continue
        if binding.get("source") != owner.get("source"):
            problems.append(issue("binding_source_range_mismatch", bid))
        if binding.get('owner_type') != owner.get('native',{}).get('root_owner_type'):
            problems.append(issue('binding_native_root_owner_mismatch',bid))
        for key in ("owner_type", "read_method", "write_method", "failure_type"):
            if not SYMBOL.fullmatch(binding.get(key, "")):
                problems.append(issue("invalid_native_api_name", bid, key))
        if binding.get("value_type") == "signed_word" and owner.get("source", {}).get("width_bytes") != 4:
            problems.append(issue("signed_word_width_mismatch", bid))
        if not binding.get("evidence_refs"):
            problems.append(issue("missing_binding_evidence", bid))
        # Verify claimed mapping from the actual pinned method bodies rather
        # than accepting a registry's self-authored 'proved' flag.
        if check_pins:
            concrete=[r for r in binding.get('evidence_refs',[]) if isinstance(r,dict) and r.get('kind')=='concrete native accessor body']
            if len(concrete)!=2:
                problems.append(issue('missing_concrete_accessor_pair',bid))
            else:
                try:
                    read,_=extract_method(concrete[0]['path'],binding['owner_type'],binding['read_method'])
                    write,_=extract_method(concrete[1]['path'],binding['owner_type'],binding['write_method'])
                    if accessor_member(read,write)!=owner.get('native',{}).get('member_path'):
                        problems.append(issue('native_mapping_concrete_accessor_disagrees',bid))
                except (ContractError,OSError,KeyError) as e:
                    problems.append(issue('native_mapping_replay_failed',bid,str(e)))
    for alias in registry.get("aliases", []):
        aid = alias.get("id", "<missing>")
        owner = owners.get(alias.get("owner_id"))
        if not owner:
            problems.append(issue("alias_owner_missing", aid))
            continue
        if alias.get("source") != owner.get("source"):
            problems.append(issue("alias_source_range_mismatch", aid))
        if (alias.get("basis") != "same_storage_concrete_accessors" or not alias.get("evidence_refs")
                or alias.get("resolved_member_path") != owner.get("native", {}).get("member_path")):
            problems.append(issue("unsupported_alias", aid))
        if not any(b.get("id") == alias.get("binding_id") and b.get("owner_id") == owner["id"] for b in registry.get("bindings", [])):
            problems.append(issue("alias_binding_missing", aid))
    return {"schema": "mkar.native-storage-validation/v1", "valid": not problems,
            "issues": problems, "owner_count": len(owners),
            "binding_count": len(registry.get("bindings", [])), "native_credit_added": 0}


def validate_candidate(registry, candidate, check_pins=True):
    result = validate_registry(registry, check_pins=check_pins)
    problems = list(result["issues"])
    if candidate.get("schema") != CANDIDATE_SCHEMA:
        problems.append(issue("wrong_candidate_schema", "candidate"))
    if candidate.get("source_image_sha256") not in {p.get("sha256") for p in registry.get("inputs", [])}:
        problems.append(issue("candidate_source_identity_unpinned", "candidate"))
    bindings = {b["id"]: b for b in registry.get("bindings", [])}
    owners = {o["id"]: o for o in registry.get("owners", [])}
    projection = []
    accesses = candidate.get("accesses", [])
    if not accesses:
        problems.append(issue("candidate_has_no_accesses", "candidate"))
    for index, access in enumerate(accesses):
        subject = access.get("binding_id", f"access:{index}")
        binding = bindings.get(subject)
        if binding is None:
            problems.append(issue("unbound_source_storage", subject))
            continue
        owner = owners.get(binding.get("owner_id"))
        if owner is None:
            continue
        if access.get("source") != binding.get("source"):
            problems.append(issue("candidate_source_range_mismatch", subject))
        if access.get("source", {}).get("image_sha256") != candidate.get("source_image_sha256"):
            problems.append(issue("candidate_mixed_source_identity", subject))
        if access.get("operation") not in {"read", "write"}:
            problems.append(issue("unsupported_access_operation", subject))
        role = owner.get("role", {})
        if role.get("classification") in {"pointer", "handle", "callback", "vtable"} and binding.get("value_type") == "signed_word":
            problems.append(issue("pointer_as_scalar", subject))
        elif role.get("classification") != "scalar":
            problems.append(issue("pointer_scalar_role_unresolved", subject))
        if role.get("source_wide_proved") is not True or not role.get("evidence_refs"):
            problems.append(issue("source_wide_role_proof_missing", subject))
        closure = owner.get("access_closure", {})
        if closure.get("proved") is not True or not closure.get("evidence_refs"):
            problems.append(issue("source_access_alias_closure_missing", subject))
        if owner.get("mapping", {}).get("proved") is not True:
            problems.append(issue("native_owner_mapping_unproved", subject))
        gates=('ownership','abi')
        if candidate.get('purpose','emission_preflight')=='native_admission':
            gates+=('differential','production_integration')
        elif candidate.get('purpose','emission_preflight')!='emission_preflight':
            problems.append(issue('unsupported_candidate_purpose',subject))
        for field in gates:
            gate = owner.get("admission", {}).get(field, {})
            if gate.get("passed") is not True or not gate.get("evidence_refs"):
                problems.append(issue("admission_gate_missing", subject, field))
        projection.append({k: binding[k] for k in ("owner_type", "read_method", "write_method", "failure_type", "value_type")})
    return {"schema": "mkar.native-storage-candidate-validation/v1", "allowed": not problems,
            "issues": problems, "runtime_api_projection": projection if not problems else [],
            "native_credit_added": 0}


def mask_cpp(text):
    """Preserve character offsets/newlines while masking comments and literals."""
    pattern = r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''
    return re.sub(pattern, lambda m: "".join("\n" if c == "\n" else " " for c in m[0]), text)


def balanced(text, start, left="{", right="}"):
    require(start < len(text) and text[start] == left, "missing_balanced_start")
    depth = 0
    for pos in range(start, len(text)):
        if text[pos] == left:
            depth += 1
        elif text[pos] == right:
            depth -= 1
            if not depth:
                return pos + 1
    raise ContractError("unbalanced_cpp")


def reference(path, text, start, end, kind):
    return {"path": str(Path(path).resolve()), "line": text.count("\n", 0, start) + 1,
            "char_start":start,"char_end":end,
            "span_sha256": sha_bytes(text[start:end].encode()), "kind": kind}


def extract_generator(fork):
    """Accept exact literals and the current named-array loop; reject omissions."""
    path = Path(fork) / "recomp/native_typed_v2_main.cpp"
    text = path.read_text(encoding="utf-8")
    contracts = []
    pattern = re.compile(r'session_gp\[0x([0-9A-Fa-f]+)u\]\s*=\s*recomp::NativeFieldContract\{\s*0x([0-9A-Fa-f]+)u\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*recomp::NativeValueType::(\w+)\s*,?\s*\};')
    consumed = []
    for m in pattern.finditer(text):
        require(m[1].lower() == m[2].lower(), "generator_key_contract_address_disagrees")
        contracts.append(dict(address=f"{int(m[1],16):08x}", owner_type=m[3], read_method=m[4],
                              write_method=m[5], failure_type=m[6], value_type=m[7],
                              evidence_refs=[reference(path, text, m.start(), m.end(), "NativeFieldContract literal")]))
        consumed.append((m.start(), m.end()))
    a = re.search(r"static\s+constexpr\s+std::uint32_t\s+kAuditedGpScalars\[\]\s*=\s*\{([\s\S]*?)\};", text)
    # The literal formatter is checked as text to avoid treating arbitrary C++ as evidence.
    loop = re.search(r"for\s*\(const std::uint32_t addr : kAuditedGpScalars\)\s*\{", text)
    require(a and loop, "generator_known_array_loop_missing")
    loop_end = balanced(mask_cpp(text), text.index("{", loop.start()))
    loop_text = text[loop.start():loop_end]
    required = ['session_gp[addr] = recomp::NativeFieldContract{', 'addr, "mka::retail::NativeRetailGameSession",',
                'std::format("record_word_{:06x}", addr),', 'std::format("store_record_word_{:06x}_from_source", addr),',
                '"RetailGameSessionFailure", recomp::NativeValueType::signed_word,']
    normalized = " ".join(loop_text.split())
    expected = " ".join(('for (const std::uint32_t addr : kAuditedGpScalars) { ' + " ".join(required) + ' }; }').split())
    require(normalized == expected, "generator_unsupported_array_binding_loop")
    require(not re.sub(r"0x[0-9a-fA-F]+u|[\s,]", "", a[1]), "generator_unsupported_array_member")
    for addr in re.findall(r"0x([0-9a-fA-F]+)u", a[1]):
        address = int(addr, 16)
        contracts.append(dict(address=f"{address:08x}", owner_type="mka::retail::NativeRetailGameSession",
                              read_method=f"record_word_{address:06x}", write_method=f"store_record_word_{address:06x}_from_source",
                              failure_type="RetailGameSessionFailure", value_type="signed_word",
                              evidence_refs=[reference(path, text, a.start(), a.end(), "audited address array"),
                                             reference(path, text, loop.start(), loop_end, "NativeFieldContract exact loop")]))
    consumed.append((loop.start(), loop_end))
    assignments = list(re.finditer(r"session_gp\[[^]]+\]\s*=", mask_cpp(text)))
    require(all(any(start <= m.start() < end for start,end in consumed) for m in assignments), "unparsed_generator_contract_assignment")
    require(len({x['address'] for x in contracts}) == len(contracts), "duplicate_generator_source_binding")
    return contracts, pin(path)


def extract_method(path, owner_type, method):
    text = Path(path).read_text(encoding="utf-8")
    masked = mask_cpp(text)
    matches = list(re.finditer(r"\b" + re.escape(owner_type.split("::")[-1]) + r"::" + re.escape(method) + r"\s*\(", masked))
    require(len(matches) == 1, "native_accessor_missing_or_overloaded:" + method)
    match = matches[0]
    begin = masked.index("{", match.end())
    end = balanced(masked, begin)
    return text[begin+1:end-1], reference(path,text,match.start(),end,"concrete native accessor body")


def accessor_member(read_body, write_body):
    read = mask_cpp(read_body)
    write = mask_cpp(write_body)
    ident = r"([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)"
    reads = re.findall(r"return\s+(?:std::bit_cast<std::int32_t>\(\s*)?" + ident + r"\s*\)?\s*;", read)
    reads = [x for x in reads if x not in {"true", "false", "nullptr"}]
    writes = re.findall(ident + r"\s*=\s*(?:std::bit_cast<std::uint32_t>\(\s*)?(?:value|mode)\s*\)?\s*;", write)
    require(len(reads) == len(writes) == 1 and reads[0] == writes[0], "unresolved_native_accessor_storage_or_alias")
    require("validate_current_thread" in read and "validate_current_thread" in write, "accessor_lifetime_guard_missing")
    return reads[0]


def records(fork):
    """Bounded declaration parser: unknown class/member forms remain unresolved."""
    found = {}
    for path in sorted((Path(fork)/"runtime/include/mka").glob("*.hpp")):
        text = path.read_text(encoding="utf-8")
        masked = mask_cpp(text)
        for m in re.finditer(r"\b(?:class|struct)\s+(\w+)\s*(?:final\s*)?(?::[^;{}\n]+)?\{", masked):
            start = masked.index("{",m.start()); end = balanced(masked,start)
            body = masked[start+1:end-1]
            if m[1] in found:
                # Ambiguous same-name record cannot resolve automatically.
                found[m[1]] = None
                continue
            members = {}
            # Restrict to simple declarations; nested method/initializer braces
            # do not alter type-name identity, and expressions never become members.
            for d in re.finditer(r"\b(std::(?:u?int(?:8|16|32|64)_t)|float|double|[A-Za-z_]\w*(?:::\w+)*)\s+([^;\n]+);", body):
                type_name, declarations = d[1], d[2]
                for decl in declarations.split(","):
                    dm = re.fullmatch(r"\s*(\w+)\s*(?:\{[^{}]*\}|=\s*[^;]+)?\s*", decl)
                    if dm:
                        members[dm[1]] = dict(type=type_name, evidence=reference(path,text,start+1+d.start(),start+1+d.end(),"typed native field declaration"))
            found[m[1]] = members
    return found


def resolve_declaration(record_map, root_owner, member_path):
    current = root_owner.split("::")[-1]
    refs = []
    terminal_owner = current
    terminal_type = None
    for member in member_path.split("."):
        members = record_map.get(current)
        require(members and member in members, "unresolved_native_member_declaration:"+current+"."+member)
        declaration = members[member]
        refs.append(declaration["evidence"])
        terminal_owner, terminal_type = current, declaration["type"]
        current = terminal_type.split("::")[-1]
    require(terminal_type in NUMERIC, "native_terminal_is_not_proved_numeric_storage")
    width, signed = NUMERIC[terminal_type]
    return dict(root_owner_type=root_owner, owner_type="mka::retail::"+terminal_owner,
                member_path=member_path, cpp_type=terminal_type, width_bytes=width,
                signed=signed, declaration_refs=refs)


def elf_segments(data):
    require(data[:6] == b"\x7fELF\x01\x01", "source_not_little_endian_ELF32")
    ph = struct.unpack_from("<I",data,28)[0]
    size,count = struct.unpack_from("<HH",data,42)
    require(size >= 32 and ph+size*count <= len(data), "invalid_ELF_program_headers")
    result = []
    for i in range(count):
        t,off,v,_,fs,ms,flags,_ = struct.unpack_from("<8I",data,ph+i*size)
        if t == 1:
            require(fs <= ms and off+fs <= len(data), "invalid_ELF_load_segment")
            result.append(dict(file_offset=off,vaddr=v,file_size=fs,memory_size=ms,flags=flags))
    return result


def birth_evidence(data, segments, address, width, elf_ref):
    found = [s for s in segments if s['vaddr'] <= address and address+width <= s['vaddr']+s['memory_size']]
    require(len(found) == 1, "source_birth_segment_ambiguous_or_missing")
    seg = found[0]
    if address >= seg['vaddr']+seg['file_size']:
        return dict(kind="pt_load_zero_fill", width_bytes=width, segment=seg,
                    initialized_data_sha256=sha_bytes(bytes(width)), evidence_refs=[elf_ref])
    require(address+width <= seg['vaddr']+seg['file_size'], "source_birth_crosses_file_zero_boundary")
    offset = seg['file_offset']+address-seg['vaddr']
    return dict(kind="file_backed",width_bytes=width,segment=seg,file_offset=offset,
                initialized_data_sha256=sha_bytes(data[offset:offset+width]), evidence_refs=[elf_ref])


def bounded_direct_gp(data,segments,addresses,gp=0x6540f0,lo=0x100000,hi=0x54de80):
    widths = {0x20:1,0x24:1,0x28:1,0x21:2,0x25:2,0x29:2,0x23:4,0x27:4,0x2b:4,0x31:4,0x39:4,0x37:8,0x3f:8,0x1e:16,0x1f:16}
    names = {0x20:'LB',0x24:'LBU',0x28:'SB',0x21:'LH',0x25:'LHU',0x29:'SH',0x23:'LW',0x27:'LWU',0x2b:'SW',0x31:'LWC1',0x39:'SWC1',0x37:'LD',0x3f:'SD',0x1e:'LQ',0x1f:'SQ'}
    hits = {a:[] for a in addresses}
    overlaps = []
    for seg in segments:
        if not seg['flags']&1:
            continue
        for delta in range(0,seg['file_size']-3,4):
            pc=seg['vaddr']+delta
            if not lo <= pc < hi:
                continue
            w=struct.unpack_from('<I',data,seg['file_offset']+delta)[0];op=w>>26
            if (w>>21)&31 != 28 or op not in widths:
                continue
            imm=w&65535;imm=imm-65536 if imm&32768 else imm;addr=(gp+imm)&0xffffffff
            row=dict(pc=f'{pc:08x}',opcode=names[op],width_bytes=widths[op],access_address=f'{addr:08x}',
                     instruction_sha256=sha_bytes(struct.pack('<I',w)))
            if addr in hits:
                hits[addr].append(row)
            for a in addresses:
                if a < addr+widths[op] and addr < a+4 and (addr != a or widths[op] != 4):
                    overlaps.append(dict(owner_address=f'{a:08x}',**row))
    return hits, overlaps


def build_registry(parent, audit_path):
    parent=Path(parent).resolve();fork=parent/'external/forks/ps2-native-recomp'
    elf=parent/'research/inputs/SLUS_214.10';elf_ref=pin(elf)
    require(elf_ref['sha256'] == ELF_SHA, "retail_ELF_identity_mismatch")
    data=elf.read_bytes();segments=elf_segments(data)
    contracts,generator_pin=extract_generator(fork)
    audit_path=Path(audit_path).resolve();audit=json.loads(audit_path.read_text(encoding='utf-8'))
    require(audit.get('schema') == 'mkar.scalar-identity.bounded-audit.v1' and audit.get('elf',{}).get('sha256')==ELF_SHA, 'scalar_audit_identity_mismatch')
    require(audit.get('field_count')==72 and audit.get('independent_native_fields')==71, 'scalar_audit_shape_changed')
    record_map=records(fork);session=fork/'runtime/src/native/retail_game_session.cpp'
    owners=[];bindings=[];aliases=[];inputs=[elf_ref,generator_pin,pin(audit_path),pin(session),pin(__file__)]
    by_audit={x['address']:x for x in audit['fields']}
    hits,overlaps=bounded_direct_gp(data,segments,[int(c['address'],16)for c in contracts])
    for c in contracts:
        read,read_ref=extract_method(session,c['owner_type'],c['read_method'])
        write,write_ref=extract_method(session,c['owner_type'],c['write_method'])
        member=accessor_member(read,write)
        native=resolve_declaration(record_map,c['owner_type'],member)
        source=dict(image_sha256=ELF_SHA,module='SLUS_214.10',kind='global',address=c['address'],width_bytes=4)
        oid='storage:'+c['address'];bid='SLUS_214.10:global:'+c['address']
        evidence=c['evidence_refs']+[read_ref,write_ref]+native['declaration_refs']
        scope=by_audit.get(c['address'])
        if scope:
            require(len(scope['direct_gp_sites'])==len(hits[int(c['address'],16)]),'bounded_audit_site_count_changed:'+c['address'])
            for old,new in zip(scope['direct_gp_sites'],hits[int(c['address'],16)]):
                require((old['pc'],old['opcode'],old['width'],old['instruction_sha256'])==(new['pc'],new['opcode'],new['width_bytes'],new['instruction_sha256']),'bounded_audit_site_identity_changed')
        owners.append(dict(id=oid,source=source,native=native,birth=birth_evidence(data,segments,int(c['address'],16),4,elf_ref),
                           mapping=dict(proved=True,evidence_refs=evidence,scope='literal generator binding -> concrete guarded read/write bodies -> actual typed declaration'),
                           role=dict(classification='unresolved',source_wide_proved=False,evidence_refs=[],
                                     unresolved=['loaded scalar versus pointer/handle role','full reaching definitions and caller/consumer semantics']),
                           access_closure=dict(proved=False,evidence_refs=[],unresolved=['absolute and indirect accesses','cross-call aliases','whole-source access-width and lifetime closure']),
                           bounded_access_evidence=dict(scope='bounded static direct-GP instruction candidates only; executable PT_LOAD includes data',
                                                        candidate_interval=['00100000','0054de80'],sites=hits[int(c['address'],16)],
                                                        source_wide_proof=False),admission={},native_credit_added=0))
        bindings.append(dict(id=bid,source=source,owner_id=oid,**{k:c[k] for k in ('owner_type','read_method','write_method','failure_type','value_type')},evidence_refs=evidence))
        if scope and scope.get('existing_owner_alias'):
            require(scope['existing_owner_alias']=='NativeRetailAuxiliaryTexture.gate_word_' and member=='auxiliary_texture_.gate_word_', 'existing_owner_alias_not_concrete_or_supported')
            aux=fork/'runtime/src/native/retail_auxiliary_texture.cpp'
            abody,aref=extract_method(aux,'NativeRetailAuxiliaryTexture','store_gate_from_source')
            obody,oref=extract_method(aux,'NativeRetailAuxiliaryTexture','observe')
            require(re.search(r'\bgate_word_\s*=\s*value\s*;',mask_cpp(abody)) and 'gate_word_' in mask_cpp(obody),'existing_owner_gate_evidence_missing')
            aliases.append(dict(id='existing-auxiliary-texture-gate',owner_id=oid,binding_id=bid,source=source,
                                basis='same_storage_concrete_accessors',resolved_member_path=member,
                                existing_owner_api='NativeRetailAuxiliaryTexture.store_gate_from_source/observe',
                                evidence_refs=[aref,oref,read_ref,write_ref]))
    input_paths={p['path'] for p in inputs}
    for obj in owners:
        for ref in obj['native']['declaration_refs']:
            if ref['path'] not in input_paths:
                inputs.append(pin(ref['path']));input_paths.add(ref['path'])
    for alias in aliases:
        for ref in alias['evidence_refs']:
            if ref['path'] not in input_paths:
                inputs.append(pin(ref['path']));input_paths.add(ref['path'])
    registry=dict(schema=SCHEMA,inputs=inputs,owners=owners,bindings=bindings,aliases=aliases,
                  bounded_width_conflicts=overlaps,scope={'generator_contracts':'all parsed session_gp assignments in pinned generator source',
                  'whole_source_semantic_proof':False,'native_declaration_parser':'bounded simple numeric/member declarations; unsupported syntax refuses',
                  'struct_contracts':'validator supports image-pinned structure identity + byte offset; no unproved struct recovery inferred',
                  'automatic_owner_guessing':False},native_credit_added=0)
    # Actual observed conflicts must be structural failures, never a report-only warning.
    for o in owners:
        bad=[x for x in overlaps if x['owner_address']==o['source']['address']]
        if bad:
            o['width_conflicts']=bad
    return registry


def corpus_report(registry):
    validations=[]
    for b in registry['bindings']:
        candidate=dict(schema=CANDIDATE_SCHEMA,source_image_sha256=b['source']['image_sha256'],
                       accesses=[dict(binding_id=b['id'],source=b['source'],operation='read')])
        result=validate_candidate(registry,candidate,check_pins=False)
        validations.append(dict(binding_id=b['id'],allowed=result['allowed'],issues=result['issues']))
    counter=Counter(i['code'] for v in validations for i in v['issues'])
    return dict(schema='mkar.native-storage-corpus-report/v1',registry_validation=validate_registry(registry),
                counts=dict(owners=len(registry['owners']),bindings=len(registry['bindings']),
                            concrete_existing_owner_aliases=len(registry['aliases']),
                            bounded_direct_gp_sites=sum(len(o['bounded_access_evidence']['sites'])for o in registry['owners']),
                            bounded_width_conflicts=len(registry['bounded_width_conflicts']),
                            candidate_preflights_allowed=sum(v['allowed']for v in validations),candidate_preflights_refused=sum(not v['allowed']for v in validations)),
                blocker_counts=dict(sorted(counter.items())),bindings=validations,native_credit_added=0,
                limits=['No source-wide semantic identity, pointer-role or alias closure supplied by this bounded evidence.',
                        'No candidate C++ emitted, no native admission or production claim.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    build=sub.add_parser('build');build.add_argument('--parent',required=True,type=Path);build.add_argument('--audit',required=True,type=Path);build.add_argument('--out',required=True,type=Path)
    check=sub.add_parser('validate');check.add_argument('--registry',required=True,type=Path);check.add_argument('--candidate',type=Path);check.add_argument('--out',required=True,type=Path)
    a=parser.parse_args()
    try:
        if a.command=='build':
            registry=build_registry(a.parent,a.audit);write_json(a.out/'native_storage_registry.json',registry)
            report=corpus_report(registry);write_json(a.out/'native_storage_corpus_report.json',report)
            print(json.dumps(dict(registry=str(a.out/'native_storage_registry.json'),**report['counts'],structurally_valid=report['registry_validation']['valid'])))
            return 0 if report['registry_validation']['valid'] else 2
        registry=json.loads(a.registry.read_text(encoding='utf-8'))
        if a.candidate:
            result=validate_candidate(registry,json.loads(a.candidate.read_text(encoding='utf-8')))
            passed=result['allowed']
        else:
            result=validate_registry(registry);passed=result['valid']
        write_json(a.out,result);print(json.dumps(dict(path=str(a.out),passed=passed,issues=len(result['issues']))));return 0 if passed else 2
    except (ContractError,OSError,KeyError,ValueError,TypeError) as e:
        print(json.dumps(dict(status='REFUSED',reason=str(e))));return 2


if __name__=='__main__':
    sys.exit(main())
