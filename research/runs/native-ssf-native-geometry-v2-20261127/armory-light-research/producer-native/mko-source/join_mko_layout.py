"""Compare existing-reader metadata with original2170E0 variable-row traversal."""
from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent
b=(D/'armory.mko').read_bytes();m=json.loads((D/'MKO_PARSER_METADATA.json').read_bytes())
def sha(x):return hashlib.sha256(x).hexdigest()
def u32(o):assert 0<=o<=len(b)-4;return struct.unpack_from('<I',b,o)[0]
def take(o,n):assert 0<=o<=o+n<=len(b);return b[o:o+n]
assert list(struct.unpack_from('<8I',b))==m['header']
cursor=32+4*m['header'][0];functions=[]
for f in m['functions']:
    start=cursor;words=struct.unpack('<5I',take(cursor,20));count=words[4]
    assert count<=len(b)//4
    links=list(struct.unpack('<'+'I'*count,take(cursor+20,4*count))) if count else []
    assert links==[x&0xffffffff for x in f['links']] and words[1]*4+4==f['offset_bytes']
    cursor+=20+4*count
    functions.append(dict(index=f['index'],name=f['name'],row_offset=start,row_end=cursor,name_offset_one_based=words[0],
        code_offset_words=words[1],declared_word2=words[2],local_descriptor_word3=words[3],link_count=count,links=[f'{x:08x}'for x in links],raw_sha256=sha(take(start,cursor-start))))
variable_index_offset=cursor;cursor+=4*m['header'][6];variables=[]
for v in m['variables']:
    start=cursor;words=struct.unpack('<5I',take(cursor,20));count=words[4]
    assert count<=len(b)//4
    links=list(struct.unpack('<'+'I'*count,take(cursor+20,4*count))) if count else []
    assert links==[x&0xffffffff for x in v['links']]
    assert list(words[1:4])==[v['unknown'],v['offset_words'],v['elements']]
    cursor+=20+4*count
    variables.append(dict(index=v['index'],variable_id_one_based=v['index']+1,name=v['name'],row_offset=start,row_end=cursor,
        name_offset_one_based=words[0],type_descriptor_offset_one_based=words[1],payload_offset_words=words[2],elements=words[3],
        link_count=count,links=[f'{x:08x}' for x in links],raw_sha256=sha(take(start,cursor-start))))
names_base=cursor;strings_base=cursor+m['header'][2];types_base=strings_base+m['header'][3];data_base=types_base+m['header'][4]
assert data_base==m['data_base']
for row in functions+variables:
    no=row['name_offset_one_based'];assert 1<=no<=m['header'][2]
    name=take(names_base+no-1,m['header'][2]-no+1).split(b'\0',1)
    assert len(name)==2 and name[0].decode('ascii')==row['name']
code_base=data_base+m['header'][7];code_end=code_base+m['header'][1]
assert code_end<=len(b) and take(code_end,len(b)-code_end)==b'\0'*(len(b)-code_end)
out=dict(status='EXISTING_READER_AND_ORIGINAL_2170E0_LAYOUT_AGREE',header=dict(offset=0,bytes=32,words=m['header'],raw_hex=b[:32].hex()),
    function_index_table=dict(offset=32,bytes=4*m['header'][0]),functions=functions,
    variable_index_table=dict(offset=variable_index_offset,bytes=4*m['header'][6]),variables=variables,
    regions=dict(names=dict(offset=names_base,bytes=m['header'][2]),strings=dict(offset=strings_base,bytes=m['header'][3]),
                 types=dict(offset=types_base,bytes=m['header'][4]),data=dict(offset=data_base,bytes=m['header'][7]),
                 code=dict(offset=code_base,bytes=m['header'][1]),trailing_zero_padding=dict(offset=code_end,bytes=len(b)-code_end)),
    default_variable_id_one_based=m['header'][5],default_variable_index=m['header'][5]-1,
    default_variable_name=m['variables'][m['header'][5]-1]['name'],
    note='Indexpointertable bytes are overwritten by2170E0 with runtime descriptoraddresses; they are not imported as native pointers. Rowstride=20+4*linkcount, not fixed20.',
    oracle_runs=0)
(D/'MKO_LAYOUT_JOINS.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print(out['status'],out['regions'],'default',out['default_variable_id_one_based'],out['default_variable_index'],out['default_variable_name'])
