"""Join original MPG bytes to selected complete VU source spans; no execution."""
from pathlib import Path
import hashlib, json, struct, re
D=Path(__file__).resolve().parent
R=Path(r'D:\Codex\work\mkar-material-light-20261130')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
elf=P/'research/inputs/SLUS_214.10'
raw=elf.read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
assert sha(raw)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
assert raw[:6]==b'\x7fELF\x01\x01'
phoff=struct.unpack_from('<I',raw,28)[0];phsize,phnum=struct.unpack_from('<HH',raw,42)
segments=[struct.unpack_from('<8I',raw,phoff+i*phsize)for i in range(phnum)]
def at(v,n):
 hit=[x for x in segments if x[0]==1 and x[2]<=v and n<=x[4]-(v-x[2])];assert len(hit)==1
 return hit[0][1]+v-hit[0][2]
base=0x5818d0;off=at(base,16);qwc=struct.unpack_from('<I',raw,off)[0]&65535
packet=raw[off:off+16+qwc*16];stream=packet[8:];cursor=0;image=bytearray(16384);mapping={}
while cursor<len(stream):
 cmd=struct.unpack_from('<I',stream,cursor)[0];cursor+=4
 if not cmd:continue
 assert cmd>>24==0x4a
 count=(cmd>>16)&255;count=count or 256;dest=(cmd&65535)*8
 size=count*8;assert cursor+size<=len(stream)
 image[dest:dest+size]=stream[cursor:cursor+size]
 for k in range(0,size,8):mapping[dest+k]=off+8+cursor+k
 cursor+=size
expected=R/'vu-source/005818d0.static-image.bin';assert image==expected.read_bytes()
orientation=R/'vu-source/selected_5818d0_entry0.corrected.txt'
lines={int(m[1],16):s for s in orientation.read_text().splitlines()if(m:=re.match(r'L_([0-9A-Fa-f]+):',s))}
spans=[(0x01b8,0x0358,'dispatch with delay slots'),(0x0a08,0x0f90,'single and dual destination vertex body'),
       (0x28b8,0x2928,'output count and XGKICK'),(0x2ca8,0x2ec0,'pre-vertex copy table')]
rows=[];private=[]
for start,end,label in spans:
 assert all(pc in mapping for pc in range(start,end,8))
 joined=bytearray()
 for pc in range(start,end,8):
  original=raw[mapping[pc]:mapping[pc]+8];assert original==image[pc:pc+8];joined+=original
  lo,hi=struct.unpack('<II',original)
  private.append(dict(vu_pc=f'{pc:04x}',original_elf_offset=mapping[pc],lower=f'{lo:08x}',upper=f'{hi:08x}',orientation=lines.get(pc)))
 rows.append(dict(start=f'{start:04x}',end_exclusive=f'{end:04x}',role=label,instructions=(end-start)//8,
                  bytes=end-start,sha256=sha(joined)))
(D/'VU_TOPOLOGY_WORDS.private.json').write_text(json.dumps(private,indent=2)+'\n')
receipt=dict(schema='mkar.optimized-unskinned-vu-word-join.v1',elf=pin(elf),segments=[dict(offset=x[1],vaddr=x[2],filesz=x[4],memsz=x[5])for x in segments if x[0]==1],
 packet=dict(address=f'{base:08x}',file_offset=off,bytes=len(packet),sha256=sha(packet)),image=pin(expected),
 controller=pin(Path(__file__)),orientation=pin(orientation),decode_reference=pin(F/'recomp/vurecomp_gen.cpp'),
 selected_spans=rows,total_instructions=sum(x['instructions']for x in rows),
 private_full_word_rows=pin(D/'VU_TOPOLOGY_WORDS.private.json'),
 claim='All selected original words joined; original MPG payload only. Generated AOT is orientation, not independent execution/reference authority.',
 limits=['No VU execution or clip/cull/raster equivalence.','External historical decode_vu1.py was observed to decode split imm15 and several lower opcodes incorrectly; none of its text is used as word evidence.'])
(D/'VU_TOPOLOGY_WORD_JOIN.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(dict(instructions=receipt['total_instructions'],spans=len(rows),receipt=pin(D/'VU_TOPOLOGY_WORD_JOIN.json')),indent=2))
