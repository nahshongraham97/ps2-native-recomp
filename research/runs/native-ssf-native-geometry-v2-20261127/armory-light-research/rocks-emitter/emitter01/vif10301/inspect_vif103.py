"""Private exact packet/command metadata; no VIF execution/decoder changes."""
from pathlib import Path
import json,struct,hashlib
D=Path(__file__).resolve().parent
parent=D.parent
driver=(parent/"background_frame_alias.py").read_text()
driver=driver[:driver.index("selected=[")]
# Its __file__ must stay the authenticated metadata controller location.
output=D
scope=dict(globals(),__file__=str(parent/"background_frame_alias.py"))
exec(compile(driver,str(parent/"background_frame_alias.py"),"exec"),scope)
globals().update(scope);D=output
out=[];mismatches=[]
for gi in (103,104):
 g=gc[gi+1];p=g['begin']+12;morph=w(p+12)
 mp=p+16+24*morph;ml_end=mp+12+w(mp+4);ep=ml_end
 ext=chunks(ep+12,ep+12+w(ep+4));assert len(ext)==1 and ext[0]['id']==0x50e
 bm=ext[0];mesh_count=w(bm['begin']+4);np=ep+12+w(ep+4)
 for mi in range(mesh_count):
  packet_header=np;pkt_size,align=struct.unpack_from('<2I',b,np);np+=8
  pkt_begin=np;pkt_end=np+pkt_size;np=pkt_end
  dp=pkt_begin
  while dp<pkt_end and b[dp]==b'PAD128'[(dp-pkt_begin)%6]:dp+=1
  commands=[];cl=wl=1;batch=0;done=False;dma=[]
  while not done:
   tag=w(dp);qwc=tag&65535;ident=(tag>>28)&7;assert ident in (0,1,6)
   vend=dp+16+qwc*16;assert vend<=pkt_end;vp=dp+8
   dma.append(dict(offset=dp,qwc=qwc,id=ident,range_sha256=sha(span(dp,vend-dp))))
   while vp<vend:
    v=w(vp);cmd=(v>>24)&127;row=dict(offset=vp,word=f'{v:08x}',cmd=f'{cmd:02x}',cl=cl,wl=wl,batch_assumed_by_current_decoder=batch)
    old=vp
    if cmd in (0,4,5,0x10,0x11,0x13):vp+=4
    elif cmd==1:cl=v&255;wl=(v>>8)&255;vp+=4;row['new_cycle']=[cl,wl]
    elif cmd==0x20:row['mask']=f'{w(vp+4):08x}';vp+=8
    elif cmd in(0x30,0x31):row['state_words']=[f'{w(vp+4+i*4):08x}'for i in range(4)];vp+=20
    elif cmd in(0x14,0x15,0x17):batch=0;vp+=4
    elif cmd>=0x60:
     vn=(cmd>>2)&3;vl=cmd&3;num=(v>>16)&255;num=num or 256
     addr=v&1023;usn=(v>>14)&1;fmt=cmd&0x6f;bits=(32>>vl)*(vn+1);size=((bits*num+31)//32)*4
     assert size<=vend-vp-4,(gi,mi,hex(vp),hex(v),size,vend-vp-4)
     row.update(num=num,addr=f'{addr:03x}',unsigned=usn,fmt=f'{fmt:02x}',payload_bytes_current_rule=size,
       payload_first32_hex=span(vp+4,min(size,32)).hex())
     if fmt==0x6e and usn==1 and addr==1 and cl==1:
      batch=b[vp+4];row['batch_header_bytes']=list(span(vp+4,size))
     if fmt==0x68 and usn==0 and addr in(0x11,2,0):
      if num!=batch:mismatches.append(dict(geometry=gi,mesh=mi,command=row,preceding_commands=commands[-8:]))
     vp+=4+size
    else:raise AssertionError(('unknown',gi,mi,hex(vp),hex(v)))
    assert vp>old;commands.append(row)
   assert vp==vend;batch=0
   if ident in(0,6):done=True
   else:dp=vend
  out.append(dict(geometry=gi,mesh=mi,material=w(bm['begin']+12+mi*8+4),packet_header=packet_header,pkt_begin=pkt_begin,pkt_end=pkt_end,align=align,dma=dma,commands=commands))
report=dict(schema='mkar.background.vif103-position-count-inspection.v1',status='PRIVATE_COMMAND_METADATA_CURRENT_DECODER_ASSUMPTIONS_NOT_VIF_EXECUTION',
 resource=pin(parent/'BACKGROUND_SELECTOR10_FRAME_ALIAS.json'),reader=pin(prior),decoder_source=pin(F/'runtime/src/native/retail_ssf_geometry.cpp'),controller=pin(Path(__file__)),packets=out,mismatches=mismatches)
(D/'VIF_COMMAND_METADATA.private.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(packets=len(out),mismatches=mismatches[:4],total_mismatches=len(mismatches)),indent=2))

