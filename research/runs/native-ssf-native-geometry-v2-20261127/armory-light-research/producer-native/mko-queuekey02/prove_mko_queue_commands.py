"""Bounded original native-table/command join; no new parser or execution."""
from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent;BASE=D.parent;M=BASE/'mko-source'
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
E=P/'research/inputs/SLUS_214.10';elf=E.read_bytes();b=(M/'armory.mko').read_bytes()
def sha(raw):return hashlib.sha256(raw).hexdigest()
assert sha(elf)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
assert sha(b)=='ef477b4b6b375d98f91cbded1dd67213cf7b7c866de16c2d754c74f4a0281c44'
def original(a,n):
    assert 0x100000<=a and a+n<=0x64de80
    return elf[0x100+a-0x100000:0x100+a-0x100000+n]
def u32(a):return struct.unpack('<I',original(a,4))[0]
meta=json.loads((M/'MKO_PARSER_METADATA.json').read_bytes());scan=json.loads((M/'COMMON_1000_DIRECT_CALL_SCAN.json').read_bytes())
typed=json.loads((M/'ARMORY_TYPED_MKO_DATA.json').read_bytes())
assert sha((M/'MKO_PARSER_METADATA.json').read_bytes())==typed['parser_metadata_sha256']
assert scan['mko_sha256']==sha(b) and scan['decoded_commands']==2009
sets=[struct.unpack('<3I',original(0x5acea0+12*i,12)) for i in range(u32(0x5fea20))]
def resolve_native(code):
    rows=[x for x in sets if x[0]&255==code>>24];assert len(rows)==1
    setid,table,count=rows[0];ordinal=code&0xffffff;assert 1<=ordinal<=count
    at=table+4*(ordinal-1)
    return dict(encoded=f'{code:08x}',set_id=setid&255,ordinal_one_based=ordinal,table_word_address=f'{at:08x}',
                table_word_original_hex=original(at,4).hex(),callee=f'{u32(at):08x}')
fn=meta['functions'][29];assert fn['name']=='armory_wall_hider_startup'
start=meta['functions_base']+fn['offset_bytes'];end=start+fn['size'];assert (start,end)==(33560,34456)
selected=[]
for off,selector in ((33748,0xb1),(33980,0xb2)):
    code,header,arg=struct.unpack_from('<3I',b,off);assert code==0x020000e4 and header&65535==1 and arg==selector
    prior=next(x for x in scan['commands'] if x['offset_in_mko']==off)
    raw=b[off:off+12];assert sha(raw)==prior['raw_sha256']
    target=resolve_native(code);assert target['callee']=='00237b90'
    selected.append(dict(offset_in_MKO=off,bytes=12,sha256=sha(raw),raw_words=[f'{x:08x}' for x in (code,header,arg)],
        native_command=target,argument_selector=f'{selector:08x}',source_function_index=29,source_function_id_one_based=30,
        runtime_reachability='Functioncontainscommands; actualentry/taskreachabilityisnotestablished.'))
wrapper=original(0x237b90,16);words=struct.unpack('<4I',wrapper)
assert words==(0x8f82a718,0x08052890,0x8c440004,0)
body=json.loads((D/'ins_00217610.json').read_bytes());metadata=json.loads((D/'meta_00217610.json').read_bytes())
assert not body['has_more'] and body['offset']==0
pcs=[int(x['address'],16) for x in body['items']];assert pcs==list(range(int(metadata['body_start'],16),int(metadata['body_end'],16)+1,4))
assert all(original(int(x['address'],16),4)==bytes.fromhex(x['bytes']) for x in body['items'])
direct_script_calls=[]
for c in scan['commands']:
    if c['raw_native_code']=='00000013':
        args=bytes.fromhex(c['arguments_hex']);target_id=struct.unpack_from('<I',args)[0]
        assert c['callee']=='00217610' and 1<=target_id<=len(meta['functions'])
        direct_script_calls.append(dict(offset=c['offset_in_mko'],containing_function=c['function'],target_id_one_based=target_id,
                                       target_index=target_id-1,target_name=meta['functions'][target_id-1]['name'],sha256=c['raw_sha256']))
wall_calls=[x for x in direct_script_calls if x['target_id_one_based']==30];assert not wall_calls
other=next(c for c in scan['commands'] if c['offset_in_mko']==21300)
assert other['raw_native_code']=='01000137' and other['arguments_hex']=='efbeadde38000000'
result=dict(status='EXACT_ARMORY_MKO_QUEUEKEY_COMMANDS_PROVED_ENTRY_REACHABILITY_OPEN',
    source_pins={str(p):sha(p.read_bytes()) for p in [E,M/'armory.mko',M/'MKO_PARSER_METADATA.json',M/'COMMON_1000_DIRECT_CALL_SCAN.json',M/'MKO_LAYOUT_JOINS.json',Path(__file__)]},
    parser_route='Existing unchangedMKOReader reflection and original216C90 commandwalk reused; no alternate parser/decompiler or new source input.',
    function=dict(name=fn['name'],index_zero_based=29,id_one_based=30,offset=start,bytes=end-start,sha256=sha(b[start:end]),
                  reader_metadata_sha256=typed['parser_metadata_sha256']),commands=selected,
    wrapper_subset=dict(address='00237b90',bytes=16,sha256=sha(wrapper),original_words=[f'{x:08x}' for x in words],
        semantics='LWv0,GP-58E8(global64E808) thenJ14A240,delayLWa0,+4(v0). a0is commandargumentselector.',
        bound='Exactselectedentry/tailjump/delaywords; no Ghidrafunctionbodydefinitionclaim.'),
    script_call_helper=dict(address='00217610',words=len(pcs),start=f'{min(pcs):08x}',end_exclusive=f'{max(pcs)+4:08x}',
        span_sha256=sha(original(min(pcs),max(pcs)+4-min(pcs))),all_listed_words_join_original=True,
        semantics='Readsfirstfunctionargument, subtracts1 toindexmodule+7Cfunctionpointertable;calleePC=module+8C+descriptorcodeoffset*4. Sourcefunction IDsareONEBASED.'),
    ordinary_direct_calls_to_wall_hider=wall_calls,ordinary_direct_script_call_count=len(direct_script_calls),
    startup_direct_script_calls=[x for x in direct_script_calls if x['containing_function']=='startup_armory'],
    unrelated_type56_command=dict(offset=21300,native=resolve_native(0x01000137),raw_argument_words=['deadbeef','00000038'],
        containing_function='startup_armory',scope='PatchedownerplaceholderatthissiteisnotproofitselectsBACKGROUND B1/B2. Do notsubstitutethiscommandforthewrapper237B90selectorcommands.'),
    native_producer_counterpart='Rasteragent separatelyjoins237B90->14A240->14A180(BACKGROUNDowner6600AC,selector)->descriptorlookup/bind->13F910(descriptor,56)->13FD80. Referitscompleteoriginalreceipt; no call executionclaimedhere.',
    limits=['Actualentry/taskinvocationofArmoryfunctionID30isnotproved. Zeroordinarydirectcall_script_function(30) doesnotprovenativetask/indirectentryabsence.',
            'Sourcecommandpresenceandproducermeaningdonotestablishdrawqueueenqueuevisibility. RasteragentobservedbothB1/B2atomicbyte2bit4clearinall6savedstates,so31DB60doesnotenqueueeither; anyforcedcomponentvisibilityisconstructed.',
            'No objectclass name, scheduler wakeunits, later13FD80taskbehavior or genericdescriptor-defaultabsenceisinferred.'],
    ordinary_direct_script_calls=direct_script_calls,original_execution_count=0,oracle_runs=0,canonical_edits=0,native_credit_added=0)
(D/'MKO_QUEUEKEY_COMMAND_RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n')
files={str(p.relative_to(D)):dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(D.rglob('*')) if p.is_file() and p.name!='MANIFEST.json'}
(D/'MANIFEST.json').write_text(json.dumps(dict(status='SEALED_BOUNDED_MKO_QUEUEKEY_COMMAND_JOIN',files=files),indent=2)+'\n')
print(json.dumps(dict(status=result['status'],receipt_sha256=sha((D/'MKO_QUEUEKEY_COMMAND_RECEIPT.json').read_bytes()),manifest_sha256=sha((D/'MANIFEST.json').read_bytes()),commands=len(selected),direct_wall_calls=len(wall_calls))))
