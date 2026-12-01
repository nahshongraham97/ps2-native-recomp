from pathlib import Path
import json, hashlib, struct
O=Path(__file__).resolve().parent
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def pin(p): return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def local(n):return pin(O/n)
J=json.loads((O/'ALL_CAPTURED_ORIGINAL_WORD_JOIN10.json').read_bytes())
by={x['address']:x for x in J['captures']}
def functions(*aa):
 assert all(a in by for a in aa)
 return {a:by[a] for a in aa}
def require(a,pc,asm):
 text=(O/(a+'.joined03.txt')).read_text()
 assert any(l.startswith(pc+' ') and asm in l for l in text.splitlines()),(a,pc,asm)
for row in [('002e2350','002e23b8','lw a2,0x54(s5)'),('002e2350','002e23c0','lw a1,0x58(s5)'),('002e2350','002e23e0','subu s1,a2,a1'),('002e45e0','002e4e20','lw v1,0x58(s3)'),('002e45e0','002e4e28','sw v1,0x58(s3)'),('002e9c00','002e9d24','sw v1,0x0(s3)'),('002e9c00','002e9d28','sw zero,0x4(s3)'),('002e9c00','002e9d38','jal 0x002e3b30'),('00211590','002115ec','lb v1,0x8(v1)'),('00211590','00211600','jal 0x00212a40'),('00212150','002121e4','move a2,s1'),('00212150','002121f8','jal 0x001dba60'),('00212150','00212218','sw a1,0x20(s5)')]:require(*row)
out={
 'status':'ORIGINAL_WORDS_PINNED_FIXED_SMOKE_ORDER_CAPACITY_AND_EMPTY_ATTACHMENT_PROFILE',
 'original_words':local('ALL_CAPTURED_ORIGINAL_WORD_JOIN10.json'),
 'functions':functions('002e2350','002e2740','002e45e0','002e7ae0','002ea650','002e60e0','002e9c00','002e3b30','002e91c0','002e9a20','002e7ac0','00212150','00211590','002f9880','002f8f10','002f96b0','002fc2b0','002ff210','002e2a90','002e2a30','002fa9d0'),
 'capacity':{
  'load_before_budget':'2E2350:23B8 loads PFX+54 maximum12;23C0 loads PFX+58 live;23E0 branch delay computes maximum-live before23EC calls2E2740.',
  'budget_cap':'2E2740:2950..2964 caps budget to PFX+54-PFX+58;2E2350:2420..242C recaps returned budget to the earlier difference.',
  'commit':'2E45E0:4E20/24/28 increments PFX+58 after each actual birth;4E44/48/4C increments behavior new_count. Next emitter therefore sees old_count+already-born count.',
  'fixed_formula':'available = 12 - old_live_count - already_born_this_pass, assuming admitted live counts0..12. New births fill this pass capacity before any kill. Kill results cannot free capacity for later emitters in the same pass.',
  'source_order':'2E9C00:9C4C..9C6C visits all six emitters before9CE8 onward initializes births/updates old/merges/kills. No replacement entropy or speculative birth on full capacity.'},
 'physical_order':{
  'prepare':'2E7AE0 copies old published behavior+28/+30 to old-input+8/+10, then points first behavior+28/+30 to new writable PFX+4C buffers.',
  'births':'2EA650 with index-2 selects PFX+4C new output.2E45E0 emits into output[new_count*stride], so births form the output PREFIX.',
  'old_behavior':'2E60E0 fallback saves counts/pointers, offsets old-output by new_count*stride at61E8..6210, temporarily clears new_count, transforms only original old_count input, and restores at6D70..6D9C. Old particles follow birth prefix.',
  'merge':'2E9C00:9D18..9D28 merges old_count+new_count and clears new_count BEFORE9D38 kill.',
  'kill':'Fixed sole behavior has null transfer target. Kind2 kill selects2E3D30..3DD0, compares age<=24 to keep; otherwise copies LAST COMBINED particle primary+optional secondary into dead index, decrements live_count and index, then rechecks that index. It does not compact old particles before joining births.',
  'after':'With one fixed behavior,9D40 skips2E7C90 transfer.9D78 publishes total survivors to PFX+58.2E9A20 surrounds this with prepare2E7AE0 and finish2E7AC0; finish is a no-op.',
  'not_selected':'2E4420 generic transfer-target deletion is not the null-target fixed path.'},
 'natural_deactivation':{
  'predicate':'2FF210:FF360 first requires PFX+58==0. FF380..FF3C4 requires every one of six slots to satisfy2E2A90 OR2E2A30.',
  'predicate_b':'2E2A30 requires elapsed+48==0, repeat-progress+50==0, inactive flagbit0 set, emitted-count+4C==0. Thus unused reset slots qualify; a just-started active slot with zero particles does not qualify merely because count is zero.',
  'clear_before_cleanup':'FF3D0..FF3EC clears resource byte8 bit08, with SB in JAL211590 delay slot, then performs attachment cleanup.'},
 'empty_attachment_profile':{
  'birth':'212150 computes allocation including six12-byte attachment records;2121D4 allocates;2121E4 establishes a2=full allocation size;2121F0/F4/F8 memsets the entire allocation to zero;212218 assigns resource+20 attachment head/base.',
  'factory':'Authenticated factory53 (serialized function index52) creates the fixed6-emitter resource, resolves its named fx handle and sets render priority52. It has no attachment command.235FA0 wrapper tail-J2F9880; after actual handle resolution,2F9880 only writes resource+2C queue. These are not attachment stores.',
  'impact':'2923E0 selected smoke path acquires via2F8F10/reset, calls2F96B0 with property202 (XYZ-only stores2F97F8/FC/9800), then2FC2B0 start (slot/resource flag stores). None attaches.',
  'update_cleanup':'211590 loops each slot; nonzero duration and attachment-owned byte8 are both required before212A40. All six records remain null/cookie0/owned0 for this closed source profile.212970 also skips null attachment owners.',
  'native_admission':'An immutable definition plus typed XYZ spawn/update API exposing no attachment ingress may omit this profile-unused attachment container; natural clear still performs its real active-bit transition. Any future attachment-capable producer must refuse until real owner/cleanup bindings exist. This is a profile proof, not a claim that all retail FX have empty attachments.',
  'separate_ownership':'Do not omit actual FX group parent observer, resource retirement, or native scene/resource ownership on this basis.'},
 'pins':{'producer':local('SMOKE_PRODUCER_CHAIN09.json'),'definition':pin(O/'definition08/verification01/RESULT.json'),'factory_orientation':pin(O/'armory-fx-decompile01/armory_fx/decompiled/armory_rock_crush_fx.c')},
 'limits':['Original source words/order/profile only; decompiled command names are orientation and authenticated fixed bytes remain authority.','No new numerical reference, physical EE agreement, runtime execution or retail raster/VU equivalence.','No full global FX/Main/bgnd_effect admission: other actual factories and parent/group/task bindings remain separately required.'],
 'canonical_edits':0,'builds':0,'oracle_runs':0,'model_inference':0}
(O/'SMOKE_PARTICLE_ORDER_CAPACITY_ATTACHMENT10.json').write_text(json.dumps(out,indent=2)+'\n')

ep=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
elf=ep.read_bytes();phoff=struct.unpack_from('<I',elf,28)[0];ent,num=struct.unpack_from('<HH',elf,42)
segments=[struct.unpack_from('<8I',elf,phoff+i*ent) for i in range(num)]
segs=[s for s in segments if s[0]==1]
bss=[]
for addr,size,label in [(0x795300,60,'slot generation counters'),(0x795340,120,'15 weak registry pointer/cookie pairs'),(0x7952b0,80,'factory builder context'),(0x64eba0,4,'current group'),(0x64eb94,4,'packed lookup cache')]:
 matches=[s for s in segs if s[2]+s[4]<=addr and addr+size<=s[2]+s[5]]
 assert len(matches)==1,(hex(addr),label)
 s=matches[0];bss.append({'address':hex(addr),'bytes':size,'label':label,'filebacked_end':hex(s[2]+s[4]),'memory_end':hex(s[2]+s[5]),'initial_bytes':'ELF loader zero fill; not file-backed data'})
native=['runtime/include/mka/retail_task_registry.hpp','runtime/src/native/retail_task_registry.cpp','runtime/include/mka/retail_game_session.hpp','runtime/include/mka/retail_observer_list.hpp','runtime/include/mka/retail_scene_object.hpp']
nativepins=[pin(F/n) for n in native if (F/n).is_file()]
out={
 'status':'ORIGINAL_FX_GROUP_CONSTRUCTION_WEAK_REGISTRY_ORDER_AND_RETIREMENT_SOURCE_CONTRACT',
 'original_words':local('ALL_CAPTURED_ORIGINAL_WORD_JOIN10.json'),
 'functions':functions('002fd7d0','002fd780','002ff500','002ff640','002fa9d0','002ff060','002ff210','002feFc0'.lower(),'00152660','00152740'),
 'birth_bss':bss,
 'task_init':'2FEFC0 explicitly clears15 registry pairs and lookup cache, creates12EC50(4) task, publishes kind32/priority7777/body2FF060 with actual owned-data0. This does not reset separate FXLCG64C808 or counter table795300.',
 'scene_ingress':'151DC0 uses152660 source tag then152740.152740 creates actual scope containing supplied tag, source mode-dependent second tag, current BACKGROUND owner, and zero; assigns actual module+94 scope, visits null-terminated scene-entry+9C module names through2FD780, then clears scope.2FD780 reads actual current module scope and calls2FD7D0; it does not invent anonymous owners.',
 'default_armory_factories':{'variable_id':91,'zero_based_index':90,'row_offset':4324,'schema_offset':10692,'payload_offset':12864,'payload_bytes':64,'count':8,'sentinel':False,'pairs':[{'id':50,'count':1},{'id':51,'count':1},{'id':52,'count':2},{'id':53,'count':1},{'id':54,'count':1},{'id':55,'count':8},{'id':56,'count':7},{'id':57,'count':3}],'total_actual_children':24,'smoke_zero_based_child_index':4,'proof':'Actual admitted armory_fx module variable schema/type1009 declares8 pairs; do not trust tool-reported60-byte final-variable truncation or assume sentinel.'},
 'construction':'2FD7D0 resolves actual module/default definition, sums child counts, allocates group capacity, attaches group to actual BACKGROUND+2C observer head if present, otherwise current Task+EC, sets context-dependent group mask, and executes actual factories in listed order. Current group64EBA0 and builder remaining-count bind actual resource appends; they are cleared afterward.',
 'registry':'2FF500 selects FIRST null or pointer/cookie-stale slot0..14. Stale selection does not destroy that object.2FF640 owns copied group name and zeros all capacity child pointer/cookie pairs plus secondary refs; cursor starts0. Registry holds pointer/cookie pairs; actual parent observer owns group.',
 'generation_caution':'2FF5EC..600 literally loads counter, adds1, ANDs FF000000, stores it. No monotonic generation semantics are proved by that sequence. Do not substitute a guessed cookie progression. Native opaque lifetime identity is a native safety policy, not proof of equivalent packed numbers.',
 'append':'2FA9D0:2FB300..388 appends child pointer/cookie at cursor+1C if below capacity+18, zeros same-index secondary ref, increments cursor. It does not search child holes or compact existing indices. Construction reset RNG draws occur after actual append.',
 'traversal':'2FF060 walks15 source registry slots in index order and reloads pointer/cookie before each group.2FF210 walks append order, reloads live child bound+1C after each iteration, skips null/stale entries, then requires resource active byte8 bit3. A future slot/child added by a source callout may therefore become visible this pass; do not replace it with a captured whole-list snapshot.',
 'per_resource':'2FF210 calls attachment maintenance212970, selects normal PFX branch onlywhen resource+85==0, reads64DE94 game step per resource, executes2E9A20, optionally follows real secondary link at same child index. Fixed smoke has no alternate-format branch or secondary link. Other active unbound FX types must fail by name.',
 'resource_retirement':'Vtable59FD90+C points210920 tail210780: revoke resource cookie before releasing actual attached slots and PFX chunks; retire optional task then130CF0 observer cleanup. Group child records remain stale; no source index compaction.',
 'group_retirement':'Vtable5CB990+C points2FF8D0 tail2FF8E0; tail delay clears lookup cache.2FF8E0 iterates full capacity+18, clears same-index secondary ref first, validates each child pointer/cookie and PFX vtable, invokes actual child destructor, then stores group cookie0 in JAL130CF0 delay. Registry pairs are not explicitly cleared; later generation validation skips stale entries.',
 'minimal_native_proposal':[
  'Session-owned service contains exactly15 ordered WEAK group registrations and actual registry lifetime identities. Actual scene/BACKGROUND or task EC observer retains each group; group retains its real typed child resources.',
  'Expose actual parent-owner-bound group construction, append typed resource with source order, retire group/resources, and ordered update dispatcher. Borrow strong Session/group/resource across callouts; logical retirement must revoke promptly while borrowed storage cleanup is safely deferred.',
  'Reuse NativeRetailObservedObject/NativeRetailObserverList and Session fx_random/game_step; do not create a duplicate random stream or game-step owner. Existing current_task_observers_from_158080 returns E8 and cannot stand in for actual EC fallback.',
  'Full Armory bgnd_effect constructor needs all8 real factories and24 actual child owners, authenticated module definition, actual scene tag/mask and parent observer, and source-tagged32/7777/plain12EC50 retain-bit2 task binding. Missing any binding refuses by name before claiming complete source admission.',
  'The implemented factory53 smoke resource may be exercised with explicit native fixture cadence and real per-resource2FF210 behavior. A single smoke-owner call is not full2FF060/globalFX/Main admission. Do not fill missing factories with fake empty/no-op resources.'
 ],
 'native_snapshot':nativepins,'asset_definition_proof':local('SMOKE_ASSET_INGRESS06.json'),
 'limits':['No unrelated factory numeric/render expansion.','Native proposal is a required ownership/order boundary, not an implemented global FX service.','Retail original VU/raster and full native game acceptance remain OPEN.'],
 'canonical_edits':0,'builds':0,'oracle_runs':0,'model_inference':0}
(O/'FX_GROUP_OWNERSHIP10.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'order_receipt':local('SMOKE_PARTICLE_ORDER_CAPACITY_ATTACHMENT10.json'),'group_receipt':local('FX_GROUP_OWNERSHIP10.json'),'original_words':local('ALL_CAPTURED_ORIGINAL_WORD_JOIN10.json')},indent=2))
