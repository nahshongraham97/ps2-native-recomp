from pathlib import Path
import json,struct
R=Path(__file__).resolve().parent
elf=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10').read_bytes()
x=json.loads((R/'RAW_RASTER_REFERENCES.json').read_text());rows=[]
for selector,pcs in x['alpha_selector_immediate_candidates'].items():
    for p in pcs:
        a=int(p,16);start=max(0x100000,a-80);words=[(q,struct.unpack_from('<I',elf,q-0x100000+0x100)[0]) for q in range(start,a+84,4)]
        loads=[f'{q:08X}' for q,w in words if w>>26==35 and w&65535==0xF2B0]
        direct=[f'{q:08X}' for q,w in words if w>>26==3 and (w&0x3FFFFFF)*4==0x126FC0]
        if loads or direct:rows.append(dict(selector=selector,argument_pc=p,renderer_pointer_loads=loads,direct_fast_setter_calls=direct))
(R/'ALPHA_CALL_CANDIDATES.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows,indent=2))
