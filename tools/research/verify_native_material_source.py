"""Join saved Ghidra material/light listings to the pinned retail ELF.

Read-only evidence production; no game execution, matching, ownership or native
admission. A split body remains partial, regardless of its reported byte count.
All generated evidence is written to a fresh D: directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

ELF_SHA256 = "a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f"
ENTRIES = (
    "001af0e0", "001be8c0", "001cb4d0", "001cb630", "001cd360",
    "001cf6d0", "001cfca0", "001cfd00", "001cfe10", "001d2670",
    "001d2da0", "001d56b0", "001d5760", "00213620", "002136d0",
    "00218dc0", "003021e0", "00302260", "003025f0", "003028f0",
    "00302c30", "00302fb0", "00304730", "00304eb0", "00305460",
    "00306ae0", "00307730",
)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pin(path):
    return {"path": str(path), "sha256": digest(path.read_bytes())}


def join(elf, directory):
    data = elf.read_bytes()
    need(digest(data) == ELF_SHA256, "pinned retail ELF identity")
    need(data[:7] == b"\x7fELF\x01\x01\x01", "ELF32 little endian")
    offset = struct.unpack_from("<I", data, 28)[0]
    width, count = struct.unpack_from("<HH", data, 42)
    need(width == 32 and offset + width * count <= len(data), "program header extent")
    segments = []
    for index in range(count):
        kind, position, vma, _, size, memory, flags, _ = struct.unpack_from("<8I", data, offset + width * index)
        if kind == 1:
            need(position + size <= len(data) and memory >= size, "file-backed segment extent")
            segments.append(dict(offset=position, vaddr=vma, filesz=size, memsz=memory, flags=flags))

    def original(pc, size):
        matches = [row for row in segments if row["vaddr"] <= pc and
                   size <= row["filesz"] - (pc - row["vaddr"])]
        need(len(matches) == 1, "unique file-backed original range")
        position = matches[0]["offset"] + pc - matches[0]["vaddr"]
        return data[position:position + size], position

    bodies = []
    for entry in ENTRIES:
        path = directory / ("ins_" + entry + ".json")
        document = json.loads(path.read_bytes())
        meta, listing = document["meta"], document["listing"]
        need(meta["address"] == entry and not listing["has_more"], "complete exported listing identity")
        start, end = int(meta["body_start"], 16), int(meta["body_end"], 16) + 1
        need(start == int(entry, 16) and start % 4 == end % 4 == 0 and end > start, "body extent")
        instructions = listing["items"]
        need(len(instructions) == listing["total"], "listing count")
        addresses = set()
        for instruction in instructions:
            pc = int(instruction["address"], 16)
            raw = bytes.fromhex(instruction["bytes"])
            need(start <= pc < end and pc % 4 == 0 and pc not in addresses and len(raw) == 4,
                 "unique aligned instruction within body")
            need(original(pc, 4)[0] == raw, "original instruction mismatch at " + instruction["address"])
            addresses.add(pc)
        need(meta["body_size"] == len(addresses) * 4, "reported body size joins actual ranges")
        gaps = [f"{pc:08x}" for pc in range(start, end, 4) if pc not in addresses]
        raw, position = original(start, end - start)
        bodies.append(dict(entry=entry, start=f"{start:08x}", end_exclusive=f"{end:08x}",
                           span_bytes=len(raw), listed_bytes=len(instructions) * 4,
                           full_contiguous_body=not gaps, omitted_pcs=gaps, sha256=digest(raw),
                           file_offset=position, listing=pin(path),
                           words=[dict(pc=row["address"], le_hex=row["bytes"],
                                       assembly=row["instruction"]) for row in instructions]))

    table, position = original(0x5a3fc0, 6 * 6 * 4)
    values = struct.unpack("<36i", table)
    need(values[3 * 6 + 2] == 0x44 and values[1 * 6 + 2] == 0x48,
         "original source-alpha/inverse-source-alpha and additive table cells")
    return dict(schema="mkar.material-light.original-words.v1", elf=pin(elf), segments=segments,
                bodies=bodies, complete_bodies=sum(row["full_contiguous_body"] for row in bodies),
                partial_bodies=sum(not row["full_contiguous_body"] for row in bodies),
                listed_words=sum(len(row["words"]) for row in bodies),
                blend_table=dict(vma="005a3fc0", file_offset=position, sha256=digest(table),
                                 le_hex=table.hex(), rows=[list(values[i:i + 6]) for i in range(0, 36, 6)],
                                 index="destination*6+source; 0/1/2/3/4/5 = zero/one/srcA/invSrcA/dstA/invDstA"),
                limits=["Original-word identity is not instruction semantics, source matching or equivalence.",
                        "1AF0E0 is a split Ghidra body. Its omitted PCs remain explicit; selected objdump blocks are separate evidence.",
                        "Draw selection, VU arithmetic, effect flags, ABI and gameplay require caller/consumer proof."],
                native_credit_added=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--elf", type=Path, required=True)
    parser.add_argument("--listings", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    need(out.drive.upper() == "D:" and not out.exists(), "fresh D: output")
    result = join(args.elf.resolve(), args.listings.resolve())
    out.mkdir(parents=True)
    (out / "RESULT.json").write_text(json.dumps(result, indent=2) + "\n", newline="\n")
    print(json.dumps({key: result[key] for key in ("complete_bodies", "partial_bodies", "listed_words", "native_credit_added")}))


if __name__ == "__main__":
    main()
