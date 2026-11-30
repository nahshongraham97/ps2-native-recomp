from pathlib import Path
import json,struct,hashlib
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130');D=R/'raster-source'
E=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research/inputs/SLUS_214.10').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(E)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
h=struct.unpack_from('<16sHHIIIIIHHHHHH',E)
ph=[struct.unpack_from('<8I',E,h[5]+i*h[9])for i in range(h[10])]
def at(a,n):
 matches=[s for s in ph if s[0]==1 and s[2]<=a and a+n<=s[2]+s[4]]
 assert len(matches)==1
 s=matches[0];return E[s[1]+a-s[2]:s[1]+a-s[2]+n]
j=json.loads((D/'WORD_JOIN_RECEIPT.json').read_bytes());count=0;complete=0
for row in j['body_rows']:
 p=Path(row['listing']['path']);assert sha(p.read_bytes())==row['listing']['sha256']
 data=json.loads(p.read_text(encoding='utf-8-sig'));listing=data.get('listing',data)
 assert not listing['has_more']
 raw=[]
 for w in listing['items']:
  b=bytes.fromhex(w['bytes']);assert at(int(w['address'],16),4)==b;raw.append(b)
 assert len(raw)==row['listed_instructions'] and sha(b''.join(raw))==row['listed_sequence_sha256']
 assert sha(at(int(row['body_start'],16),row['span_bytes']))==row['span_sha256']
 count+=len(raw);complete+=row['contiguous_span_fully_listed']
for row in j['direct_call_target_joins']:
 pc=int(row['pc'],16);b=at(pc,4);w=struct.unpack('<I',b)[0]
 assert sha(b)==row['word_sha256'] and w>>26 in (2,3)
 assert (((pc+4)&0xF0000000)|((w&0x03FFFFFF)<<2))==int(row['target'],16)
for row in j['data_range_pins']:assert sha(at(int(row['start'],16),row['bytes']))==row['sha256']
assert count==1905 and complete==8 and len(j['body_rows'])==10
out=dict(status='PASS_INDEPENDENT_RASTER_IDENTITY_REJOIN',listed_words=count,metadata_bodies=10,complete_contiguous_listings=complete,partial_listings=2,direct_transfer_targets=len(j['direct_call_target_joins']),data_ranges=len(j['data_range_pins']),scope='Original word/data identity only; partial listing semantics, caller arguments and actual render state remain unproved.',native_changes=0,native_credit_added=0)
(R/'INDEPENDENT_RASTER_SOURCE_REVIEW.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n')
print(json.dumps(out))
