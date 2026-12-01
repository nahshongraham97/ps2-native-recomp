"""Complete original EE reader/consumer joins for native count authority."""
from pathlib import Path
import json,hashlib,struct
D=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
S=Path(r'D:\Codex\work\mkar-material-light-20261130\source')
O=D.parents[1]/'render-owner01'
b=(P/'research/inputs/SLUS_214.10').read_bytes();sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(b)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
def pin(p):
 z=p.read_bytes();return dict(path=str(p),bytes=len(z),sha256=sha(z))
rows=[]
for directory,name in [(D,x)for x in ['0022bad0','0022bd90','0022b0c0','0022b2a0','0031aad0','0031b1c0']]+[(O,'0022b460')]:
 path=directory/f'ins_{name}.json';r=json.loads(path.read_text());r=r.get('structuredContent',r)
 mp=directory/f'meta_{name}.json';m=json.loads(mp.read_text());m=m.get('structuredContent',m)
 assert not r['has_more'];lo=int(m['body_start'],16);hi=int(m['body_end'],16)+1
 assert 0x100000<=lo<=hi<=0x64de80
 start=0x100+lo-0x100000;words={}
 for item in r['items']:
  pc=int(item['address'],16);w=bytes.fromhex(item['bytes']);assert len(w)==4
  assert b[0x100+pc-0x100000:0x104+pc-0x100000]==w
  assert pc not in words;words[pc]=w
 missing=[pc for pc in range(lo,hi,4)if pc not in words]
 assert all(b[0x100+pc-0x100000:0x104+pc-0x100000]==bytes(4)for pc in missing)
 rows.append(dict(entry=name,listing=pin(path),metadata=pin(mp),body_begin=f'{lo:08x}',body_end_exclusive=f'{hi:08x}',
  body_bytes=hi-lo,body_sha256=sha(b[start:start+hi-lo]),listed_words=len(words),omitted_zero_NOP_pcs=[f'{pc:08x}'for pc in missing]))
out=dict(schema='mkar.native-packet-consumer-word-join.v1',controller=pin(Path(__file__)),
 elf=pin(P/'research/inputs/SLUS_214.10'),functions=rows,total_functions=len(rows),new_functions=6,
 total_listed_words=sum(x['listed_words']for x in rows),
 source_contract=[
  dict(body='0022b460',claim='Selected source clump reader22B460 calls22BAD0 to read geometry list, then22B6B0 atomic list.'),
  dict(body='0022bad0',claim='Per geometry-list record find0x0F chunk and call22BD90; this is the actual stream path.'),
  dict(body='0022bd90',pcs=['0022be84','0022c17c','0022c190'],claim='Reads generic16-byte geometry struct for constructor. Native flag0x01000000 bypasses generic CPU attribute/triangle arrays and selects22B0C0 packet attachment.'),
  dict(body='0022b0c0',pcs=['0022b104','0022b10c','0022b13c','0022b158','0022b230','0022b234','0022b23c'],claim='Outer count comes from geometry-binmesh resource-entry count (mesh/material packets). Each serialized native packet has explicit byte length; source attaches and skips exactly that length, then fixes DMA chain relocation via22B2A0. Generic triangle count is not its packet loop or byte limit.'),
  dict(body='0022b2a0',claim='Walks native DMA chain by tag ID and QWC, applying REF address relocation; no generic triangle count input/read.'),
  dict(body='0031b1c0',claim='Native geometry flag bypasses generic CPU instancing; no reinvention of generic triangle arrays for preinstanced native data.'),
  dict(body='0031aad0',pcs=['0031afb4','0031afc8','0031afd8','0031afe8','0031afec','0031affc'],claim='Selected bridge obtains native resource-entry packet pointer+0x20 and emits DMACALL to that packet. It does not impose generic geometry triangle count as submission limit. Output primitive count comes from packet/VU NLOOP header28D0..2900, joined separately.'),
 ],limits=['These selected complete readers/bridge show actual native submission authority; no whole-game census or claim that every other user of generic metadata was audited.',
 'Declared generic metadata remains retained, distinct from reconstructed native topology. Reason Geometry104 declares176 but submits152 enabled source triangles remains unknown.',
 'No game/oracle/compiler/program execution; all raw listings private D. No raster/clip/cull/lighting equivalence claim.'])
(D/'NATIVE_PACKET_COUNT_AUTHORITY.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(dict(functions=len(rows),words=out['total_listed_words'],receipt=pin(D/'NATIVE_PACKET_COUNT_AUTHORITY.json')),indent=2))
