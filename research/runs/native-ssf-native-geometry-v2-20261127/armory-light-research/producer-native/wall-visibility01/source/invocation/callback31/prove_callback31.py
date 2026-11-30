"""Original-word/command proof for the single Armory callback31 dependency.

No script/guest instruction execution and no native implementation are run.
"""
from pathlib import Path
import hashlib,json,re,shutil,struct,subprocess
D=Path(__file__).parent;I=D.parent;BASE=I.parents[1];M=BASE/'mko-source';V=I.parent/'visibility'
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');E=P/'research/inputs/SLUS_214.10';elf=E.read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(elf)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',elf,28)[0];ents,num=struct.unpack_from('<HH',elf,42)
loads=[p for i in range(num) if (p:=struct.unpack_from('<8I',elf,phoff+i*ents))[0]==1]
def raw(a,n):
    found=[p for p in loads if p[2]<=a and a+n<=p[2]+p[4]];assert len(found)==1
    p=found[0];return elf[p[1]+a-p[2]:p[1]+a-p[2]+n]
def word(a):return struct.unpack('<I',raw(a,4))[0]
reused={}
for source,entries in [(I,['00216750','00216630','00216460']),(V,['0014abb0','0014ad00'])]:
    for entry in entries:
        for prefix in ('ins','meta'):
            src=source/(prefix+'_'+entry+'.json');dst=D/src.name
            if not dst.exists():shutil.copyfile(src,dst)
            assert src.read_bytes()==dst.read_bytes();reused[src.name]=dict(path=str(src),sha256=sha(src.read_bytes()))
bodies=[];refused=[]
for path in sorted(D.glob('ins_*.json')):
    j=json.loads(path.read_bytes())
    if j.get('isError'):refused.append(dict(path=path.name,sha256=sha(path.read_bytes()),reason='GhidraFUNCTION_NOT_FOUND; no bodyclaim'));continue
    assert j['has_more'] is False and j['offset']==0;items=j['items'];assert len(items)==j['total']
    pcs={int(x['address'],16) for x in items};start=min(pcs);end=max(pcs)+4
    assert int(json.loads((D/('meta_'+path.stem[4:]+'.json')).read_bytes())['address'],16)==start
    assert all(raw(int(x['address'],16),4)==bytes.fromhex(x['bytes']) for x in items)
    gaps=[dict(pc=f'{pc:08x}',original_hex=raw(pc,4).hex()) for pc in range(start,end,4) if pc not in pcs]
    delays=[]
    for x in items:
        pc=int(x['address'],16);w=word(pc);op=w>>26
        if op in(1,2,3,4,5,6,7,20,21,22,23) or(op==0 and w&63 in(8,9)) or(op in(16,17,18) and(w>>21)&31==8):
            delays.append(dict(pc=f'{pc:08x}',delay=f'{pc+4:08x}',listed=pc+4 in pcs,original_hex=raw(pc+4,4).hex()))
    (D/f'{start:08x}.joined.txt').write_text('\n'.join(f"{x['address']} {x['bytes']} {x['instruction']}" for x in items)+'\n')
    bodies.append(dict(entry=f'{start:08x}',start=f'{start:08x}',end_exclusive=f'{end:08x}',words=len(items),span_sha256=sha(raw(start,end-start)),
        listing_sha256=sha(path.read_bytes()),gaps=gaps,delays=delays))
subsets=[]
for name,start,end in [('argument-load',0x217ec0,0x217ef0),('constant-load',0x217f20,0x217f40),('patch-argument',0x217f40,0x217f70),
    ('integer-compare-switch',0x217a10,0x217b1c),('callback-wrapper',0x236e30,0x236e40),('factory-wrapper',0x236e40,0x236e58)]:
    args=['wsl.exe','-e','mipsel-linux-gnu-objdump','-D','-z','-m','mips:5900',f'--start-address={start:#x}',f'--stop-address={end:#x}',
          '/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/research/inputs/SLUS_214.10']
    r=subprocess.run(args,capture_output=True,timeout=30);assert r.returncode==0
    (D/(name+'.private.objdump.txt')).write_bytes(r.stdout)
    rows=re.findall(rb'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.+)$',r.stdout,re.M)
    assert [int(a,16) for a,_,_ in rows]==list(range(start,end,4)) and all(int(w,16)==word(int(a,16)) for a,w,_ in rows)
    subsets.append(dict(name=name,start=f'{start:08x}',end_exclusive=f'{end:08x}',words=len(rows),span_sha256=sha(raw(start,end-start)),listing_sha256=sha(r.stdout),
        scope='Exactselectedoriginalspanincludingreturn/delays; no inventedGhidrafunctionmetadata.',rows=[dict(pc=a.decode(),word=w.decode(),instruction=text.decode()) for a,w,text in rows]))
jt=raw(0x5fe5d0,32);targets=list(struct.unpack('<8I',jt));assert targets[15-12]==0x217a80
assert word(0x217a80)==0x14c50022 and word(0x217a8c)==0x24090001 # BNE->false;fallthroughsets1.
wreceipt=dict(status='ORIGINAL_CALLBACK31_WORDS_JOINED',elf_sha256=sha(elf),bodies=bodies,subsets=subsets,refusals=refused,reused=reused,
    jump_table=dict(address='005fe5d0',bytes=32,sha256=sha(jt),targets=[f'{x:08x}' for x in targets],op15_target='00217a80',meaning='signedint equalitycase;notNE'),
    bodies_count=len(bodies),listed_words=sum(x['words'] for x in bodies),omitted_words=sum(len(x['gaps']) for x in bodies),
    subset_words=sum(x['words'] for x in subsets),missing_delays=sum(not y['listed'] for x in bodies for y in x['delays']))
assert wreceipt['missing_delays']==0
(D/'WORD_JOINS.json').write_text(json.dumps(wreceipt,indent=2)+'\n')

b=(M/'armory.mko').read_bytes();meta=json.loads((M/'MKO_PARSER_METADATA.json').read_bytes());scan=json.loads((M/'COMMON_1000_DIRECT_CALL_SCAN.json').read_bytes())
assert sha(b)==scan['mko_sha256']=='ef477b4b6b375d98f91cbded1dd67213cf7b7c866de16c2d754c74f4a0281c44'
fn=meta['functions'][30];assert fn['name']=='armory_hide_crusher_fx'
start=meta['functions_base']+fn['offset_bytes'];end=start+fn['size'];assert(start,end)==(34460,34544) and b[end:end+4]==bytes(4)
commands=[x for x in scan['commands'] if start<=x['offset_in_mko']<end];assert len(commands)==5
for x in commands:assert sha(b[x['offset_in_mko']:x['offset_in_mko']+x['bytes']])==x['raw_sha256']
assert [x['raw_native_code'] for x in commands]==['00000004','00000002','0000000d','00000001','02000159']
factory=next(x for x in scan['commands'] if x['offset_in_mko']==20200);assert factory['raw_native_code']=='02000158' and factory['callee']=='00236e40'
assert factory['arguments_hex']=='07000000550000000000000000002041'
assert raw(0x62a3a8,13)==b'ARMORY_ROCKS\0'
truth=[dict(transition_argument=x,context_frame_word3=x,compare_op15_equal_zero=int(x==0),native292030_argument=int(x==0),
            written_owner_data44=int(not bool(x==0))) for x in(0,1)]
assert [x['written_owner_data44'] for x in truth]==[0,1]
visibility=V/'VISIBILITY_SOURCE_CONTRACT.json';assert sha(visibility.read_bytes())=='936824bcd4e87d612d41eca67ad15c161ff98d96351a081261811dfd5cbf7b81'
result=dict(status='CALLBACK31_TYPED_STATE_EFFECT_SOURCE_PROVED_REQUIRED_EFFECT_OWNER_UNBOUND',
    source_pins={str(p):sha(p.read_bytes()) for p in [E,M/'armory.mko',M/'MKO_PARSER_METADATA.json',M/'COMMON_1000_DIRECT_CALL_SCAN.json',I/'INVOCATION_RECEIPT.json',visibility,Path(__file__)]},
    word_receipt_sha256=sha((D/'WORD_JOINS.json').read_bytes()),
    callback=dict(id_one_based=31,index=30,name=fn['name'],command_start=start,command_bytes=end-start,command_sha256=sha(b[start:end]),
        zero_return_marker_offset=end,logical_complete_span_bytes=end+4-start,logical_complete_span_sha256=sha(b[start:end+4]),commands=commands),
    invocation_ABI=[
        '14ABB0passescontext64E80C,count1,value0to216750;14AD00samewithvalue1. Theseoccuraftervisibility/effecttransitionwritesinjoinedsourceorder.',
        '216750validatescontextandcount1..5,storeslow32ofthirdABIargumentat*(context+1A8)+0C. Thisisfunction-frameword3,notaregisterorschedulertaskpointer.',
        '216630selectsONEBASED31andkeepsactiveframeargumentstorage;216460executesfunctionanditszero-returnmarker.',
        '217EC0cmd(3,3)loadsframeword3intoR3;217F20cmd(4,0)setsR4=0;217A10cmd(0,3,4,15)selectstable5FE5D0[3]=217A80EQandsetsR0=(state==0).',
        '217F40cmd(0,2)patchesnextcommandargumentfromR0. Raw02000159->236E30tail292030withthisboolargument. Typednativecodecanreducefixedsourceoperationswithoutanopcode/registermodel.'
    ],truth_table=truth,
    native_effect=dict(function='00292030',global_owner='0064eab0',global_generation='0064eab4',
        lifetime_guard='Ownernonnullandowner+4equalsrecordedgeneration;elseoriginalno-op.12E930looksthroughowner+E8generation-validcomponentlistvia130860,andvirtualgetter+4;nullreturneddataalsooriginalno-op.',
        write='data+44 = NOT(argument !=0). Foractualtransition0/1thisequalsstateexactly.',
        allocation='Callback31/292030allocatesnothinganddoesnotcreateorretainanowner.130860mayunlink/recycleinvalidwrappernodeswhilelookingupdata;rawpointerstalenessmustnotbeportedintonativeobjects.'),
    owner_factory=dict(script_command=factory,source_function='startup_armory',wrapper='00236e40',factory='00291c00',
        original_arg_words=['00000007','00000055','00000000','41200000'],wrapper_ABI='a0=7,a1=85,f12=float0,f13=float10;meaningsoftheintegercapacity/selectorargumentsarenotguessed.',
        condition='291C00clearsowner64EAB0/stamp64EAB4,thenrequirescurrentlevelindex660094==2andresource300050(ARMORY_ROCKS,A019,0)success.',
        source_resource=dict(address='0062a3a8',bytes=13,sha256=sha(raw(0x62a3a8,13)),text='ARMORY_ROCKS'),
        task='Creates12DE80(tagA010,prio20,callback292090,data48hex,outptr). Stores taskidentityandgenerationin64EAB0/B4;attachescreatedobjects/taskunderBACKGROUND+2C. Existingdata/geometry/lifetimefailuresremainexplicitdependencies.',
        ordering='InitialmoduleID5startupcommand20200runsbeforeloaderinvokeswallID30andregisterscallback31. No nativefallbackobjectisinvented.'),
    field44_consumer=dict(callback='00292090',semantics='Reads currentcallbackdata64DF4C. Subtracts122B80stepfromtimer+2CBEFOREfield44test. Onlyfield44==0andexpiredtimerentersnew-emission/random/slotcreationbranch. Existingparticleupdatesandfurthergeometryprocessingexecuteafterthegateevenwhen44!=0.',
        result='Originalf0returnsnegative1ifnocurrentdata,positive1afterprocessing;genericreschedule/stopmeaningisnotprovedhere.',
        required_dependencies=['source-correspondingstep122B80withoutinventedseconds/frameunits','random185B70/185BE0andstate/order','geometry/submesh212C60andupdates2923E0/2927D0','ARMORY_ROCKSresourceandBACKGROUNDownership','taskA010lifetime/schedulingandscene-resetretirement']),
    typed_native_callback_contract=dict(possible=True,signature='on_wall_rule_transition(bool active, required ArmoryRockEffectOwnerBinding)',
        behavior='Set emission_suppressed=active onthecorrectnativeeffectownerafterthealreadyprovedtransitioneffects,withoutreassociationornewallocation.',
        owner_binding='Distinguishliveowner,validatedsourcecreationabsence/expiredsame-lifetimeowner,andunboundUnknown. AnunknownrequiredFX/taskbindingfailsbyname;neverpretendtheserviceisempty.',
        known_absence='Originalnull/staleowner/datameansno-op. Atypedweakhandlecanpreserveknownlifetimeexpirywithoutguestgenerationwords. Thisdoesnotauthorizeignoringunboundcreation/geometry/effectservices.',
        prohibited='No consoleVM,opcodeparser,sourcecontext/registerarray,guestpointers,or genericconsole state machine isproposed. A latergeneratedtypedfunctionimplementsfixedfive-commanddataflowonly.'),
    limits=['Scalarboolcallbackeffectandactualfactory/orderareproved;thefullARMORY_ROCKSsimulation/clock/random/rendering/nativeownershipclosureisOPEN.',
        'Nooriginalprogramexecution,hardwarecomparison,tasktimingcaptureorwholegameacceptanceisclaimed.',
        'Originalclass/vtablenamesandunseenusersoffield44arenotinvented. Thetypednameemission_suppresseddescribestheproved292090gateonly.'],
    canonical_edits=0,oracle_runs=0,original_executions=0,native_credit_added=0,live_process_handles=[])
(D/'CALLBACK31_RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n')
files={str(p.relative_to(D)):dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(D.rglob('*')) if p.is_file() and p.name!='MANIFEST.json'}
(D/'MANIFEST.json').write_text(json.dumps(dict(status='SEALED_CALLBACK31_SOURCE_DEPENDENCY',files=files),indent=2)+'\n')
print(json.dumps(dict(status=result['status'],bodies=wreceipt['bodies_count'],words=wreceipt['listed_words'],gaps=wreceipt['omitted_words'],subset_words=wreceipt['subset_words'],
    receipt_sha256=sha((D/'CALLBACK31_RECEIPT.json').read_bytes()),manifest_sha256=sha((D/'MANIFEST.json').read_bytes()))))
