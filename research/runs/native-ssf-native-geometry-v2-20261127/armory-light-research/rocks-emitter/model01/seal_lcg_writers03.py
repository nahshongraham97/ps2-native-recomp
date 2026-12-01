from pathlib import Path
import struct,json,hashlib
O=Path(__file__).resolve().parent
p=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
gp=0x6540f0;target=0x64c808
ops={0x28:('SB',1),0x29:('SH',2),0x2a:('SWL',4),0x2b:('SW',4),0x2c:('SDL',8),0x2d:('SDR',8),0x2e:('SWR',4),0x3f:('SD',8),0x1f:('SQ',16),0x39:('SWC1',4),0x3d:('SDC1',8),0x3e:('SQC2',16)}
phoff=struct.unpack_from('<I',b,28)[0];phent,phnum=struct.unpack_from('<HH',b,42)
hits=[]
for i in range(phnum):
 t,off,va,pa,fs,ms,flags,al=struct.unpack_from('<8I',b,phoff+i*phent)
 if t!=1:continue
 for x in range(0,fs-3,4):
  w=struct.unpack_from('<I',b,off+x)[0];op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31
  if rs!=28 or op not in ops:continue
  imm=struct.unpack('<h',struct.pack('<H',w&65535))[0];a=gp+imm;name,n=ops[op]
  # Include natural aligned block for partial stores; this overapproximates.
  lo=(a//n)*n if name in ('SWL','SWR','SDL','SDR','SQ','SQC2') else a
  if lo<target+4 and target<lo+n:
   hits.append(dict(address=f'{va+x:08x}',word=f'{w:08x}',operation=name,source_register=rt,effective_address=f'{a:08x}',overlap_block_start=f'{lo:08x}',width=n))
exact=[h for h in hits if h['operation']=='SW' and h['effective_address']=='0064c808']
assert len(exact)==15 and len(hits)==15
fs=['002e2e00','002e3060','002e3170','002e34b0','002e3640','002e3870','002e3a00','002e3aa0','002e3af0']
owners=[]
for f in fs:
 j=json.loads((O/f'body_{f}.json').read_bytes()); ins=j['instructions']['items'];stores=[i for i in ins if i['instruction'].startswith('sw ') and '-0x78e8(gp)' in i['instruction']]
 assert stores
 owners.append(dict(function=f,stores=[i['address'] for i in stores],capture_sha256=hashlib.sha256((O/f'body_{f}.json').read_bytes()).hexdigest(),classification='LCG recurrence result or intermediate recurrence result; no seed argument/direct external seed assignment in these bodies'))
assert sorted(i for x in owners for i in x['stores'])==sorted(h['address'] for h in exact)
out=dict(status='BOUNDED_DIRECT_GP_STORE_WRITER_CLOSURE',initial_word='abababab',storage='file_backed_not_BSS',target='0064c808',gp='006540f0',all_direct_gp_overlapping_store_hits=hits,inspected_writer_bodies=owners,recurrence='low32(old*0x41C64E6D+0x3039)',same_stream_as_native_retail_random=False,not_proved=['No global absence of absolute-address, computed-alias, DMA, bulk-copy or unaligned base-register writers.','No actual native Armory entry seed/state is established by the ELF initializer; earlier FX consumers advance this same stream.','Saved-state be5dfde3 is observation only, not a permitted default native seed.'])
(O/'LCG_WRITER_CLOSURE03.json').write_text(json.dumps(out,indent=2)+'\n');print('LCG_DIRECT_OVERLAPPING_STORES',len(hits),'WRITER_BODIES',len(owners))
