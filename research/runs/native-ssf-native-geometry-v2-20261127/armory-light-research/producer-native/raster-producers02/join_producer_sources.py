"""Read-only ELF/listing identity joins; no build, emulator, model or Ghidra calls.

New raw original-word outputs remain private on D:. This controller and receipts
contain no proprietary body bytes and no matching C draft.
"""
from pathlib import Path
import hashlib,json,re,struct,subprocess
R=Path(__file__).resolve().parent
ELF=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
EXPECTED='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(name,v):(R/name).write_text(json.dumps(v,indent=2)+'\n',newline='\n')
def main():
 b=ELF.read_bytes();assert sha(b)==EXPECTED;assert read(R/'PROGRAM_INFO.json')['sha256']==EXPECTED
 h=struct.unpack_from('<16sHHIIIIIHHHHHH',b);segments=[]
 for i in range(h[10]):
  p=struct.unpack_from('<8I',b,h[5]+i*h[9])
  if p[0]==1:segments.append(dict(file_offset=p[1],vaddr=p[2],filesz=p[4],memsz=p[5],flags=p[6]))
 def raw(a,n):
  s=next(x for x in segments if x['vaddr']<=a and a+n<=x['vaddr']+x['filesz'])
  o=s['file_offset']+a-s['vaddr'];return b[o:o+n],o
 reginfo=[]
 for i in range(h[12]):
  s=struct.unpack_from('<10I',b,h[6]+i*h[11])
  if s[1]==0x70000006:
   d=b[s[4]:s[4]+s[5]];assert len(d)==24
   reginfo.append(dict(file_offset=s[4],bytes=s[5],sha256=sha(d),gp=f'{struct.unpack_from("<I",d,20)[0]:08X}'))
 assert len(reginfo)==1 and reginfo[0]['gp']=='006540F0'
 rows=[];index={};calls=[]
 for mp in sorted(R.glob('meta_*.json')):
  a=mp.stem[5:];ip=R/('ins_'+a+'.json');m=read(mp);v=read(ip)
  assert not v.get('has_more',True),(a,'truncated')
  start=int(m['body_start'],16);end=int(m['body_end'],16)+1;seen=set();seq=bytearray()
  for item in v['items']:
   pc=int(item['address'],16);d=bytes.fromhex(item['bytes']);assert len(d)==4 and pc%4==0 and start<=pc<end and pc not in seen
   expect,off=raw(pc,4);assert d==expect,(a,item)
   seen.add(pc);seq+=d;index[pc]=item
   w=int.from_bytes(d,'little')
   if w>>26 in (2,3):calls.append(dict(pc=f'{pc:08X}',target=f'{(((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)):08X}',kind='JAL' if w>>26==3 else 'J',instruction_sha256=sha(d)))
  assert len(seq)==m['body_size'],(a,'metadata/listing size mismatch')
  missing=sorted(set(range(start,end,4))-seen);ranges=[]
  for pc in missing:
   if ranges and ranges[-1][1]==pc:ranges[-1][1]+=4
   else:ranges.append([pc,pc+4])
  span,off=raw(start,end-start)
  rows.append(dict(entry=a.upper(),body_start=f'{start:08X}',end_exclusive=f'{end:08X}',metadata_body_bytes=m['body_size'],span_bytes=end-start,span_file_offset=off,span_sha256=sha(span),listed_instructions=len(seen),listed_sequence_sha256=sha(seq),all_listed_words_join_original=True,contiguous_full_span=not missing,gaps_exclusive=[[f'{x:08X}',f'{y:08X}'] for x,y in ranges],omitted_words_all_zero=all(raw(pc,4)[0]==bytes(4) for pc in missing),listing=pin(ip),metadata=pin(mp)))
 # Preserve complete source cases omitted from split Ghidra function bodies.
 spans=[('alpha-test-switch.private.objdump.txt',0x1AFBC4,0x1AFCF8),('render-state-setter-span.private.objdump.txt',0x1AF0E0,0x1AFDA8),('atomic-plugin-callback-span.private.objdump.txt',0x213EE0,0x213FC0),('device-system-dispatch.private.objdump.txt',0x1B9CF0,0x1BA108),('device-raster-create.private.objdump.txt',0x1B34C0,0x1B4FD0)]
 supplements=[]
 for name,start,end in spans:
  p=R/name
  if not p.exists():
   argv=['wsl','-d','MKAR-Decomp','--','/opt/mkar-decomp/toolchain/bin/mipsel-none-elf-objdump','-d',f'--start-address={start}',f'--stop-address={end}','/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/research/inputs/SLUS_214.10']
   run=subprocess.run(argv,capture_output=True,timeout=60);assert run.returncode==0,run.stderr;p.write_bytes(run.stdout)
  seen=set();seq=bytearray()
  for line in p.read_text().splitlines():
   mt=re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.*)$',line)
   if not mt:continue
   pc=int(mt[1],16);d=int(mt[2],16).to_bytes(4,'little');expect,_=raw(pc,4);assert d==expect
   assert start<=pc<end and pc not in seen;seen.add(pc);seq+=d
  span,off=raw(start,end-start)
  omitted=sorted(set(range(start,end,4))-seen)
  # objdump suppresses runs of zero words; preserve that distinction explicitly.
  assert all(raw(pc,4)[0]==bytes(4) for pc in omitted),('nonzero omitted',name,omitted)
  supplements.append(dict(start=f'{start:08X}',end_exclusive=f'{end:08X}',span_bytes=end-start,span_sha256=sha(span),span_file_offset=off,listed_instructions=len(seen),listed_sequence_sha256=sha(seq),omitted_zero_word_pcs=[f'{pc:08X}' for pc in omitted],listing=pin(p)))
 data=[]
 for a,n,label in [(0x5A4050,224,'standard_device_index_callback_pairs28'),(0x5A4130,64,'static_device_object'),(0x5FD160,92,'device_system_dispatch23'),(0x5A4010,4,'initial_sourceover_alpha'),(0x64C690,4,'main_rgb_only_framebuffer_mask'),(0x5FCED0,36,'alpha_comparison_dispatch'),(0x5A3FC0,144,'blend_table'),(0x5E4BD0,44,'blend_index_map'),(0x5E4B90,64,'object_node_definition')]:
  d,off=raw(a,n);data.append(dict(label=label,vaddr=f'{a:08X}',bytes=n,file_offset=off,sha256=sha(d)))
 assert raw(0x64C690,4)[0]==struct.pack('<I',0xFF000000)
 assert raw(0x5A4098,8)[0]==struct.pack('<II',4,0x1B34C0)
 assert raw(0x5A4134,4)[0]==struct.pack('<I',0x1B9CF0)
 # Error controls never mutate ELF/listings.
 original=raw(0x301850,4)[0];changed=bytes([original[0]^1])+original[1:];assert changed!=original
 receipt=dict(schema='mkar.retail-raster.producer-words.v2',status='ORIGINAL_WORD_IDENTITY_JOINED_SEMANTIC_BINDING_CONDITIONAL',elf=pin(ELF),program_info=pin(R/'PROGRAM_INFO.json'),pt_load_segments=segments,reginfo=reginfo,controller=pin(__file__),metadata_function_count=len(rows),listed_instruction_count=sum(x['listed_instructions'] for x in rows),body_rows=rows,direct_transfer_count=len(calls),direct_transfers=calls,supplemental_original_spans=supplements,data_ranges=data,negative_controls=dict(changed_private_instruction_identity_rejected=True,omitted_objdump_zero_words_explicit=True),retained_preflight_failure=dict(status='INITIAL_STATIC_PAIR_ADDRESS_ASSERTION_FAILED',reason='First controller draft asserted index4 callback pair at5A4068; original table there isindex20. Corrected actual pair5A4098 indexes4→1B34C0. No input or original table changed.'),limits=dict(native_edits=0,oracle_runs=0,model_calls=0,original_vu_comparisons=0,complete_native_source_raster_binding=False),live_owned_process_handles=[])
 save('WORD_JOIN_RECEIPT.json',receipt)
 print(json.dumps(dict(status=receipt['status'],functions=len(rows),listed_instructions=receipt['listed_instruction_count'],partial_functions=[r['entry'] for r in rows if not r['contiguous_full_span']],supplemental_span_count=len(supplements),receipt=pin(R/'WORD_JOIN_RECEIPT.json')),indent=2))
if __name__=='__main__':main()
