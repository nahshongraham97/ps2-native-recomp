"""Join saved read-only instruction listings and selected data to original ELF."""
from pathlib import Path
import hashlib
import json
import struct

D=Path(__file__).parent
ELF=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
EXPECTED='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
data=ELF.read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(data)==EXPECTED
assert data[:6]==b'\x7fELF\x01\x01'
phoff=struct.unpack_from('<I',data,28)[0]
ents,num=struct.unpack_from('<HH',data,42)
loads=[]
for i in range(num):
    p=struct.unpack_from('<8I',data,phoff+i*ents)
    if p[0]==1:loads.append(dict(offset=p[1],vaddr=p[2],filesz=p[4],memsz=p[5]))
shoff=struct.unpack_from('<I',data,32)[0]
shents,shnum,shstr=struct.unpack_from('<HHH',data,46)
sections=[struct.unpack_from('<10I',data,shoff+i*shents) for i in range(shnum)]
names_section=sections[shstr]
names=data[names_section[4]:names_section[4]+names_section[5]]
reginfo_section=next(s for s in sections if names[s[0]:].split(b'\0',1)[0]==b'.reginfo')
reginfo_raw=data[reginfo_section[4]:reginfo_section[4]+reginfo_section[5]]
assert len(reginfo_raw)==24
gp=struct.unpack_from('<I',reginfo_raw,20)[0]
assert gp==0x6540f0
reginfo=dict(section='.reginfo',file_offset=reginfo_section[4],bytes=len(reginfo_raw),raw_hex=reginfo_raw.hex(),sha256=sha(reginfo_raw),gp=f'{gp:08x}',scope='ELF ABI metadata outside PT_LOAD, not runtime BSS data')
def at(va,size):
    hits=[p for p in loads if p['vaddr']<=va and va+size<=p['vaddr']+p['filesz']]
    assert len(hits)==1,('not uniquely filebacked',hex(va),size)
    p=hits[0];return data[p['offset']+va-p['vaddr']:p['offset']+va-p['vaddr']+size]
def string(va):
    try:b=at(va,96).split(b'\0',1)[0];return b.decode('ascii')
    except (AssertionError,UnicodeError):return None
rows=[]
seen={}
for ins_path in sorted(D.glob('ins_*.json')):
    value=json.loads(ins_path.read_bytes())
    if 'items' not in value:continue
    assert value['has_more'] is False
    words=value['items'];assert len(words)==value['total'] and value['offset']==0
    if not words:continue
    for w in words:
        original=bytes.fromhex(w['bytes']);assert len(original)==4
        assert at(int(w['address'],16),4)==original,(ins_path,w)
    entry=int(words[0]['address'],16)
    if entry in seen:
        assert words==seen[entry]
        continue
    seen[entry]=words
    runs=[]
    for w in words:
        pc=int(w['address'],16)
        if runs and pc==runs[-1][1]:runs[-1][1]+=4
        else:runs.append([pc,pc+4])
    start=runs[0][0];end=runs[-1][1]
    addresses={int(w['address'],16) for w in words}
    gaps=[f'{pc:08x}' for pc in range(start,end,4) if pc not in addresses]
    delays=[]
    for w in words:
        pc=int(w['address'],16);raw=int.from_bytes(bytes.fromhex(w['bytes']),'little');op=raw>>26
        is_control=op in (1,2,3,4,5,6,7,20,21,22,23) or (op==0 and raw&63 in (8,9)) or (op in (16,17,18) and (raw>>21)&31==8)
        if is_control:delays.append(dict(pc=f'{pc:08x}',instruction=w['instruction'],delay_pc=f'{pc+4:08x}',delay_listed=pc+4 in addresses,delay_original_hex=at(pc+4,4).hex()))
    stem=f'{entry:08x}'
    joined='\n'.join(f"{w['address']} {w['bytes']} {w['instruction']}" for w in words)+'\n'
    (D/(stem+'.joined.txt')).write_text(joined,encoding='utf-8')
    (D/(stem+'.span.bin')).write_bytes(at(start,end-start))
    meta_path=D/('meta_'+ins_path.stem[4:]+'.json')
    assert meta_path.is_file(),('missing saved body metadata',ins_path)
    meta=json.loads(meta_path.read_bytes())
    assert int(meta['address'],16)==entry
    rows.append(dict(entry=stem,listing=str(ins_path),listing_sha256=sha(ins_path.read_bytes()),body_metadata=str(meta_path),body_metadata_sha256=sha(meta_path.read_bytes()),listed_words=len(words),
                     start=f'{start:08x}',end_exclusive=f'{end:08x}',span_sha256=sha(at(start,end-start)),
                     covered_runs=[[f'{a:08x}',f'{b:08x}'] for a,b in runs],omitted_span_words=gaps,
                     omitted_original_words=[dict(address=g,hex=at(int(g,16),4).hex()) for g in gaps],branch_delay_slots=delays))
activation=[]
for i in range(14):
    va=0x5a0450+i*12;raw=at(va,12);mask,list_address,state=struct.unpack('<3I',raw)
    activation.append(dict(index=i,address=f'{va:08x}',mask=f'{mask:08x}',list_global=f'{list_address:08x}',initial_cache_state=state,raw_hex=raw.hex()))
scene_rows=[]
for i in range(96):
    va=0x5a0a00+i*24;raw=at(va,24);words=struct.unpack('<6I',raw)
    filename=string(words[1])
    if filename and filename.lower().endswith('.mko'):
        filename_raw=at(words[1],len(filename)+1)
        scene_rows.append(dict(scene_index=i,address=f'{va:08x}',words=[f'{w:08x}' for w in words],mko_filename=filename,
                               filename_original_hex=filename_raw.hex(),filename_sha256=sha(filename_raw),raw_hex=raw.hex()))
dispatch_raw=at(0x5f5480,28)
dispatch=[dict(record_tag=i,target=f'{target:08x}') for i,target in enumerate(struct.unpack('<7I',dispatch_raw))]
selected_data=dict(activation_table_14_rows=activation,scene_rows_with_original_mko_filenames=scene_rows,
                   dispatcher_table=dict(address='005f5480',raw_hex=dispatch_raw.hex(),entries=dispatch),
                   scene_table_search_scope='bounded inspection96entries; not a proved full scene-count declaration',
                   runtime_globals_not_filebacked=['0066008c','00660090','006600a0','0064ded4','0064dfd0','0064dfd4'])
(D/'DATA_JOINS.json').write_text(json.dumps(selected_data,indent=2)+'\n',encoding='utf-8')
result=dict(status='ALL_SELECTED_LISTED_WORDS_JOIN_ORIGINAL_ELF',elf_sha256=EXPECTED,pt_loads=loads,elf_abi_reginfo=reginfo,bodies=rows,
            unique_body_count=len(rows),listed_word_count=sum(r['listed_words'] for r in rows),
            limits='Ghidra decompiler is orientation only. Complete paginated listing means full returned body only; omitted span words and branch delay gaps remain explicit. Data tables are initial ELF bytes; mutable cache values are not immutable runtime state.',
            oracle_runs=0,native_credit_added=0)
(D/'SOURCE_WORD_JOINS.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(result['status'],len(rows),'bodies',result['listed_word_count'],'listedwords')
print('Activation14:',[(r['mask'],r['list_global'],r['initial_cache_state']) for r in activation])
print('Armory:',[r for r in scene_rows if 'armor' in r['mko_filename'].lower()])
