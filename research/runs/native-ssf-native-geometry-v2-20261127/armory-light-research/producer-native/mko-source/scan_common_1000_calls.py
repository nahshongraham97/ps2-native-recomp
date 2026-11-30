"""Bounded original216C90 instruction-boundary walk; no script execution."""
from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent
b=(D/'armory.mko').read_bytes();m=json.loads((D/'MKO_PARSER_METADATA.json').read_bytes());layout=json.loads((D/'MKO_LAYOUT_JOINS.json').read_bytes())
elf=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10').read_bytes()
def at(va,n):
    assert 0x100000<=va and va+n<=0x64de80
    return elf[0x100+va-0x100000:0x100+va-0x100000+n]
sets=[struct.unpack('<3I',at(0x5acea0+12*i,12)) for i in range(struct.unpack('<I',at(0x5fea20,4))[0])]
def target(code):
    rows=[row for row in sets if row[0]&255==code>>24]
    assert len(rows)==1,('unknown native set',hex(code))
    _,table,count=rows[0];index=(code&0xffffff)-1;assert 0<=index<count,('unknown ordinal',hex(code))
    return struct.unpack('<I',at(table+4*index,4))[0]
known_wrappers={0x239f80:'150F30 genericcreation(group1000)',0x237560:'150F40 taskownedcreation(group1000)',
                0x233b90:'31E7A0 ownerconditionalcreation(group1000)',0x234b50:'292B60 positionedcreation(group1000)',
                0x234b80:'292BE0 trackedtaskcreation(group1000)'}
code=layout['regions']['code'];pc=code['offset'];end=pc+code['bytes'];commands=[];zero_words=[]
while pc<end:
    word=struct.unpack_from('<I',b,pc)[0]
    if word==0:zero_words.append(pc);pc+=4;continue
    assert pc+8<=end
    header=struct.unpack_from('<I',b,pc+4)[0];args=header&65535;size=8+4*args
    assert pc+size<=end,('instruction extent',pc,args)
    callee=target(word)
    owner=max((f for f in m['functions'] if m['functions_base']+f['offset_bytes']<=pc),key=lambda f:f['offset_bytes'])
    commands.append(dict(offset_in_mko=pc,bytes=size,raw_native_code=f'{word:08x}',callee=f'{callee:08x}',function=owner['name'],
                         raw_sha256=hashlib.sha256(b[pc:pc+size]).hexdigest(),arguments_hex=b[pc+8:pc+size].hex()))
    pc+=size
assert pc==end
matches=[dict(c,known_wrapper=known_wrappers[int(c['callee'],16)]) for c in commands if int(c['callee'],16) in known_wrappers]
out=dict(status='BOUNDED_DIRECT_CALL_SCAN_ONLY',mko_sha256=hashlib.sha256(b).hexdigest(),source_boundary_rule='216C90codewordzero advances4;othercodeword advances8+4*(followingwordlow16)',
    code_start=code['offset'],code_end=end,decoded_commands=len(commands),zero_padding_words=len(zero_words),
    target_wrappers={f'{k:08x}':v for k,v in known_wrappers.items()},direct_creation_matches=matches,
    commands=commands,scope='Authenticarmory.mko directnativecalls only. Does not proveabsence ofnestednativeFX/otherMKO/task-createdlights or common1000groupatdraw. Generalindirectcallclosure remainsOPEN.',oracle_runs=0)
(D/'COMMON_1000_DIRECT_CALL_SCAN.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print('BOUNDED_DIRECT_CALL_SCAN_ONLY',len(commands),'commands',len(matches),'direct1000creationmatches')
for row in matches:print(row['function'],hex(row['offset_in_mko']),row['known_wrapper'])
