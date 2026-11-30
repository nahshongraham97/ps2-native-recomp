from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent
b=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10').read_bytes()
assert hashlib.sha256(b).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
def word(a):return struct.unpack_from('<I',b,a-0x100000+0x100)[0]
gp=0x6540F0
rows={}
for addr,label in [(0x64E5D0,'ZBUF_LOW_QWORD'),(0x64E5E0,'FRAME_TEST_QWORD'),(0x64E610,'ALPHA'),(0x64C5FC,'ATOMIC_PLUGIN_OFFSET'),(0x64C690,'FRAME_ALPHA_WRITE_MASK'),(0x64E6AC,'UNCLASSIFIED_OBJECT_BOOLEAN')]:
    hits=[];imm=(addr-gp)&65535
    for a in range(0x100000,0x500000,4):
        w=word(a)
        if w>>21&31==28 and w&65535==imm and w>>26 in (30,31,35,43,55,63):hits.append(dict(pc=f'{a:08X}',opcode=w>>26))
    rows[label]=hits
rows['atomic_plugin_offset_initial_file_word']=word(0x64C5FC)
rows['possible_alpha_block_setter_pointer']=[f'{a:08X}' for a in range(0x100000,0x64DE80,4) if word(a)==0x1B03C0]
(R/'RAW_EXTENDED_REFERENCES.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
