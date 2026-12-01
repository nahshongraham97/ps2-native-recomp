from pathlib import Path
import json,struct,hashlib,collections
O=Path(__file__).resolve().parent;D=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\mko-source')
j=json.loads((D/'SSF_DIRECTORY.json').read_bytes());s=j['sections'][0];r=s['entries'][9]
assert (s['type'],r['type'],r['name'])==(1,2,'ARMORY_SMOKEPUFF')
p=Path(j['pak']['path']);absolute=j['member']['offset']+s['offset']+r['offset']
with p.open('rb') as f:f.seek(absolute);b=f.read(r['size'])
assert hashlib.sha256(b).hexdigest()==r['sha256']
u=lambda a:struct.unpack_from('<I',b,a)[0]
n=b[4];assert n==0;rw=13;w,h=u(5),u(9);assert (w,h)==(64,64)
assert (u(rw),u(rw+4),u(rw+8),u(rw+12),u(rw+16))==(1,8,0x1803ffff,0x325350,0x1101)
header=rw+76;fields=[u(header+4*i) for i in range(16)];assert fields[:4]==[64,64,8,0x22504]
data=header+64;backing,pixoff,paloff=u(data+12),u(data+16),u(data+20)
base=((r['offset']+data+24+127)&~127)-r['offset'];ph=base+pixoff;ch=base+paloff;tw,th=u(ph+32),u(ph+36)
assert base+backing<=len(b) and ph+80+tw*th*4<=ch and ch+1104<=len(b)
block=[[0,1,4,5,16,17,20,21],[2,3,6,7,18,19,22,23],[8,9,12,13,24,25,28,29],[10,11,14,15,26,27,30,31]]
word=[[[0,1,4,5,8,9,12,13],[2,3,6,7,10,11,14,15]],[[8,9,12,13,0,1,4,5],[10,11,14,15,2,3,6,7]]]
inverse=[None]*2048
for y in range(32):
 for x in range(64):
  a=block[y//8][x//8]*256+((y&7)//2)*64+word[0][y&1][x&7]*4;inverse[a//4]=y*64+x
indices=bytearray();rgba=bytearray()
for y in range(h):
 for x in range(w):
  lx,ly=x%128,y%64;wx,wy=lx%16,ly%16;col,row=wy//4,wy%4
  a=block[ly//16][lx//16]*256+col*64+word[((row&2)//2)^(col&1)][row&1][wx&7]*4+(wx&8)//4+(row&2)//2
  xy=inverse[a//4];cx,cy=xy%64,xy//64;src=(((y//64*32+cy)*tw+x//128*64+cx)*4)+(a&3);assert src<tw*th*4
  idx=b[ph+80+src];indices.append(idx);pi=(idx&~24)|((idx&8)<<1)|((idx&16)>>1);rgba.extend(b[ch+80+pi*4:ch+80+pi*4+4])
(O/'ARMORY_SMOKEPUFF.authentic-payload06.bin').write_bytes(b);(O/'ARMORY_SMOKEPUFF.indices06.bin').write_bytes(indices);(O/'ARMORY_SMOKEPUFF.rgba-raw-alpha06.bin').write_bytes(rgba)
# Observation of the source-produced atlas, followed by source construction join.
intake=json.loads((D.parent/'saved-light-context01/INTAKE_RESULT.json').read_bytes());st=next(x for x in intake['states'] if 'f017793.state' in x['path']);p=Path(st['path']);sb=p.read_bytes();assert hashlib.sha256(sb).hexdigest()==st['sha256'];ram=sb[st['layout']['ram']:st['layout']['ram']+33554432]
ru=lambda a:struct.unpack_from('<I',ram,a)[0];sm=json.loads((O/'SMOKE_SAVED_RESOURCE_GRAPH03.json').read_bytes())['resources'][0];obj=int(sm['address'],16);table=ru(obj+0x1ec);atlas=[list(struct.unpack_from('<2I',ram,table+8*i)) for i in range(6)]
expected=[[0,0],[0x41a80000,0],[0x42280000,0],[0,0x42000000],[0x41a80000,0x42000000],[0x42280000,0x42000000]];assert atlas==expected
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
out=dict(status='AUTHENTIC_TYPE2_EMPTY_WRAPPER_TEXTURE_AND_SOURCE_ATLAS',outer_section=dict(index=s['index'],type=s['type'],name=s['name'],offset=s['offset'],size=s['size'],SEC_version=4,SEC_class=3),resource=r,absolute_pak_payload_offset=absolute,wrapper=dict(name_bytes=0,embedded_name='',width=w,height=h,RW_offset=rw),native_decoder_gap='Current decode_retail_ssf_texture rejects empty wrapper names; original3015E0 permits zero and3011D0 calls it for rawtype2/3. Need explicit type2 empty-wrapper admission; directory name is separate metadata.',raster_fields=[f'{x:08x}' for x in fields],sampler_serialized='00001101',sampler_source_normalized='00001102',alpha_class='source format2504 alpha-capable; raw alpha retained',backing=dict(base=base,bytes=backing,pixel_header=ph,palette_header=ch,transfer_width=tw,transfer_height=th),decoded=dict(method='Independent direct transcription of existing native texture serialized permutation, allowing the original empty wrapper; not a run of native decoder/candidate',indices_sha256=hashlib.sha256(indices).hexdigest(),rgba_raw_alpha_sha256=hashlib.sha256(rgba).hexdigest(),rgba_bytes=len(rgba),alpha_histogram=dict(sorted(collections.Counter(rgba[3::4]).items())),decoder_source_sha256=hashlib.sha256((F/'runtime/src/native/retail_ssf_texture.cpp').read_bytes()).hexdigest()),atlas=dict(texture_definition_words=['00000001','00000006','3ea8f5c3','3f800000'],source='2FA9D0->2FC840->2E95F0;2E60E0(kind19)->2E95A0',columns=3,frames=6,frame_width_pixels=21,frame_height_pixels=32,frame_width_word='41a80000',frame_height_word='42000000',origin_pixel_words=[[f'{x:08x}' for x in row] for row in atlas],diagnostic_normalization='divide pixel origins/span by actual decoded64x64 once for native normalized UV; source packet performs its own texture-dimension division',numeric_limit='2FC840 float MUL/DIV/CVT fields and frame timing require the explicit retained-AOT mapping policy; saved atlas is corroboration, not general CVT rounding proof'),original_VU_raster_equivalence='OPEN')
(O/'SMOKE_TEXTURE_ATLAS06.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
