"""Original-payload-only fixed BG103/104 attribute projection; never reads candidate."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,struct
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');S=R/'emitter01/vif10301';O=R/'optimized-reference01';O.mkdir(exist_ok=False)
DIRECTORY=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\mko-source\SSF_DIRECTORY.json')
def sha(v):return hashlib.sha256(v).hexdigest()
def pin(p):return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def save(n,v):(O/n).write_bytes((json.dumps(v,indent=2)+'\n').encode())
def fnv(v,basis=0xcbf29ce484222325):
 for x in v:basis=((basis^x)*0x100000001b3)&0xffffffffffffffff
 return f'{basis:016x}'
def digest(v):return {'bytes':len(v),'sha256':sha(v),'fnv1a64':fnv(v),'fnv1a64_legacy_short_basis':fnv(v,1469598103934665603)}
sealed_names=['OPTIMIZED_TOPOLOGY_SOURCE_CONTRACT.json','OPTIMIZED_TOPOLOGY_PROJECTION.json','verify_optimized_topology.py','VIF_COMMAND_METADATA.private.json','NATIVE_PACKET_COUNT_AUTHORITY.json','VU_TOPOLOGY_WORD_JOIN.json']
sealed_before={n:pin(S/n) for n in sealed_names}
assert sealed_before['OPTIMIZED_TOPOLOGY_SOURCE_CONTRACT.json']['sha256']=='fe8a164753412851a01e8a98cfa47e20126dce648f80d3a409e62780e7f39ba1'
contract=json.loads((S/'OPTIMIZED_TOPOLOGY_SOURCE_CONTRACT.json').read_bytes())
for value in contract['evidence'].values():assert pin(Path(value['path']))['sha256']==value['sha256'],value['path']
directory=json.loads(DIRECTORY.read_bytes());section=next(x for x in directory['sections']if x['name']=='armory.sec');entry=next(x for x in section['entries']if x['name']=='BACKGROUND')
absolute=directory['member']['offset']+section['offset']+entry['offset']
with Path(directory['pak']['path']).open('rb')as stream:stream.seek(absolute);payload=stream.read(entry['size'])
assert sha(payload)==entry['sha256']=='3c0441d1c9d0dcb200f0825891b3e372a9b5d191f2003375052894c95bc6de00'
first,last,chunk_id,body_bytes=struct.unpack_from('<4I',payload);assert(first,last,chunk_id)==(0,41,16)
data=payload[8:8+body_bytes+12];assert len(data)==body_bytes+12
def chunks(begin,end):
 rows=[]
 while begin<end:
  kind,size,stamp=struct.unpack_from('<3I',data,begin);assert stamp==0x1803ffff and begin+12+size<=end
  rows.append((kind,begin+12,begin+12+size));begin+=12+size
 assert begin==end;return rows
root=chunks(0,len(data));assert len(root)==1 and root[0][0]==16
parts=chunks(root[0][1],root[0][2]);assert parts[2][0]==26
geometry_list=chunks(parts[2][1],parts[2][2]);declared={}
for gi in [103,104]:
 geometry=geometry_list[gi+1];assert geometry[0]==15
 flags,triangles,vertices,morphs=struct.unpack_from('<4I',data,geometry[1]+12)
 declared[gi]={'flags':f'{flags:08x}','declared_triangles':triangles,'declared_vertices':vertices,'morphs':morphs,'geometry_header_offset_in_rw':geometry[1]+12}
assert declared[103]['declared_triangles']==848 and declared[104]['declared_triangles']==176
metadata=json.loads((S/'VIF_COMMAND_METADATA.private.json').read_bytes());prior=json.loads((S/'OPTIMIZED_TOPOLOGY_PROJECTION.json').read_bytes())
prior_mesh={(x['geometry'],x['mesh']):x for x in prior['rows']}
grouped={};packet_outputs=[];private_mapping=[];parsed=[]
def fields(raw):return {'positions':raw[:12],'uv':raw[12:20],'rgba':raw[20:24],'normal':raw[24:27]}
for packet in metadata['packets']:
 gi,mesh,material=packet['geometry'],packet['mesh'],packet['material'];assert gi in [103,104]
 packet_size,alignment=struct.unpack_from('<II',data,packet['packet_header']);assert packet['pkt_begin']+packet_size==packet['pkt_end']and alignment==packet['align']
 for dma in packet['dma']:
  at=dma['offset'];end=at+16+dma['qwc']*16;assert sha(data[at:end])==dma['range_sha256']
 batches=[];current=None
 for command in packet['commands']:
  at=command['offset'];assert struct.unpack_from('<I',data,at)[0]==int(command['word'],16)
  if 'payload_first32_hex'in command:
   sample=bytes.fromhex(command['payload_first32_hex']);assert data[at+4:at+4+len(sample)]==sample
  if 'batch_header_bytes'in command:
   assert len(command['batch_header_bytes'])==4 and list(data[at+4:at+8])==command['batch_header_bytes']
   current={'header':command['batch_header_bytes'],'header_command':command};batches.append(current)
  fmt,addr=command.get('fmt'),command.get('addr')
  key={('68','011'):'position',('6a','012'):'normal',('64','013'):'uv',('6e','014'):'rgba',('61','011'):'first',('61','012'):'second',('6d','002'):'copies'}.get((fmt,addr))
  if key:
   assert current is not None and key not in current,(gi,mesh,key);current[key]=command
 previous=None;previous_base=None;packet_attrs=bytearray();packet_adc=bytearray();packet_triangle=bytearray();batch_rows=[];packet_slot_start=0
 g=grouped.setdefault(gi,{'attributes':bytearray(),'adc':bytearray(),'triangles':bytearray(),'mesh_rows':[],'slots':0,'triangle_count':0,'fresh_inputs':0,'copy_pairs':0,'duals':0,'batches':0})
 mesh_global_start=g['slots'];local_triangles=bytearray()
 for bi,batch in enumerate(batches):
  x,y,z,w=batch['header'];base=238+(485 if bi&1 else 0);assert w==x+2*y+2*z
  for key in ['position','normal','uv','rgba','first','second']:assert batch[key]['num']==x+y,(gi,mesh,bi,key)
  assert batch['normal']['unsigned']==0 and batch['rgba']['unsigned']==1
  n=x+y;attrs=[]
  for i in range(n):
   def item(key,size):a=batch[key]['offset']+4+size*i;return data[a:a+size]
   raw=item('position',12)+item('uv',8)+item('rgba',4)+item('normal',3);assert len(raw)==27;attrs.append(raw)
  first=struct.unpack_from('<'+'H'*n,data,batch['first']['offset']+4);second=struct.unpack_from('<'+'H'*n,data,batch['second']['offset']+4)
  if z:
   assert batch['copies']['num']==z and batch['copies']['unsigned']==1
   copy_words=struct.unpack_from('<'+'H'*(z*4),data,batch['copies']['offset']+4)
  else:assert 'copies'not in batch;copy_words=[]
  output=[None]*w;copy_provenance=[]
  for pair in range(2*z):
   src,dst=copy_words[2*pair:2*pair+2];source_address=src&0x7fff
   assert previous is not None and previous_base<=source_address<previous_base+len(previous)*3
   assert (source_address-previous_base)%3==0 and base<=dst<base+w*3 and (dst-base)%3==0
   old=previous[(source_address-previous_base)//3];ordinal=(dst-base)//3;assert output[ordinal]is None
   # Raw diagnostic attributes and original source identity remain unchanged;
   # only the source-encoded ADC high bit replaces the previous ADC state.
   output[ordinal]=(old[0],old[1],bool(src&0x8000));assert output[ordinal][1]==old[1]
   copy_provenance.append({'pair':pair,'source_previous_ordinal':(source_address-previous_base)//3,'output_ordinal':ordinal,'origin':list(old[0]),'adc':int(bool(src&0x8000))})
  for i in range(n):
   for token in ((first[i],)if i<x else(first[i],second[i])):
    address=token&0x7fff;assert base<=address<base+w*3 and(address-base)%3==0;ordinal=(address-base)//3;assert output[ordinal]is None
    output[ordinal]=((gi,mesh,bi,i),attrs[i],bool(token&0x8000))
  assert all(v is not None for v in output)
  raw=b''.join(v[1]for v in output);adc=bytes(int(v[2])for v in output);triangles=[]
  for i in range(2,w):
   if output[i][2]:continue
   a,b,c=i-2,i-1,i
   if i&1:a,b=b,a
   # Suppressed XYZ3 still advances queue/parity; previous two output slots
   # participate in the next enabled kick. No strip-length reset on ADC.
   triangles.append((a,b,c));global_indices=(g['slots']+a,g['slots']+b,g['slots']+c)
   record=struct.pack('<4I',*global_indices,material);packet_triangle.extend(record);g['triangles'].extend(record)
   local_triangles.extend(struct.pack('<4I',packet_slot_start+a,packet_slot_start+b,packet_slot_start+c,material))
  assert len(triangles)==prior_mesh[(gi,mesh)]['batches'][bi]['enabled_triangles']
  assert all(len({output[i][0]for i in tri})==3 and len({output[i][1][:12]for i in tri})==3 for tri in triangles)
  packet_attrs.extend(raw);packet_adc.extend(adc);g['attributes'].extend(raw);g['adc'].extend(adc)
  batch_rows.append({'batch':bi,'header':list(batch['header']),'header_offset_in_rw':batch['header_command']['offset']+4,'output_base':base,'geometry_global_vertex_start':g['slots'],'output_slots':w,'fresh_inputs':n,'dual_inputs':y,'copy_pairs':2*z,'triangle_count':len(triangles),'attributes27':digest(raw),'adc':digest(adc)})
  private_mapping.append({'geometry':gi,'mesh':mesh,'batch':bi,'copy_provenance':copy_provenance,'ordered_origins':[list(v[0])for v in output],'ordered_adc':list(adc)})
  parsed.append({'packet':packet,'batch':bi,'fields':batch,'first':first,'second':second,'copy_words':copy_words,'previous_base':previous_base,'previous_count':len(previous) if previous else 0,'base':base,'count':w})
  g['slots']+=w;g['triangle_count']+=len(triangles);g['fresh_inputs']+=n;g['copy_pairs']+=2*z;g['duals']+=y;g['batches']+=1;packet_slot_start+=w;previous,previous_base=output,base
 assert sum(v['triangle_count']for v in batch_rows)==prior_mesh[(gi,mesh)]['enabled_triangles']
 mr={'geometry':gi,'mesh':mesh,'material':material,'geometry_global_vertex_start':mesh_global_start,'output_slots':packet_slot_start,'triangle_count':sum(v['triangle_count']for v in batch_rows),'batch_count':len(batches),'optimized_batch_count':sum(bool(v['dual_inputs']or v['copy_pairs'])for v in batch_rows),'attributes27':digest(bytes(packet_attrs)),'adc':digest(bytes(packet_adc)),'triangles_geometry_global_indices':digest(bytes(packet_triangle)),'triangles_mesh_local_indices':digest(bytes(local_triangles)),'channel_digests':{k:digest(b''.join(fields(bytes(packet_attrs[i:i+27]))[k]for i in range(0,len(packet_attrs),27)))for k in ['positions','uv','rgba','normal']},'batches':batch_rows}
 packet_outputs.append(mr);g['mesh_rows'].append(mr)
geometries=[]
for gi,g in sorted(grouped.items()):
 geometries.append({'geometry':gi,**declared[gi],'output_slots':g['slots'],'triangle_count':g['triangle_count'],'fresh_inputs':g['fresh_inputs'],'dual_inputs':g['duals'],'copy_pairs':g['copy_pairs'],'batches':g['batches'],'attributes27':digest(bytes(g['attributes'])),'adc':digest(bytes(g['adc'])),'triangles_geometry_global_indices':digest(bytes(g['triangles']))})
assert len(packet_outputs)==5 and sum(x['batches']for x in geometries)==36
assert [x['triangle_count']for x in geometries]==[848,152]
def coordinate(offset):return {'offset_in_rw':offset,'offset_in_resource_payload':offset+8,'offset_in_ssf':section['offset']+entry['offset']+8+offset,'offset_in_pak':absolute+8+offset}
mutations=[]
def mutation(name,offset,before,after,scope,reason):
 assert data[offset:offset+len(before)]==before and len(before)==len(after)and before!=after
 mutations.append({'name':name,**coordinate(offset),'bytes':len(before),'before_hex':before.hex(),'after_hex':after.hex(),'scope':scope,'source_invalidity':reason,'precheck':'Exact original payload bytes compared before mutation; controller never mutates canonical/original input.'})
dual=next(v for v in parsed if v['fields']['header'][1]>0);x,y,z,w=dual['fields']['header'];scope={'geometry':dual['packet']['geometry'],'mesh':dual['packet']['mesh'],'batch':dual['batch']}
mutation('header_output_count_mismatch',dual['fields']['header_command']['offset']+4+3,bytes([w]),bytes([w-1]),scope,'NLOOP no longer equals single+2*dual+2*copy rows; input count is unchanged.')
offset=dual['fields']['second']['offset']+4+2*x
mutation('first_dual_second_destination_conflict',offset,struct.pack('<H',dual['second'][x]),struct.pack('<H',dual['first'][x]),scope,'First dual now writes its first output ordinal twice and leaves its second ordinal missing; reject duplicate/conflicting destination.')
copy=next(v for v in parsed if v['fields']['header'][2]>0);cw=copy['copy_words'];cp=copy['fields']['copies']['offset']+4;scope={'geometry':copy['packet']['geometry'],'mesh':copy['packet']['mesh'],'batch':copy['batch']}
source=cw[0];low=source&0x7fff;assert copy['previous_base']<=low<copy['previous_base']+copy['previous_count']*3 and(low-copy['previous_base'])%3==0
undefined=(source&0x8000)|(copy['previous_base']+copy['previous_count']*3)
mutation('copy_source_undefined_previous_endpoint',cp,struct.pack('<H',source),struct.pack('<H',undefined),scope,'Aligned source equals immediately previous output exclusive endpoint; not a defined previous-batch ordinal.')
mutation('copy_source_misaligned',cp,struct.pack('<H',source),struct.pack('<H',(source&0x8000)|(low+1)),scope,'Source remains inside previous output extent but is not aligned to stride3 ordinal.')
assert cw[1]!=cw[3]
mutation('copy_destination_duplicate_pair',cp+6,struct.pack('<H',cw[3]),struct.pack('<H',cw[1]),scope,'Second copy pair targets first pair destination; reject duplicate write and resulting undefined output gap.')
for name in sealed_names:assert pin(S/name)==sealed_before[name],'sealed original source evidence was modified'
serialization={'attributes27':'For each geometry: packet(mesh) order, batch order, complete output ordinal order. Per slot concatenate original position XYZ3 little-endian32-bit float bits(12B), original UV2 little-endian32-bit float bits(8B), stored RGBA4 bytes, signed normal XYZ3 original raw bytes. No numeric conversion/normalization, padding, IDs or ADC in this27B stream.','triangles16':'For each enabled i>=2 in batch order: eveni(i-2,i-1,i), oddi swap first2. Indices add geometry-global output-slot start; then mesh material index. Four LE32 words=16B per tuple. Suppressed ADC advances queue/parity and only disables current kick.','adc':'Separate one byte0/1 per complete output slot. Copies preserve raw attributes/source identity and replace only encoded ADC.','fnv1a64':'Standard unsigned wrap64 offset basis0xcbf29ce484222325, prime0x100000001b3, xor byte then multiply. Secondary explicitly named legacy-short-basis uses1469598103934665603; do not mix variants.'}
manual={'title':'GS Users Manual','version':'6.0 April2002','url':'https://www.scribd.com/document/784545197/GS-Users-Manual','sections':['3.2.3-.5 pages38-42','XYZ2/XYZ3 pages137-138'],'paraphrase':'XYZ3 advances the vertex queue without initiating a draw. The next enabled strip kick uses its preceding two vertex entries, including a suppressed entry; ADC does not restart the strip.','access':'Read through web tool from original manual text hosted at the supplied URL; no full manual reproduction.'}
portable={'schema':'mkar.bg103104.optimized-full-attribute-reference.v1','status':'ORIGINAL_PAYLOAD_SOURCE_IDENTITY_PROJECTION_ONLY','created_utc':datetime.now(timezone.utc).isoformat(),'chronology':{'existing_counts_mapping':'Parent reports topology/count mapping reference predates candidate; exact sealed files pinned here.','attribute_extension':'THIS full attribute+triangle serialization extension was authored AFTER parent reported an existing UNBUILT candidate. It does not claim to predate candidate authoring.','candidate_access':'No candidate source, candidate outputs, binaries or implementation algorithm were opened/read/imported.'},'serialization':serialization,'geometries':geometries,'meshes':[{k:v for k,v in m.items()if k!='batches'}for m in packet_outputs],'manual_source':manual,'limits':['Raw diagnostic attribute projection by source identity; not execution or equivalence of original VU transform, clipping, lighting, culling or raster arithmetic.','TOP alternation238/723 is only the authenticated selected packet domain, not a generic producer ABI.','Geometry104 declared176 triangles is retained separately from selected enabled triangle count152; never force the declaration to match projection.','Original payload and all raw attribute bytes stay private and are never embedded in this report/header.']}
save('PORTABLE_EXPECTED_ATTRIBUTES01.json',portable)
save('FULL_BATCH_REFERENCE.private.json',{'geometries':geometries,'packets':packet_outputs,'source_identity_mapping':private_mapping})
save('MUTATION_OFFSETS01.json',{'schema':'mkar.bg103104.optimized-original-mutation-offsets.v1','original_resource':{'pak_path':directory['pak']['path'],'offset_in_pak':absolute,'bytes':entry['size'],'sha256':sha(payload),'rw_offset_in_resource':8},'mutations':mutations,'limits':['Offsets are original source metadata coordinates, not scans for signatures.','Root must assert before_hex bytes against its actual unmodified selected input before applying a private fixture mutation.','No mutations executed here; no malformed-runtime success/refusal result is claimed.']})
lines=['#pragma once','#include <cstdint>','// Raw original-attribute projection; diagnostic topology only. Physical VU/raster equivalence OPEN.','// Attribute27 and triangle16 ordering/FNV basis defined in PORTABLE_EXPECTED_ATTRIBUTES01.json.','namespace mka::test {','struct OptimizedGeometryGolden { unsigned geometry,declared_triangles,declared_vertices,output_slots,triangles; const char* attributes_sha; std::uint64_t attributes_fnv; const char* triangles_sha; std::uint64_t triangles_fnv; };','inline constexpr OptimizedGeometryGolden optimized_geometry_goldens[]{']
for g in geometries:lines.append('    {%d,%d,%d,%d,%d,"%s",0x%sull,"%s",0x%sull},'%(g['geometry'],g['declared_triangles'],g['declared_vertices'],g['output_slots'],g['triangle_count'],g['attributes27']['sha256'],g['attributes27']['fnv1a64'],g['triangles_geometry_global_indices']['sha256'],g['triangles_geometry_global_indices']['fnv1a64']))
lines+=['};','struct OptimizedMeshGolden { unsigned geometry,mesh,material,output_slots,triangles; const char* attributes_sha; std::uint64_t attributes_fnv; const char* triangles_sha; std::uint64_t triangles_fnv; };','inline constexpr OptimizedMeshGolden optimized_mesh_goldens[]{']
for g in packet_outputs:lines.append('    {%d,%d,%d,%d,%d,"%s",0x%sull,"%s",0x%sull},'%(g['geometry'],g['mesh'],g['material'],g['output_slots'],g['triangle_count'],g['attributes27']['sha256'],g['attributes27']['fnv1a64'],g['triangles_geometry_global_indices']['sha256'],g['triangles_geometry_global_indices']['fnv1a64']))
lines+=['};','} // namespace mka::test'];(O/'optimized_topology_expected01.hpp').write_bytes(('\n'.join(lines)+'\n').encode())
save('REFERENCE_RECEIPT01.json',{'status':'PASS_ORIGINAL_ONLY_COMPLETE_ATTRIBUTES_AND_TRIANGLE_PROJECTION','controller':pin(Path(__file__)),'sealed_input_pins':sealed_before,'directory':pin(DIRECTORY),'original_payload':{'path':directory['pak']['path'],'offset':absolute,'bytes':entry['size'],'sha256':sha(payload),'rw_sha256':sha(data)},'portable_expected':pin(O/'PORTABLE_EXPECTED_ATTRIBUTES01.json'),'header':pin(O/'optimized_topology_expected01.hpp'),'private_batch_reference':pin(O/'FULL_BATCH_REFERENCE.private.json'),'mutation_offsets':pin(O/'MUTATION_OFFSETS01.json'),'counts':{'packets':len(packet_outputs),'batches':sum(x['batches']for x in geometries),'geometries':[{k:g[k]for k in ['geometry','declared_triangles','declared_vertices','output_slots','triangle_count','fresh_inputs','dual_inputs','copy_pairs','batches']}for g in geometries]},'candidate_access':0,'canonical_edits':0,'builds':0,'original_program_or_oracle_runs':0,'model_requests':0,'publish_exclusions':['Original PAK/SSF/resource/packet/raw attribute bytes and private batch-source mapping remain private.','Only authored controller, portable hash/count/header, selected mutation offsets and receipt are proposed public artifacts.']})
print(json.dumps({'receipt':pin(O/'REFERENCE_RECEIPT01.json'),'geometries':geometries,'meshes':[{k:m[k]for k in ['geometry','mesh','material','output_slots','triangle_count']}for m in packet_outputs],'mutations':mutations},indent=2))
