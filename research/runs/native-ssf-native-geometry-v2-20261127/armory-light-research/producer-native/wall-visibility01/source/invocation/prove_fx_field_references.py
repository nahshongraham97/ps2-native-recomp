"""Join existing-reader function links to mutable source field obligations."""
from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent;BASE=D.parents[1];M=BASE/'mko-source'
def sha(b):return hashlib.sha256(b).hexdigest()
meta=json.loads((M/'MKO_PARSER_METADATA.json').read_bytes());typed=json.loads((M/'ARMORY_TYPED_MKO_DATA.json').read_bytes())
b=(M/'armory.mko').read_bytes();scan=json.loads((M/'COMMON_1000_DIRECT_CALL_SCAN.json').read_bytes());commands={x['offset_in_mko']:x for x in scan['commands']}
assert sha(b)==typed['mko']['sha256'] and sha((M/'MKO_PARSER_METADATA.json').read_bytes())==typed['parser_metadata_sha256']
record=typed['background_data_table'];assert record['name']=='armoryBgndDataTable' and record['index']==12 and record['variable_id_one_based']==13
assert record['type_descriptor']['type_id']==7001 and record['bytes']==68 and record['elements']==1
assert sha(b[record['offset_in_mko']:record['end_in_mko']])==record['sha256']
wall=meta['functions'][29];torch=meta['functions'][25]
assert wall['name']=='armory_wall_hider_startup' and torch['name']=='armory_start_torch_pfx'
assert wall['links'][0]&0xffffffff==torch['links'][2]&0xffffffff==0x8000000d
chains=[]
for field,writeoff,readoff,patchoff,appendoff in ((0x1c,32228,33760,33792,33808),(0x20,32460,33820,33852,33868),
                                               (0x24,32692,33992,34024,34040),(0x28,32924,34052,34084,34100)):
    writer=commands[writeoff];reader=commands[readoff];patch=commands[patchoff];append=commands[appendoff]
    writeargs=list(struct.unpack('<6I',bytes.fromhex(writer['arguments_hex'])))
    readargs=list(struct.unpack('<6I',bytes.fromhex(reader['arguments_hex'])))
    assert writeargs==[2,0x80000002,14,field,68,0] and readargs==[0,0x80000000,14,field,68,1]
    local=commands[writeoff-16];store=commands[writeoff+32]
    assert local['callee']=='00217ec0' and local['arguments_hex']=='0100000008000000'
    assert store['callee']=='00217d20' and store['arguments_hex']=='020000000100000004000000'
    assert patch['callee']=='00217f40' and patch['arguments_hex']=='0000000002000000'
    assert append['raw_native_code']=='02000055' and append['callee']=='00238c90' and append['arguments_hex']=='00000000'
    assert record['type_descriptor']['field_codes'][field//4]=='00'
    involved=[local,writer,store,reader,patch,append]
    assert all(sha(b[x['offset_in_mko']:x['offset_in_mko']+x['bytes']])==x['raw_sha256'] for x in involved)
    chains.append(dict(field_offset=f'{field:02x}',field_index=field//4,serialized_word='00000000',schema_code='00',
        producer_function_id_one_based=26,producer_name=torch['name'],producer_function_link_ordinal=2,
        consumer_function_id_one_based=30,consumer_name=wall['name'],consumer_function_link_ordinal=0,
        source_argument_14_meaning='Context index-register14, not variableID14. Address=resolvedVar+fieldOffset+R14*68.',
        required_native_index_domain='Declaredtablehasone68B element; checkedselectionrequiresindex0. ThisreceiptdoesnotassumeanunprovedliveR14value.',
        register_dataflow='217EC0loadsfunctionlocalword8intoR1;217720mode0returnsfieldaddressinR2;217D20copies4B R1tothataddress. Later217720mode1LOADSfieldwordintoR0;217F40patchesnextcommandargword2fromR0;238C90tail14A0C0appendsittocurrentrule.',
        source_commands=involved))
startup_call=commands[19488];assert startup_call['raw_native_code']=='00000013' and startup_call['arguments_hex']=='1a000000'
opaque_producers=[commands[x] for x in (32076,32312,32544,32776)]
assert opaque_producers[0]['raw_native_code']=='80000015' and all(x['raw_native_code']=='80000034' for x in opaque_producers[1:])
result=dict(status='SOURCE_MUTABLE_TABLE_FIELD_IDENTITIES_AND_DATAFLOW_PROVED_EFFECT_SERVICE_UNBOUND',
    source_pins={str(p):sha(p.read_bytes()) for p in [M/'armory.mko',M/'MKO_PARSER_METADATA.json',M/'MKO_LAYOUT_JOINS.json',M/'ARMORY_TYPED_MKO_DATA.json',M/'COMMON_1000_DIRECT_CALL_SCAN.json',D/'WORD_JOINS.json',Path(__file__)]},
    table=dict(name=record['name'],variable_id_one_based=13,variable_index=12,offset_in_MKO=record['offset_in_mko'],bytes=68,type_id=7001,elements=1,
        original_range_sha256=record['sha256'],field_codes=record['type_descriptor']['field_codes']),
    startup_before_wall=dict(command=startup_call,meaning='Initialstartup_armory callsID26 beforeloaderinvokes sceneID30;fieldwritersbelongtoID26.'),
    opaque_native_producers=opaque_producers,field_chains=chains,
    obligations=['SelectedB1/B2rulesretainallfourfield-backednativeeffectobligations;serializedzeroesaremutableinitialvalues,notruntimeabsenceproof.',
        'Schema00isnotatypednativepointeroraclassname. Theproducerreturnsopaqueeffecttokensfrom236780/236420;typedcreation/clone/emitand2FC*consumerlifetimesneedseparateadmission.',
        'Noordinaryopcodeparser/contextregistermodelorconsolestatemachineisproposed. A latergeneratednativeinitializerneedsvalidatedtypedfield/effectbindingsorrefusesbyname.',
        'Register14index0mustbeestablishedbysource/currenttypedinput;boundedtableidentitydoesnotproveallpriornativecalleesleaveit0.'],
    original_executions=0,canonical_edits=0,native_credit_added=0)
(D/'FX_FIELD_REFERENCE_RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],fields=len(chains),receipt_sha256=sha((D/'FX_FIELD_REFERENCE_RECEIPT.json').read_bytes()))))
