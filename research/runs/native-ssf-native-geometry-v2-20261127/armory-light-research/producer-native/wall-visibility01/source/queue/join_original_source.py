from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
E=P/'research/inputs/SLUS_214.10'
b=E.read_bytes();digest=hashlib.sha256(b).hexdigest()
assert digest=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
header=struct.unpack_from('<16sHHIIIIIHHHHHH',b)
segments=[struct.unpack_from('<8I',b,header[5]+i*header[9]) for i in range(header[10])]
rows=[]
for p in sorted(R.glob('*.private.json')):
 d=json.loads(p.read_bytes());items=d['items'];assert items and not d['has_more'] and len(items)==d['total']
 lo=int(items[0]['address'],16);hi=int(items[-1]['address'],16)+4
 segs=[s for s in segments if s[0]==1 and s[2]<=lo and hi<=s[2]+s[4]];assert len(segs)==1
 s=segs[0];listed={int(w['address'],16):w for w in items};omitted=[]
 for a in range(lo,hi,4):
  raw=b[s[1]+a-s[2]:s[1]+a-s[2]+4]
  if a in listed:assert bytes.fromhex(listed[a]['bytes'])==raw,(str(p),hex(a))
  else:assert raw==b'\0'*4;omitted.append(f'{a:08X}')
 raw=b[s[1]+lo-s[2]:s[1]+hi-s[2]]
 rows.append(dict(listing=p.name,listing_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),start=f'{lo:08X}',end_exclusive=f'{hi:08X}',words=len(raw)//4,listed_words=len(items),omitted_zero_words=omitted,body_sha256=hashlib.sha256(raw).hexdigest(),segment=dict(offset=s[1],vaddr=s[2],filesz=s[4])))
out=dict(status='PASS_ORIGINAL_FILE_BACKED_WORD_JOINS',elf=dict(path=str(E),sha256=digest),language='r5900:LE:32:default',source='Read-only existing Ghidra MCP program; no project switch, edits or lock removal.',functions=rows,source_functions=len(rows),listed_words=sum(x['listed_words']for x in rows),claims=['31D3B0 reads signed32 keys via sign-extendingLW before signedSLT; equal keys use orderedC.LE.S depth.','31CE60 traverses child+8, node, then child+4. Rotations preserve in-order sequence. This yields ascending signedkey, descendingdepth, insertionorder for equal key/depth.','31D230 computes depth only forkey45. Everyotherkey gets exactzero. Nativekey45 arithmetic is a separate unboundcapability; original250entrypool is not a hostlimit.','180ED0 creates tag1003 transformwrapper around each actualRwCameraframe at181010 andstoresrecord+4.1810EC/F4/FC initialize the saved pointer/cookie pair+14/+18 from SAMEwrapper.1817F0 returnsaddress ofthatpair;1817C0 returnsdirectrecord+4pointer. Do not call either channelgameplayer byassumption.'],limits=['Later retargeting and live native camera/transform task ingress remain unproved.','This is source identity and static behavior; no original execution, native admission or gamepass.'])
(R/'ORIGINAL_WORD_JOIN.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n')
print('PASS_SOURCE_JOINS',len(rows),out['listed_words'])
