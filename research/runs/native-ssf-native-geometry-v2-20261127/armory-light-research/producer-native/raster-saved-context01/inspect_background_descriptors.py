"""Bounded read-only source/saved-RAM joins; no original execution or restore."""
from pathlib import Path
import hashlib,json,struct,re
R=Path(__file__).resolve().parent;B=R.parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(n,v):(R/n).write_text(json.dumps(v,indent=2)+'\n')
def main():
 elf=P/'research/inputs/SLUS_214.10';eb=elf.read_bytes();assert sha(eb)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
 h=struct.unpack_from('<16sHHIIIIIHHHHHH',eb);segments=[]
 for i in range(h[10]):
  s=struct.unpack_from('<8I',eb,h[5]+i*h[9])
  if s[0]==1:segments.append(dict(file_offset=s[1],vaddr=s[2],filesz=s[4],memsz=s[5]))
 def original(a,n):
  s=next(x for x in segments if x['vaddr']<=a and a+n<=x['vaddr']+x['filesz']);off=s['file_offset']+a-s['vaddr'];return eb[off:off+n],off
 sources=[(R,'0013f440'),(R,'001c9910'),(R,'001cc2d0'),(B/'raster-producers02','00301700'),(B/'raster-producers02','0013bb60'),(B/'raster-producers02','0013bd00'),(B/'raster-producers02','0031d7b0'),(B/'raster-producers02','0031ce60'),(B/'raster-source','0031aad0'),(B/'raster-source','0031b080'),(Path(r'D:\Codex\work\mkar-material-light-20261130\source'),'00306750')]
 sources += [(R,a) for a in ['0013f910','0013f9d0','0013ba20','0013b670','0013fd80','0031d3b0','0021fa00','0031cca0']]
 sources += [(B/'raster-producers02',a) for a in ['0031db60','0031d230','002136d0','001b1790']]
 joins=[];allwords=[]
 for directory,key in sources:
  p=directory/('ins_'+key+'.json');v=load(p);assert not v.get('has_more',False);words=v['items'];seq=bytearray()
  for w in words:
   a=int(w['address'],16);d=bytes.fromhex(w['bytes']);assert d==original(a,4)[0];seq+=d;allwords.append((a,d))
  row=dict(entry=key,listing=pin(p),listed_words=len(words),listed_sequence_sha256=sha(seq),all_listed_words_match_ELF=True)
  meta=directory/('meta_'+key+'.json')
  if meta.exists():
   m=load(meta);a=int(m['body_start'],16);end=int(m['body_end'],16)+1;body,off=original(a,end-a)
   seen={int(w['address'],16) for w in words};missing=sorted(set(range(a,end,4))-seen)
   row.update(metadata=pin(meta),start=f'{a:08x}',end_exclusive=f'{end:08x}',span_bytes=end-a,span_sha256=sha(body),file_offset=off,metadata_body_bytes=m['body_size'],listed_covers_contiguous_span=not missing,omitted_pcs=[f'{pc:08x}'for pc in missing],omitted_words_all_zero=all(original(pc,4)[0]==bytes(4)for pc in missing))
  joins.append(row)
 spans=[]
 for name,start,end in [('237b60-237c80.private.objdump.txt',0x237b60,0x237c80),('14a180-14a320.private.objdump.txt',0x14a180,0x14a320)]:
  p=R/name;seen=set()
  for line in p.read_text(encoding='utf-8-sig').splitlines():
   m=re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.*)$',line)
   if m:
    a=int(m[1],16);d=int(m[2],16).to_bytes(4,'little');assert original(a,4)[0]==d;seen.add(a);allwords.append((a,d))
  missing=sorted(set(range(start,end,4))-seen);assert all(original(a,4)[0]==bytes(4)for a in missing)
  d,off=original(start,end-start);spans.append(dict(start=f'{start:08x}',end_exclusive=f'{end:08x}',span_bytes=end-start,span_sha256=sha(d),file_offset=off,listing=pin(p),listed_words=len(seen),omitted_zero_pcs=[f'{a:08x}'for a in missing],function_boundary_claim=False))
 intake=load(B/'saved-light-context01/INTAKE_RESULT.json');auth=load(B/'saved-light-context01/ARMORY_LIGHT_CONTEXT_RESULT.json');selected=[x for x in auth['states'] if x['status']=='AUTHENTIC_ARMORY_SCENE0_SAVED_CONTEXT'];assert len(selected)==6
 layouts={x['path']:x['layout'] for x in intake['states']};rows=[]
 for item in selected:
  p=Path(item['path']);assert sha(p.read_bytes())==item['sha256']
  with p.open('rb') as f:f.seek(layouts[str(p)]['ram']);ram=f.read(33554432)
  def read(a,n):assert 0<a<=len(ram)-n,(p.name,hex(a),n);return ram[a:a+n]
  def u32(a):return struct.unpack('<I',read(a,4))[0]
  def hx(a):return f'{a:08x}'
  def words(a,n):return [hx(u32(a+4*i)) for i in range(n)]
  assert all(read(a,4)==d for a,d in allwords),'saved code differs from joined original listing'
  bg=u32(0x6600ac);assert hx(bg)==item['background_owner'];clump=u32(bg+0x1c);co=u32(0x64c5f4);ao=u32(0x64c5fc);mo=u32(0x64c604)
  assert u32(bg+0x18)==1 and u32(clump+co)==bg
  head=clump+8;node=u32(head);seen=set();atoms=[]
  while node!=head:
   assert node not in seen and len(seen)<4096;seen.add(node);atomic=node-0x40;assert u32(atomic+0x3c)==clump
   plugin=atomic+ao;desc=u32(plugin+8);geometry=u32(atomic+0x18);count=u32(geometry+0x24);assert count<4096;materials=[]
   for j in range(count):
    material=u32(u32(geometry+0x20)+j*4);texture=u32(material);raster=u32(texture) if texture else 0
    materials.append(dict(index=j,material=hx(material),source_plugin_words=words(material+mo,10),material_selector=hx(u32(material+mo+0x24)),bias_bits=hx(u32(material+mo+0x10)),rgba_bytes=list(read(material+4,4)),texture=hx(texture),raster=hx(raster),raster_format_byte=read(raster+0x23,1)[0] if raster else None,source_texture_alpha_class=('rgba' if (read(raster+0x23,1)[0]&15) in (1,5) else 'not_alpha_1_or_5') if raster else 'untextured'))
   atom=dict(list_index=len(atoms),atomic=hx(atomic),atomic_flags_byte2=read(atomic+2,1)[0],source_31db60_render_bit_set=bool(read(atomic+2,1)[0]&4),atomic_plugin_words=words(plugin,4),clump_backlink=hx(u32(atomic+0x3c)),geometry=hx(geometry),material_count=count,descriptor=hx(desc),materials=materials)
   if desc:
    atom['descriptor_inputs']=dict(vtable=hx(u32(desc)),generation=u32(desc+4),flags_byte8=read(desc+8,1)[0],raster_flags_byte9=read(desc+9,1)[0],source_atomic_flags=hx(u32(desc+0xc)),object_type=u32(desc+0x10),atomic_backlink=hx(u32(desc+0x14)),frame=hx(u32(desc+0x18)),owner_backlink=hx(u32(desc+0x1c)),blend_override=hx(u32(desc+0x2c)))
    assert u32(desc+0x14)==atomic
   atoms.append(atom);node=u32(node)
  rows.append(dict(path=str(p),sha256=item['sha256'],frame=item['frame'],ee_pc=item['EE_pc'],source_words_match_ELF=True,background_owner=hx(bg),background_owner_generation=u32(bg+4),background_owner_mask=hx(u32(bg+0x30)),clump=hx(clump),clump_owner_plugin_offset=co,atomic_plugin_offset=ao,material_plugin_offset=mo,clump_owner_backlink=hx(u32(clump+co)),atomics=atoms))
 save('ORIGINAL_WORD_JOIN.json',dict(status='LISTED_ORIGINAL_WORDS_JOINED',elf=pin(elf),pt_load_segments=segments,functions=joins,listed_words=sum(x['listed_words'] for x in joins),supplemental_original_spans=spans,source_parser=pin(B/'saved-light-context01/INTAKE_RESULT.json'),producer_ABI=pin(B/'saved-light-context01/PRODUCER_ABI_RECEIPT.json')))
 save('BACKGROUND_DESCRIPTOR_OBSERVATIONS.json',dict(status='AUTHENTICATED_SAVED_ARMORY_BACKGROUND_OBJECT_GRAPH',source_context=pin(B/'saved-light-context01/ARMORY_LIGHT_CONTEXT_RESULT.json'),word_join=pin(R/'ORIGINAL_WORD_JOIN.json'),controller=pin(__file__),states=rows,limits=['Saved graph/values only; no execution at31D7B0 or proof of unchanged values at future draw.','No inference from BSS, arbitrary GS cache or serialized zero slots.','Native atomic index identity needs an independently authenticated serialized-geometry join; runtime list indices are not asset indices.'],original_runs=0,state_writes=0,canonical_edits=0))
 print(json.dumps(dict(states=len(rows),atomics=[len(x['atomics']) for x in rows],selected=[[dict(index=a['list_index'],plugin=a['atomic_plugin_words'],descriptor=a.get('descriptor_inputs'),materials=a['materials']) for a in x['atomics'] if int(a['atomic_plugin_words'][0],16)&0x7fffffff in (0xb1,0xb2)] for x in rows]),indent=2))
if __name__=='__main__':main()
