"""Bounded selected ARMORY_ROCKS record metadata inspection in existing native decoder read order.
Not a VIF/geometry decoder and not a replacement runtime parser. No original payload is written.
"""
from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
M=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\mko-source')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
directory=M/'SSF_DIRECTORY.json';j=json.loads(directory.read_bytes());section=next(s for s in j['sections']if s['name']=='armory.sec')
entry=next(x for x in section['entries']if x['name']=='ARMORY_ROCKS')
offset=j['member']['offset']+section['offset']+entry['offset']
with Path(j['pak']['path']).open('rb')as f:f.seek(offset);payload=f.read(entry['size'])
assert sha(payload)==entry['sha256']=='6beb67e68ca219db2be4953e6a2d07d8f019163cc96a7db657b3f1d2a788bc0e'
first,last,chunk_id,body_bytes=struct.unpack_from('<4I',payload)
assert(first,last,chunk_id,body_bytes)==(42,42,16,18444)
skip=8;n=body_bytes+12;b=payload[skip:skip+n]
def w(p):assert 0<=p<=len(b)-4;return struct.unpack_from('<I',b,p)[0]
def span(p,n):assert 0<=p<=len(b)-n;return b[p:p+n]
def chunks(begin,end):
 out=[]
 while begin<end:
  assert end-begin>=12
  kind,size,stamp=struct.unpack_from('<3I',b,begin);assert stamp==0x1803ffff
  stop=begin+12+size;assert stop<=end
  out.append(dict(id=kind,at=begin,begin=begin+12,end=stop));begin=stop
 assert begin==end;return out
def extent(c):return dict(offset_in_rw=c['at'],bytes=c['end']-c['at'],sha256=sha(span(c['at'],c['end']-c['at'])))
root=chunks(0,len(b));assert len(root)==1 and root[0]['id']==16
parts=chunks(root[0]['begin'],root[0]['end']);count=w(parts[0]['begin'])
assert parts[0]['id']==1 and parts[0]['end']-parts[0]['begin']==12 and len(parts)==count+4
assert parts[1]['id']==14 and parts[2]['id']==26
fr=chunks(parts[1]['begin'],parts[1]['end']);frame_count=w(fr[0]['begin'])
assert fr[0]['end']-fr[0]['begin']==4+frame_count*56 and len(fr)==frame_count+1
frames=[]
for i in range(frame_count):
 at=fr[0]['begin']+4+i*56
 frames.append(dict(index=i,offset_in_rw=at,affine_bits=[f'{w(at+k*4):08x}'for k in range(12)],
  parent=struct.unpack_from('<i',b,at+48)[0],flags=f'{w(at+52):08x}'))
gc=chunks(parts[2]['begin'],parts[2]['end']);geometry_count=w(gc[0]['begin']);assert len(gc)==geometry_count+1
atoms=[]
for i,c in enumerate(parts[3:-1]):
 assert c['id']==20;ac=chunks(c['begin'],c['end']);assert len(ac)==2 and ac[0]['id']==1 and ac[0]['end']-ac[0]['begin']==16 and ac[1]['id']==3
 row=dict(serialized_atomic_ordinal=i,frame=w(ac[0]['begin']),geometry=w(ac[0]['begin']+4),atomic_flags=f'{w(ac[0]['begin']+8):08x}',extent=extent(c),extensions=[])
 for e in chunks(ac[1]['begin'],ac[1]['end']):
  assert (e['end']-e['begin'])%4==0
  words=[f'{w(a):08x}'for a in range(e['begin'],e['end'],4)]
  row['extensions'].append(dict(id=f'{e["id"]:08x}',extent=extent(e),words=words))
  if e['id']==0x895302:
   assert len(words)==4;row['atomic_plugin_words']=words;row['source_selector_low12']=int(words[1],16)&0xfff;row['pipeline_id']=int(words[3],16)
 atoms.append(row)
geometries=[]
for i,g in enumerate(gc[1:]):
 assert g['id']==15 and w(g['begin'])==1
 p=g['begin']+12;flags,tri,vert,morph=struct.unpack_from('<4I',b,p);assert flags&0x1000000 and morph>=1
 mp=p+16+24*morph;mlkind,mllen,stamp=struct.unpack_from('<3I',b,mp);assert mlkind==8 and stamp==0x1803ffff
 ml=chunks(mp+12,mp+12+mllen);mcount=w(ml[0]['begin']);assert len(ml)==mcount+1
 materials=[]
 for mi,c in enumerate(ml[1:]):
  assert c['id']==7;mc=chunks(c['begin'],c['end']);sp=mc[0]['begin'];assert mc[0]['id']==1 and mc[0]['end']-sp==28
  mat=dict(material_ordinal=mi,extent=extent(c),stored_rgba=list(span(sp+4,4)),surface_bits=[f'{w(sp+16+k*4):08x}'for k in range(3)],textured=bool(w(sp+12)))
  if mat['textured']:
   tx=next(x for x in mc if x['id']==6);tc=chunks(tx['begin'],tx['end']);mat['texture_name']=span(tc[1]['begin'],tc[1]['end']-tc[1]['begin']).split(b'\0')[0].decode()
   mat['sampler_word']=f'{w(tc[0]["begin"]):08x}'
  ext=chunks(mc[-1]['begin'],mc[-1]['end']);assert len(ext)==1 and ext[0]['id']==0x895303
  e=ext[0];head=w(e['begin']);ver=head&65535;storage=head>>16;assert ver==5 and storage in(0,0x8000)
  cursor=e['begin'];mat['source_extension']=dict(version=ver,storage_flags=f'{storage:04x}',control_bits=f'{w(cursor+4):08x}',scalar04_bits=f'{w(cursor+8):08x}',
   color_word=f'{w(cursor+12):08x}',scalar0c_bits=f'{w(cursor+16):08x}',scalar10_bits=f'{w(cursor+20):08x}',
   vector_bits=[f'{w(cursor+24+k*4):08x}'for k in range(4)]if storage&0x8000 else None,tail_word=f'{w(e["end"]-4):08x}')
  assert e['end']-e['begin']==28+(16 if storage&0x8000 else 0);materials.append(mat)
 geometries.append(dict(geometry_ordinal=i,extent=extent(g),flags=f'{flags:08x}',declared_triangles=tri,declared_vertices=vert,morphs=morph,materials=materials))
textures=[x for x in section['entries']if x['type']&0x3fffffff==3];selected_texture=textures[first]
assert selected_texture['index']==73
out=dict(status='AUTHENTIC_SELECTED_RECORD_METADATA_NOT_DECODED_VIF_OR_RENDER_ADMISSION',source=pin(directory),pak_range=dict(path=j['pak']['path'],offset=offset,bytes=entry['size'],sha256=sha(payload)),texture_wrapper_words=[first,last],rw_offset_in_record=skip,rw_header_words=[chunk_id,body_bytes,0x1803ffff],
 rw_extent=dict(bytes=n,sha256=sha(b)),native_decoder_read_order_reference=pin(F/'runtime/src/native/retail_ssf_geometry.cpp'),
 native_clump_reference=pin(F/'runtime/src/native/retail_ssf_bundle.cpp'),native_diagnostic_fixture=pin(F/'tests/test_retail_ssf_native_geometry.cpp'),
 serialized_atomic_count=count,frame_count=frame_count,geometry_count=geometry_count,atomics=atoms,frames=frames,geometries=geometries,texture_record=selected_texture,
 runtime_order_limit='Serialized atomic ordinal is not silently equated with actual clump linked traversal or owner94 order. Source13BAC0/1C9910/13BB60/12FEE0 mapping retained separately.',
 limits=['No full VIF attributes/topology decode or native loading/drawing performed by this script.','Existing native diagnostic loader/test is the reusable decoder/render seam; this inspector only joins selected original fixed fields/ranges.'])
(D/'AUTHENTIC_ROCK_METADATA.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(dict(atomics=atoms,geometries=geometries,texture_record=selected_texture),indent=2))

