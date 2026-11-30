"""Use existing bounded PAK/SEC reader; authenticate and extract only Armory MKO."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import struct

D=Path(__file__).parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
TOOLS=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\forks')
READER=P/'tools/research/extract_mka_character_ssf.py'
PAK=P/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon/mkda.pak'
ELF=P/'research/inputs/SLUS_214.10'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
source_pins={str(p):sha(p) for p in [READER,TOOLS/'SSFExplorer/SSFExplorer/code/MKArchive.h',TOOLS/'SSFExplorer/SSFExplorer/code/SSFExplorer.cpp',
    *(TOOLS/'mkoasm/mkoasm').rglob('*.cpp'),*(TOOLS/'mkoasm/mkoasm').rglob('*.h'),TOOLS/'mkoasm/mkoasm/ini.c',TOOLS/'mkoasm/data/mka_def.txt']}
(D/'TOOL_SOURCE_PINS.json').write_text(json.dumps(source_pins,indent=2)+'\n',encoding='utf-8')
m=runpy.run_path(str(READER),run_name='bounded_reader')
item,ssf,pak_hash=m['read_pak_entry'](PAK,r'\ps2dvd\art\armory.ssf')
assert pak_hash.lower()=='ff51cdff04e6487460ef3c3a1db309a68ced43e4c4bfd084fa965cb41c8c227a'
outer=m['sec_entries'](ssf);assert outer is not None
elf=ELF.read_bytes();assert hashlib.sha256(elf).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
def original(va,size):
    assert 0x100000<=va and va+size<=0x64de80
    return elf[0x100+va-0x100000:0x100+va-0x100000+size]
def original_string(va):return original(va,96).split(b'\0',1)[0].decode('ascii')
scene=struct.unpack('<6I',original(0x5a0a30,24))
assert original_string(scene[1])=='armory.mko'
catalogue=scene[0]
name_joins=[]
for section in outer:
    address=catalogue+12*(section['index']+1)
    descriptor,offset,size=struct.unpack('<3I',original(address,12))
    assert offset==section['offset'] and size==section['size'],'ELFcatalogue must exactly matchSSFsectionextent'
    filename_pointer=struct.unpack('<I',original(descriptor,4))[0]
    name=original_string(filename_pointer)
    name_joins.append(dict(section_index=section['index'],catalogue_address=f'{address:08x}',catalogue_original_hex=original(address,12).hex(),
                           descriptor_address=f'{descriptor:08x}',descriptor_original_hex=original(descriptor,16).hex(),
                           filename_pointer=f'{filename_pointer:08x}',filename=name,offset=offset,size=size))
    section['name']=name
(D/'ELF_SSF_NAME_JOINS.json').write_text(json.dumps(dict(elf=dict(path=str(ELF),sha256=sha(ELF)),scene_index=2,
    scene_row_address='005a0a30',scene_row_original_hex=original(0x5a0a30,24).hex(),catalogue_address=f'{catalogue:08x}',entries=name_joins),indent=2)+'\n',encoding='utf-8')
rows=[];matches=[]
for section in outer:
    children=m['sec_entries'](section['payload'])
    row={k:v for k,v in section.items() if k!='payload'}
    row.update(sha256=hashlib.sha256(section['payload']).hexdigest(),signature=section['payload'][:32].hex(),is_sec=children is not None)
    if children is not None:
        row['entries']=[]
        for child in children:
            c={k:v for k,v in child.items() if k!='payload'}
            c['sha256']=hashlib.sha256(child['payload']).hexdigest();c['signature']=child['payload'][:32].hex()
            row['entries'].append(c)
            if child['name'].lower()=='armory.mko':matches.append((section,child))
    elif section['name'].lower()=='armory.mko':matches.append((None,section))
    rows.append(row)
(D/'SSF_DIRECTORY.json').write_text(json.dumps(dict(pak=dict(path=str(PAK),sha256=pak_hash.lower()),member=item,sections=rows),indent=2)+'\n',encoding='utf-8')
print('AuthenticatedSSF',item['index'],item['offset'],item['size'],len(outer),'sections')
for row in rows:print('Section',row['index'],row['type'],row['name'],'entries',len(row.get('entries',[])),row['signature'])
assert len(matches)==1,('exact named ArmoryMKO match count',len(matches))
section,child=matches[0]
assert child['type']==2,'named MKO must be script type2, not inferred from nearby data'
path=D/'armory.mko';assert not path.exists();path.write_bytes(child['payload'])
intake=dict(status='AUTHENTICATED_NAMED_ARMORY_MKO_EXTRACTED',pak=dict(path=str(PAK),sha256=pak_hash.lower()),ssf_member=item,
    outer_section={k:v for k,v in section.items() if k!='payload'} if section else None,
    mko={**{k:v for k,v in child.items() if k!='payload'},'path':str(path),'sha256':sha(path),'bytes':len(child['payload'])},
    offset_in_pak=item['offset']+(section['offset'] if section else 0)+child['offset'],
    naming_authority='OriginalELF scene2catalogue60C650, selected by151C50/26F070 and exactname lookup26EC40; all22offset/size extents match authenticatedSSFdirectory',
    reader=dict(path=str(READER),sha256=sha(READER)),tool_source_pins_unchanged=all(sha(p)==h for p,h in source_pins.items()),
    oracle_runs=0,canonical_edits=0)
assert intake['tool_source_pins_unchanged']
(D/'INTAKE.json').write_text(json.dumps(intake,indent=2)+'\n',encoding='utf-8')
print('MKO',sha(path),len(child['payload']),hex(intake['offset_in_pak']))
