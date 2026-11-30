"""Original ELF/listing joins for read-only wall visibility research."""
from pathlib import Path
import hashlib,json,struct,re
R=Path(__file__).resolve().parent;B=R.parent.parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(n,x):(R/n).write_text(json.dumps(x,indent=2)+'\n')
def main():
 elf=P/'research/inputs/SLUS_214.10';b=elf.read_bytes();assert sha(b)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
 assert load(R/'PROGRAM_INFO.json')['sha256']==sha(b)
 h=struct.unpack_from('<16sHHIIIIIHHHHHH',b);segments=[]
 for i in range(h[10]):
  p=struct.unpack_from('<8I',b,h[5]+i*h[9])
  if p[0]==1:segments.append(dict(file_offset=p[1],vaddr=p[2],filesz=p[4],memsz=p[5]))
 def raw(a,n):
  s=next(x for x in segments if x['vaddr']<=a and a+n<=x['vaddr']+x['filesz']);o=s['file_offset']+a-s['vaddr'];return b[o:o+n],o
 rows=[];calls=[]
 for mp in sorted(R.glob('meta_*.json')):
  m=load(mp);ip=mp.with_name('ins_'+mp.name[5:]);v=load(ip);assert not v.get('has_more',True);seen=set();seq=bytearray();lines=[]
  for w in v['items']:
   pc=int(w['address'],16);d=bytes.fromhex(w['bytes']);assert d==raw(pc,4)[0] and pc not in seen
   seq+=d;seen.add(pc);lines.append(f"{pc:08X} {w['bytes']} {w['instruction']}")
   n=int.from_bytes(d,'little')
   if n>>26 in (2,3):calls.append(dict(pc=f'{pc:08X}',target=f'{((pc+4)&0xF0000000)|((n&0x3FFFFFF)<<2):08X}',kind='JAL'if n>>26==3 else'J'))
  start=int(m['body_start'],16);end=int(m['body_end'],16)+1;missing=sorted(set(range(start,end,4))-seen);span,off=raw(start,end-start)
  assert all(raw(pc,4)[0]==bytes(4)for pc in missing),('nonzero omitted words',mp,missing)
  for pc in missing:lines.append(f'{pc:08X} 00000000 [original zero word omitted by Ghidra]')
  lines.sort();(R/(mp.stem[5:]+'.joined.private.txt')).write_text('\n'.join(lines)+'\n')
  rows.append(dict(entry=mp.stem[5:],listing=pin(ip),metadata=pin(mp),start=f'{start:08X}',end_exclusive=f'{end:08X}',span_bytes=end-start,file_offset=off,span_sha256=sha(span),metadata_body_bytes=m['body_size'],listed_words=len(seen),listed_sequence_sha256=sha(seq),omitted_zero_pcs=[f'{pc:08X}'for pc in missing],all_original_words_accounted=True))
 spans=[]
 for p in sorted(R.glob('*.private.objdump.txt')):
  start,end=[int(x,16)for x in p.name.split('.')[0].split('-')];seen=set()
  for line in p.read_text(encoding='utf-8-sig').splitlines():
   m=re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.*)$',line)
   if m:
    pc=int(m[1],16);d=int(m[2],16).to_bytes(4,'little');assert d==raw(pc,4)[0]and start<=pc<end and pc not in seen;seen.add(pc)
  missing=sorted(set(range(start,end,4))-seen);assert all(raw(pc,4)[0]==bytes(4)for pc in missing)
  d,off=raw(start,end-start);spans.append(dict(listing=pin(p),start=f'{start:08X}',end_exclusive=f'{end:08X}',span_bytes=end-start,span_sha256=sha(d),file_offset=off,listed_words=len(seen),omitted_zero_pcs=[f'{pc:08X}'for pc in missing],whole_function_boundary_claim=False))
 constants=[]
 for a,n,label in [(0x5A0FA0,12,'14A890 initial heading vector'),(0x5A0F90,16,'wall-rule allocation source descriptor')]:
  d,off=raw(a,n);constants.append(dict(label=label,vaddr=f'{a:08X}',bytes=n,file_offset=off,sha256=sha(d),words=[f'{x:08X}'for x in struct.unpack('<'+'I'*(n//4),d)]))
 receipt=dict(status='ORIGINAL_WALL_VISIBILITY_WORDS_JOINED',elf=pin(elf),program_info=pin(R/'PROGRAM_INFO.json'),segments=segments,functions=rows,function_count=len(rows),listed_words=sum(r['listed_words']for r in rows),supplemental_spans=spans,direct_transfers=calls,constants=constants,reused_saved_context=pin(B/'raster-saved-context01/RESULT.json'),reused_MKO_queuekey=pin(B/'mko-queuekey02/MKO_QUEUEKEY_COMMAND_RECEIPT.json'),controller=pin(__file__),original_runs=0,canonical_edits=0)
 save('WORD_JOIN_RECEIPT.json',receipt)
 print(json.dumps(dict(functions=len(rows),listed_words=receipt['listed_words'],spans=len(spans),receipt=pin(R/'WORD_JOIN_RECEIPT.json')),indent=2))
if __name__=='__main__':main()
