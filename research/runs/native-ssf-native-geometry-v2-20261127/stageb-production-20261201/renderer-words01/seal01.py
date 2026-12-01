from pathlib import Path
import difflib,hashlib,json,re,struct
O=Path(__file__).parent;R=O.parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
def read(p):return json.loads(p.read_text())
elf=P/'research/inputs/SLUS_214.10';b=elf.read_bytes();assert sha(b)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
eh=struct.unpack_from('<16sHHIIIIIHHHHHH',b);loads=[]
for i in range(eh[10]):
 q=struct.unpack_from('<IIIIIIII',b,eh[5]+i*eh[9])
 if q[0]==1:loads.append(dict(offset=q[1],va=q[2],file_bytes=q[4],memory_bytes=q[5]))
def filebytes(a,n):
 q=next(x for x in loads if x['va']<=a and a+n<=x['va']+x['file_bytes'])
 off=q['offset']+a-q['va'];return b[off:off+n],off
joins=[]
for entry,end in [(0x125d60,0x125d88),(0x125d90,0x125d9c),(0x225d50,0x225d88),(0x225da0,0x225dac)]:
 data,off=filebytes(entry,end-entry)
 rows=[dict(pc=f'{pc:08x}',word=f'{struct.unpack_from("<I",data,pc-entry)[0]:08x}') for pc in range(entry,end,4)]
 (O/'source'/f'{entry:08x}.original-words.private.json').write_text(json.dumps(rows,indent=2)+'\n')
 joins.append(dict(entry=f'{entry:08x}',end_exclusive=f'{end:08x}',bytes=len(data),words=len(rows),file_offset=off,sha256=sha(data)))
assert [r['word'] for r in read(O/'source/00125d90.original-words.private.json')]==['24030001','03e00008','af839dc8']
assert [r['word'] for r in read(O/'source/00225da0.original-words.private.json')]==['24030001','03e00008','af839fec']
notice_listing=Path(r'D:\Codex\work\mkar-native-reset-resources-20261201\queue-source01\actual-known-callback225D50.private.objdump.txt')
parsed=[(int(m[1],16),int(m[2],16)) for m in re.finditer(r'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s',notice_listing.read_text(),re.M)]
assert [x[0] for x in parsed]==list(range(0x225d50,0x225d88,4))
for a,w in parsed:assert struct.unpack('<I',filebytes(a,4)[0])[0]==w
pointer_joins=[]
for entry in ['00131600','001319b0','004314d0']:
 p=O/'source'/f'ins_{entry}.private.json';j=read(p);items=j['items'];assert not j['has_more'] and j['total']==len(items)
 addrs=[int(x['address'],16) for x in items];assert addrs==list(range(addrs[0],addrs[-1]+4,4))
 for item in items:assert bytes.fromhex(item['bytes'])==filebytes(int(item['address'],16),4)[0]
 data,off=filebytes(addrs[0],len(items)*4)
 pointer_joins.append(dict(entry=entry,words=len(items),bytes=len(data),file_offset=off,sha256=sha(data),listing=pin(p)))
for address in [0x64deb8,0x64e500,0x64e0dc]:
 assert any(q['va']+q['file_bytes']<=address and address+4<=q['va']+q['memory_bytes'] for q in loads)
files=[];diff=[]
for rel in ['runtime/include/mka/retail_game_session.hpp','runtime/src/native/retail_game_session.cpp']:
 old=O/'before'/Path(rel).name;current=F/rel
 diff.extend(difflib.unified_diff(old.read_text().splitlines(True),current.read_text().splitlines(True),fromfile='before/'+rel,tofile='after/'+rel))
 files.append(dict(relative_path=rel,before=pin(old),current=pin(current)))
(O/'SCOPED.diff').write_text(''.join(diff),newline='')
fog=Path(r'D:\Codex\work\mkar-retail-scene-reset-20261130\fog-reference01\REFERENCE_RECEIPT.json')
fogj=read(fog)
for fn in fogj['functions']:
 if fn['address'] not in ['00125d60','00125ba0']:continue
 a,end=fn['range'];data,off=filebytes(a,end-a);assert sha(data)==fn['sha256'] and off==fn['file_offset']
contract=dict(schema='mkar.stageb.session-renderer-word-bindings.v1',status='IMPLEMENTED_SOURCE_PROVED_UNBUILT_UNLOCK_UNMEASURED',
 elf=pin(elf),pt_loads=loads,gp='006540f0',selected_complete_original_spans=joins,notice_GNU_listing=pin(notice_listing),
 reused_contracts=[pin(fog),pin(Path(r'D:\Codex\work\mkar-native-queue-completion-20261201\source-review01\SOURCE_CONTRACT01.json')),pin(Path(r'D:\Codex\work\mkar-native-queue-completion-20261201\source-review01\GAMEWORD_64E0DC_REVIEW01.json'))],
 map_contracts=[dict(address='0064deb8',field='game_records_values_.scene_fog.enabled_word',getter='record_word_64deb8',store='store_record_word_64deb8_from_source',meaning='Stored fog enable word.125BA0 tests complete word;125D60 clears and125D90 stores1 in JR delay.'),dict(address='0064e500',field='game_records_values_.renderer_notice',getter='record_word_64e500',store='store_record_word_64e500_from_source',meaning='Raw completion notice control.225D50 LW32 equality1 thenORI2/SW32 before163CC0; other queue users remain distinct/unbound.'),dict(address='0064e0dc',field='game_records_values_.renderer_source_flag',getter='record_word_64e0dc',store='store_record_word_64e0dc_from_source',meaning='Neutral raw32 game word:225DA0 stores1 in JR delay,127260 caller. No consumer meaning/queue-birth inference.')],
 common_contract=dict(owner='mka::retail::NativeRetailGameSession',value_type='signed_word',native_type='std::int32_t',failure='RetailGameSessionFailure',getter_result='optional<int32_t>',store_result='bool',stored_representation='existing uint32 field, bit_cast at API boundary',birth='zero: original PT_LOAD zero-fill; existing Session Records default',admission='validate_current_thread before any read/write; caller retains actual Session, no copied/mirrored state',effects='raw storage only; no implicit callback/poll/submission/fog application, normalization or allocation'),
 ranking=pin(R/'GP_RANK01.json'),current_census=pin(R/'census01/TOP20_GP.json'),
 rejected_high_frequency_pointer_fields=[dict(address='0064f250',first_refusals=85,evidence='4314D4 LW ->indexed base4314D8 ->dereference4314DC ->resourcefields4314E0. Pointer, not scalar.'),dict(address='0064dfc0',first_refusals=52,evidence='131608 LW ->13160C LW+0xC70 and131624SW+0xC70. Pointer, not scalar.'),dict(address='0064dfbc',first_refusals=31,evidence='1319B0 LW ->1319BC/C4/D4 LWC1 offsetsC0/C4/C8. Pointer, not scalar.')],
 rejected_pointer_complete_word_joins=pointer_joins,other_deferrals=['64DEBC usesSB/LBU; bytewidth contract not current signed_word map','64E318 usesLD64; not a32-bit scalar mapping','64E4FC is callback identity; never expose raw codepointer','No arbitrary unproved GP field is added to existing Records'],
 canonical_files=files,scoped_diff=pin(O/'SCOPED.diff'),controller=pin(Path(__file__)),records_header_changed=False,recomp_changed_by_this_agent=False,
 limits=['Static GP grouping is not function reachability or actual unlock count','No builds/tests/generation/ledger edits/oracle/model calls by this agent','No full queue/fog/GameMain/runtime admission or physicalEE comparison claimed','High frequency pointer globals need actual typed owner/callee routes, not numeric aliases'])
(O/'BINDING_CONTRACT01.json').write_text(json.dumps(contract,indent=2)+'\n')
print(json.dumps(dict(receipt=pin(O/'BINDING_CONTRACT01.json'),files=files,complete_span_count=len(joins),pointer_rejection_words=sum(x['words'] for x in pointer_joins)),indent=2))
