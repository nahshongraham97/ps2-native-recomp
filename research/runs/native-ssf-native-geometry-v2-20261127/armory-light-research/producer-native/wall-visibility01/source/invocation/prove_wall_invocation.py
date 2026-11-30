"""Seal original Armory scene callback invocation; no original execution/VM.

Existing unchanged MKOReader reflection/source joins supply metadata. This
controller performs byte/table identity checks, never interprets the script.
"""
from pathlib import Path
import hashlib,json,re,shutil,struct,subprocess
D=Path(__file__).parent;BASE=D.parents[1];L=BASE/'light-source';M=BASE/'mko-source';S=BASE/'saved-light-context01'
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');E=P/'research/inputs/SLUS_214.10'
elf=E.read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(elf)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',elf,28)[0];ents,num=struct.unpack_from('<HH',elf,42)
loads=[x for i in range(num) if (x:=struct.unpack_from('<8I',elf,phoff+i*ents))[0]==1]
def raw(a,n):
    hits=[p for p in loads if p[2]<=a and a+n<=p[2]+p[4]];assert len(hits)==1
    p=hits[0];return elf[p[1]+a-p[2]:p[1]+a-p[2]+n]
def word(a):return struct.unpack('<I',raw(a,4))[0]
reused={}
for entry in ('00151c50','00151dc0','00149450'):
    for prefix in ('meta','ins'):
        src=L/(prefix+'_'+entry+'.json');dst=D/src.name
        if not dst.exists():shutil.copyfile(src,dst)
        assert dst.read_bytes()==src.read_bytes();reused[src.name]=dict(path=str(src),sha256=sha(src.read_bytes()))
bodies=[];refusals=[]
for p in sorted(D.glob('ins_*.json')):
    j=json.loads(p.read_bytes())
    if j.get('isError'):
        refusals.append(dict(path=p.name,sha256=sha(p.read_bytes()),reason='Ghidra FUNCTION_NOT_FOUND; no body/listing admission'));continue
    assert j['has_more'] is False and j['offset']==0
    items=j['items'];assert items and len(items)==j['total']
    pcs={int(x['address'],16) for x in items};start=min(pcs);end=max(pcs)+4
    meta=D/('meta_'+p.stem[4:]+'.json');assert int(json.loads(meta.read_bytes())['address'],16)==start
    assert all(raw(int(x['address'],16),4)==bytes.fromhex(x['bytes']) for x in items)
    gaps=[dict(pc=f'{pc:08x}',original_hex=raw(pc,4).hex()) for pc in range(start,end,4) if pc not in pcs]
    delays=[]
    for x in items:
        pc=int(x['address'],16);w=word(pc);op=w>>26
        if op in (1,2,3,4,5,6,7,20,21,22,23) or (op==0 and w&63 in (8,9)) or (op in (16,17,18) and(w>>21)&31==8):
            delays.append(dict(pc=f'{pc:08x}',delay_pc=f'{pc+4:08x}',delay_listed=pc+4 in pcs,original_hex=raw(pc+4,4).hex()))
    (D/f'{start:08x}.joined.txt').write_text('\n'.join(f"{x['address']} {x['bytes']} {x['instruction']}" for x in items)+'\n')
    bodies.append(dict(entry=f'{start:08x}',start=f'{start:08x}',end_exclusive=f'{end:08x}',listed_words=len(items),
        span_sha256=sha(raw(start,end-start)),listing_sha256=sha(p.read_bytes()),metadata_sha256=sha(meta.read_bytes()),gaps=gaps,delays=delays))
subsets=[]
for name,start,end in [('callback-registration',0x14a080,0x14a0b8),('callback-wrapper',0x237b30,0x237b40),('initial-clear-wrapper',0x2384e0,0x2384f0),
    ('local-store',0x217e90,0x217ec0),('local-load',0x217ec0,0x217ef0),('patch-next-argument',0x217f40,0x217f70)]:
    args=['wsl.exe','-e','mipsel-linux-gnu-objdump','-D','-z','-m','mips:5900',f'--start-address={start:#x}',f'--stop-address={end:#x}',
          '/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/research/inputs/SLUS_214.10']
    run=subprocess.run(args,capture_output=True,timeout=30);assert run.returncode==0
    (D/(name+'.private.objdump.txt')).write_bytes(run.stdout)
    parsed=re.findall(rb'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.+)$',run.stdout,re.M)
    assert [int(a,16) for a,_,_ in parsed]==list(range(start,end,4))
    assert all(int(w,16)==word(int(a,16)) for a,w,_ in parsed)
    subsets.append(dict(name=name,start=f'{start:08x}',end_exclusive=f'{end:08x}',words=len(parsed),span_sha256=sha(raw(start,end-start)),
        listing_sha256=sha(run.stdout),argv=args,full_function_boundary_claim=False,
        words_joined=[dict(pc=f'{int(a,16):08x}',word=f'{int(w,16):08x}',instruction=text.decode()) for a,w,text in parsed]))
word_receipt=dict(status='ORIGINAL_WORD_JOINS_COMPLETE_BODIES_WITH_EXPLICIT_SUBSETS',elf_sha256=sha(elf),pt_loads=[list(x) for x in loads],
    bodies=bodies,subsets=subsets,reused_source_pins=reused,complete_bodies=len(bodies),listed_words=sum(x['listed_words'] for x in bodies),
    omitted_span_words=sum(len(x['gaps']) for x in bodies),missing_listed_delays=sum(not y['delay_listed'] for x in bodies for y in x['delays']),ghidra_body_refusals=refusals)
assert word_receipt['missing_listed_delays']==0
(D/'WORD_JOINS.json').write_text(json.dumps(word_receipt,indent=2)+'\n')

b=(M/'armory.mko').read_bytes();typed=json.loads((M/'ARMORY_TYPED_MKO_DATA.json').read_bytes());meta=json.loads((M/'MKO_PARSER_METADATA.json').read_bytes())
assert sha(b)==typed['mko']['sha256']=='ef477b4b6b375d98f91cbded1dd67213cf7b7c866de16c2d754c74f4a0281c44'
assert sha((M/'MKO_PARSER_METADATA.json').read_bytes())==typed['parser_metadata_sha256']
scene=typed['scene_entries'];config=typed['scene_configuration']
assert sha(b[scene['offset_in_mko']:scene['end_in_mko']])==scene['sha256']
assert sha(b[config['offset_in_mko']:config['end_in_mko']])==config['sha256']
scene_field=scene['offset_in_mko']+0x64;wall_id=struct.unpack_from('<I',b,scene_field)[0]
startup_id=struct.unpack_from('<I',b,config['offset_in_mko']+0x64)[0]
assert wall_id==30 and startup_id==5
wall=meta['functions'][wall_id-1];startup=meta['functions'][startup_id-1];assert wall['name']=='armory_wall_hider_startup' and startup['name']=='startup_armory'
fstart=meta['functions_base']+wall['offset_bytes'];fend=fstart+wall['size']
scan=json.loads((M/'COMMON_1000_DIRECT_CALL_SCAN.json').read_bytes());assert scan['mko_sha256']==sha(b)
commands=[c for c in scan['commands'] if fstart<=c['offset_in_mko']<fend]
assert len(commands)==47 and all(c['function']==wall['name'] for c in commands)
for c in commands:
    assert sha(b[c['offset_in_mko']:c['offset_in_mko']+c['bytes']])==c['raw_sha256']
assert commands[0]['raw_native_code']=='0200008f' and commands[-1]['raw_native_code']=='020000ea'
assert commands[-1]['arguments_hex']=='1f000000'
assert meta['functions'][30]['name']=='armory_hide_crusher_fx'
sets=[struct.unpack('<3I',raw(0x5acea0+12*i,12)) for i in range(word(0x5fea20))]
native_joins=[]
for c in commands:
    code=int(c['raw_native_code'],16);r=[x for x in sets if x[0]&255==code>>24];assert len(r)==1
    _,table,count=r[0];index=(code&0xffffff)-1;assert 0<=index<count
    assert word(table+4*index)==int(c['callee'],16)
    native_joins.append(dict(**c,table_word=f'{table+4*index:08x}',ordinal_one_based=index+1))
snapshots=json.loads((S/'ARMORY_LIGHT_CONTEXT_RESULT.json').read_bytes());intake=json.loads((S/'INTAKE_RESULT.json').read_bytes());admitted={r['path']:r for r in intake['states']}
observed=[]
for r in snapshots['states']:
    if r['status']!='AUTHENTIC_ARMORY_SCENE0_SAVED_CONTEXT':continue
    item=admitted[r['path']];assert item['sha256']==r['sha256']
    with Path(r['path']).open('rb') as stream:stream.seek(item['layout']['ram']);ram=stream.read(33554432)
    def ramword(a):return struct.unpack_from('<I',ram,a)[0]
    cp=ramword(0x66008c);sp=ramword(0x660090)
    assert ramword(sp+0x64)==30 and ramword(cp+0x64)==5 and ramword(cp+0x88)&1==0
    observed.append(dict(state=Path(r['path']).name,state_sha256=r['sha256'],mode=ramword(0x64dea4),config_script_id=ramword(cp+0x64),
        scene_script_id=ramword(sp+0x64),config_skip_bit=ramword(cp+0x88)&1,
        meaning='Authenticatedsavedfieldidentityonly;notanexecutiontrace.'))
result=dict(status='ARMORY_SCENE0_WALL_HIDER_INVOCATION_SOURCE_PROVED',source_input_pins={str(p):sha(p.read_bytes()) for p in [E,M/'armory.mko',M/'MKO_PARSER_METADATA.json',M/'ARMORY_TYPED_MKO_DATA.json',M/'COMMON_1000_DIRECT_CALL_SCAN.json',S/'INTAKE_RESULT.json',S/'ARMORY_LIGHT_CONTEXT_RESULT.json']},
    word_receipt_sha256=sha((D/'WORD_JOINS.json').read_bytes()),
    selected_scene_callback=dict(variable='armory_levels',element=0,field_offset='64',offset_in_MKO=scene_field,original_hex=b[scene_field:scene_field+4].hex(),
        script_id_one_based=30,function_index=29,function_name=wall['name'],function_start=fstart,function_end_exclusive=fend,function_body_sha256=sha(b[fstart:fend])),
    preceding_module_startup=dict(variable='armory_data',field_offset='64',script_id_one_based=startup_id,function_index=startup_id-1,function_name=startup['name']),
    invocation_order=[
        '151C50selectsmoduledefaultvariableID29 armory_data andstoresits+A8firstarmory_levelsrecordintocurrententry660090;scene0field+64is30.',
        '151DC0earlyexit/resourceloaderfailureguardsmustpass. ActualArmoryconfig+88skipbitis0;BACKGROUNDmustloadsuccessfully.',
        '151DC01520E8..152100requestsyieldviacurrenttask64DF54 virtual+14with64DF58=3F800000. Resumptioncontinuesat152104;nohosttime/wakeunitassumption.',
        '151DC01524BC..1524E0readsmoduleconfig+64 ID5,216630selectsstartup_armory,216460executesit.1524E4calls516D90;thatcalleeisnotsemanticallyadmittedhere.',
        '151DC01524F4loadscurrententry;1524FCLWa1,+64. NonzeroID30leads15250CJAL216630with152510delayLWa0,module6600A0;152518JAL216460with15251Cdelayreloadsamemodule.',
        '216630requiresnonnullcurrentcontext64E80Candvalid1..modulefunctioncount;uses(ID-1)module+7Cindexandmodule+8Ccodeoffset.216460sequentiallyinvokesalready-relocatednativecommandsandhandlesfunctionreturn;thisoriginalengineisresearchevidence,notaproposedshippingVM.',
        'FunctionID30contains47decodedcommandsinoriginalorder.First0200008F->2384E0->1765A0;second020000E3(arg0)->237BA0->14A6E0creates/bindsthevisibilitycallbacktaskifabsent(separaterasteragentproof).',
        'Commands020000E4at33748/33980withB1/B2selectthetypedBACKGROUNDdescriptorsandsetqueuekey56through14A240/14A180/13F910(separateproducerproof).',
        'Last020000EA(arg31)->237B30->14A080registersONEBASEDscriptcallback31 armory_hide_crusher_fxonCURRENT rule+B8onlywhenemptiedslotis0;registrationdoesnotexecuteitthere.',
        '149450scene-selection/updatepathalsoinvokescurrententry+64through216630/216460;frozenfullbodyretained. Noabsenceofordinarycall_script_function(30)isusedasunreachabilityevidence.'
    ],
    context_lifetime=dict(helper='216990',semantics='Findsvalidcontextclassvtable59FE20ontask+E8orallocates1B4context,initializesscriptcall/argumentstorage,attachescontexttotaskandsets task+D0bit20;updates64E80Cwhenassociatedwithcurrenttask64DF54. Nativeportusesordinarytypedcallbacklifetime,nottheguestlayout.'),
    callback_argument_helper=dict(helper='216750',semantics='Forcontextnonnullandcount1..5,copieslow32bitvarargsintocurrentcontextframe+0C onward. Transitioncallerspasscontextglobal64E80C,count1,state0/1;thisisnotaschedulertaskpointer.'),
    callback_registration=dict(wrapper='237B30',target='14A080',state_global='006600e8',current_rule_field='14',callback_field='b8',callback_id=31,
        semantics='Ifstatepointerandcurrentruleexistandrule+B8==0,store31. Agentproofidentifiesglobal6600E8as24Btaskdata,+14currentrule;donotconflateitwithschedulerobject.'),
    first_clear=dict(wrapper='2384E0',target='1765A0',semantics='Writes64E268=0 andcalls1DBA60(69CC50,0,1D88). Broaderpurposeunlabelled;effectmustnotbesilentlydropped.'),
    decoded_commands=native_joins,authenticated_snapshot_fields=observed,
    supersedes='Historicalmko-queuekey02receiptentryreachabilitygaponly:sceneentry+64nowprovidestheactualinvocation. Itszerodirectscriptcall30findinganddraw-bitlimitsremaintrue.',
    proposed_native_target='LatergeneratedtypedArmoryscene0visibility-initializerfunctionwithprovedtypedowner/rule/effectargumentsandexplicitnativecontinuation. Noopcodeparser,consolecontext,guestregistersorconsolestatemachineisproposed.',
    remaining_limits=['Nooriginalprogramwasexecuted;sourceinvocationand6savedfieldidentitiesareseparatefromruntimecalltrace.',
        'Visibilitytask8107/provider/transitionsareownedbythecooperatingvisibilitysourceproof. Schedulerperiod/wakeunitsandprovider69EAF4meaningsareexplicitlyunbound.',
        'Thepreceding516D90calleeandbroader1765A0bufferpurposeareunlabelleddependencies,notguesseddefaults.',
        'Typednativeclosureofall47commandsandcallback31requiresseparateargument/effectadmission. Dataflowproofdoesnotauthorizeaninterpreterfallback.',
        'ActualsixB1/B2savedatomicslackrenderbit4;visiblecomponentplacement/visibilitydoesnotestablishrealretaildrawqueueorwholegameacceptance.'],
    original_executions=0,oracle_runs=0,canonical_edits=0,native_credit_added=0,live_process_handles=[])
(D/'INVOCATION_RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n')
files={str(p.relative_to(D)):dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(D.rglob('*')) if p.is_file() and p.name!='MANIFEST.json'}
(D/'MANIFEST.json').write_text(json.dumps(dict(status='SEALED_SOURCE_WALL_HIDER_INVOCATION',files=files),indent=2)+'\n')
print(json.dumps(dict(status=result['status'],bodies=word_receipt['complete_bodies'],words=word_receipt['listed_words'],gaps=word_receipt['omitted_span_words'],
    subset_words=sum(x['words'] for x in subsets),commands=len(commands),saved_fields=len(observed),receipt_sha256=sha((D/'INVOCATION_RECEIPT.json').read_bytes()),manifest_sha256=sha((D/'MANIFEST.json').read_bytes()))))
