"""Constructed pointer-provenance joins; no retail or native-credit evidence."""
import hashlib,json,struct,sys
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
def i(op,rs,rt,imm):return op<<26|rs<<21|rt<<16|(imm&65535)
def r(rs,rt,rd,fn=0x25):return rs<<21|rt<<16|rd<<11|fn
ret=[r(31,0,0,8),0]
cases=[]
def add(name,words,expect):cases.append((0x1000+len(cases)*0x100,name,words,expect))
# Undefined incoming s0 is a real ABI dependency. Joining an unbound path with
# a defined pointer must not silently bind both paths to the pointer's owner.
add("branch_uninit_read",[i(4,5,0,2),0,r(4,0,16),i(35,16,2,0)]+ret,"must_refuse_unbound_s0")
add("branch_zero_read",[r(0,0,16),i(4,5,0,2),0,r(4,0,16),i(35,16,2,0)]+ret,"conservative_refusal")
add("branch_same_owner",[r(4,0,16),i(4,5,0,2),0,r(4,0,16),i(35,16,2,0)]+ret,"safe_acceptance")
add("branch_two_owners",[r(4,0,16),i(4,5,0,2),0,r(6,0,16),i(35,16,2,0)]+ret,"must_refuse_identity_join")
add("branch_shifted_owner",[r(4,0,16),i(4,5,0,2),0,i(9,4,16,4),i(35,16,2,0)]+ret,"conservative_refusal")
add("movz_uninit_read",[r(4,5,16,0x0a),i(35,16,2,0)]+ret,"must_refuse_select")
add("movn_uninit_read",[r(4,5,16,0x0b),i(35,16,2,0)]+ret,"must_refuse_select")
add("movz_same_owner",[r(4,0,16),r(4,5,16,0x0a),i(35,16,2,0)]+ret,"conservative_refusal")
add("loop_uninit_read",[i(4,5,0,5),0,r(4,0,16),i(9,5,5,-1),i(5,5,0,-3),0,i(35,16,2,0)]+ret,"must_refuse_unbound_s0")
add("loop_same_owner",[r(4,0,16),i(4,5,0,5),0,r(4,0,16),i(9,5,5,-1),i(5,5,0,-3),0,i(35,16,2,0)]+ret,"safe_acceptance")
add("likely_uninit_read",[i(20,5,0,2),r(4,0,16),0,i(35,16,2,0)]+ret,"must_refuse_unbound_s0")
add("sll0_owner_null",[i(35,4,8,0),r(0,4,9,0),i(4,9,0,4),i(9,0,2,0),i(9,0,2,1)]+ret+ret,"safe_32bit_nullness")
add("sll0_two_owner_identity",[i(35,4,8,0),i(35,5,9,0),r(0,4,10,0),i(4,10,5,4),i(9,0,2,0),i(9,0,2,1)]+ret+ret,"must_refuse_identity")
add("daddiu_shifted_null",[i(35,4,8,0),i(25,4,9,4),i(20,9,0,4),i(9,0,2,0),i(9,0,2,1)]+ret+ret,"must_refuse_shifted_null")
add("partial_field_width",[i(43,4,5,0),i(33,4,2,0)]+ret,"must_refuse_overlap")
add("whole_float_bits",[i(43,4,5,0),i(49,4,0,0)]+ret,"safe_bit_alias")
add("scalar_uninit_copy",[r(16,0,2)]+ret,"must_refuse_unbound_scalar")
add("scalar_uninit_shift",[r(0,16,2,0)|(1<<6)]+ret,"must_refuse_unbound_scalar")
add("scalar_uninit_branch",[i(5,16,0,4),0,i(9,0,2,0)]+ret+[i(9,0,2,1)]+ret,"must_refuse_unbound_scalar")
add("conditional_incoming_arg",[i(5,5,0,2),0,i(9,0,4,7),r(4,0,2)]+ret,"must_require_incoming_arg4")
add("all_paths_overwrite_arg",[i(5,5,0,4),0,i(9,0,4,7),i(4,0,0,2),0,i(9,0,4,8),r(4,0,2)]+ret,"safe_no_incoming_arg4")
add("join_then_unconditional_owner",[i(4,5,0,2),0,r(4,0,16),r(4,0,16),i(35,16,2,0)]+ret,"safe_acceptance")
add("scalar_uninit_select",[r(16,4,2,0x0a)]+ret,"must_refuse_unbound_scalar")
add("partial_v0_return",[i(4,4,0,2),0,i(9,0,2,7)]+ret,"must_refuse_unbound_return")
add("saved_s0_roundtrip",[i(9,29,29,-16),i(63,29,16,0),i(9,0,2,7),i(55,29,16,0),r(31,0,0,8),i(9,29,29,16)],"safe_saved_register_spill")
add("saved_s0_used_as_data",[i(9,29,29,-16),i(63,29,16,0),i(55,29,16,0),r(16,0,2),r(31,0,0,8),i(9,29,29,16)],"must_refuse_unbound_scalar_after_restore")
add("conditional_incoming_arg5",[i(5,4,0,2),0,i(9,0,5,7),r(5,0,2)]+ret,"must_require_incoming_arg5")
add("all_paths_overwrite_arg5",[i(5,4,0,4),0,i(9,0,5,7),i(4,0,0,2),0,i(9,0,5,8),r(5,0,2)]+ret,"safe_no_incoming_arg5")
# A source fragment may be below the actual entry; sorted address order is not
# execution order or the authority for frame allocation.
lower_entry=0x1000+len(cases)*0x100
add("lower_fragment_entry",[i(9,0,2,1),i(4,4,0,-18),i(9,2,2,2)]+ret,"safe_lower_fragment")
lower_frame=0x1000+len(cases)*0x100
add("lower_fragment_stack_entry",[i(9,29,29,-16),i(63,29,31,8),i(9,0,2,7),i(4,0,0,-20),0,r(31,0,0,8),i(9,29,29,16)],"safe_lower_frame")
size=0x100+len(cases)*0x100;raw=bytearray(size);raw[:7]=b"\x7fELF\x01\x01\x01"
struct.pack_into("<HHIIIIIHHHHHH",raw,16,2,8,1,0x1000,52,0,0,52,32,1,0,0,0)
struct.pack_into("<IIIIIIII",raw,52,1,0x100,0x1000,0x1000,size-0x100,size-0x100,5,16)
for at,name,words,expect in cases:
    for index,word in enumerate(words):struct.pack_into("<I",raw,0x100+at-0x1000+4*index,word)
for at,words in ((lower_entry-0x40,[r(31,0,0,8),i(9,0,2,9)]),
                 (lower_frame-0x40,[i(55,29,31,8),r(31,0,0,8),i(9,29,29,16)])):
    for index,word in enumerate(words):struct.pack_into("<I",raw,0x100+at-0x1000+4*index,word)
(out/"joins.elf").write_bytes(raw);(out/"joins.sha256").write_text(hashlib.sha256(raw).hexdigest()+"\n")
(out/"functions.txt").write_text("".join(f"{at:08x} {name} {expect}\n"for at,name,words,expect in cases))
(out/"FIXTURES.json").write_text(json.dumps({"scope":"constructed instruction and ABI semantics only","sha256":hashlib.sha256(raw).hexdigest(),"cases":[{"address":f"{at:08x}","name":name,"expect":expect,"words":[f"{word:08x}"for word in words]}for at,name,words,expect in cases]},indent=2)+"\n")
