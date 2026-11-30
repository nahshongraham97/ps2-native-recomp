"""Independent byte-level canonical export checks and fail-before-output CLI controls."""
from pathlib import Path
import copy,hashlib,json,os,struct,subprocess,sys
D=Path(__file__).parent
OUT=D/'portable-output'/'controls-01'
assert not OUT.exists();OUT.mkdir(parents=True)
typed=json.loads((D/'ARMORY_TYPED_MKO_DATA.json').read_bytes())
blob=(D/'portable-output/canonical-01/armory.lit').read_bytes()
mko=(D/'armory.mko').read_bytes()
at=0
def take(fmt):
    global at
    result=struct.unpack_from(fmt,blob,at);at+=struct.calcsize(fmt);return result
assert take('<8sIIIQ')==(b'MKARLIT1',6,3,2,0x1009)
decoded=[]
for light in typed['lights']:
    kind,behavior,mask=take('<IIQ'); vals=take('<7I');n,=take('<I')
    key=blob[at:at+n].decode('ascii');at+=n
    r=light['record'];words=struct.unpack_from('<'+'I'*(r['bytes']//4),mko,r['offset_in_mko'])
    assert key==light['variable']
    assert kind=={1:1,3:2}[words[0]] and behavior=={0:0,0x100004e:1,0x100004d:2}[words[1]]
    assert mask==words[2] and vals[:4]==words[3:7]
    assert vals[4:]==(words[7:10] if words[0]==3 else (0,0,0))
    decoded.append(dict(key=key,kind=kind,behavior=behavior,mask=mask,rgba_bits=list(vals[:4]),euler_bits=list(vals[4:])))
groups=[]
for expected in ((0x100,3,0,4,0),(4,3,3,1,2),(1,3,0,0,0)):
    actual=take('<QI3I');assert actual==expected;groups.append(list(actual))
assert take('<2Q')==(8,0x1000)
assert at==len(blob)==551,'exact EOF/no padding'
cases=[]
def case(name,mutate,*,mko_path=None,metadata_path=None):
    t=copy.deepcopy(typed);mutate(t)
    tp=OUT/(name+'.json');tp.write_text(json.dumps(t,indent=2)+'\n',encoding='utf-8')
    dest=OUT/(name+'-must-not-exist')
    args=[sys.executable,str(D/'export_portable_armory_lighting.py'),'--typed-data',str(tp),'--mko',str(mko_path or D/'armory.mko'),'--metadata',str(metadata_path or D/'MKO_PARSER_METADATA.json'),'--output',str(dest)]
    env=os.environ.copy();env.update(TEMP=str(OUT),TMP=str(OUT),PYTHONDONTWRITEBYTECODE='1')
    run=subprocess.run(args,capture_output=True,text=True,env=env)
    (OUT/(name+'.stdout.log')).write_text(run.stdout,encoding='utf-8');(OUT/(name+'.stderr.log')).write_text(run.stderr,encoding='utf-8')
    assert run.returncode!=0 and not dest.exists(),(name,run.returncode,run.stdout,run.stderr)
    cases.append(dict(name=name,exit_code=run.returncode,output_directory_absent=True,args=args,error=run.stderr.splitlines()[-1]))
case('rgba-bit-mismatch',lambda t:t['lights'][0]['rgba'][0].update(bits='3f800000'))
case('euler-bit-mismatch',lambda t:t['lights'][0]['euler_xyz'][1].update(bits='00000000'))
case('raw-range-offset',lambda t:t['lights'][0]['record'].update(offset_in_mko=t['lights'][0]['record']['offset_in_mko']+4))
case('raw-range-hash',lambda t:t['lights'][0]['record'].update(sha256='0'*64))
case('unknown-tag',lambda t:t['lights'][0].update(record_tag=4))
case('unknown-callback',lambda t:t['lights'][1]['optional_native_task'].update(encoded='0100ffff'))
case('duplicate-key',lambda t:t['lights'][1].update(variable=t['lights'][0]['variable']))
case('dangling-ref',lambda t:t['scene0_light_groups'][2]['slots'].__setitem__(0,'unbound'))
case('removed-null-slot',lambda t:t['scene0_light_groups'][0]['slots'].pop())
case('group-mask-mutated',lambda t:t['scene0_light_groups'][0].update(group_mask='00000008'))
case('common-provider-dropped',lambda t:t['background_mask'].update(unbound_common_groups=['00000008']))
case('enabled-at-creation',lambda t:t['lights'][0].update(flags_after_128140=3))
case('selected-extent-disagreement',lambda t:t['lights'][0]['record'].update(source_tool_extent_agreement=False))
case('default-var-mutated',lambda t:t['layout'].update(default_variable_id=28))
case('reader-pin-mutated',lambda t:t.update(parser_metadata_sha256='0'*64))
wrong=bytearray(mko);wrong[-1]^=1;(OUT/'wrong-mko.bin').write_bytes(wrong)
case('whole-MKO-mismatch',lambda t:None,mko_path=OUT/'wrong-mko.bin')
result=dict(status='PASS_CANONICAL_AND_16_REFUSALS',canonical_bytes=len(blob),canonical_sha256=hashlib.sha256(blob).hexdigest(),
            independently_decoded_definitions=decoded,execution_order_groups=groups,required_common=[8,0x1000],exact_eof=True,
            controls=cases,oracle_runs=0,hardware_equivalence_claim=False,
            source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (D/'export_portable_armory_lighting.py',Path(__file__))})
(OUT/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(status=result['status'],controls=len(cases),bytes=len(blob),sha256=result['canonical_sha256'])))
