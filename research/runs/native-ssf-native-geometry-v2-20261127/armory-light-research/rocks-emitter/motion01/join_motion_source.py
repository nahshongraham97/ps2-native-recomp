"""Read-only twelve-body transform intake plus reused particle instruction joins."""
from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
OLD=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\wall-visibility01\invocation\rocks-boundary')
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def main():
 elf=P/'research/inputs/SLUS_214.10';b=elf.read_bytes();assert pin(elf)['sha256']=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
 h=struct.unpack_from('<16sHHIIIIIHHHHHH',b);segments=[]
 for i in range(h[10]):
  s=struct.unpack_from('<8I',b,h[5]+i*h[9])
  if s[0]==1:segments.append(dict(file_offset=s[1],vaddr=s[2],filesz=s[4],memsz=s[5]))
 def raw(a,n):
  s=next(s for s in segments if s['vaddr']<=a and a+n<=s['vaddr']+s['filesz']);o=s['file_offset']+a-s['vaddr'];return b[o:o+n],o
 inputs=[(R,p.name[5:-5])for p in sorted(R.glob('meta_*.json'))]+[(OLD,a)for a in ['002927d0','002923e0','00292620']]
 rows=[];calls=[]
 for d,a in inputs:
  ip=d/('ins_'+a+'.json');mp=d/('meta_'+a+'.json');v=load(ip);m=load(mp);assert not v.get('has_more',True);seen=set();seq=bytearray();lines=[]
  for w in v['items']:
   pc=int(w['address'],16);z=bytes.fromhex(w['bytes']);assert z==raw(pc,4)[0]and pc not in seen;seen.add(pc);seq+=z;lines.append(f"{pc:08X} {w['bytes']} {w['instruction']}")
   n=int.from_bytes(z,'little')
   if n>>26 in(2,3):calls.append(dict(function=a,pc=f'{pc:08X}',target=f'{((pc+4)&0xF0000000)|((n&0x3FFFFFF)<<2):08X}',kind='JAL'if n>>26==3 else'J'))
  start=int(m['body_start'],16);end=int(m['body_end'],16)+1;z,o=raw(start,end-start);missing=sorted(set(range(start,end,4))-seen)
  assert all(raw(pc,4)[0]==bytes(4)for pc in missing)
  lines += [f'{pc:08X} 00000000 [original zero omitted by listing]'for pc in missing];lines.sort();(R/(a+'.joined.private.txt')).write_text('\n'.join(lines)+'\n')
  rows.append(dict(entry=a,reused=d==OLD,listing=pin(ip),metadata=pin(mp),start=f'{start:08X}',end_exclusive=f'{end:08X}',bytes=end-start,file_offset=o,span_sha256=hashlib.sha256(z).hexdigest(),listed_words=len(seen),listed_sequence_sha256=hashlib.sha256(seq).hexdigest(),omitted_zero_pcs=[f'{pc:08X}'for pc in missing],all_words_accounted=True))
 data=[]
 for a,n,label in[(0x5F9240,16,'first-angle axis X'),(0x5F9260,16,'second-angle axis Z'),(0x5F9250,16,'third-angle axis Y'),(0x5F4AF8,36,'medium range-reduction constants'),(0x5F4E74,32,'cosine kernel constants'),(0x5F4F1C,28,'sine kernel constants')]:
  z,o=raw(a,n);data.append(dict(label=label,vaddr=f'{a:08X}',bytes=n,file_offset=o,sha256=hashlib.sha256(z).hexdigest(),words=[f'{x:08X}'for x in struct.unpack('<'+'I'*(n//4),z)]))
 result=dict(status='ORIGINAL_MOTION_AND_TRANSFORM_INTAKE_JOINED_POSITION_PROJECTION_TARGETED',elf=pin(elf),program_info=pin(R/'PROGRAM_INFO.json'),pt_load_segments=segments,new_bodies=sum(not x['reused']for x in rows),reused_bodies=sum(x['reused']for x in rows),listed_words=sum(x['listed_words']for x in rows),functions=rows,calls=calls,data=data,source_semantic_scope='Position projection and particle business flow. Full basis/libm semantics not implemented or admitted by word identity.',controller=pin(__file__),builds=0,original_runs=0,canonical_edits=0)
 (R/'WORD_JOIN_RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(new_bodies=result['new_bodies'],reused_bodies=result['reused_bodies'],words=result['listed_words'],receipt=pin(R/'WORD_JOIN_RECEIPT.json')),indent=2))
if __name__=='__main__':main()
