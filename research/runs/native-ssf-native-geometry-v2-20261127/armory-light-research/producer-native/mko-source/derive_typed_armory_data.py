"""Validate existing-reader metadata against original bytes and original relocation rules."""
from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent
meta=json.loads((D/'MKO_PARSER_METADATA.json').read_bytes())
intake=json.loads((D/'INTAKE.json').read_bytes())
b=(D/'armory.mko').read_bytes();base=meta['data_base'];unknown_base=base-meta['header'][4]
def sha(x):return hashlib.sha256(x).hexdigest()
assert sha(b)==intake['mko']['sha256']
assert tuple(meta['header'])==struct.unpack_from('<8I',b)
ELF=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
elf=ELF.read_bytes();assert sha(elf)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
def original(va,n):
    assert 0x100000<=va and va+n<=0x64de80
    return elf[0x100+va-0x100000:0x100+va-0x100000+n]
native_sets=[struct.unpack('<3I',original(0x5acea0+i*12,12)) for i in range(struct.unpack('<I',original(0x5fea20,4))[0])]
def native(code):
    if code==0:return None
    matches=[row for row in native_sets if row[0]&255==code>>24];assert len(matches)==1
    _,table,count=matches[0];index=(code&0xffffff)-1;assert 0<=index<count
    target=struct.unpack('<I',original(table+4*index,4))[0]
    return dict(encoded=f'{code:08x}',set_id=code>>24,ordinal_one_based=index+1,table_word_address=f'{table+4*index:08x}',callee=f'{target:08x}')
variables=meta['variables']
def payload(v):
    start=base+v['offset_bytes'];end=start+v['size']
    assert 0<=start<=end<=len(b)
    return b[start:end]
def resolve(v,word):
    if word==0:return None
    ordinal=word&0x7fffffff;assert ordinal<len(v['links'])
    link=v['links'][ordinal]&0xffffffff;target_id=link&0x7fffffff
    assert link>>31==1 and 1<=target_id<=len(variables)
    target=variables[target_id-1]
    assert target['unknown']!=0,'external variable requires separately authenticated native global binding'
    return dict(local_ordinal=ordinal,link_word=f'{link:08x}',target_variable_id=target_id,target_variable_index=target_id-1,target_name=target['name'])
validated=[]
for v in variables[1:]:
    raw=payload(v);start=base+v['offset_bytes'];prefix=struct.unpack_from('<I',b,start-4)[0]
    assert 1<=prefix<=len(variables),('bounded variableIDprefix',v['name'],prefix)
    if v['index']<=28:assert prefix==v['index']+1,('selected variableIDprefix',v['name'],prefix)
    descriptor=unknown_base+v['unknown']-1;assert unknown_base<=descriptor<base
    type_id=struct.unpack_from('<I',b,descriptor)[0];fields=b[descriptor+4];codes=list(b[descriptor+5:descriptor+5+fields])
    source_size=4*fields*v['elements']
    if len(raw)!=source_size:
        assert v['index']==58 and v['name']=='armory_level_start_v3' and len(raw)==8 and source_size==12
        assert start+source_size==base+meta['header'][7]
        raw=b[start:start+source_size]
    assert start+len(raw)<=base+meta['header'][7]
    refs=[]
    for e in range(v['elements']):
        for field,code in enumerate(codes):
            word=struct.unpack_from('<I',raw,4*(e*fields+field))[0]
            if code==0x85:refs.append(dict(element=e,field_offset=field*4,encoded=f'{word:08x}',resolved=resolve(v,word)))
    validated.append(dict(index=v['index'],name=v['name'],variable_id_one_based=v['index']+1,serialized_prefix_id=prefix,
        offset_in_mko=start,end_in_mko=start+len(raw),offset_in_pak=intake['offset_in_pak']+start,bytes=len(raw),tool_reported_bytes=v['size'],sha256=sha(raw),raw_hex=raw.hex(),
        type_descriptor=dict(offset_in_mko=descriptor,type_id=type_id,field_count=fields,field_codes=[f'{code:02x}' for code in codes]),
        elements=v['elements'],links=[f'{x&0xffffffff:08x}' for x in v['links']],references=refs,
        source_tool_extent_agreement=len(raw)==v['size'],
        native_selection_refusal='Armory finalscratchvariable extent unresolved(tool8/schema12); requiredselection refused' if len(raw)!=v['size'] else None))
by_name={v['name']:v for v in validated}
def scalar(bits):return dict(bits=f'{bits:08x}',hex_float=struct.unpack('<f',struct.pack('<I',bits))[0].hex(),value=struct.unpack('<f',struct.pack('<I',bits))[0])
lights=[]
for index in (1,2,3,4,8,9):
    v=variables[index];words=list(struct.unpack('<'+'I'*(v['size']//4),payload(v)))
    assert words[0] in (1,3) and len(words)==(7 if words[0]==1 else 10)
    lights.append(dict(variable=v['name'],record=by_name[v['name']],record_tag=words[0],rw_light_subtype=2 if words[0]==1 else 1,
        constructor_flags=3,flags_after_128140=0,optional_native_task=native(words[1]),source_game_object_mask=f'{words[2]:08x}',
        game_object_mask_scope='tag3copiesrecord+8 togameobject+30;tag1has noordinaryframe/gameobject and does not consume thismaskfield',
        rgba=[scalar(w) for w in words[3:7]],euler_xyz=[scalar(w) for w in words[7:10]] if words[0]==3 else None))
groups=[]
for name in ('armory_bgnd_lights','armory_bgnd_spec_lights','armory_char_lights','skinned_obj_light_list'):
    v=by_name[name];assert v['bytes']==12
    groups.append(dict(name=name,slots=[r['resolved']['target_name'] if r['resolved'] else None for r in v['references']],record=v))
config=by_name['armory_data'];levels=by_name['armory_levels']
assert meta['header'][5]==config['variable_id_one_based']==29
level_ref=next(r for r in config['references'] if r['field_offset']==0xa8)
assert level_ref['resolved']['target_name']=='armory_levels'
assert levels['elements']==2 and levels['bytes']==216 and levels['raw_hex'][108*2:]=='00'*108
level0_refs={r['field_offset']:r['resolved']['target_name'] if r['resolved'] else None for r in levels['references'] if r['element']==0}
assert level0_refs=={0x48:'armory_bgnd_lights',0x4c:'armory_bgnd_spec_lights',0x50:'armory_char_lights'}
graph=[dict(scene_entry_offset=f'{offset:02x}',variable=name,group_mask=mask,group_list_global=global_address,
            slots=next(g['slots'] for g in groups if g['name']==name))
       for offset,name,mask,global_address in [(0x48,'armory_bgnd_lights','00000001','0064e01c'),
          (0x4c,'armory_bgnd_spec_lights','00000100','0064e000'),(0x50,'armory_char_lights','00000004','0064e014')]]
assert next(g for g in groups if g['name']=='armory_bgnd_lights')['slots']==[None,None,None]
result=dict(status='AUTHENTIC_INITIAL_ARMORY_RECORDS_SOURCE_DERIVED_COMMON_LIGHT_CONTEXT_OPEN',
    mko=dict(path=str(D/'armory.mko'),sha256=sha(b),bytes=len(b)),parser_metadata_sha256=sha((D/'MKO_PARSER_METADATA.json').read_bytes()),
    existing_parser='unchangedMKOReader Armageddon mode; private reflection only; no alternate fileparser',
    original_consumers=['2170E0header/tables','216D80type06nativecode/type85variable-ref relocation','2163C0variable selection','151C50scene selection','151DC0lighttriplet dispatch','128140typedlight recordconsumer'],
    layout=dict(data_base=base,unknown_type_data_base=unknown_base,tool_functions_base=meta['functions_base'],source_code_base=base+meta['header'][7],
        default_variable_id=29,default_variable='armory_data',scene_entry_reference=level_ref,
        serialized_scene_entries=2,initial_scene_entry_index=0,initial_index_source='151C50takesconfig+A8pointer directly; noindexoffset',
        additional_selectable_scene_entries=0,selection_count_source='149450boundsindex<elementcount-1; secondrecordallzero sentinel'),
    lights=lights,groups=groups,scene0_light_groups=graph,
    background_mask=dict(value='00001009',source='151DC0setsbackgroundowner+30 to1009becausecurrententry+48pointerexists; emptytripletcontents do not make pointerabsent',
        selected_masks=['00000001','00000008','00001000'],selected_mko_group_1_empty=True,
        unbound_common_groups=['00000008','00001000'],excluded_mko_groups=['00000100','00000004']),
    background_data_table=by_name['armoryBgndDataTable'],scene_entries=levels,scene_configuration=config,
    bounds_and_errors=['Everytypedpayloadbounds,boundedprefixID,fieldcount*elements size andlocalreferenceordinal checked;selectedvariables1..28alsoexactprefixordinal match.',
        'Someauthenticscratchcloneprefixes differfrom descriptorordinal; rawprefixretained,no25810range-querysuccess claimedforclones.',
        'Existingmkoasm reports8bytes forlastscratchvariable whose originaltype requires12; sourceendbound10632authenticates12,toolsize retainedseparately. Selectedlight/scene/configsizes agree.',
        'Externalg_game_info(index0)notresolved; unsupportedexternalreferences must failbyname whenneeded.',
        'Nonzero native tasks retained; char2 resolves1514B0,skinnedobjdirection151550. Selectedunsupportedtask/frame/playercontexts must failbyname.',
        'Source variable schema contains passthrough runtimeowner slots(type88), not serialized pointerabsence proof.',
        'Basebackground selectedMKOtriplet is empty. Do not substitute character/specular lights. Commongroups8/1000 remain unproved, so no backgroundlighting admission from thisfilealone.',
        'Scene-entry/configuration uninterpreted fields remain rawbytes; no guessed camera, fog, raster or shaderdefaults.'],
    inspected_typed_variable_count=len(validated),source_tool_extent_agreement_count=sum(v['source_tool_extent_agreement'] for v in validated),
    selected_variable_extent_policy='Only requiredrecords with exactschema/tool/sourceboundsagreement admitted; lastscratchvariable remains refusedifselected. The12Binspectiondoesnot globally reinterpret tool8Bextent.',
    oracle_runs=0,native_credit_added=0)
(D/'ARMORY_TYPED_MKO_DATA.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(result['status'],'typedvariables',len(validated))
print('Scene0groups',[(g['group_mask'],g['variable'],g['slots'])for g in graph])
print('Lightcallbacks',[(l['variable'],l['optional_native_task'])for l in lights if l['optional_native_task']])
