from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent;E=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
b=E.read_bytes();assert hashlib.sha256(b).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',b,28)[0];ents,num=struct.unpack_from('<HH',b,42)
segments=[struct.unpack_from('<8I',b,phoff+i*ents)for i in range(num)]
rows=[]
for p in segments:
 if p[0]!=1:continue
 for off in range(p[1],p[1]+p[4]-3,4):
  w=struct.unpack_from('<I',b,off)[0]
  if (w>>21)&31==28 and w&65535==0x9da4 and w>>26 in(35,43,49,57):
   rows.append(dict(pc=f'{p[2]+off-p[1]:08x}',word=f'{w:08x}',operation={35:'LW',43:'SW',49:'LWC1',57:'SWC1'}[w>>26],data_address='0064de94',file_offset=off))
j=dict(status='PINNED_ELF_EXACT_GP_MEMORY_REFERENCE_SCAN_NOT_REACHABILITY_PROOF',target='0064de94',gp='006540f0',signed_offset=-25180,rows=rows,
 limitations=['Only direct GP+signed16 selected memory instructions. This is not exhaustive for pointer/absolute/alias references. Data interpreted as words may match; actual function/code joins determine relevance.'])
(D/'DIRECT_STEP_REFERENCES.json').write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j))

