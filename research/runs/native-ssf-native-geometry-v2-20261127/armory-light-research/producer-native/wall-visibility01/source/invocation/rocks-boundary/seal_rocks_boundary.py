"""Read-only original body joins and native-service boundary inventory; no code execution of game inputs."""
from pathlib import Path
import hashlib,json,re,struct,subprocess
D=Path(__file__).parent
I=D.parent;C=I/'callback31';R=I.parents[1];M=R/'mko-source'
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp';E=P/'research/inputs/SLUS_214.10'
def sha(b):return hashlib.sha256(b).hexdigest()
elf=E.read_bytes()
assert sha(elf)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',elf,28)[0];ents,num=struct.unpack_from('<HH',elf,42)
loads=[p for i in range(num) if (p:=struct.unpack_from('<8I',elf,phoff+i*ents))[0]==1]
def raw(a,n):
    found=[p for p in loads if p[2]<=a and a+n<=p[2]+p[4]];assert len(found)==1
    p=found[0];return elf[p[1]+a-p[2]:p[1]+a-p[2]+n]
def word(a):return struct.unpack('<I',raw(a,4))[0]
bodies=[];calls={}
selected=[(C,'00291c00'),(C,'00292090')]+[(D,p.stem[4:]) for p in sorted(D.glob('ins_*.json'))]
for folder,a in selected:
    path=folder/('ins_'+a+'.json');j=json.loads(path.read_bytes())
    assert not j.get('isError') and j['has_more'] is False and j['offset']==0
    rows=j['items'];assert len(rows)==j['total']
    pcs={int(x['address'],16) for x in rows};start=min(pcs);end=max(pcs)+4
    meta=folder/('meta_'+a+'.json');mj=json.loads(meta.read_bytes());assert int(mj['address'],16)==start
    assert all(raw(int(x['address'],16),4)==bytes.fromhex(x['bytes']) for x in rows)
    gaps=[dict(pc=f'{pc:08x}',original_hex=raw(pc,4).hex()) for pc in range(start,end,4) if pc not in pcs]
    delays=[];direct=[]
    for x in rows:
        pc=int(x['address'],16);w=word(pc);op=w>>26
        if op in(1,2,3,4,5,6,7,20,21,22,23) or(op==0 and w&63 in(8,9)) or(op in(16,17,18) and(w>>21)&31==8):
            delays.append(dict(pc=f'{pc:08x}',delay=f'{pc+4:08x}',listed=pc+4 in pcs,original_hex=raw(pc+4,4).hex()))
        if op==3:
            target=f'{((pc+4)&0xf0000000)|((w&0x3ffffff)<<2):08x}'
            direct.append(dict(pc=f'{pc:08x}',target=target,delay_pc=f'{pc+4:08x}',delay_hex=raw(pc+4,4).hex()))
    calls[a]=direct
    (D/(a+'.joined.txt')).write_text('\n'.join(f"{x['address']} {x['bytes']} {x['instruction']}" for x in rows)+'\n')
    bodies.append(dict(entry=a,start=f'{start:08x}',end_exclusive=f'{end:08x}',words=len(rows),span_sha256=sha(raw(start,end-start)),gaps=gaps,delays=delays,
        listing_path=str(path),listing_sha256=sha(path.read_bytes()),metadata_path=str(meta),metadata_sha256=sha(meta.read_bytes()),direct_calls=direct))
subsets=[]
for label,start,end in [('recursive-callback-refusal',0x213040,0x213048)]:
    args=['wsl.exe','-e','mipsel-linux-gnu-objdump','-D','-z','-m','mips:5900',f'--start-address={start:#x}',f'--stop-address={end:#x}',
        '/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/research/inputs/SLUS_214.10']
    r=subprocess.run(args,capture_output=True,timeout=30);assert r.returncode==0
    (D/(label+'.private.objdump.txt')).write_bytes(r.stdout)
    rows=re.findall(rb'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.+)$',r.stdout,re.M)
    assert [int(a,16) for a,_,_ in rows]==list(range(start,end,4))
    assert all(int(w,16)==word(int(a,16)) for a,w,_ in rows)
    subsets.append(dict(label=label,start=f'{start:08x}',end_exclusive=f'{end:08x}',words=len(rows),span_sha256=sha(raw(start,end-start)),
        meaning='JR RA with delay V0=0. Complete selected8B body, GhidraFUNCTION_NOT_FOUND preserved; not a rendering implementation.'))
w=dict(status='ORIGINAL_ROCK_OWNER_WORDS_JOINED',elf_sha256=sha(elf),file_backed_PT_LOAD=[dict(offset=p[1],vma=p[2],file_bytes=p[4],memory_bytes=p[5]) for p in loads],
    bodies=bodies,subsets=subsets,bodies_count=len(bodies),listed_words=sum(x['words'] for x in bodies),omitted_words=sum(len(x['gaps']) for x in bodies),
    missing_delays=sum(not y['listed'] for x in bodies for y in x['delays']),subset_words=sum(x['words'] for x in subsets))
assert w['missing_delays']==0
(D/'WORD_JOINS.json').write_text(json.dumps(w,indent=2)+'\n')
# Actual existing sealed directory; this is a range/hash join, not a new resource parser.
directory=M/'SSF_DIRECTORY.json';s=json.loads(directory.read_bytes());section=next(x for x in s['sections'] if x['name']=='armory.sec')
entry=next(x for x in section['entries'] if x['name']=='ARMORY_ROCKS')
pos=s['member']['offset']+section['offset']+entry['offset']
with Path(s['pak']['path']).open('rb') as f:f.seek(pos);payload=f.read(entry['size'])
assert sha(payload)==entry['sha256']
wrapper=struct.unpack_from('<4I',payload);assert wrapper==(42,42,16,18444)
resource=dict(directory_path=str(directory),directory_sha256=sha(directory.read_bytes()),member=s['member'],section_index=section['index'],
    entry=entry,pak_absolute_offset=pos,wrapper_words=list(wrapper),meaning='Source-named ARMORY_ROCKS type4 resource, one texture-index interval42..42, RW payload starts16 and declared length18444; full rock geometry/pipeline admission remains OPEN.',
    string_literals=[dict(pc='0062a3a8',text='ARMORY_ROCKS',sha256=sha(raw(0x62a3a8,13))),dict(pc='0062a3c0',text='rock_crush_smoke',sha256=sha(raw(0x62a3c0,17)))])
assert raw(0x62a3a8,13)==b'ARMORY_ROCKS\0'
assert raw(0x62a3c0,17)==b'rock_crush_smoke\0' #16 text bytes plus one terminator
(D/'RESOURCE_RANGE_JOIN.json').write_text(json.dumps(resource,indent=2)+'\n')
native=[
('random','runtime/include/mka/retail_random.hpp','NativeRetailRandom::next supplies exact existing26D4A0 raw draw. low16_range is integer185C30 and must NOT replace185B70/BE0 floating adapters. Preserve shared state and call order; dedicated seed would change retail sequence.'),
('random_body','runtime/src/native/retail_random.cpp','Existing generator body; no emitter float-random adapter is exposed here.'),
('task_registry','runtime/include/mka/retail_task_registry.hpp','NativeRetailTaskBody cleanup, publish_task, class plain_12ec50 already exist. Concrete12DE80/A010 producer + priority32 callback scheduling remains unbound. Source cookie/lifetime comes from actual producer, not invented counters.'),
('task_execution','runtime/include/mka/retail_task_execution.hpp','Existing typed initial/task execution, yield/wait surface. Do not map callback f0+1/-1 to an invented duration or stop rule.'),
('scene_object','runtime/include/mka/retail_scene_object.hpp','NativeRetailSceneObject retains real session/lifetime identity, useful for weak emitter/background ownership.'),
('scene_resources','runtime/include/mka/retail_scene_resources.hpp','RetailSceneResources journals actual successfully created renderer resources, cleanup and rollback.'),
('ssf_bundle','runtime/include/mka/retail_ssf_bundle.hpp','Existing NativeRetailSsfArtSection::clump(name) and retained views support named ARMORY_ROCKS lookup.'),
('ssf_geometry','runtime/include/mka/retail_ssf_geometry.hpp','Existing decoded immutable geometry/frames/nativeVIF data reusable after explicit rock resource/pipeline admission; no assumed selected Armory BG material whitelist.'),
('content','runtime/include/mka/content_volume.hpp','Existing ContentVolume read-only content lookup/read surface; no new loader or guest address resolver needed.'),
('frames','runtime/include/mka/retail_renderer_frames.hpp','Native frames set_modelling/update_object_frame can own mutable per-instance matrices. Existing directional-light evaluator is NOT full157F40 scaled XYZ transform implementation.'),
('world','runtime/include/mka/retail_renderer_world.hpp','Native World scene objects/submission scopes and handle lifecycle available. No exposed GPU instanced-batch draw or smoke service: source212F50 calls saved callback once; this alone does NOT prove matrix consumption.'),
('game_records','runtime/include/mka/retail_game_records.hpp','Existing native state record surface reviewed; no122B80/64DE94 step adapter found in runtime search.')]
inv=[]
for label,name,note in native:
    p=F/name;assert p.is_file();inv.append(dict(service=label,path=str(p),sha256=sha(p.read_bytes()),capability_and_limit=note))
(D/'NATIVE_SERVICE_INVENTORY.json').write_text(json.dumps(dict(status='READ_ONLY_EXISTING_NATIVE_SERVICE_INVENTORY',items=inv,
    source_native_distinction='Available header APIs do not establish a live game producer or a source-equivalent effect. No new infrastructure or code is installed.'),indent=2)+'\n')
print(json.dumps(dict(bodies=w['bodies_count'],words=w['listed_words'],gaps=w['omitted_words'],missing_delays=w['missing_delays'],resource_offset=pos,resource_sha256=sha(payload))))

