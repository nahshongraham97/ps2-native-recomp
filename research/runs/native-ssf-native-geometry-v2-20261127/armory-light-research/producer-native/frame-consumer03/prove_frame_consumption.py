"""Original-word frame-consumer joins and bounded saved root-frame observations."""
from pathlib import Path
import hashlib,json,math,struct,shutil
D=Path(__file__).parent;BASE=D.parent;L=BASE/'light-source';M=BASE/'mko-source';S=BASE/'saved-light-context01'
ELF=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
elf=ELF.read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(elf)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',elf,28)[0];ents,num=struct.unpack_from('<HH',elf,42)
loads=[p for i in range(num) if (p:=struct.unpack_from('<8I',elf,phoff+i*ents))[0]==1]
def original(a,n):
    found=[p for p in loads if p[2]<=a and a+n<=p[2]+p[4]];assert len(found)==1
    p=found[0];return elf[p[1]+a-p[2]:p[1]+a-p[2]+n]
reused={}
for entry in ('001a7580','001d2670','0013c540','00157c10','0026dd20','00128140'):
    for prefix in ('meta','ins'):
        src=L/(prefix+'_'+entry+'.json');dest=D/src.name
        if not dest.exists():shutil.copyfile(src,dest)
        assert dest.read_bytes()==src.read_bytes();reused[src.name]=dict(source=str(src),sha256=sha(src.read_bytes()))
bodies=[]
for path in sorted(D.glob('ins_*.json')):
    j=json.loads(path.read_bytes());assert j['has_more'] is False and j['offset']==0
    rows=j['items'];assert rows and len(rows)==j['total']
    pcs={int(x['address'],16) for x in rows};start=min(pcs);end=max(pcs)+4
    meta=D/('meta_'+path.stem[4:]+'.json');assert int(json.loads(meta.read_bytes())['address'],16)==start
    for x in rows:assert bytes.fromhex(x['bytes'])==original(int(x['address'],16),4)
    gaps=[dict(pc=f'{pc:08x}',original_hex=original(pc,4).hex()) for pc in range(start,end,4) if pc not in pcs]
    delays=[]
    for x in rows:
        pc=int(x['address'],16);word=int.from_bytes(bytes.fromhex(x['bytes']),'little');op=word>>26
        if op in (1,2,3,4,5,6,7,20,21,22,23) or (op==0 and word&63 in (8,9)) or (op in (16,17,18) and (word>>21)&31==8):
            delays.append(dict(pc=f'{pc:08x}',delay_pc=f'{pc+4:08x}',delay_listed=pc+4 in pcs,delay_original_hex=original(pc+4,4).hex()))
    (D/f'{start:08x}.joined.txt').write_text('\n'.join(f"{x['address']} {x['bytes']} {x['instruction']}" for x in rows)+'\n')
    bodies.append(dict(entry=f'{start:08x}',start=f'{start:08x}',end_exclusive=f'{end:08x}',words=len(rows),
                       span_sha256=sha(original(start,end-start)),listing_sha256=sha(path.read_bytes()),meta_sha256=sha(meta.read_bytes()),gaps=gaps,delays=delays))
word_receipt=dict(status='ORIGINAL_ELF_FRAME_CONSUMER_WORD_JOINS',elf_sha256=sha(elf),pt_loads=[list(p) for p in loads],
    bodies=bodies,reused_source_pins=reused,total_bodies=len(bodies),listed_words=sum(x['words'] for x in bodies),
    omitted_span_words=sum(len(x['gaps']) for x in bodies),missing_listed_delays=sum(not s['delay_listed'] for x in bodies for s in x['delays']))
assert word_receipt['missing_listed_delays']==0
(D/'WORD_JOINS.json').write_text(json.dumps(word_receipt,indent=2)+'\n')

def f(w):return struct.unpack('<f',struct.pack('<I',w))[0]
def w(v):return struct.unpack('<I',struct.pack('<f',v))[0]
def fp(v):return f(w(v))
def mul(a,b):return fp(a*b)
def add(a,b):return fp(a+b)
def negate(v):return f(w(v)^0x80000000)
def source_pack(sign,e,m):
    if e>255:return sign|0x7fffffff
    if e<=0:return sign
    return sign|(e<<23)|(m&0x7fffff)
def implementation_mul(a,b):
    a=w(a);b=w(b);sign=(a^b)&0x80000000;ea=(a>>23)&255;eb=(b>>23)&255
    if not ea or not eb:return f(sign)
    product=((a&0x7fffff)|0x800000)*((b&0x7fffff)|0x800000);e=ea+eb-127
    if product>>47:product>>=24;e+=1
    else:product>>=23
    return f(source_pack(sign,e,product))
def implementation_add(a,b):
    a=w(a);b=w(b)
    if not ((a>>23)&255):a&=0x80000000
    if not ((b>>23)&255):b&=0x80000000
    aa=a&0x7fffffff;ba=b&0x7fffffff
    if not ba:return f(a if aa else a&b)
    if not aa:return f(b)
    if ba>aa:a,b=b,a;aa,ba=ba,aa
    e=aa>>23;diff=e-(ba>>23);ma=((aa&0x7fffff)|0x800000)<<1
    mb=0 if diff>25 else (((ba&0x7fffff)|0x800000)<<1)>>diff
    if (a^b)&0x80000000:
        ma-=mb
        if not ma:return 0.0
        shift=32-ma.bit_length()-7;ma<<=shift;e-=shift
    else:
        ma+=mb
        if ma&0x2000000:ma>>=1;e+=1
    return f(source_pack(a&0x80000000,e,ma>>1))
nearest_mul=mul;nearest_add=add
def quantize(angle,convert):
    q=convert(mul(angle,f(0x4822f986)));return mul(float(q&0xfffff),f(0x36c90fda))
def pair(angle,convert):
    q=convert(mul(angle,f(0x4822f983)));k=q&0x3ffff
    if q&0x40000:k=0x40000-k
    r=mul(float(k),f(0xb6c90fdb if q&0x80000 else 0x36c90fdb));u=mul(r,r)
    c=add(mul(add(mul(add(mul(f(0xbaae3d41),u),f(0x3d2aaaab)),u),f(0xbf000000)),u),f(0x3f800000))
    if ((q<<1)^q)&0x80000:c=negate(c)
    s=mul(add(mul(add(mul(add(mul(f(0xb9491414),u),f(0x3c088889)),u),f(0xbe2aaaab)),u),f(0x3f800000)),r)
    return c,s
def at_from_produced(euler,convert):
    cx,sx=pair(euler[0],convert);cy,sy=pair(euler[1],convert)
    return [w(mul(sy,cx)),w(negate(sx)),w(mul(cy,cx))]

result=json.loads((S/'ARMORY_LIGHT_CONTEXT_RESULT.json').read_bytes());typed=json.loads((M/'ARMORY_TYPED_MKO_DATA.json').read_bytes())
intake=json.loads((S/'INTAKE_RESULT.json').read_bytes());admitted={x['path']:x for x in intake['states']}
definitions={x['variable']:x for x in typed['lights']}
records=[]
for row in result['states']:
    if row['status']!='AUTHENTIC_ARMORY_SCENE0_SAVED_CONTEXT':continue
    parsed=admitted[row['path']];assert parsed['sha256']==row['sha256'] and parsed['layout']['ram']==1476
    with Path(row['path']).open('rb') as source:source.seek(parsed['layout']['ram']);ram=source.read(33554432)
    saved_code_checks=[]
    for body in bodies:
        listing=json.loads((D/('ins_'+body['entry']+'.json')).read_bytes())['items']
        assert all(ram[int(x['address'],16):int(x['address'],16)+4]==bytes.fromhex(x['bytes']) for x in listing), 'saved source code differs'
        saved_code_checks.append(body['entry'])
    def u32(a):assert 0<=a<=len(ram)-4;return struct.unpack_from('<I',ram,a)[0]
    groups={x['mask']:x for x in row['groups']}
    for key,member in [('armory_char_light1',groups['4']['members'][1]),('armory_char_light2',groups['4']['members'][2]),('armory_bgnd_spec_light',groups['100']['members'][0])]:
        frame=int(member['frame'],16);gobj=member['light_game_object_ref'];assert gobj['valid']
        assert u32(frame+4)==0 and u32(frame+0xa0)==frame,'saved frame is not an unparented root'
        assert u32(frame+0x98)==0,'saved light root has child subtree outside this isolated contract'
        rootflags=ram[frame+3];assert rootflags&1 and rootflags&4,'dirty transform flags not set'
        # Joined1A90B0 copies exactly16 raw u32 words (64 bytes), no matrix arithmetic.
        fresh=ram[frame+0x10:frame+0x50];stored=ram[frame+0x50:frame+0x90]
        at=[struct.unpack_from('<I',fresh,0x20+i*4)[0] for i in range(3)]
        euler=[int(x,16) for x in gobj['produced_euler_xyz_bits']]
        policies=[]
        for name,convert,op_mul,op_add in [('host_binary32_round_nearest_each_op_CVT_truncate',math.trunc,nearest_mul,nearest_add),
                ('host_binary32_round_nearest_each_op_CVT_nearest_even',round,nearest_mul,nearest_add),
                ('protected_runtime_fp_integer_policy_CVT_truncate',math.trunc,implementation_mul,implementation_add)]:
            mul=op_mul;add=op_add
            candidate=at_from_produced([f(x) for x in euler],convert)
            initial=[quantize(f(int(x['bits'],16)),convert) for x in definitions[key]['euler_xyz']]
            policies.append(dict(policy=name,candidate_at_bits=[f'{x:08x}' for x in candidate],exact_match_modelling_at=candidate==at,
                                 produced_initial_euler_bits=[f'{w(x):08x}' for x in initial],
                                 fixed_record_produced_euler_matches=euler==[w(x) for x in initial] if key!='armory_char_light2' else None))
        records.append(dict(state=Path(row['path']).name,state_sha256=row['sha256'],frame_number=row['frame'],definition=key,
            saved_RAM_code_all_listed_original_words_match=saved_code_checks,
            frame=f'{frame:08x}',parent='00000000',root=f'{u32(frame+0xa0):08x}',child='00000000',root_flags_before=rootflags,
            root_flags_after_1a90b0=rootflags&0xfa,copy_exactly_bytes=64,fresh_world_equals_model_bytes=True,
            dirty_stored_world_already_equals_modelling=stored==fresh,fresh_world_at_bits=[f'{x:08x}' for x in at],
            saved_produced_euler_bits=[f'{x:08x}' for x in euler],numeric_policy_comparisons=policies))
helper=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\forks\ps2-native-recomp\runtime\include\ps2\fpu.hpp')
out=dict(status='SOURCE_ROOT_COPY_PROVED_SAVED_PROJECTION_NUMERIC_POLICIES_COMPARED',root_directional_probes=len(records),records=records,
    implementation_policy_source=dict(path=str(helper),sha256=sha(helper.read_bytes()),scope='Only integerfp::mul/add finite scalar policy cloned for offline comparison; not a new instruction interpreter or original hardware authority.'),
    context_result_sha256=sha((S/'ARMORY_LIGHT_CONTEXT_RESULT.json').read_bytes()),word_receipt_sha256=sha((D/'WORD_JOINS.json').read_bytes()),
    numeric_limits=['Copy projection is source dataflow, not execution of original code.',
                    'Host binary32 policies are explicitly labelled candidates. Matching these finite observed samples does not prove all EE CVT/MUL/ADD edge behavior.',
                    'No parented frame composition, subtree updates, original-VU/oracle execution or wholefunction-equivalence claim.'],oracle_runs=0,state_mutations=0)
(D/'SAVED_ROOT_FRAME_COMPARISON.json').write_text(json.dumps(out,indent=2)+'\n')
print('SOURCE_ROOT_COPY',len(records),'directional probes')
for policy in range(3):print(records[0]['numeric_policy_comparisons'][policy]['policy'],sum(x['numeric_policy_comparisons'][policy]['exact_match_modelling_at'] for x in records),'AT exact',sum(x['numeric_policy_comparisons'][policy]['fixed_record_produced_euler_matches'] is True for x in records),'fixed Euler exact')
print('WORDS',word_receipt['total_bodies'],word_receipt['listed_words'],'GAPS',word_receipt['omitted_span_words'])
