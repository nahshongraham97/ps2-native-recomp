from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parent
ELF=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
b=ELF.read_bytes();assert hashlib.sha256(b).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
h=struct.unpack_from('<16sHHIIIIIHHHHHH',b);segments=[]
for i in range(h[10]):
    p=struct.unpack_from('<8I',b,h[5]+i*h[9])
    if p[0]==1:segments.append(dict(offset=p[1],vaddr=p[2],filesz=p[4],memsz=p[5],flags=p[6]))
def word(a):
    s=next(s for s in segments if s['vaddr']<=a and a+4<=s['vaddr']+s['filesz'])
    return struct.unpack_from('<I',b,s['offset']+a-s['vaddr'])[0]
gp=0x6540F0
names={0x64E5E8:'TEST',0x64E5D8:'ZBUF',0x64E600:'CLAMP',0x64E608:'TEX1',0x64E610:'ALPHA',0x64C4D8:'PRIM_FLAGS'}
out={'elf_sha256':hashlib.sha256(b).hexdigest(),'segments':segments,'gp':gp,'raw_candidate_warning':'Raw word/data hits only; must join Ghidra function/instruction/caller evidence before any behavior claim.','gp_refs':{},'pointer_to_1AF0E0':[],'dispatch_tables':{},'alpha_selector_immediate_candidates':{}}
for s in segments:
    for off in range(s['offset'],s['offset']+s['filesz']-3,4):
        if struct.unpack_from('<I',b,off)[0]==0x1AF0E0:out['pointer_to_1AF0E0'].append(f"{s['vaddr']+off-s['offset']:08X}")
for address,name in names.items():
    imm=(address-gp)&65535;rows=[]
    for a in range(0x100000,0x500000,4):
        w=word(a)
        if w>>21&31==28 and w&65535==imm and w>>26 in (32,33,35,36,37,55,40,41,43,63):rows.append(f'{a:08X}')
    out['gp_refs'][name]=rows
for start,n in [(0x5FCED0,9),(0x5FCF00,9),(0x5FCF30,9),(0x5FCF60,7)]:
    out['dispatch_tables'][f'{start:08X}']=[f'{word(start+4*i):08X}' for i in range(n)]
for selector in (29,30):
    out['alpha_selector_immediate_candidates'][str(selector)]=[f'{a:08X}' for a in range(0x100000,0x500000,4) if word(a) in (0x24040000|selector,0x34040000|selector)]
(ROOT/'RAW_RASTER_REFERENCES.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
