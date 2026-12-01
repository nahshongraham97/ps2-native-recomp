from pathlib import Path
import json,hashlib,struct,re
O=Path(__file__).resolve().parent
ep=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
elf=ep.read_bytes(); es=hashlib.sha256(elf).hexdigest();assert es=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
segs=[]
phoff=struct.unpack_from('<I',elf,28)[0]; phent,phnum=struct.unpack_from('<HH',elf,42)
for i in range(phnum):
 t,off,va,pa,fs,ms,flags,align=struct.unpack_from('<8I',elf,phoff+i*phent)
 if t==1:segs.append((va,off,fs,ms))
def read(a,n):
 for va,off,fs,ms in segs:
  if va<=a and a+n<=va+fs:return elf[off+a-va:off+a-va+n]
 raise ValueError(hex(a))
joined=[]; rejected=[]
for p in sorted(O.glob('body_*.json')):
 j=json.loads(p.read_bytes()); d=j.get('instructions',{})
 if 'items' not in d:
  rejected.append(dict(file=p.name,reason='GHIDRA_FUNCTION_NOT_FOUND_PRESERVED'));continue
 assert not d['has_more'] and len(d['items'])==d['total'],p
 lines=[]; bytecat=b''
 for ins in d['items']:
  a=int(ins['address'],16); b=bytes.fromhex(ins['bytes']);assert read(a,len(b))==b,(p,ins)
  bytecat+=b;lines.append(ins['address']+' '+ins['bytes']+' '+ins['instruction'])
 op=O/(j['address']+'.joined03.txt'); op.write_text('\n'.join(lines)+'\n')
 joined.append(dict(address=j['address'],words=len(lines),first=d['items'][0]['address'],last=d['items'][-1]['address'],instruction_bytes_sha256=hashlib.sha256(bytecat).hexdigest(),capture_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),joined_sha256=hashlib.sha256(op.read_bytes()).hexdigest(),body_bytes=j['metadata']['body_size']))
gnu=[]
for name,lo,hi in [('00210780.destructor.objdump.txt',0x210780,0x21091c),('00210920.destructor-window.objdump.txt',0x210920,0x210928),('002fc9a0.duration-leaf.objdump.txt',0x2fc9a0,0x2fc9dc),('00235fa0.priority-wrapper.objdump.txt',0x235fa0,0x235fb0),('002ff8d0.group-destructor-window.objdump.txt',0x2ff8d0,0x2ff9c8)]:
 p=O/name; rr=[]
 for l in p.read_text().splitlines():
  m=re.match(r'\s*([0-9a-f]+):\s*([0-9a-f]{8})\s+(.*)',l)
  if not m:continue
  a,w,asm=int(m[1],16),int(m[2],16),m[3]
  if not lo<=a<hi:continue
  assert read(a,4)==struct.pack('<I',w);rr.append(dict(address=f'{a:08x}',word=f'{w:08x}',assembly=asm))
 assert [int(x['address'],16) for x in rr]==list(range(lo,hi,4))
 gnu.append(dict(file=name,start=f'{lo:08x}',exclusive_end=f'{hi:08x}',sha256=hashlib.sha256(p.read_bytes()).hexdigest(),words=rr))
out=dict(status='ALL_CAPTURED_INSTRUCTION_WORDS_EXACT_ORIGINAL_ELF_JOINED',elf_sha256=es,captures=joined,total_functions=len(joined),total_words=sum(x['words'] for x in joined),preserved_unavailable=rejected,gnu_exact_selected_bodies=gnu,limits=['Function instruction membership only; noncontiguous gaps are not admitted.','No execution, compiler result, numeric EE-host equivalence or graphics equivalence is established by this join.'])
(O/'ALL_CAPTURED_ORIGINAL_WORD_JOIN10.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ['status','total_functions','total_words']}))
