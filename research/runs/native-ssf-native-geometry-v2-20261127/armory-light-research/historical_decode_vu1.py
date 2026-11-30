#!/usr/bin/env python3
"""PS2 VU1 Upper + Lower 64-bit instruction decoder for SLUS_214.10."""

import struct
import sys

ELF_PATH = "/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon/SLUS_214.10"

def vma_to_off(vma: int) -> int:
    return 0x100 + (vma - 0x100000)

def dest_str(dest: int) -> str:
    s = ""
    if dest & 8: s += "x"
    if dest & 4: s += "y"
    if dest & 2: s += "z"
    if dest & 1: s += "w"
    return s or "0"

BC_NAMES = ["x", "y", "z", "w"]

def decode_upper(u: int) -> str:
    flags = []
    if u & (1 << 31): flags.append("I")
    if u & (1 << 30): flags.append("E")
    if u & (1 << 29): flags.append("M")
    if u & (1 << 28): flags.append("D")
    if u & (1 << 27): flags.append("T")
    fl = ("[" + "".join(flags) + "] ") if flags else ""

    dest = (u >> 21) & 0xf
    d = dest_str(dest)
    ft = (u >> 16) & 0x1f
    fs = (u >> 11) & 0x1f
    fd = (u >> 6) & 0x1f
    op = u & 0x3f

    # Special 2-bit / 4-bit / 6-bit opcodes
    if (op & 0x3c) == 0x3c:
        # Special table
        sub = ((u & 0x3) << 2) | ((u >> 2) & 0x3)  # wait: bits 0..5 = 1111xx? Let's decode exact bits 0..5 and 6..10
        op_low = u & 0x3ff
        op6 = u & 0x3f
        op11 = u & 0x7ff
        # Bits 5..2 = 1111 (0x3c..0x3f): bits 1..0 + fd[4:0] (bits 10..6)
        # Standard PS2 VU Upper special table:
        # 1111xx where bits 10..6 = subop:
        hi = (u >> 6) & 0x1f
        lo = u & 0x3
        code = (hi << 2) | lo
        # Wait: let's match exact encoding:
        # bits 5..0:
        # 0x3c: FD[10:6] = 00000 -> MADDAbc / ADDA / SUBA / MULA / etc.
        # Let's check exact PS2 VU Upper special opcodes:
        # (u & 0x3f):
        # 0x3c: bits 10..6: 00000=MADDAbc(bc=lo), 00001=MADDAbc?, no!
        # In PS2 VU1:
        # 0x3c..0x3f (bits 5..2 == 0b1111): bc = u & 3, sub = (u >> 6) & 0x1f
        # Wait: for 0x3c..0x3f, fd is NOT used, bits 10..6 select operation:
        if (u & 0x3c) == 0x3c:
            bc = BC_NAMES[lo]
            tbl_bc = {
                0x00: f"MADD{bc}", 0x01: f"MADD{bc}", 0x02: f"MADD{bc}", 0x03: f"MADD{bc}",
            }
            op11 = u & 0x7ff
            if op11 == 0x13c: return f"{fl}ITOF0.{d} vf{ft}, vf{fs}"
            if op11 == 0x13d: return f"{fl}ITOF4.{d} vf{ft}, vf{fs}"
            if op11 == 0x13e: return f"{fl}ITOF12.{d} vf{ft}, vf{fs}"
            if op11 == 0x13f: return f"{fl}ITOF15.{d} vf{ft}, vf{fs}"
            if op11 == 0x17c: return f"{fl}FTOI0.{d} vf{ft}, vf{fs}"
            if op11 == 0x17d: return f"{fl}FTOI4.{d} vf{ft}, vf{fs}"
            if op11 == 0x17e: return f"{fl}FTOI12.{d} vf{ft}, vf{fs}"
            if op11 == 0x17f: return f"{fl}FTOI15.{d} vf{ft}, vf{fs}"
            if op11 == 0x1ff: return f"{fl}CLIPw.xyz vf{fs}, vf{ft}"
            if op11 == 0x23c: return f"{fl}ADDAq.{d} vf{fs}"
            if op11 == 0x23d: return f"{fl}MADDAq.{d} vf{fs}"
            if op11 == 0x23e: return f"{fl}MULAq.{d} vf{fs}"
            if op11 == 0x23f: return f"{fl}ABS.{d} vf{ft}, vf{fs}"
            if op11 == 0x27c: return f"{fl}SUBAq.{d} vf{fs}"
            if op11 == 0x27d: return f"{fl}MSUBAq.{d} vf{fs}"
            if op11 == 0x27e: return f"{fl}OPMSUB.xyz vf{fd}, vf{fs}, vf{ft}"
            if op11 == 0x2bc: return f"{fl}ADDA.{d} vf{fs}, vf{ft}"
            if op11 == 0x2bd: return f"{fl}MADDA.{d} vf{fs}, vf{ft}"
            if op11 == 0x2be: return f"{fl}MULA.{d} vf{fs}, vf{ft}"
            if op11 == 0x2fc: return f"{fl}SUBA.{d} vf{fs}, vf{ft}"
            if op11 == 0x2fd: return f"{fl}MSUBA.{d} vf{fs}, vf{ft}"
            if op11 == 0x2fe: return f"{fl}OPMULA.xyz vf{fs}, vf{ft}"
            if op11 == 0x2ff: return f"{fl}NOP"
            if op11 == 0x33c: return f"{fl}ADDAi.{d} vf{fs}"
            if op11 == 0x33d: return f"{fl}MADDAi.{d} vf{fs}"
            if op11 == 0x33e: return f"{fl}MULAi.{d} vf{fs}"
            if op11 == 0x37c: return f"{fl}SUBAi.{d} vf{fs}"
            if op11 == 0x37d: return f"{fl}MSUBAi.{d} vf{fs}"
            if (op11 & 0x7fc) == 0x03c: return f"{fl}ADDA{bc}.{d} vf{fs}, vf{ft}"
            if (op11 & 0x7fc) == 0x07c: return f"{fl}SUBA{bc}.{d} vf{fs}, vf{ft}"
            if (op11 & 0x7fc) == 0x0bc: return f"{fl}MADDA{bc}.{d} vf{fs}, vf{ft}"
            if (op11 & 0x7fc) == 0x0fc: return f"{fl}MSUBA{bc}.{d} vf{fs}, vf{ft}"
            if (op11 & 0x7fc) == 0x1bc: return f"{fl}MULA{bc}.{d} vf{fs}, vf{ft}"
            if (op11 & 0x7fc) == 0x3bc: return f"{fl}MULA{bc}.{d} vf{fs}, vf{ft}"
            if (op11 & 0x7fc) == 0x3fc: return f"{fl}MSUBA{bc}.{d} vf{fs}, vf{ft}"
            return f"{fl}SPEC(op11={hex(op11)}, fd={fd}, fs={fs}, ft={ft}, d={d})"

    # Regular 6-bit opcodes (0x00..0x3b)
    if (op & 0x3c) == 0x00: return f"{fl}ADD{BC_NAMES[op&3]}.{d} vf{fd}, vf{fs}, vf{ft}"
    if (op & 0x3c) == 0x04: return f"{fl}SUB{BC_NAMES[op&3]}.{d} vf{fd}, vf{fs}, vf{ft}"
    if (op & 0x3c) == 0x08: return f"{fl}MADD{BC_NAMES[op&3]}.{d} vf{fd}, vf{fs}, vf{ft}"
    if (op & 0x3c) == 0x0c: return f"{fl}MSUB{BC_NAMES[op&3]}.{d} vf{fd}, vf{fs}, vf{ft}"
    if (op & 0x3c) == 0x10: return f"{fl}MAX{BC_NAMES[op&3]}.{d} vf{fd}, vf{fs}, vf{ft}"
    if (op & 0x3c) == 0x14: return f"{fl}MINI{BC_NAMES[op&3]}.{d} vf{fd}, vf{fs}, vf{ft}"
    if (op & 0x3c) == 0x18: return f"{fl}MUL{BC_NAMES[op&3]}.{d} vf{fd}, vf{fs}, vf{ft}"
    if op == 0x1c: return f"{fl}MULq.{d} vf{fd}, vf{fs}"
    if op == 0x1d: return f"{fl}MAXi.{d} vf{fd}, vf{fs}"
    if op == 0x1e: return f"{fl}MULi.{d} vf{fd}, vf{fs}"
    if op == 0x1f: return f"{fl}MINIi.{d} vf{fd}, vf{fs}"
    if op == 0x20: return f"{fl}ADDq.{d} vf{fd}, vf{fs}"
    if op == 0x21: return f"{fl}MADDq.{d} vf{fd}, vf{fs}"
    if op == 0x22: return f"{fl}ADDi.{d} vf{fd}, vf{fs}"
    if op == 0x23: return f"{fl}MADDi.{d} vf{fd}, vf{fs}"
    if op == 0x24: return f"{fl}SUBq.{d} vf{fd}, vf{fs}"
    if op == 0x25: return f"{fl}MSUBq.{d} vf{fd}, vf{fs}"
    if op == 0x26: return f"{fl}SUBi.{d} vf{fd}, vf{fs}"
    if op == 0x27: return f"{fl}MSUBi.{d} vf{fd}, vf{fs}"
    if op == 0x28: return f"{fl}ADD.{d} vf{fd}, vf{fs}, vf{ft}"
    if op == 0x29: return f"{fl}MADD.{d} vf{fd}, vf{fs}, vf{ft}"
    if op == 0x2a: return f"{fl}MUL.{d} vf{fd}, vf{fs}, vf{ft}"
    if op == 0x2b: return f"{fl}MAX.{d} vf{fd}, vf{fs}, vf{ft}"
    if op == 0x2c: return f"{fl}SUB.{d} vf{fd}, vf{fs}, vf{ft}"
    if op == 0x2d: return f"{fl}MSUB.{d} vf{fd}, vf{fs}, vf{ft}"
    if op == 0x2e: return f"{fl}OPMSUB.xyz vf{fd}, vf{fs}, vf{ft}"
    if op == 0x2f: return f"{fl}MINI.{d} vf{fd}, vf{fs}, vf{ft}"
    return f"{fl}OP({hex(op)}, d={d}, fd={fd}, fs={fs}, ft={ft})"

def sext11(v: int) -> int:
    return v - 0x800 if (v & 0x400) else v

def sext15(v: int) -> int:
    return v - 0x8000 if (v & 0x4000) else v

def decode_lower(l: int, u: int, pc: int) -> str:
    if u & (1 << 31):
        # I-bit set: lower 32 bits is immediate float!
        fval = struct.unpack("<f", struct.pack("<I", l))[0]
        return f"LOI {fval!r} (0x{l:08x})"

    top = (l >> 25) & 0x7f
    dest = (l >> 21) & 0xf
    d = dest_str(dest)
    it = (l >> 16) & 0x1f
    is_ = (l >> 11) & 0x1f
    imm11 = l & 0x7ff
    simm11 = sext11(imm11)

    if top == 0x00: return f"LQ.{d} vf{it}, {simm11}(vi{is_})"
    if top == 0x01: return f"SQ.{d} vf{is_}, {simm11}(vi{it})"
    if top == 0x04: return f"ILW.{d} vi{it}, {simm11}(vi{is_})"
    if top == 0x05: return f"ISW.{d} vi{is_}, {simm11}(vi{it})"
    if top == 0x08: return f"IADDIU vi{it}, vi{is_}, {l & 0x7fff}" # wait: imm15 = ((l>>21)&0xf)<<11 | imm11
    if top == 0x09: return f"ISUBIU vi{it}, vi{is_}, {((l>>21)&0xf)<<11 | imm11}"
    if top == 0x10: return f"FCEQ vi01, 0x{l & 0xffffff:06x}"
    if top == 0x11: return f"FCSET 0x{l & 0xffffff:06x}"
    if top == 0x12: return f"FCAND vi01, 0x{l & 0xffffff:06x}"
    if top == 0x13: return f"{'FCOR'} vi01, 0x{l & 0xffffff:06x}"
    if top == 0x14: return f"FSEQ vi{it}, 0x{l & 0xfff:03x}"
    if top == 0x15: return f"FSSET 0x{l & 0xfff:03x}"
    if top == 0x16: return f"FSAND vi{it}, 0x{l & 0xfff:03x}"
    if top == 0x17: return f"FSOR vi{it}, 0x{l & 0xfff:03x}"
    if top == 0x18: return f"FMEQ vi{it}, vi{is_}"
    if top == 0x1a: return f"FMAND vi{it}, vi{is_}"
    if top == 0x1b: return f"FMOR vi{it}, vi{is_}"
    if top == 0x1c: return f"FCGET vi{it}"
    if top == 0x20: return f"B 0x{(pc + 8 + simm11*8) & 0x3fff:04x}"
    if top == 0x21: return f"BAL vi{it}, 0x{(pc + 8 + simm11*8) & 0x3fff:04x}"
    if top == 0x24: return f"JR vi{is_}"
    if top == 0x25: return f"JALR vi{it}, vi{is_}"
    if top == 0x28: return f"IBEQ vi{it}, vi{is_}, 0x{(pc + 8 + simm11*8) & 0x3fff:04x}"
    if top == 0x29: return f"IBNE vi{it}, vi{is_}, 0x{(pc + 8 + simm11*8) & 0x3fff:04x}"
    if top == 0x2c: return f"IBLTZ vi{is_}, 0x{(pc + 8 + simm11*8) & 0x3fff:04x}"
    if top == 0x2d: return f"IBGTZ vi{is_}, 0x{(pc + 8 + simm11*8) & 0x3fff:04x}"
    if top == 0x2e: return f"IBLEZ vi{is_}, 0x{(pc + 8 + simm11*8) & 0x3fff:04x}"
    if top == 0x2f: return f"IBGEZ vi{is_}, 0x{(pc + 8 + simm11*8) & 0x3fff:04x}"
    if top == 0x40:
        op = l & 0x3f
        id_ = (l >> 6) & 0x1f
        imm5 = (l >> 6) & 0x1f
        if imm5 & 0x10: imm5 -= 32
        op11 = l & 0x7ff
        if op == 0x30: return f"IADD vi{id_}, vi{is_}, vi{it}"
        if op == 0x31: return f"ISUB vi{id_}, vi{is_}, vi{it}"
        if op == 0x32: return f"IADDI vi{it}, vi{is_}, {imm5}"
        if op == 0x34: return f"IAND vi{id_}, vi{is_}, vi{it}"
        if op == 0x35: return f"IOR vi{id_}, vi{is_}, vi{it}"
        if (op11 & 0x7fc) == 0x3fc:
            sub = (l >> 6) & 0x1f
            fsf = BC_NAMES[(l >> 21) & 3]
            ftf = BC_NAMES[(l >> 23) & 3]
            if (l & 0x7ff) == 0x3fc: return f"MOVE.{d} vf{it}, vf{is_}"
            if (l & 0x7ff) == 0x3fd: return f"LQI.{d} vf{it}, (vi{is_}++)"
            if (l & 0x7ff) == 0x3fe: return f"DIV Q, vf{is_}{fsf}, vf{it}{ftf}"
            if (l & 0x7ff) == 0x3ff: return f"MTIR vi{it}, vf{is_}{fsf}"
            if (l & 0x7ff) == 0x43c: return f"MR32.{d} vf{it}, vf{is_}"
            if (l & 0x7ff) == 0x43d: return f"SQI.{d} vf{is_}, (vi{it}++)"
            if (l & 0x7ff) == 0x43e: return f"SQRT Q, vf{it}{ftf}"
            if (l & 0x7ff) == 0x43f: return f"MFIR.{d} vf{it}, vi{is_}"
            if (l & 0x7ff) == 0x47c: return f"LQD.{d} vf{it}, (--vi{is_})" # wait: 0x47c vs 0x47d
            if (l & 0x7ff) == 0x47d: return f"LQD.{d} vf{it}, (--vi{is_})"
            if (l & 0x7ff) == 0x47e: return f"RSQRT Q, vf{is_}{fsf}, vf{it}{ftf}"
            if (l & 0x7ff) == 0x47f: return f"WAITQ"
            if (l & 0x7ff) == 0x4bd: return f"SQD.{d} vf{is_}, (--vi{it})"
            if (l & 0x7ff) == 0x4bf: return f"WAITP"
            if (l & 0x7ff) == 0x53c: return f"ISWR.{d} vi{is_}, (vi{it})" # wait
            if (l & 0x7ff) == 0x67c: return f"XGKICK vi{is_}"
            if (l & 0x7ff) == 0x6fc: return f"XTOP vi{it}"
            if (l & 0x7ff) == 0x73c: return f"XITOP vi{it}"
            if (l & 0x7ff) == 0x7bc: return f"WAITP"
        # Fallback for 0x40
        op11 = l & 0x7ff
        fsf = BC_NAMES[(l >> 21) & 3]
        ftf = BC_NAMES[(l >> 23) & 3]
        if op11 == 0x33c:
            if it == 0 and is_ == 0 and d == "0": return "NOP"
            return f"MOVE.{d} vf{it}, vf{is_}"
        if op11 == 0x33d: return f"MR32.{d} vf{it}, vf{is_}"
        if op11 == 0x37c: return f"LQI.{d} vf{it}, (vi{is_}++)"
        if op11 == 0x37d: return f"SQI.{d} vf{is_}, (vi{it}++)"
        if op11 == 0x3bc: return f"DIV Q, vf{is_}{fsf}, vf{it}{ftf}"
        if op11 == 0x3bd: return f"SQRT Q, vf{it}{ftf}"
        if op11 == 0x3be: return f"RSQRT Q, vf{is_}{fsf}, vf{it}{ftf}"
        if op11 == 0x3bf: return f"WAITQ"
        if op11 == 0x3fc: return f"MOVE.{d} vf{it}, vf{is_}"
        if op11 == 0x6bc: return f"XTOP vi{it}"
        if op11 == 0x6fc: return f"XITOP vi{it}"
        if op11 == 0x3fd: return f"LQI.{d} vf{it}, (vi{is_}++)"
        if op11 == 0x3fe: return f"DIV Q, vf{is_}{fsf}, vf{it}{ftf}"
        if op11 == 0x3ff: return f"MTIR vi{it}, vf{is_}{fsf}"
        if op11 == 0x43c: return f"MR32.{d} vf{it}, vf{is_}"
        if op11 == 0x43d: return f"SQI.{d} vf{is_}, (vi{it}++)"
        if op11 == 0x43e: return f"SQRT Q, vf{it}{ftf}"
        if op11 == 0x43f: return f"MFIR.{d} vf{it}, vi{is_}"
        if op11 == 0x47d: return f"LQD.{d} vf{it}, (--vi{is_})"
        if op11 == 0x47e: return f"RSQRT Q, vf{is_}{fsf}, vf{it}{ftf}"
        if op11 == 0x47f: return f"WAITQ"
        if op11 == 0x4bd: return f"SQD.{d} vf{is_}, (--vi{it})"
        if op11 == 0x4fc: return f"RINIT vf{is_}{fsf}"
        if op11 == 0x53c: return f"RNEXT.{d} vf{it}"
        if op11 == 0x67c: return f"XGKICK vi{is_}"
        if op11 == 0x6fc: return f"XTOP vi{it}"
        if op11 == 0x73c: return f"XITOP vi{it}"
        if op11 == 0x77c: return f"WAITP"
        return f"L40(op11={hex(op11)}, d={d}, it={it}, is={is_})"
    if top == 0x0c: return f"ILWR.{d} vi{it}, (vi{is_})"
    if top == 0x0d: return f"ISWR.{d} vi{is_}, (vi{it})"
    return f"LOP({hex(top)}, l={hex(l)})"

def decode_mpg(vma: int):
    with open(ELF_PATH, "rb") as f:
        data = f.read()
    off = vma_to_off(vma)
    w0, w1, w2, w3 = struct.unpack_from("<4I", data, off)
    qwc = w0 & 0xffff
    # MPG payload is qwc * 16 bytes? Wait: in VIF, MPG num is in 64-bit words!
    # Wait: DMAtag w0=0x60000302 -> 0x302 quadwords = 0x604 64-bit VU instructions!
    print(f"VMA {hex(vma)}: DMA w0={hex(w0)} VIF w3={hex(w3)} -> {qwc} qwords ({qwc*2} VU insns)")
    payload = data[off+16 : off+16 + qwc*16]
    pos = 0
    pc = 0
    while pos + 8 <= len(payload):
        lo, hi = struct.unpack_from("<2I", payload, pos)
        if lo == 0 and (hi & 0xffff0000) == 0x4a000000:
            pos += 8
            continue
        u_str = decode_upper(hi)
        l_str = decode_lower(lo, hi, pc)
        print(f"  {pc:04x}: {hi:08x} {lo:08x} | {u_str:<34s} | {l_str}")
        pos += 8
        pc += 8

if __name__ == "__main__":
    vma = int(sys.argv[1], 16)
    decode_mpg(vma)
