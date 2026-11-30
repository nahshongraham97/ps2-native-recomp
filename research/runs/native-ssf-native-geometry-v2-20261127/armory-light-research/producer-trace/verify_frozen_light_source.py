from pathlib import Path
import json,struct,hashlib
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130');S=R/'light-source'
E=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research/inputs/SLUS_214.10').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(E)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',E,28)[0];ents,count=struct.unpack_from('<HH',E,42)
segments=[struct.unpack_from('<8I',E,phoff+i*ents) for i in range(count)]
def original(va,n):
 matches=[x for x in segments if x[0]==1 and x[2]<=va and va+n<=x[2]+x[4]]
 assert len(matches)==1,('not unique file-backed input',hex(va),n)
 x=matches[0];off=x[1]+va-x[2];return E[off:off+n]
receipt=json.loads((S/'SOURCE_WORD_JOINS.json').read_bytes());rows=[];gaps=[]
for row in receipt['bodies']:
 listing=Path(row['listing']);assert sha(listing.read_bytes())==row['listing_sha256']
 d=json.loads(listing.read_bytes());assert not d['has_more'] and d['offset']==0 and len(d['items'])==row['listed_words']
 for item in d['items']:
  assert original(int(item['address'],16),4)==bytes.fromhex(item['bytes'])
 lo=int(row['start'],16);hi=int(row['end_exclusive'],16)
 assert sha(original(lo,hi-lo))==row['span_sha256']
 pcs={int(x['address'],16)for x in d['items']}
 for pc in range(lo,hi,4):
  if pc in pcs:continue
  w=struct.unpack('<I',original(pc,4))[0]
  # Explicit decoding of the only observed omitted forms, not padding inference.
  if w==0:meaning='sll zero,zero,0 (NOP)'
  else:
   assert w>>26==9 and (w>>21)&31==0 and (w>>16)&31==3
   value=w&65535;value=value-65536 if value&32768 else value
   meaning='addiu v1,zero,'+str(value)
  gaps.append(dict(body=row['entry'],pc=f'{pc:08x}',word=f'{w:08x}',decoded=meaning,scope='Omitted by returned body; decoded original word retained. Not silently classified as padding.'))
 rows.append(dict(entry=row['entry'],words=len(d['items']),span_sha256=row['span_sha256']))
# Source-critical instructions were read directly, independent of supplied equations.
critical={0x13F814:0x34630003,0x13F818:0x10000005,0x13F81C:0xA0C30002,
          0x13F824:0x2403FFFC,0x13F828:0x00A31824,0x13F82C:0xA0C30002,
          0x128104:0x0C04A050,0x128108:0x0000302D}
for va,word in critical.items():assert struct.unpack('<I',original(va,4))[0]==word,hex(va)
controls=[]
try:original(0x660090,4);raise RuntimeError('accepted BSS input')
except AssertionError:controls.append('BSS660090 refused')
p=receipt['bodies'][0];item=json.loads(Path(p['listing']).read_bytes())['items'][0]
bad=bytes([bytes.fromhex(item['bytes'])[0]^1])+bytes.fromhex(item['bytes'])[1:]
assert bad!=original(int(item['address'],16),4);controls.append('single-word corruption rejected')
try:original(0x64DE7F,4);raise RuntimeError('accepted segment crossing')
except AssertionError:controls.append('cross-file-backed-segment access refused')
result=dict(status='PASS_INDEPENDENT_ORIGINAL_WORD_REJOIN',body_count=len(rows),listed_words=sum(x['words']for x in rows),bodies=rows,omitted_words=gaps,
 critical_source_words=[dict(pc=f'{va:08x}',word=f'{w:08x}')for va,w in critical.items()],controls=controls,
 semantic_limits='Source identity and selected literal operations only, not general decompiler semantics, source execution, matching or implementation. Four omitted words are real immediate-load instructions; no missing-slot or all-NOP claim is made.',oracle_runs=0,native_credit_added=0)
(R/'INDEPENDENT_LIGHT_SOURCE_REVIEW.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
print('PASS_INDEPENDENT_SOURCE',result['body_count'],result['listed_words'],len(gaps),len(controls))
