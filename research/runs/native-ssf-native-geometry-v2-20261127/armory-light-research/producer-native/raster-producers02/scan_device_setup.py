from pathlib import Path
import struct,json
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
b=P.read_bytes();rows=[]
for a in range(0x100000,0x500000,4):
 w=struct.unpack_from('<I',b,a-0x100000+0x100)[0]
 if (w&65535) in (0xf2d8,0xf2e8,0xf290) and (w>>26) in (9,13,35,43):rows.append(dict(pc=f'{a:08X}',word=f'{w:08X}'))
Path(__file__).with_name('DEVICE_SETUP_IMMEDIATE_HITS.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
