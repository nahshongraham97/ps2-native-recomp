"""Offline source-joined exporter; uses unchanged MKOReader reflection, never a runtime parser.

No original payload bytes or numeric light values are embedded in this controller.
The separately pinned typed receipt is the semantic source join, not an arbitrary input schema.
"""
from pathlib import Path
import argparse, hashlib, json, math, re, struct

def sha(b): return hashlib.sha256(b).hexdigest()
def need(ok, message):
    if not ok: raise ValueError(message)
def bits(x):
    need(isinstance(x, str) and re.fullmatch('[0-9a-fA-F]{8}', x), 'invalid binary32/word spelling')
    return int(x, 16)

def build(typed_path, mko_path, metadata_path):
    tb=Path(typed_path).read_bytes(); t=json.loads(tb)
    b=Path(mko_path).read_bytes(); mb=Path(metadata_path).read_bytes(); m=json.loads(mb)
    need(sha(b)==t['mko']['sha256'] and len(b)==t['mko']['bytes'], 'MKO pin mismatch')
    need(sha(mb)==t['parser_metadata_sha256'], 'unchanged-reader reflection pin mismatch')
    need(list(struct.unpack_from('<8I', b))==m['header'], 'reader/header mismatch')
    need(m['data_base']==t['layout']['data_base'], 'reader data base mismatch')
    need(t['layout']['default_variable_id']==m['header'][5] and t['layout']['initial_scene_entry_index']==0,
         'initial scene selection mismatch')
    variables=m['variables']; byname={v['name']:v for v in variables}
    need(len(byname)==len(variables), 'duplicate reflected variable')
    selected=[]
    def record(r):
        name=r['name']; need(name in byname, 'unreflected variable')
        v=byname[name]; off=m['data_base']+v['offset_bytes']; size=v['size']
        need(r['index']==v['index'] and r['offset_in_mko']==off and r['bytes']==size
             and r['end_in_mko']==off+size and r['tool_reported_bytes']==size, 'record extent mismatch')
        need(r['source_tool_extent_agreement'] is True and r['native_selection_refusal'] is None,
             'selected record extent refused')
        need(0<=off-4<off+size<=len(b), 'record bounds')
        raw=b[off:off+size]
        need(sha(raw)==r['sha256'] and raw.hex()==r['raw_hex'], 'selected raw range mismatch')
        need(r['variable_id_one_based']==v['index']+1==r['serialized_prefix_id']
             ==struct.unpack_from('<I',b,off-4)[0], 'selected variable ID mismatch')
        need(r['elements']==v['elements'] and [bits(x) for x in r['links']]==[x&0xffffffff for x in v['links']],
             'reader links/elements mismatch')
        d=r['type_descriptor']; doff=m['data_base']-m['header'][4]+v['unknown']-1
        need(v['unknown']!=0 and d['offset_in_mko']==doff, 'external or wrong type descriptor')
        tid,n=struct.unpack_from('<IB',b,doff)
        need(tid==d['type_id'] and n==d['field_count'] and list(b[doff+5:doff+5+n])==[int(x,16) for x in d['field_codes']],
             'type descriptor mismatch')
        need(size==4*n*v['elements'], 'selected schema extent mismatch')
        selected.append(dict(name=name,offset=off,bytes=size,sha256=sha(raw)))
        return raw,v
    def resolve(rawword, v):
        if rawword==0:return None
        ordinal=rawword&0x7fffffff
        need(ordinal<len(v['links']), 'variable link ordinal bounds')
        link=v['links'][ordinal]&0xffffffff; target=link&0x7fffffff
        need(link>>31==1 and 1<=target<=len(variables), 'unsupported/external variable link')
        dst=variables[target-1];need(dst['unknown']!=0,'unbound external variable')
        return dst['name']
    def fwords(entries, count):
        need(isinstance(entries,list) and len(entries)==count,'float field count')
        words=[bits(x['bits']) for x in entries]
        need(all(math.isfinite(struct.unpack('<f',struct.pack('<I',w))[0]) for w in words),'nonfinite float')
        return words
    lights=t['lights']; need(len(lights)==6,'definition count changed; source rejoin required')
    keys=[x['variable'] for x in lights]
    need(len(set(keys))==len(keys) and all(re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',k) for k in keys),'invalid/duplicate definition key')
    keyid={k:i+1 for i,k in enumerate(keys)}; definitions=[]; encoded=[]
    for light in lights:
        need(light['record']['name']==light['variable'],'definition key mismatch')
        raw,v=record(light['record']); words=struct.unpack('<'+'I'*(len(raw)//4),raw)
        tag,task,mask=words[:3]
        need(tag==light['record_tag'] and tag in (1,3),'unsupported light tag')
        need(light['rw_light_subtype']==({1:2,3:1}[tag]),'light subtype mismatch')
        need(light['constructor_flags']==3 and light['flags_after_128140']==0,'source creation flags mismatch')
        need(mask==bits(light['source_game_object_mask']),'source owner mask mismatch')
        rgba=fwords(light['rgba'],4);need(tuple(rgba)==words[3:7],'RGBA bits mismatch')
        optional=light['optional_native_task']
        need((task==0 and optional is None) or (optional is not None and bits(optional['encoded'])==task),'task metadata mismatch')
        behavior={0:0,0x0100004e:1,0x0100004d:2}.get(task)
        need(behavior is not None,'unknown included callback')
        if task:need(optional['callee']=={1:'001514b0',2:'00151550'}[behavior],'callback source join mismatch')
        if tag==1:
            need(len(words)==7 and light['euler_xyz'] is None and task==0,'unsupported ambient fields')
            euler=[0,0,0];kind=1
        else:
            euler=fwords(light['euler_xyz'],3);need(len(words)==10 and tuple(euler)==words[7:10],'Euler bits mismatch');kind=2
        key=light['variable'].encode('ascii')
        encoded.append(struct.pack('<IIQ7II',kind,behavior,mask,*rgba,*euler,len(key))+key)
        definitions.append(dict(key=light['variable'],kind=kind,behavior=behavior,source_owner_mask=mask,rgba_bits=rgba,euler_bits=euler))
    # Join source default variable -> initial scene pointer through the existing reader's links.
    config,cv=record(t['scene_configuration']); scene,sv=record(t['scene_entries'])
    need(cv['index']+1==m['header'][5] and resolve(struct.unpack_from('<I',config,0xa8)[0],cv)==sv['name'], 'default scene relocation mismatch')
    need(sv['elements']==2 and len(scene)==216 and not any(scene[108:]),'scene sentinel/count mismatch')
    group_records={g['name']:g for g in t['groups']}; need(len(group_records)==len(t['groups']),'duplicate group')
    scene_groups=t['scene0_light_groups'];need(len(scene_groups)==3,'authored group count')
    byoffset={int(g['scene_entry_offset'],16):g for g in scene_groups}
    need(set(byoffset)=={0x48,0x4c,0x50},'scene group field set')
    groups=[]
    # Execution order at original152024,15205C,152190, not field order.
    for field,mask in ((0x4c,0x100),(0x50,4),(0x48,1)):
        g=byoffset[field]; need(bits(g['group_mask'])==mask,'source group mask mismatch')
        name=resolve(struct.unpack_from('<I',scene,field)[0],sv)
        need(name is not None and name==g['variable'] and name in group_records,'scene group relocation mismatch')
        source=group_records[name]; raw,v=record(source['record'])
        need(len(raw)==12 and v['elements']==1,'triplet extent')
        slots=[resolve(w,v) for w in struct.unpack('<3I',raw)]
        need(slots==g['slots']==source['slots'],'triplet slots/nullable order mismatch')
        need(all(k is None or k in keyid for k in slots),'dangling light definition')
        refs=[0 if k is None else keyid[k] for k in slots]
        encoded.append(struct.pack('<QI3I',mask,3,*refs));groups.append(dict(mask=mask,refs=refs))
    background=t['background_mask'];need(bits(background['value'])==0x1009,'BACKGROUND mask source join mismatch')
    common=[bits(x) for x in background['unbound_common_groups']]
    need(common==[8,0x1000] and [bits(x) for x in background['selected_masks']]==[1,8,0x1000], 'required common providers changed')
    payload=struct.pack('<8sIIIQ',b'MKARLIT1',len(lights),len(groups),len(common),0x1009)+b''.join(encoded)+struct.pack('<2Q',*common)
    receipt=dict(status='OFFLINE_SOURCE_JOINED_EXPORT_COMMON_CONTEXT_REQUIRED',format='MKARLIT1',
        typed_sha256=sha(tb),mko_sha256=sha(b),parser_metadata_sha256=sha(mb),
        selected_source_ranges=selected,definitions=definitions,groups=groups,required_common=common,
        output_bytes=len(payload),output_sha256=sha(payload),creation_flags=0,
        caveats=['Raw initial Euler requires the separately source-derived frame producer.',
                 'Mode7 may create separate CHAR owners for groups2/8/2000, only when absent; runtime mode is required.',
                 'Common1000 and conditional common8 context remain explicit requirements.',
                 'No oracle, instruction comparison, or numeric hardware-equivalence claim.'])
    return payload,receipt

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--typed-data',required=True);p.add_argument('--mko',required=True);p.add_argument('--metadata',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();out=Path(a.output)
    need(str(out.resolve()).lower().startswith('d:\\codex\\'),'output must be under D:\\Codex')
    need(not out.exists(),'output directory already exists')
    payload,receipt=build(a.typed_data,a.mko,a.metadata)
    out.mkdir(parents=True);(out/'armory.lit').write_bytes(payload)
    (out/'EXPORT_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=receipt['status'],bytes=len(payload),sha256=sha(payload))))
if __name__=='__main__':main()
