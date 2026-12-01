from pathlib import Path
import hashlib,struct,json
D=Path(__file__).parent;E=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10');b=E.read_bytes()
assert hashlib.sha256(b).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
rows=[]
for off in range(256,256+0x54de80,4):
 w=struct.unpack_from('<I',b,off)[0]
 if w>>26==43 and(w>>21)&31==28 and w&65535 in(0xa8d0,0xa8cc):
  rows.append(dict(pc=f'{off-256+0x100000:08x}',word=f'{w:08x}',global_address=f'{0x6540f0+((w&65535)-65536):08x}'))
(D/'PIPELINE_SLOT_STORES.json').write_text(json.dumps(dict(status='SELECTED_TWO_GP_SLOT_DIRECT_STORE_SCAN_NOT_ALIAS_CENSUS',rows=rows),indent=2)+'\n');print(json.dumps(rows))

