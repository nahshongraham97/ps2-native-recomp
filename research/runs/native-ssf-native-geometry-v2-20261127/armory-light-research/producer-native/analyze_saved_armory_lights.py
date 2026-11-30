"""Authenticate source module/initial scene before observing saved light lists.

Uses only RAM offsets admitted by inspect_saved_light_context.py's exact existing
version8 parser. No process launch, replay, state write, or pointer fabrication.
"""
from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent/'saved-light-context01';M=D.parent/'mko-source';L=D.parent/'light-source'
intake=json.loads((D/'INTAKE_RESULT.json').read_bytes())
typed=json.loads((M/'ARMORY_TYPED_MKO_DATA.json').read_bytes());layout=json.loads((M/'MKO_LAYOUT_JOINS.json').read_bytes())
mko=(M/'armory.mko').read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(mko)==typed['mko']['sha256']
out=[]
for item in intake['states']:
    p=Path(item['path'])
    with p.open('rb') as f:f.seek(item['layout']['ram']);ram=f.read(33554432)
    assert len(ram)==33554432
    def fits(a,n):return isinstance(a,int) and 0<=a<=len(ram)-n
    def read(a,n):assert fits(a,n),('out-of-bounds RAM pointer',p.name,hex(a),n);return ram[a:a+n]
    def u32(a):return struct.unpack('<I',read(a,4))[0]
    def words(a,n):return [f'{w:08x}' for w in struct.unpack('<'+'I'*n,read(a,4*n))]
    row=dict(path=str(p),sha256=item['sha256'],frame=item['layout']['frame'],EE_pc=f"{item['layout']['pc']:08x}",
             status='NOT_APPLICABLE_NOT_AUTHENTICATED_ARMORY')
    obj=u32(0x6600a0)
    if not fits(obj,0x94) or obj==0:row['reason']='no bounded active MKO object';out.append(row);continue
    h=[u32(obj+a) for a in (0x50,0x60,0x54,0x58,0x5c,0x64,0x68,0x6c)]
    row['active_mko_header_words']=h
    if h!=layout['header']['words']:
        row['reason']='active source-parsed module header differs from authenticated Armory MKO';out.append(row);continue
    # Original2170E0: runtime+80 names,+84 strings,+88 type,+74 data,+8C code.
    checks={};bases=[]
    for name,member in (('names',0x80),('strings',0x84),('types',0x88),('data',0x74),('code',0x8c)):
        region=layout['regions'][name];ptr=u32(obj+member);bases.append(ptr-region['offset'])
        if name in ('names','strings','types'):
            actual=read(ptr,region['bytes']);original=mko[region['offset']:region['offset']+region['bytes']]
            checks[name]=dict(runtime_pointer=f'{ptr:08x}',bytes=len(actual),sha256=sha(actual),matches_original=actual==original)
    if len(set(bases))!=1 or not all(x['matches_original'] for x in checks.values()):
        row.update(reason='runtime module region identity/adjacency mismatch',module_checks=checks);out.append(row);continue
    base=bases[0];need_header=read(base,32)==mko[:32]
    # Authenticated code consumers themselves must still be original words.
    code_checks={}
    for entry in ('00151c50','00151dc0','0013f6e0','00128140','001d2670'):
        ins=json.loads((L/('ins_'+entry+'.json')).read_bytes())['items']
        matches=all(read(int(w['address'],16),4)==bytes.fromhex(w['bytes']) for w in ins)
        code_checks[entry]=dict(words=len(ins),all_match_original=matches)
    assert need_header and all(x['all_match_original'] for x in code_checks.values()),'source code/header identity refused'
    data=u32(obj+0x74);config=u32(0x66008c);scene=u32(0x660090)
    assert config==data+typed['scene_configuration']['offset_in_mko']-typed['layout']['data_base']
    initial=data+typed['scene_entries']['offset_in_mko']-typed['layout']['data_base']
    scene0=scene==initial and u32(config+0xa8)==initial
    row.update(status='AUTHENTIC_ARMORY_OTHER_SCENE' if not scene0 else 'AUTHENTIC_ARMORY_SCENE0_SAVED_CONTEXT',
               active_MKO_object=f'{obj:08x}',module_base=f'{base:08x}',module_checks=checks,code_checks=code_checks,
               default_variable_id=u32(obj+0x64),configuration_pointer=f'{config:08x}',scene_pointer=f'{scene:08x}',
               expected_scene0_pointer=f'{initial:08x}',main_mode=u32(0x64dea4))
    if not scene0:out.append(row);continue
    # Compare every retained numeric light field to actual original record bytes;
    # native callback/address relocation is tracked separately, never mistaken for source ID.
    resident=[]
    for light in typed['lights']:
        r=light['record'];address=data+r['offset_in_mko']-typed['layout']['data_base'];raw=read(address,r['bytes'])
        original=mko[r['offset_in_mko']:r['end_in_mko']]
        assert raw[:4]==original[:4] and raw[8:]==original[8:],'resident numeric definition differs'
        task=u32(address+4);expected=0 if light['optional_native_task'] is None else int(light['optional_native_task']['callee'],16)
        assert task==expected,'resident task relocation source mismatch'
        resident.append(dict(key=light['variable'],runtime_record=f'{address:08x}',numeric_fields_match_original=True,
                             task_runtime_word=f'{task:08x}',rgba_bits=words(address+12,4),euler_bits=words(address+28,3) if r['bytes']==40 else None))
    row['resident_definitions']=resident
    provider_ins=json.loads((M/'ins_001817c0.json').read_bytes())['items']
    assert all(read(int(w['address'],16),4)==bytes.fromhex(w['bytes']) for w in provider_ins)
    player0=u32(0x69eae4)
    row['source_player0_heading_provider']=dict(source='1817C0(0): original1817E4 delay-slot LW from0069EAE4',
        original_resolver_words_match=True,pointer=f'{player0:08x}',bounded_nonnull=player0!=0 and fits(player0,0xfc))
    if player0 and fits(player0,0xfc):
        row['source_player0_heading_provider'].update(object_generation=u32(player0+4),object_tag=u32(player0+0x10),
            euler_xyz_bits=words(player0+0xf0,3),heading_y_bits=words(player0+0xf4,1)[0])
    allgroups={1:0x64e01c,2:0x64e018,4:0x64e014,8:0x64e010,0x100:0x64e000,0x1000:0x64dff4,0x2000:0x64e008}
    groups=[]
    for mask,global_ in allgroups.items():
        head=u32(global_);node=head;seen=set();members=[]
        while node:
            assert node not in seen and len(seen)<1024,'group cycle/excess bound';seen.add(node)
            read(node,24);owner=u32(node);generation=u32(node+16)
            member=dict(wrapper=f'{node:08x}',owner=f'{owner:08x}',wrapper_generation=generation,
                        wrapper_flags=read(node+20,1)[0],valid=False)
            if owner and fits(owner,20):
                valid=u32(owner+4)==generation;member['owner_generation']=u32(owner+4);member['valid']=valid
                if valid:
                    light=u32(owner+8);read(light,0x40);kind=read(light+1,1)[0];frame=u32(light+4)
                    member.update(light=f'{light:08x}',light_type=kind,light_flags_byte2=read(light+2,1)[0],
                                  rgba_bits=words(light+0x18,4),frame=f'{frame:08x}')
                    game_object=u32(owner+0xc);object_generation=u32(owner+0x10)
                    member['light_game_object_ref']=dict(pointer=f'{game_object:08x}',captured_generation=object_generation,
                        valid=game_object!=0 and fits(game_object,0xfc) and u32(game_object+4)==object_generation)
                    if member['light_game_object_ref']['valid']:
                        member['light_game_object_ref'].update(object_tag=u32(game_object+0x10),
                            source_owner_mask=f'{u32(game_object+0x30):08x}',flags_byte0c=read(game_object+0xc,1)[0],
                            produced_euler_xyz_bits=words(game_object+0xf0,3),frame_pointer=f'{u32(game_object+0x24):08x}',
                            modelling_pointer=f'{u32(game_object+0x28):08x}')
                        assert u32(game_object+0x24)==frame and u32(game_object+0x28)==frame+0x10
                    if frame:
                        read(frame,0xa4);root=u32(frame+0xa0);dirty=read(root+3,1)[0] if root and fits(root+3,1) else None
                        member['frame_state']=dict(modelling_bits=words(frame+0x10,16),world_bits=words(frame+0x50,16),
                            world_at_bits=words(frame+0x70,3),dirty_root=f'{root:08x}',dirty_root_byte3=dirty,
                            source_1a7580_would_call_1a90b0=dirty is not None and bool(dirty&1),
                            world_at_is_stored_snapshot_only=True)
            members.append(member);node=u32(node+4)
        groups.append(dict(mask=f'{mask:x}',head_global=f'{global_:08x}',head=f'{head:08x}',members=members,
                           generation_valid_members=sum(x['valid'] for x in members),empty_head=head==0))
    row['groups']=groups
    bg=u32(0x6600ac);row['background_owner']=f'{bg:08x}';row['background_owner_mask']=f'{u32(bg+0x30):08x}'
    row['stored_scene_triplets']=[dict(mask=g['group_mask'],field=g['scene_entry_offset'],pointer=f"{u32(scene+int(g['scene_entry_offset'],16)):08x}") for g in typed['scene0_light_groups']]
    out.append(row)
selected=[r for r in out if r['status']=='AUTHENTIC_ARMORY_SCENE0_SAVED_CONTEXT']
summary=dict(status='BOUNDED_AUTHENTIC_SAVED_ARMORY_LIGHT_CONTEXT_OBSERVATIONS',states_inspected=len(out),
    authenticated_Armory_scene0_count=len(selected),not_applicable_count=sum(r['status'].startswith('NOT_APPLICABLE') for r in out),
    mode_values=sorted({r['main_mode'] for r in selected}),
    all_authenticated_group8_empty=bool(selected) and all(next(g for g in r['groups'] if g['mask']=='8')['empty_head'] for r in selected),
    all_authenticated_group1000_empty=bool(selected) and all(next(g for g in r['groups'] if g['mask']=='1000')['empty_head'] for r in selected),
    limits=['Saved component observations only; these do not prove retail light producers absent in every mode or time.',
            'Mode4 snapshots cannot validate execution of conditional mode7 factories.',
            'Stored frame-at is retained with root dirty flag; no frame update is executed offline.',
            'No full saved-machine restore, replay, original-VU instruction comparison or whole-game equivalence.'],
    input_receipt_sha256=sha((D/'INTAKE_RESULT.json').read_bytes()),controller_sha256=sha(Path(__file__).read_bytes()),states=out,
    oracle_runs=0,state_writes=0,native_credit_added=0)
(D/'ARMORY_LIGHT_CONTEXT_RESULT.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='states'}))
