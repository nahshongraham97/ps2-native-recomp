from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent;P=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';B=Path('D:/Codex/work/mkar-retail-light-producers-20261130/wall-visibility01/invocation/rocks-boundary')
def pin(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size)
ef=P/'research/inputs/SLUS_214.10';raw=ef.read_bytes();assert pin(ef)['sha256']=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',raw,28)[0];phsize,phnum=struct.unpack_from('<HH',raw,42);loads=[]
for i in range(phnum):
 t,o,v,pa,fs,ms,fl,al=struct.unpack_from('<8I',raw,phoff+i*phsize)
 if t==1:loads.append((o,v,fs))
def word(address):
 s=[r for r in loads if r[1]<=address and address+4<=r[1]+r[2]];assert len(s)==1
 o,v,n=s[0];return struct.unpack_from('<I',raw,o+address-v)[0]
def branch_target(address):
 w=word(address);im=w&65535;im=im-65536 if im&32768 else im
 return address+4+4*im
assert word(0x29212c)==0x00a2082a # signed SLT, loaded positive active/capacity domain
assert word(0x292134)==0x1020004c and branch_target(0x292134)==0x292268
assert word(0x291fc4)==0x24050010
checks=[dict(pc=f'{a:08x}',le32=f'{word(a):08x}',bytes=struct.pack('<I',word(a)).hex())for a in [0x2920d0,0x2920dc,0x2920e0,0x29212c,0x292134,0x292138,0x292224,0x292228,0x292234,0x292258,0x292264,0x292268,0x291fc4]]
out=dict(status='SOURCE_DERIVED_EMITTER_CONTROL_NOT_RUNTIME_VERIFIED',elf=pin(ef),prior_complete_body_join=pin(B/'ROCKS_BOUNDARY_CONTRACT.json'),checks=checks,findings=[
 dict(topic='full_selected_batch',source_branch='29212C signed SLT(active,capacity);292134 BEQ at,zero ->292268',behavior='No append, no round-robin increment and no interval RNG/reset when active>=capacity. Timer subtraction already happened. Existing particle updates still run.',supersedes='Earlier conversational carry-over incorrectly said a full selected batch advances the index and resets timer. First proof driver mis-labelled SLT as292130; original-word assertion rejected it before publishing any receipt; actual PC is29212C.'),
 dict(topic='background_selector',source_instruction='291FC4 li a1,0x10',behavior='BACKGROUND descriptor selector is hexadecimal0x10, decimal16. Earlier selector10 wording was ambiguous, not proof of decimal10.'),
 dict(topic='effect_order',behavior='Timer subtraction before suppression; append and activecount increment before round-robin advance, then interval draw; source-order primary batches with pre-update count accumulation; swapped-in last particle skipped until next callback; secondary updates occur after primary impacts and may include newly appended fragments.'),
 dict(topic='source_identity_birth',evidence=pin(R/'control-source01/ins_00130d00.json'),behavior='130D00 allocates actual record before constructing source cookie through the same override/counter/live-lowbit state already owned by native TaskDomain. Native record requires no guest vtable or source-size allocation.')],
 provenance=dict(A1_A8=pin(P/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json'),agents=pin(P/'AGENTS.md')),ledger_delta=0)
(R/'EMITTER_CONTROL_CONTRACT01.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n')
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes());phase=d['native_armory_rocks_emitter_20261130'];phase['emitter_control_source']=pin(R/'EMITTER_CONTROL_CONTRACT01.json');phase['motion_current']=pin(R/'motion01/MOTION_COMPARISON_RESULT.json');phase['source_findings_in_progress']=[x.replace('Descriptor+34','BACKGROUND selector0x10(16) descriptor+34')for x in phase['source_findings_in_progress']];phase['constraints_and_contradictions']+=out['findings'][:2];phase['scene_lifetime_integration']='Native Scene holds the ready or failed-cleanup render journal;125D60 explicitly retires it before world teardown and retains Scene on refusal. Implemented/unbuilt; source/gameplay admission OPEN.';p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
print(out['status'],'capacity branch target292268; Background selector0x10=16')
