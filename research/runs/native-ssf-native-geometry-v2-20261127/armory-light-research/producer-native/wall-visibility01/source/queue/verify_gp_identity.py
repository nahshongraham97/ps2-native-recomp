from pathlib import Path
import json,struct,hashlib
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
R=Path(__file__).resolve().parent;E=P/'research/inputs/SLUS_214.10';b=E.read_bytes()
assert hashlib.sha256(b).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
h=struct.unpack_from('<16sHHIIIIIHHHHHH',b)
sections=[struct.unpack_from('<10I',b,h[6]+i*h[11])for i in range(h[12])]
reg=[x for x in sections if x[1]==0x70000006];assert len(reg)==1 and reg[0][5]==24
section=reg[0];gp=struct.unpack_from('<I',b,section[4]+20)[0];assert gp==0x6540f0
ph=[struct.unpack_from('<8I',b,h[5]+i*h[9])for i in range(h[10])]
rows=[]
for pc,expected in [(0x31d338,0x64ed04),(0x31d3b0,0x64ed00),(0x31d254,0x64c5fc)]:
 segments=[s for s in ph if s[0]==1 and s[2]<=pc and pc+4<=s[2]+s[4]];assert len(segments)==1;s=segments[0]
 off=s[1]+pc-s[2];word=struct.unpack_from('<I',b,off)[0];assert word>>26==35 and(word>>21)&31==28
 imm=word&65535;signed=imm-65536 if imm&32768 else imm;actual=gp+signed;assert actual==expected
 rows.append(dict(pc=f'{pc:08X}',file_offset=off,word=f'{word:08X}',signed_immediate=signed,source_data_address=f'{actual:08X}'))
result=dict(status='PASS_ELF_REGINFO_AND_ORIGINAL_SIGNED_IMMEDIATE_JOIN',elf_sha256=hashlib.sha256(b).hexdigest(),reginfo_file_offset=section[4],reginfo_sha256=hashlib.sha256(b[section[4]:section[4]+24]).hexdigest(),gp=f'{gp:08X}',source_loads=rows,scope='Offline source provenance only. Native production has no GP or fixed address map.')
(R/'GP_IDENTITY.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print('PASS_GP_METADATA_WORD_JOIN')
