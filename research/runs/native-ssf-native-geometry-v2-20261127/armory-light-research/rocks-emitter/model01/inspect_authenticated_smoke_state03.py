from pathlib import Path
import json, hashlib, struct
O=Path(__file__).resolve().parent
B=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
intake=json.loads((B/'saved-light-context01/INTAKE_RESULT.json').read_bytes())
sr=next(x for x in intake['states'] if 'f017793.state' in x['path'])
p=Path(sr['path']); raw=p.read_bytes(); assert hashlib.sha256(raw).hexdigest()==sr['sha256']
ram=raw[sr['layout']['ram']:sr['layout']['ram']+33554432]; assert len(ram)==33554432
def u(a):
 assert 0<=a<=len(ram)-4
 return struct.unpack_from('<I',ram,a)[0]
def ws(a,n):return [f'{u(a+4*i):08x}' for i in range(n)]
def text(a):
 assert 0<a<len(ram)
 return ram[a:ram.index(b'\0',a,a+256)].decode('ascii')
def valid(a,c):return bool(a and u(a+4)==c)
groups=[]; found=[]
for i in range(15):
 slot=0x795340+8*i; g,c=u(slot),u(slot+4)
 if not valid(g,c):continue
 n=u(g+0x1c); a=u(g+0x20); assert n<=u(g+0x18)<=10000
 row=dict(index=i,address=f'{g:08x}',cookie=f'{c:08x}',count=n,mask=f'{u(g+0x14):08x}',header=ws(g,16))
 groups.append(row)
 for j in range(n):
  r,k=u(a+8*j),u(a+8*j+4)
  if not valid(r,k):continue
  name=text(u(r+0x2ac))
  if name!='rock_crush_smoke':continue
  assert u(r)==0x59fd90
  e=u(r+0x244); ec=u(r+0x240); bc=u(r+0x24c); bl=u(r+0x250); bp=[u(bl+4*t) for t in range(bc)]
  assert ec<=1000 and bc<=10
  found.append(dict(group=i,index=j,name=name,name_pointer=f'{u(r+0x2ac):08x}',address=f'{r:08x}',cookie=f'{k:08x}',header=ws(r,16),
   root_80_9c=ws(r+0x80,8),priority=u(r+0x2c),particle_limit=u(r+0x94),
   render_flags=f'{u(r+0x194):08x}',primary_mask=f'{u(r+0x254):08x}',secondary_mask=f'{u(r+0xa4):08x}',texture_ref=f'{u(r+0x1d4):08x}',texture_fields=ws(r+0x1dc,16),
   custom_update=f'{u(r+0x2a4):08x}',emitter_count=ec,behavior_count=bc,
   emitters=[dict(address=f'{e+0x380*t:08x}',head=ws(e+0x380*t,24),operator_count=u(e+0x380*t+0x360),operators=[ws(e+0x380*t+0x60+0x60*k,24) for k in range(u(e+0x380*t+0x360))],matrix_pointer=f'{u(e+0x380*t+0x370):08x}') for t in range(ec)],
   behavior_pointer_list=f'{bl:08x}',
   behavior_records=[dict(address=f'{b:08x}',head=ws(b,24),compiled_update=f'{u(b+0x4c):08x}',operator_count=u(b+0xc0),operators=ws(b+0xd0,u(b+0xc0)*12),initializer_count=u(b+0x340),initializers=ws(b+0x344,u(b+0x340)*5)) for b in bp]))
out=dict(status='READ_ONLY_AUTHENTIC_SAVED_RESOURCE_GRAPH_OBSERVATION_NOT_EXECUTION_OR_EQUIVALENCE',state=str(p),sha256=sr['sha256'],ram_offset=sr['layout']['ram'],groups=groups,resources=found,lcg_state=f'{u(0x64c808):08x}',game_step=f'{u(0x64de94):08x}')
(O/'SMOKE_SAVED_RESOURCE_GRAPH03.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
