from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent;E=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10');b=E.read_bytes();H=lambda q:hashlib.sha256(q).hexdigest();assert H(b)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
def pin(p):
 p=Path(p);v=p.read_bytes();return dict(path=str(p),bytes=len(v),sha256=H(v))
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(n,j):
 p=D/n;assert not p.exists();p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8',newline='\n');return pin(p)
po=struct.unpack_from('<I',b,28)[0];sz,num=struct.unpack_from('<HH',b,42);ps=[struct.unpack_from('<8I',b,po+i*sz) for i in range(num) if struct.unpack_from('<I',b,po+i*sz)[0]==1]
def raw(a,n):
 rs=[x for x in ps if x[2]<=a and a+n<=x[2]+x[4]];assert len(rs)==1;r=rs[0];return b[r[1]+a-r[2]:r[1]+a-r[2]+n]
def join(mp,ip,role):
 m=load(mp);j=load(ip);assert not j['has_more'];rows=j['items'];assert len(rows)==j['total'];a=int(m['body_start'],16);z=int(m['body_end'],16)+1
 pcs=[int(x['address'],16) for x in rows];assert pcs==sorted(set(pcs));missing=sorted(set(range(a,z,4))-set(pcs));assert not missing or (a==0x30ebc0 and missing==[0x30ec7c])
 for x in rows:assert bytes.fromhex(x['bytes'])==raw(int(x['address'],16),4)
 for pc in missing:assert raw(pc,4)==bytes(4)
 v=b''.join(bytes.fromhex(x['bytes']) for x in rows);assert len(v)==m['body_size']
 ranges=[]
 for pc in pcs:
  if ranges and ranges[-1][1]==pc:ranges[-1][1]=pc+4
  else:ranges.append([pc,pc+4])
 delays=[]
 for x in rows:
  pc=int(x['address'],16);w=int.from_bytes(bytes.fromhex(x['bytes']),'little');op=w>>26
  if op in(1,2,3,4,5,6,7,20,21,22,23) or(op==0 and w&63 in(8,9)):
   assert pc+4<z;delays.append(dict(control_pc=f'{pc:08x}',delay_pc=f'{pc+4:08x}'))
 return dict(role=role,entry=m['address'],start=f'{a:08x}',end_exclusive=f'{z:08x}',words=len(rows),bytes=len(v),original_listed_sha256=H(v),body_ranges=[dict(start=f'{lo:08x}',end_exclusive=f'{hi:08x}',sha256=H(raw(lo,hi-lo))) for lo,hi in ranges],physical_span_bytes=z-a,physical_span_sha256=H(raw(a,z-a)),omitted_words=[dict(pc=f'{pc:08x}',word='00000000',decode='NOP after unconditionalbranch+delay; no switchtable631470 target points here') for pc in missing],metadata=pin(mp),listing=pin(ip),delays=delays)
fs=[join(p,D/p.name.replace('meta_','ins_'),'NEW_COMPLETE_ORIGINAL_WORD_JOIN') for p in sorted(D.glob('meta_*.private.json'))]
old=Path(r'D:\Codex\work\mkar-native-reset-resources-20261201\source-aux01');reuse=[join(old/'meta_001a3190.private.json',old/'ins_001a3190.private.json','REUSED_COMPLETE_ORIGINAL_WORD_JOIN')]
q=Path(r'D:\Codex\work\mkar-native-queue-completion-20261201\source-intake');sj=load(q/'WORD_JOIN01.json');caller=next(x for x in sj['listings'] if x['listing'].endswith('ins_00126420.private.json'));assert caller['ranges'][0]['sha256']==H(raw(0x126420,748))
records=[]
for a,n,k in [(0x5cbb60,20,2),(0x5cbc40,132,1),(0x5cbb90,132,1),(0x5cbad0,132,1)]:
 v=raw(a,n);words=struct.unpack('<'+'I'*(n//4),v);records.append(dict(address=f'{a:08x}',bytes=n,sha256=H(v),consumer='0030ede0' if k==2 else'0030ebc0',constructor_kind=k,fields={f'{i*4:02x}':f'{w:08x}' for i,w in enumerate(words)}))
switch=raw(0x631470,28);switchtargets=struct.unpack('<7I',switch);assert 0x30ec7c not in switchtargets
pairs=[]
for a in (0x64c838,0x64c840,0x64c848):
 v=raw(a,8);pairs.append(dict(address=f'{a:08x}',bytes=8,sha256=H(v),u32_words=[f'{w:08x}' for w in struct.unpack('<2I',v)],authority='Actual30EBC0readsfirst2words viarecord+6C andpasses1D56B0; furtherroleunbound'))
bss=[]
for a,role in [(0x799cb0,'engineplugin_offset_result'),(0x799cb8,'live_engine_callback_count'),(0x799cbc,'registry_backing'),(0x799cc0,'registry_count'),(0x799cc4,'registry_capacity'),(0x799cc8,'registry_active'),(0x799ccc,'remembered_initial_capacity')]:
 assert any(x[2]+x[4]<=a and a+4<=x[2]+x[5] for x in ps);bss.append(dict(address=f'{a:08x}',role=role,initial_word='00000000',authority='ELFPT_LOADzero-fill atfreshprocessbirth only'))
r=dict(schema='MKA_GAME_PLUGIN131_ORIGINAL_WORD_JOIN_V1',status='PASS_ALL_COMPLETE_SELECTED_BODIES_AND_DELAYS',controller=pin(__file__),elf=pin(E),pt_loads=ps,new_complete_bodies=fs,reused_complete_bodies=reuse,reused_caller_receipt=pin(q/'WORD_JOIN01.json'),reused_126420=caller,descriptor_record_ranges=records,constructor_argument_pairs=pairs,switch_table=dict(address='00631470',bytes=28,sha256=H(switch),targets=[f'{x:08x}' for x in switchtargets]),omitted_word_private_listing=pin(D/'omitted_30ec7c.private.objdump.txt'),prior_sealer_failure=pin(D/'SEAL_FAILURE01.json'),birth=bss,counts=dict(new_bodies=len(fs),new_listed_words=sum(x['words'] for x in fs),new_physical_words=sum(x['physical_span_bytes']//4 for x in fs),reused_bodies=len(reuse),reused_words=sum(x['words'] for x in reuse),listed_control_delay_pairs=sum(len(x['delays']) for x in fs+reuse),descriptor_ranges=len(records)),limits=['No originalexecution/build/oracle/model/canonicalchanges.','30EBC0 has two listedranges totaling536B plus separatelydecodedNOP30EC7C in540Bspan; no conflation ofbody_sizeandcontiguousextent.','Referenceclassnamesneedseparateactualconsumerproof; no labelsinferredfromlibrw.','Pipelinebuilderimmediatecalleesorcodepointertargetsemanticsnotadmittedbytop-levelwordjoin.','Sourcecontracts/listings/dataareprivate; metadataallowlistrequiresseparatepublicationreview.'])
print(json.dumps(save('WORD_JOIN01.json',r),indent=2));print(r['counts'])
defs=[dict(order=0,key='00000002',parent_key='00000000',kind=2,template='005cbb60',published=None),dict(order=1,key='00010026',parent_key='00000000',kind=1,template='005cbc40',published=None),dict(order=2,key='00010006',parent_key='00000000',kind=1,template='005cbb90',published=None),dict(order=3,key='00001001',parent_key='00000000',kind=1,template='005cbad0',published=None),dict(order=4,key='00000001',parent_key='00000000',kind=1,template='005cbad0',published=None)]
s=dict(schema='MKA_GAME_PLUGIN131_STARTUP_DEFINITIONS_V1',status='SOURCE_JOINED_PENDING_DESCRIPTORS_ONLY',word_join=pin(D/'WORD_JOIN01.json'),rows=defs,registered_count=5,registration_order=[x['key'] for x in defs],activation_creation_order=['00010026','00010006','00001001','00000001','00000002'],invariants=['30E8D0copiesinputwords0/4/8/C thenoverridesrow+10withzero, regardlessinput+10.','Two5CBAD0referencesaredistinctkeyedrows, NOT deduplicatedbytemplateaddress.','Kind1recordmodule/idinitializecreatedobject+2C/+30;registryactivationthenoverrides+30withrowkey.','Registryinactiveafter30E5B0;five30E690callsdonotexecute30EBC0/30EDE0.','Capacity4 growswhenfifthrowappended; notanassetcountquota.'])
print(json.dumps(save('STARTUP_DEFINITIONS01.json',s),indent=2))
