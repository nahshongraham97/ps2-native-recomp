"""Constructed MIPS instruction fixtures; neither retail evidence nor credit."""
import hashlib
import json
import argparse
from pathlib import Path
import struct

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", type=Path, required=True)
OUT = parser.parse_args().out.resolve()
OUT.mkdir(parents=True, exist_ok=True)
programs = []
def i(op, rs, rt, imm): return op << 26 | rs << 21 | rt << 16 | (imm & 65535)
def r(rs, rt, rd, func=0x21): return rs << 21 | rt << 16 | rd << 11 | func
def ret(): return [r(31,0,0,8),0]
def add(name, words):
    address = 0x1000 + len(programs) * 0x80
    programs.append((address,name,words))
    return address
def caller(name, target, shift=0, tail=False):
    if tail:
        return add(name,[i(9,4,5,shift), (2 << 26) | (target >> 2), 0])
    # Preserve the entire low64 return identity; a word spill needs an
    # additional source-ABI proof and is deliberately refused by the compiler.
    return add(name,[i(9,29,29,-16),i(63,29,31,8),i(9,4,5,shift),
        (3 << 26) | (target >> 2),0,i(55,29,31,8),r(31,0,0,8),i(9,29,29,16)])

# Every case stores a caller-selected scalar, then reads the potentially aliased
# second field. The second word is a distinct typed field when shift=4.
read = add("callee_read_after_store",[i(43,4,6,0),i(35,5,2,0)]+ret())
caller("same_read",read)
caller("distinct_read",read,4)
caller("tail_same_read",read,tail=True)
# The instruction order writes parameter5 first, then parameter4; copy-back in
# parameter order reverses the observable last write when both aliases coincide.
write = add("callee_ordered_writes",[i(43,5,6,0),i(9,6,8,1),i(43,4,8,0),i(35,5,2,0)]+ret())
caller("same_write",write)
caller("distinct_write",write,4)
overlap = add("callee_shifted",[i(43,4,6,4),i(35,5,2,0)]+ret())
caller("shifted_read",overlap,4)
real = add("callee_float_read",[i(43,4,6,0),i(49,5,0,0)]+ret())
caller("same_float_read",real)
floatwrite = add("callee_float_write",[i(57,5,12,0),i(35,4,2,0)]+ret())
caller("same_float_write",floatwrite)
half = add("callee_half",[i(41,4,6,0),i(33,5,2,0)]+ret())
caller("same_half",half)
byte = add("callee_byte",[i(40,4,6,0),i(32,5,2,0)]+ret())
caller("same_byte",byte)
wide = add("callee_wide",[i(63,4,6,0),i(55,5,2,0)]+ret())
caller("same_wide",wide)
# Nested caller composes already borrowed views once more.
caller("nested_same",programs[1][0])
programs[-1][2][2] = i(9,0,5,0)  # unused scalar hole of the nested typed ABI
# Explicit partial and cross-width overlap must remain refused.
bad = add("callee_partial",[i(43,4,6,0),i(33,5,2,0)]+ret())
caller("reject_partial",bad)
caller("reject_unaligned_partial",bad,1)

# Every integer branch-likely observes the original pointer predicate before
# its conditional delay slot. Presence cannot stand in for identity or order.
for name,op,rt in (("beql_two_owners",20,5),("bnel_two_owners",21,5),
                   ("blezl_owner",22,0),("bgtzl_owner",23,0),
                   ("bltzl_owner",1,2),("bgezl_owner",1,3)):
    words=[i(35,4,8,0)]
    if rt==5: words.append(i(35,5,9,0))
    add("hazard_"+name, words+[i(9,0,2,0),i(op,4,rt,3),i(9,0,2,1)]+ret()+ret())
add("hazard_shifted_pointer_null",[i(35,4,9,0),i(9,4,8,4),i(9,0,2,0),
    i(20,8,0,3),i(9,0,2,1)]+ret()+ret())
add("hazard_compare_before_delay_kills_rhs",[i(35,4,8,0),i(35,5,9,0),
    i(20,4,5,4),r(0,0,5,0x25),i(9,0,2,0)]+ret()+[i(9,0,2,1)]+ret())
add("null_test_control",[i(9,0,2,0),i(20,4,0,4),i(9,0,2,1),i(35,4,2,0)]+ret()+ret())
# COP1 fmt=8 encodes a condition branch, not a read of GPR8. Select condition
# from the FCR31 argument and exercise both taken and annulled paths at runtime.
add("cop1_condition_control",[i(17,6,4,31<<11),i(9,0,2,0),
    i(17,8,3,3),i(9,0,2,1)]+ret()+ret())
add("reject_readonly_window",[i(15,0,8,0),i(13,8,8,0x7000),i(35,8,2,0)]+ret())

size=0x100+0x7004-0x1000
b=bytearray(size)
b[:16]=b"\x7fELF\x01\x01\x01"+bytes(9)
struct.pack_into("<HHIIIIIHHHHHH",b,16,2,8,1,0x1000,52,0,0,52,32,1,0,0,0)
struct.pack_into("<IIIIIIII",b,52,1,0x100,0x1000,0x1000,size-0x100,size-0x100,5,16)
for address,name,words in programs:
    if len(words)>0x80//4: raise ValueError(name)
    for index,word in enumerate(words): struct.pack_into("<I",b,0x100+address-0x1000+4*index,word)
struct.pack_into("<I",b,0x100+0x7000-0x1000,0x10008000)
path=OUT/"constructed.elf"
path.write_bytes(b)
(OUT/"functions.txt").write_text("".join(f"{a:08x} {n}\n" for a,n,w in programs))
(OUT/"fixture_receipt.json").write_text(json.dumps({
    "scope":"constructed instruction semantics only; no retail/native credit",
    "sha256":hashlib.sha256(b).hexdigest(),
    "programs":[{"address":f"{a:08x}","name":n,"words":[f"{x:08x}" for x in w]} for a,n,w in programs]
},indent=2)+"\n")
(OUT/"constructed.sha256").write_text(hashlib.sha256(b).hexdigest()+"\n")
print(hashlib.sha256(b).hexdigest())
