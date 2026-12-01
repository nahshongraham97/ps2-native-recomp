from pathlib import Path
import json,struct,hashlib
O=Path(__file__).resolve().parent;S=O.parent/'emitter01/vif10301';M=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\mko-source\SSF_DIRECTORY.json')
j=json.loads(M.read_bytes());section=next(x for x in j['sections']if x['name']=='armory.sec');entry=next(x for x in section['entries']if x['name']=='BACKGROUND');absolute=j['member']['offset']+section['offset']+entry['offset']
with Path(j['pak']['path']).open('rb')as f:f.seek(absolute);payload=f.read(entry['size'])
assert hashlib.sha256(payload).hexdigest()==entry['sha256'];data=payload[8:8+struct.unpack_from('<I',payload,12)[0]+12]
meta=json.loads((S/'VIF_COMMAND_METADATA.private.json').read_bytes());mapping=json.loads((O/'FULL_BATCH_REFERENCE.private.json').read_bytes());expected=json.loads((O/'PORTABLE_EXPECTED_ATTRIBUTES01.json').read_bytes());inputs={}
for p in meta['packets']:
 bi=-1;streams={}
 for c in p['commands']:
  if 'batch_header_bytes'in c:bi+=1;streams={}
  kind={('68','011'):(0,12),('64','013'):(1,8),('6e','014'):(2,4),('6a','012'):(3,3)}.get((c.get('fmt'),c.get('addr')))
  if kind:
   field,width=kind;streams[field]=(c['offset']+4,width,c['num'])
   if len(streams)==4:
    count={x[2]for x in streams.values()};assert len(count)==1
    for i in range(count.pop()):inputs[(p['geometry'],p['mesh'],bi,i)]=b''.join(data[streams[k][0]+i*streams[k][1]:streams[k][0]+(i+1)*streams[k][1]]for k in range(4))
raw={};tri={};slot={}
for b in mapping['source_identity_mapping']:
 gi=b['geometry'];raw.setdefault(gi,bytearray());tri.setdefault(gi,bytearray());slot.setdefault(gi,0)
 origins=b['ordered_origins'];adcs=b['ordered_adc'];assert len(origins)==len(adcs)
 for identity in origins:raw[gi].extend(inputs[tuple(identity)])
 for i,adc in enumerate(adcs):
  if i<2 or adc:continue
  indices=[slot[gi]+i-2,slot[gi]+i-1,slot[gi]+i]
  if i%2:indices[0],indices[1]=indices[1],indices[0]
  tri[gi].extend(struct.pack('<4I',*indices,b['mesh']))
 slot[gi]+=len(origins)
for g in expected['geometries']:
 gi=g['geometry'];assert hashlib.sha256(raw[gi]).hexdigest()==g['attributes27']['sha256'];assert hashlib.sha256(tri[gi]).hexdigest()==g['triangles_geometry_global_indices']['sha256'];assert slot[gi]==g['output_slots']
r={'status':'PASS_DIRECT_ORIGINAL_SOURCE_IDENTITY_ATTRIBUTE_RECHECK','source_inputs':len(inputs),'ordered_output_slots':slot,'method':'Independently read each raw attribute stream by metadata, index original bytes by(geometry,mesh,batch,inputrow), and project the frozen source identities. Reconstructed triangle tuples from recorded ADC and ordinal parity; no candidate source or outputs read.','canonical_edits':0,'builds':0,'program_execution':0}
p=O/'SOURCE_IDENTITY_RECHECK02.json';p.write_bytes((json.dumps(r,indent=2)+'\n').encode());print(json.dumps(r))
