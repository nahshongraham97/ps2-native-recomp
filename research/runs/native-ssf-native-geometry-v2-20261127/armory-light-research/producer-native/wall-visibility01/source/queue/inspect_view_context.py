from pathlib import Path
import hashlib,json,struct,collections
R=Path(__file__).resolve().parent;B=R.parents[1]
def load(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
intake=load(B/'saved-light-context01/INTAKE_RESULT.json')
context=load(B/'saved-light-context01/ARMORY_LIGHT_CONTEXT_RESULT.json')
metadata=load(B/'mko-source/MKO_PARSER_METADATA.json')
var=metadata['variables'][12];assert var['name']=='armoryBgndDataTable' and var['offset_bytes']==324 and var['size']==68
layouts={x['path']:x for x in intake['states']}
observations=[]
for row in context['states']:
 if row['status']!='AUTHENTIC_ARMORY_SCENE0_SAVED_CONTEXT':continue
 p=Path(row['path']);assert digest(p)==row['sha256']==layouts[str(p)]['sha256']
 with p.open('rb') as f:f.seek(layouts[str(p)]['layout']['ram']);ram=f.read(33554432)
 def read(a,n):assert 0<=a<=len(ram)-n;return ram[a:a+n]
 def u(a):return struct.unpack('<I',read(a,4))[0]
 def words(a,n):return [f'{u(a+4*i):08x}'for i in range(n)]
 channels=[]
 for i in range(4):
  a=0x69eae0+i*0xe4;direct=u(a+4);saved=u(a+0x14);cookie=u(a+0x18)
  result=dict(index=i,record=f'{a:08x}',camera=f'{u(a):08x}',direct_transform=f'{direct:08x}',saved_transform=f'{saved:08x}',saved_cookie=f'{cookie:08x}')
  for role,obj in [('direct',direct),('saved',saved)]:
   if obj:
    result[role]=dict(cookie=f'{u(obj+4):08x}',position_bits=words(obj+0xc0,3),euler_bits=words(obj+0xf0,3))
  result['saved_generation_valid']=bool(saved and u(saved+4)==cookie)
  channels.append(result)
 module=int(row['active_MKO_object'],16);data=u(module+0x74);bg=data+var['offset_bytes']
 fx=words(bg+0x1c,4)
 # Exact GP value is bound by the joined31D230 decompiler globals and
 # original instructions: count at64ED04, root at64ED00.
 count=u(0x64ed04);root=u(0x64ed00);nodes=[];sequence=[]
 assert count<=250
 base=0x7a2a10
 for i in range(count):
  a=base+28*i;nodes.append(dict(address=f'{a:08x}',left=f'{u(a+8):08x}',right=f'{u(a+4):08x}',key=struct.unpack('<i',read(a+16,4))[0],depth_bits=f'{u(a+20):08x}',kind=f'{u(a+12):08x}',object=f'{u(a+24):08x}'))
 by={int(x['address'],16):x for x in nodes};seen=set()
 def visit(a):
  if not a:return
  assert a in by and a not in seen;seen.add(a);n=by[a];visit(int(n['left'],16));sequence.append(n['address']);visit(int(n['right'],16))
 visit(root)
 observations.append(dict(path=str(p),sha256=row['sha256'],frame=row['frame'],channels=channels,background_data=f'{bg:08x}',wall_fx_fields=dict(zip(['1c','20','24','28'],fx)),queue=dict(count=count,root=f'{root:08x}',nodes=nodes,in_order=sequence)))
assert len(observations)==6
result=dict(status='READ_ONLY_AUTHENTIC_ARMORY_VIEW_AND_QUEUE_OBSERVATIONS',states=observations,source_context_sha256=digest(B/'saved-light-context01/ARMORY_LIGHT_CONTEXT_RESULT.json'),parser_intake_sha256=digest(B/'saved-light-context01/INTAKE_RESULT.json'),original_word_join_sha256=digest(R/'ORIGINAL_WORD_JOIN.json'),limits=['Saved data observations only. No state restored, game executed, owner retargeting inferred, or game/native admission.','The directcamera-transform and savedgeneration handle are distinct channels; common initialidentity does not make them gameplayer state.'],state_writes=0,oracle_runs=0)
(R/'VIEW_QUEUE_OBSERVATIONS.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
print('ARMORY_VIEW_QUEUE_OBSERVATIONS',[(x['frame'],x['channels'][0]['direct_transform']==x['channels'][0]['saved_transform'],x['wall_fx_fields'],x['queue']['count'])for x in observations])
