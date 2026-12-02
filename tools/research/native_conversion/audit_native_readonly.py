"""Structural native-memory audit of immutable storage and its actual uses.

Names do not grant or deny admission. A byte payload with logical indices and a
typed immutable game table are different from an address-indexed ELF window.
"""
from __future__ import annotations
import argparse,bisect,collections,json,re,struct
from pathlib import Path
if __package__:
    from . import native_storage_contracts as n
else:
    import native_storage_contracts as n

BYTE_TYPES={'std::uint8_t','uint8_t','std::byte','unsigned char'}
CONTROL={'if','for','while','switch','catch','sizeof','alignof','static_cast','reinterpret_cast','const_cast'}

def split_args(text):
    result=[];start=0;depth=0
    for i,c in enumerate(text):
        if c in '([{<':depth+=1
        elif c in ')]}>':depth-=1
        elif c==','and depth==0:result.append(text[start:i].strip());start=i+1
    result.append(text[start:].strip());return result

def functions(text):
    masked=n.mask_cpp(text);result=[]
    pattern=re.compile(r'\b(\w+)\s*\(([^;{}]*?)\)\s*(?:const\s*)?(?:noexcept\s*)?\{')
    for m in pattern.finditer(masked):
        if m[1]in CONTROL:continue
        if any(r['start']<=m.start()<r['end']for r in result):continue
        start=masked.index('{',m.start());end=n.balanced(masked,start)
        result.append(dict(name=m[1],params=m[2],start=m.start(),body_start=start+1,end=end,body=masked[start+1:end-1]))
    return result

def arrays(text):
    masked=n.mask_cpp(text);result=[]
    aliases=set(BYTE_TYPES)
    for m in re.finditer(r'using\s+(\w+)\s*=\s*([^;]+);',masked):
        if m[2].strip()in BYTE_TYPES:aliases.add(m[1])
    for m in re.finditer(r'\b(?:const\s+|constexpr\s+)(?:std::)?array\s*<\s*([^,<>]+)\s*,\s*(\d+)\s*>\s*(\w+)\s*(?:=\s*)?\{',masked):
        start=masked.index('{',m.start());end=n.balanced(masked,start);body=masked[start+1:end-1]
        cpp_type=m[1].strip();data=None
        if cpp_type in aliases:
            tokens=re.findall(r'0[xX][0-9a-fA-F]+|\d+',body)
            residue=re.sub(r'0[xX][0-9a-fA-F]+|\d+|[\s,{}uUlL]','',body)
            if not residue and len(tokens)==int(m[2]):
                values=[int(t,0)if t.lower().startswith('0x')else int(t)for t in tokens]
                if all(0<=v<=255 for v in values):data=bytes(values)
        result.append(dict(name=m[3],cpp_type=cpp_type,count=int(m[2]),byte_storage=cpp_type in aliases,data=data,start=m.start(),end=end))
    return result

def calls(function):
    body=function['body'];result=[]
    for m in re.finditer(r'\b(\w+)\s*(?:<[^<>]*>)?\s*\(',body):
        if m[1]in CONTROL:continue
        begin=body.index('(',m.start());end=n.balanced(body,begin,'(',')')
        result.append(dict(name=m[1],args=split_args(body[begin+1:end-1]),offset=function['body_start']+m.start()))
    return result

def mapped_bytes(elf,segments,address,size):
    found=[s for s in segments if s['vaddr']<=address and address+size<=s['vaddr']+s['file_size']]
    if len(found)!=1:return None
    offset=found[0]['file_offset']+address-found[0]['vaddr'];return elf[offset:offset+size]

def parse_regions(generator):
    text=Path(generator).read_text()
    return [dict(start=int(m[1],16),end=int(m[2],16),symbol=m[3])for m in re.finditer(r'ConstDataRegion\s*\{\s*0x([0-9a-fA-F]+)u\s*,\s*0x([0-9a-fA-F]+)u\s*,\s*"([^"]+)"\s*\}',text)]

def audit_text(text,elf=b'',segments=(),regions=()):
    funcs=functions(text);array_rows=arrays(text);readers={};issues=[];uses=[];native_tables=[];graph=collections.defaultdict(set)
    by_name={f['name']:f for f in funcs};call_rows={f['name']:calls(f)for f in funcs}
    for f in funcs:
        params=split_args(f['params']);pointer_indices=[];pointer_names=[]
        for i,p in enumerate(params):
            m=re.search(r'(?:const\s+)?(?:std::uint8_t|uint8_t|unsigned\s+char|std::byte)\s*\*\s*(\w+)',p)
            if m:pointer_indices.append(i);pointer_names.append(m[1])
        aliases=set(pointer_names)
        for _ in range(4):
            for m in re.finditer(r'\b(\w+)\s*=\s*(\w+)\s*;',f['body']):
                if m[2]in aliases:aliases.add(m[1])
        byte_reads=[m[0]for m in re.finditer(r'\b(\w+)\s*\[[^]]+\]',f['body'])if m[1]in aliases]
        if byte_reads:readers[f['name']]=dict(pointer_indices=pointer_indices,indexed_byte_reads=byte_reads,
            bounds_return_zero=bool(re.search(r'if\s*\([^;]+\)\s*return\s+(?:T\s*\{\}|0[ulUL]*|\{\})\s*;',f['body'])))
    changed=True
    while changed:
        changed=False
        for f in funcs:
            if f['name']in readers:continue
            if any(c['name']in readers for c in call_rows[f['name']])and re.search(r'(?:uint8_t|unsigned\s+char|std::byte)\s*\*',f['params']):
                readers[f['name']]=dict(pointer_indices=[0],indexed_byte_reads=[],bounds_return_zero=False);changed=True
    for f in funcs:
        for c in call_rows[f['name']]:
            if c['name']in by_name:graph[f['name']].add(c['name'])
    for array in array_rows:
        window=[]
        if array['data']is not None:
            for r in regions:
                if r['end']-r['start']==array['count']and mapped_bytes(elf,segments,r['start'],array['count'])==array['data']:
                    window.append(dict(start=f'{r["start"]:08x}',end=f'{r["end"]:08x}',sha256=n.sha_bytes(array['data'])))
        for f in funcs:
            aliases={array['name']+'.data()'}
            for m in re.finditer(r'\b(\w+)\s*=\s*'+re.escape(array['name'])+r'\s*\.\s*data\s*\(\s*\)',f['body']):aliases.add(m[1])
            for c in call_rows[f['name']]:
                reader=readers.get(c['name'])
                if not reader:continue
                if not any(i<len(c['args'])and any(alias in c['args'][i].replace(' ','')for alias in aliases)for i in reader['pointer_indices']):continue
                minus=[int(m[1],16)for arg in c['args']for m in re.finditer(r'-\s*0x([0-9a-fA-F]+)[uUlL]*',arg)]
                slices=[base for base in minus if array['data']is not None and mapped_bytes(elf,segments,base,len(array['data']))==array['data']]
                record=dict(function=f['name'],array=array['name'],helper=c['name'],arguments=c['args'],line=text.count('\n',0,c['offset'])+1,
                            cpp_type=array['cpp_type'],element_count=array['count'],original_base_subtractions=[f'{v:08x}'for v in minus],image_window_matches=window,
                            exact_image_slice_matches=[f'{v:08x}'for v in slices])
                if window or slices:
                    record['classification']='original_address_readonly_window'if minus else'opaque_ELF_window_read'
                    issues.append(dict(code='readonly_original_address_window_lookup',function=f['name'],array=array['name'],line=record['line']))
                    if reader['bounds_return_zero']:issues.append(dict(code='silent_zero_for_unbound_readonly_address',function=f['name'],array=array['name']))
                elif minus and any(any(s['vaddr']<=v<s['vaddr']+s['memory_size']for s in segments)for v in minus):
                    record['classification']='unresolved_original_address_observable'
                    issues.append(dict(code='unresolved_readonly_original_address_observable',function=f['name'],array=array['name']))
                else:record['classification']='logical_byte_payload_read'
                uses.append(record)
            direct=[m for m in re.finditer(r'\b'+re.escape(array['name'])+r'\s*\[([^]]+)\]',f['body'])]
            for m in direct:
                minus=[int(x,16)for x in re.findall(r'-\s*0x([0-9a-fA-F]+)[uUlL]*',m[1])]
                original=[v for v in minus if any(s['vaddr']<=v<s['vaddr']+s['memory_size']for s in segments)]
                if original:issues.append(dict(code='typed_table_original_address_observable',function=f['name'],array=array['name'],index_expression=m[1]))
                else:native_tables.append(dict(function=f['name'],array=array['name'],cpp_type=array['cpp_type'],index_expression=m[1],classification='ordinary_typed_table_index'if not array['byte_storage']else'logical_byte_payload_index'))
        array['image_window_matches']=window
    # Unsupported declaration spellings must not hide an original-VA operand.
    # This is unresolved evidence, rather than inferring an array's datatype.
    for f in funcs:
        for c in call_rows[f['name']]:
            if c['name']not in readers or any(u['function']==f['name']and u['line']==text.count('\n',0,c['offset'])+1 for u in uses):continue
            bases=[int(x,16)for arg in c['args']for x in re.findall(r'-\s*0x([0-9a-fA-F]+)[uUlL]*',arg)]
            if any(any(s['vaddr']<=v<s['vaddr']+s['memory_size']for s in segments)for v in bases):
                issues.append(dict(code='unresolved_readonly_original_address_observable',function=f['name'],helper=c['name'],reason='storage declaration or alias not resolved'))
    affected={i['function']for i in issues};changed=True
    while changed:
        changed=False
        for caller,callees in graph.items():
            if caller not in affected and callees&affected:affected.add(caller);changed=True
    return dict(schema='mkar.native-readonly-representation-audit/v1',passed=not issues,issues=issues,
                affected_functions=sorted(affected),direct_unsafe_functions=sorted({i['function']for i in issues}),
                arrays=[{k:v for k,v in row.items()if k!='data'}for row in array_rows],byte_readers=readers,uses=uses,ordinary_table_uses=native_tables,
                no_name_blacklist=True,native_credit_added=0)

def main():
    p=argparse.ArgumentParser();p.add_argument('--cpp',type=Path,required=True);p.add_argument('--elf',type=Path,required=True);p.add_argument('--generator',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    n.require(n.pin(a.elf)['sha256']==n.ELF_SHA,'retail_ELF_identity_mismatch')
    result=audit_text(a.cpp.read_text(),a.elf.read_bytes(),n.elf_segments(a.elf.read_bytes()),parse_regions(a.generator))
    result['inputs']=[n.pin(__file__),n.pin(a.cpp),n.pin(a.elf),n.pin(a.generator)]
    n.write_json(a.out,result);print(json.dumps(dict(passed=result['passed'],affected_functions=result['affected_functions'],uses=len(result['uses']),output=str(a.out))))
    raise SystemExit(0 if result['passed']else 2)
if __name__=='__main__':main()
