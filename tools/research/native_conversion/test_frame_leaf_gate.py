"""Falsify the reviewed production leaf and actual COFF object identity gate."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct
try:
    from . import frame_leaf_gate as subject
except ImportError:
    import frame_leaf_gate as subject


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fork", type=Path, required=True)
    parser.add_argument("--production-object", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(); out = args.out.resolve()
    subject.gate.need(out.drive.lower() == "d:", "OUTPUT_NOT_D"); out.mkdir(parents=True, exist_ok=False)
    cpp_path = args.fork / "runtime/src/native/retail_renderer_frames.cpp"
    hpp_path = args.fork / "runtime/include/mka/retail_renderer_frames.hpp"
    cpp, hpp = cpp_path.read_text(), hpp_path.read_text()
    controls = []
    subject.source_contract(cpp, hpp); controls.append({"name": "actual_canonical_reviewed_leaf", "result": "PASS"})
    def refuse(name, changed_cpp=cpp, changed_hpp=hpp):
        try: subject.source_contract(changed_cpp, changed_hpp)
        except subject.gate.Refusal as error: controls.append({"name": name, "result": "REJECTED", "reason": str(error)})
        else: raise AssertionError("accepted plant:" + name)
    refuse("old_next_previous_write_order", cpp.replace("root->dirty_next=dirty_first_;root->dirty_previous=nullptr;", "root->dirty_previous=nullptr;root->dirty_next=dirty_first_;", 1))
    refuse("omit_same_final_state_selected_flag_store", cpp.replace("node->flags=static_cast<std::uint8_t>(node->flags|0x0cu);", "", 1))
    refuse("return_root_instead_of_selected", cpp.replace("mark_record(node.get());return frame;", "mark_record(node.get());return handle(node->root);", 1))
    refuse("bool_decorated_as_typed_return", cpp.replace("mark_record(node.get());return frame;", "mark_record(node.get());return {};", 1))
    refuse("wide_flag_store", cpp.replace("root->flags=static_cast<std::uint8_t>(root->flags|3u);", "root->flags=static_cast<std::uint32_t>(root->flags|3u);", 1))
    refuse("opaque_original_address_window", cpp.replace("auto* root=node->root;", "auto* root=node->root;read_bytes(0x69f34c);", 1))
    refuse("unrelated_object_callback", cpp.replace("auto* root=node->root;", "auto* root=node->root;synchronize_dirty();", 1))
    refuse("lifetime_check_bypass", cpp.replace("if(!lease||!lease->validate_current_thread(sf))", "if(false)", 1))
    refuse("foreign_owner_check_bypass", cpp.replace("if(frame.owner_.lock().get()!=this)", "if(false)", 1))
    refuse("callout_during_admission", cpp.replace("f={};\n if(std::this_thread::get_id()!=thread_)", "f={};arbitrary_callback();\n if(std::this_thread::get_id()!=thread_)", 1))
    raw = args.production_object.read_bytes(); original = subject.coff_executable_contract(raw)
    mutated = bytearray(raw); count = struct.unpack_from("<H", raw, 2)[0]
    for index in range(count):
        at = 20 + 40 * index
        if struct.unpack_from("<I", raw, at + 36)[0] & 0x20000000 and struct.unpack_from("<I", raw, at + 16)[0]:
            data = struct.unpack_from("<I", raw, at + 20)[0]; mutated[data] ^= 1; break
    subject.gate.need(subject.coff_executable_contract(mutated) != original, "STALE_CODE_PLANT_MISSED")
    controls.append({"name": "stale_machine_code_same_symbols", "result": "REJECTED"})
    # A changed relocation target can preserve every raw instruction byte.
    changed = bytearray(raw); found = False
    for index in range(count):
        at = 20 + 40 * index
        if struct.unpack_from("<I", raw, at + 36)[0] & 0x20000000 and struct.unpack_from("<H", raw, at + 32)[0]:
            relocation = struct.unpack_from("<I", raw, at + 24)[0]
            kind = struct.unpack_from("<H", raw, relocation + 8)[0]
            struct.pack_into("<H", changed, relocation + 8, kind ^ 1); found = True; break
    subject.gate.need(found and subject.coff_executable_contract(changed) != original, "STALE_RELOCATION_PLANT_MISSED")
    controls.append({"name": "stale_relocation_preserves_instruction_bytes", "result": "REJECTED"})
    data_plant = bytearray(raw); changed_data = False
    for index in range(count):
        at = 20 + 40 * index; flags = struct.unpack_from("<I", raw, at + 36)[0]
        size, begin = struct.unpack_from("<II", raw, at + 16)
        if flags & 0x40000000 and not flags & 0x20000000 and size and begin:
            data_plant[begin] ^= 1; changed_data = True; break
    subject.gate.need(changed_data and subject.coff_executable_contract(data_plant) == original, "CONSTANT_DATA_PLANT_CHANGED_CODE")
    subject.gate.need(subject.coff_normalized_object(data_plant) != subject.coff_normalized_object(raw), "STALE_CONSTANT_DATA_PLANT_MISSED")
    controls.append({"name": "stale_constant_data_same_code_symbols_and_ABI", "result": "REJECTED"})
    archive = next((parent / "libmka_native_retail_startup.a" for parent in args.production_object.parents if (parent / "libmka_native_retail_startup.a").is_file()), None)
    subject.gate.need(archive is not None, "REAL_FRAME_ARCHIVE_MISSING")
    archive_raw = archive.read_bytes()
    subject.gate.need(subject.archive_member(archive_raw, args.production_object.name) == raw, "ACTUAL_ARCHIVE_OBJECT_DIFFERENCE")
    controls.append({"name": "actual_archive_member_identity", "result": "PASS"})
    start = archive_raw.find(raw); subject.gate.need(start >= 0 and archive_raw.find(raw, start + 1) < 0, "ARCHIVE_OBJECT_NOT_UNIQUE")
    planted = bytearray(archive_raw); planted[start:start + len(raw)] = mutated
    subject.gate.need(subject.archive_member(planted, args.production_object.name) != raw, "STALE_ARCHIVE_PLANT_MISSED")
    controls.append({"name": "stale_archive_member_same_name", "result": "REJECTED"})
    evidence = subject.gate.Evidence()
    for path in (__file__, subject.__file__, cpp_path, hpp_path, args.production_object, archive): evidence.pin(path)
    result = {"schema": "mkar.native-frame-leaf-gate-tests/v1", "status": "PASS", "controls": controls, "inputs": evidence.inputs, "native_credit_delta": 0}
    subject.gate.json_write(out / "TESTS.json", result)
    print(json.dumps({"status": "PASS", "controls": len(controls)}))
    return 0


if __name__ == "__main__": raise SystemExit(main())
