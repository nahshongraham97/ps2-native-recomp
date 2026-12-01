from pathlib import Path
import struct,json,hashlib
O=Path(__file__).resolve().parent;D=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\mko-source')
b=(D/'armory_fx.mko').read_bytes();assert hashlib.sha256(b).hexdigest()=='0f458f4c92f275c997c8343385619afafc6d7686ec6163477b49653400128163'
def u(o):assert 0<=o<=len(b)-4;return struct.unpack_from('<I',b,o)[0]
def span(o,n):assert 0<=o<=o+n<=len(b);return dict(offset=o,bytes=n,sha256=hashlib.sha256(b[o:o+n]).hexdigest(),raw_hex=b[o:o+n].hex())
h=list(struct.unpack_from('<8I',b));p=32+4*h[0];fi=span(32,4*h[0]);functions=[]
for i in range(h[0]):
 w=[u(p+4*k) for k in range(5)];n=w[4];assert n<=len(b)//4
 functions.append(dict(index=i,row=span(p,20+4*n),words=w,links=[u(p+20+4*k) for k in range(n)]));p+=20+4*n
vi=span(p,4*h[6]);p+=4*h[6];variables=[]
for i in range(h[6]):
 w=[u(p+4*k) for k in range(5)];n=w[4];assert n<=len(b)//4
 variables.append(dict(index=i,row=span(p,20+4*n),words=w,links=[u(p+20+4*k) for k in range(n)]));p+=20+4*n
names=p;strings=names+h[2];types=strings+h[3];data=types+h[4];code=data+h[7];assert code+h[1]<=len(b)
def name(off):
 assert 1<=off<=h[2];a=names+off-1;z=b.index(b'\0',a,names+h[2]);return b[a:z].decode('ascii')
for f in functions:
 f['name']=name(f['words'][0]);f['code_start']=code+4*f['words'][1]
for v in variables:
 v['name']=name(v['words'][0]);v['payload_start']=data+4*v['words'][2]
selected=[]
for i in [17,18,19,20]:
 v=variables[i];w=v['words'];t=types+w[1]-1;n=b[t+4];needed=4*n*w[3]
 v.update(type_schema=span(t,5+n),source_type_id=u(t),field_codes=list(b[t+5:t+5+n]),payload=span(v['payload_start'],needed),payload_words=[f'{u(v["payload_start"]+4*k):08x}' for k in range(needed//4)],prefix=span(v['payload_start']-4,4))
 selected.append(v)
funcs=[]
for i in [8,9,52]:
 f=functions[i];end=functions[i+1]['code_start'] if i+1<len(functions) else code+h[1]
 f['code']=span(f['code_start'],end-f['code_start']);funcs.append(f)
ss=json.loads((D/'SSF_DIRECTORY.json').read_bytes());entry=next(x for x in ss['sections'] if x['name']=='armory_fx.mko')
cat=next(x for x in json.loads((D/'ELF_SSF_NAME_JOINS.json').read_bytes())['entries'] if x['filename']=='armory_fx.mko')
out=dict(status='AUTHENTIC_DIRECT_SSF_TYPE2_FIXED_SMOKE_METADATA_LAYOUT',pak=ss['pak'],member=ss['member'],outer_ssf_class=0,outer_section=entry,inner_sec_or_resource_layer=None,name_authority=cat,absolute_pak_payload_offset=ss['member']['offset']+entry['offset'],header=span(0,32),header_words=h,format='MKA layout selected by authenticated section and original2170E0 consumer; no magic/version word exists in this header',function_index_table=fi,variable_index_table=vi,regions={k:span(a,n) for k,a,n in [('names',names,h[2]),('strings',strings,h[3]),('types',types,h[4]),('data',data,h[7]),('code',code,h[1])]},selected_variables=selected,selected_functions=funcs,all_descriptor_spans=dict(functions=[dict(index=x['index'],offset=x['row']['offset'],bytes=x['row']['bytes'],name=x['name']) for x in functions],variables=[dict(index=x['index'],offset=x['row']['offset'],bytes=x['row']['bytes'],name=x['name']) for x in variables]),minimal_native_admission='Open authenticated outer section2/type2 as owned bytes; bound8-word header/table walks/names/types/selected links and payloads/functions. Admit only fixed named smoke program and source factory6; execute typed native program, no serialized pointer import or generic VM. No nested art resource index exists for this direct script.',loose_paths_checked_missing=[r'C:\Users\nahsh\mk port\milestone_work_verified_playable_20261110\games\mkarmageddon\disc\art\armory_fx.mko',r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp\build\r192-hooks\game\disc\art\armory_fx.mko',r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp\build\game\disc\art\armory_fx.mko'],loose_limit='The existing D extraction is proof input, not a shipping resource fallback. No actual existing loose disc path was found among these canonical roots.',layout_authority=[dict(path=str(D/'MKO_DECODE_SPECIFICATION.txt'),sha256=hashlib.sha256((D/'MKO_DECODE_SPECIFICATION.txt').read_bytes()).hexdigest()),dict(path=str(D/'002170e0.joined.txt'),sha256=hashlib.sha256((D/'002170e0.joined.txt').read_bytes()).hexdigest()),dict(path=str(D/'00216d80.joined.txt'),sha256=hashlib.sha256((D/'00216d80.joined.txt').read_bytes()).hexdigest())])
(O/'SMOKE_ASSET_INGRESS06.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(dict(header_words=h,regions={k:(v['offset'],v['bytes']) for k,v in out['regions'].items()},variables=[(v['index'],v['name'],v['row']['offset'],v['type_schema']['offset'],v['payload_start'],v['payload_words']) for v in selected],functions=[(f['index'],f['name'],f['row']['offset'],f['code_start'],f['code']['bytes']) for f in funcs]),indent=2))
