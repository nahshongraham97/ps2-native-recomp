from pathlib import Path
import hashlib
import json
import struct
import subprocess

out=Path(__file__).resolve().parent
private=out/'registry-identities01'
parent=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
fork=parent/'external/forks/ps2-native-recomp'
prior=Path(r'D:\Codex\work\mkar-native-queue-completion-20261201\source-intake')
elf=parent/'research/inputs/SLUS_214.10'
def pin(path):
    b=path.read_bytes();return dict(path=str(path),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def save(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,indent=2);f.write('\n')
data=elf.read_bytes()
assert hashlib.sha256(data).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',data,28)[0];entsize,num=struct.unpack_from('<HH',data,42)
loads=[struct.unpack_from('<8I',data,phoff+i*entsize) for i in range(num)]
loads=[row for row in loads if row[0]==1]
def offset(start,end):
    row=next(row for row in loads if row[2]<=start and end<=row[2]+row[4])
    return row[1]+start-row[2]
entries=['001cbe20','0022b7b0','001cd6e0','001c9ac0','001c9be0','0022b6b0']
joined=[];lookup={}
for address in entries:
    meta=read(private/f'meta_{address}.private.json');ins=read(private/f'ins_{address}.private.json')
    start=int(meta['body_start'],16);end=int(meta['body_end'],16)+1
    assert not ins['has_more']
    rows={int(row['address'],16):row for row in ins['items']}
    assert len(rows)==len(ins['items'])==meta['body_size']//4
    gaps=[pc for pc in range(start,end,4) if pc not in rows]
    assert gaps==([0x1cd9e4] if address=='001cd6e0' else [])
    if gaps:
        assert data[offset(0x1cd9e4,0x1cd9e8):offset(0x1cd9e4,0x1cd9e8)+4]==bytes(4)
        assert rows[0x1cd9dc]['instruction']=='b 0x001cda00'
        assert rows[0x1cd9e0]['instruction']=='_addiu a0,a0,-0x1'
    for pc,row in rows.items():
        assert bytes.fromhex(row['bytes'])==data[offset(pc,pc+4):offset(pc,pc+4)+4]
    at=offset(start,end)
    ranges=[]
    for pc in sorted(rows):
        if ranges and ranges[-1][1]==pc:ranges[-1][1]=pc+4
        else:ranges.append([pc,pc+4])
    joined.append(dict(entry=address,start=f'{start:08x}',end_exclusive=f'{end:08x}',span_bytes=end-start,body_bytes=meta['body_size'],
                       words=len(rows),elf_offset=at,original_sha256=hashlib.sha256(data[at:at+end-start]).hexdigest(),
                       body_ranges=[dict(start=f'{a:08x}',end_exclusive=f'{b:08x}',bytes=b-a,sha256=hashlib.sha256(data[offset(a,b):offset(a,b)+b-a]).hexdigest()) for a,b in ranges],
                       intervening_gap=[dict(start='001cd9e4',end_exclusive='001cd9e8',bytes=4,sha256=hashlib.sha256(bytes(4)).hexdigest(),role='NOP after unconditional1CD9DC branch with1CD9E0 delay, before alternative target1CD9E8; not executed by the preceding branch') for _ in gaps],
                       listing=pin(private/f'ins_{address}.private.json'),metadata=pin(private/f'meta_{address}.private.json'),
                       decompiler_orientation_only=pin(private/f'dec_{address}.private.json')))
    lookup[address]=rows

proof={
 'schema':'MKA_126420_THREE_OBJECT_REGISTRY_IDENTITY_V1',
 'status':'PASS_ALL_SIX_SELECTED_ORIGINAL_FUNCTION_WORDS_AND_DELAYS',
 'elf':pin(elf),'pt_loads':loads,'program_info':pin(private/'PROGRAM_INFO.json'),
 'bodies':joined,'body_count':len(joined),'word_count':sum(r['words'] for r in joined),'intervening_nop_words':1,
 'classes':[
  {'registry':'005A4300','kind':'material','evidence':[
   '1CBE20 reads a serialized material struct; initializes complete RGBA bytes+4..7, texture+0, surface floats+0C/+10/+14, short refcount+18=1 and pipeline+8=0.',
   '1CBF64 JAL1A3480 receives registry5A4300 and this material object; delay1CBF68 stores final surface float+14.',
   '1CBFCC JAL19F1E0 uses a1=6 for its optional texture; actual1A4C70 read result is stored at material+0.',
   '1CC12C JAL1A2BC0 parses this object with5A4300, then1CC1C4 JAL1A2D90 dispatches same registry/object and serialized rights extra. Width/forwarding semantics of1A2D90 are material-agent scope.'],
   'native_coverage':'NativeRetailRendererMaterials owns typed color/surface/Texture/refcount data, but no per-material pipeline selection or stream-rights extension registration exists. The 040A module is not source131 registration.'},
  {'registry':'005A4280','kind':'atomic','evidence':[
   '1C9AC0 sets object type byte1, frame pointer+4, geometry+18, null pipeline+6C and constructor dispatch5A4280 at1C9BC0.',
   '22B6B0 searches actual serialized chunk0x14 at22B700 before calling22B7B0; forwards two index tables, then attaches returned object to supplied aggregate through1CA110.',
   '22B7B0 resolves frame and geometry indices and calls1C9BE0; 1C9BE0 addrefs new geometry, releases prior geometry, installs+18, updates sphere and dirty frame.',
   '22BA28 JAL1A2BC0 and22BA78 JAL1A2D90 use5A4280 with this object.'],
   'native_coverage':'No native Atomic class or rights API. WorldSceneObject contains host geometry/frame/material data for explicit component rendering; it is not proved complete source Atomic lifetime or rights dispatch.'},
  {'registry':'005A4330','kind':'world_leaf_sector','evidence':[
   '1CD6E0 first allocates World object s2, sets type byte7 at1CD760 and uses separate registry5A4350.',
   'It separately allocates s1 from5A4330 at1CD78C..798, writes leaf typewordFFFFFFFF at1CD7E8, bounds at+48..+74, null pipeline+7C at1CD8B4, then stores s1 into world+1C.',
   '1CD998 JAL1A3480 dispatches5A4350 for world s2;1CD9A8 dispatches5A4330 for leaf s1 with registry argument in1CD9AC delay.',
   'The same body traverses world+1C using signed node type: negative is leaf, nonnegative follows child pointers. This registry is the World leaf-sector class, not World itself, Geometry or Clump.'],
   'native_coverage':'Native World has host BSP sector values and root traversal, but no source-sector handle lifecycle, per-sector rights selection or5A4330 registration. Existing0412 World owner is a different module.'}],
 'explicit_correction':'Earlier Clump/Geometry orientation for the three source131 object registrations is withdrawn. Concrete original classes are Material, Atomic, World leaf sector. No librw class-name override was used.',
 'scope_limits':['Class identity only; no implementation, capture replay, physical EE, whole renderer or game admission.',
                 'Original listings/words remain private. Source helpers allocate/parse/cleanup far beyond the identity projections; those whole native bodies are not claimed implemented.',
                 '1A2D90 forwarding and source30E520/550/580 rights semantics are owned by the independently sealed descriptor proof, not inferred from these decompilers.']}
save(out/'REGISTRY_CLASS_PROOF01.json',proof)

native_files=[
 'runtime/include/mka/retail_renderer_core.hpp','runtime/src/native/retail_renderer_core.cpp',
 'runtime/src/native/retail_renderer_raster_registration.cpp','runtime/include/mka/retail_renderer_frames.hpp',
 'runtime/include/mka/retail_renderer_streams.hpp','runtime/include/mka/retail_renderer_materials.hpp',
 'runtime/src/native/retail_renderer_materials.cpp','runtime/include/mka/retail_renderer_geometry.hpp',
 'runtime/src/native/retail_renderer_geometry.cpp','runtime/include/mka/retail_renderer_world.hpp',
 'runtime/src/native/retail_renderer_world.cpp','runtime/include/mka/retail_game_session.hpp',
 'runtime/include/mka/retail_game_resource_registry.hpp','runtime/src/native/retail_game_resource_registry.cpp',
 'runtime/include/mka/content_volume.hpp','runtime/include/mka/art_section_data.hpp',
 'runtime/include/mka/retail_ssf_bundle.hpp','runtime/include/mka/retail_ssf_geometry.hpp',
 'runtime/src/native/retail_ssf_geometry.cpp','runtime/include/mka/retail_ssf_skin_binding.hpp',
 'runtime/include/mka/retail_ssf_animation.hpp','runtime/include/mka/retail_system_art_cpu.hpp',
 'runtime/include/mka/retail_loaded_system_art.hpp','runtime/src/native/retail_first_scene_game_plugins_required.cpp']
def anchor(relative,needle):
    path=fork/relative;lines=path.read_text(encoding='utf-8-sig').splitlines()
    hits=[i+1 for i,line in enumerate(lines) if needle in line];assert hits,(relative,needle)
    return dict(path=str(path),needle=needle,lines=hits)
calls=read(prior/'ins_00126420.private.json')['items']
start,end=0x126420,0x12670c;at=offset(start,end)
assert hashlib.sha256(data[at:at+end-start]).hexdigest()=='e687ee9dae91f7c8b506b09cefbed92c882d4fb70009942cada4ed504834f4ed'
for row in calls:
    pc=int(row['address'],16);assert bytes.fromhex(row['bytes'])==data[offset(pc,pc+4):offset(pc,pc+4)+4]
rest=['001cdbe0','0021a630','003102f0','0021b640','002dfd70','00218fa0','001d6ff0','002762d0','002956a0','002df460','00213fc0','00213d50','00213620','002132e0']
rows=[]
for address in rest:
    callsites=[r['address'] for r in calls if r['instruction']=='jal 0x'+address]
    assert len(callsites)==1
    note='No exact native binding or independently closed callee-effect proof identified in this read-only native review. Source recovery must name actual effect before owner reuse.'
    if address=='00213620':note+=' Related existing SSF material895303 v5 input decoder follows2136D0 field order; input decoding does not implement213620 registration or live callbacks.'
    rows.append(dict(source_entry=address,caller_pc=callsites[0],whole_native_binding='NOT_ESTABLISHED',evidence=note))
review={
 'schema':'MKA_126420_EXISTING_NATIVE_COVERAGE_REVIEW_V1','status':'READ_ONLY_NATIVE_INTERFACE_REVIEW_COMPLETE',
 'heads':{'parent':subprocess.check_output(['git','-C',str(parent),'rev-parse','HEAD'],text=True).strip(),
          'fork':subprocess.check_output(['git','-C',str(fork),'rev-parse','HEAD'],text=True).strip()},
 'instructions':[pin(parent/p) for p in ['AGENTS.md','PORT_STATUS.md','NATIVE_PORT_EXECUTION_CONTRACT.md','ROADMAP.md']],
 'source_126420':{'entry':'00126420','range':'[00126420,0012670C)','bytes':748,'words':187,'sha256':hashlib.sha256(data[at:at+end-start]).hexdigest(),
                 'prior_join':pin(prior/'WORD_JOIN01.json'),'listing':pin(prior/'ins_00126420.private.json')},
 'class_proof':pin(out/'REGISTRY_CLASS_PROOF01.json'),
 'reviewed_native_files':[pin(fork/p) for p in native_files],
 'actual_reusable_interfaces':[
  {'owner':'Session/Core','api':'NativeRetailRendererCore::for_session, same_session, register_factory','scope':'Actual strong Session-owned Core with weak Session backlink; register_factory copies typed native callbacks/spec, retains allocation and ordered definitions. No current game131 owner.'},
  {'owner':'Core registration phase','api':'initialize_core versus construct_registered','scope':'initialize_core registers base factories and does NOT seal. construct_registered reserves prefix storage then seals_ true; current pre-EngineOpen126420 has a real registration window. No reopening or success stub needed.'},
  {'owner':'RendererAllocator','api':'NativeRetailRendererAllocatorService','scope':'Actual Permanent heap allocation, identity and RAII ownership. Source initial capacity4 is initial storage, never native quota; need native allocation rollback/Session revalidation, not source address table.'},
  {'owner':'Materials','api':'create_material,set_color,set_surface_properties,set_texture,observe/add_ref/destroy','scope':'Real native material/color/surface/Texture lifetime; no pipeline-rights semantics yet.'},
  {'owner':'Frames','api':'create_base_frame, NativeRetailRendererFrameObjectLink','scope':'Source-proved EMPTY extension profile and typed attachment mechanics. Nonempty game-extension callbacks are explicitly not supplied.'},
  {'owner':'World','api':'WorldSceneObject / RetailWorldBspSector','scope':'Actual native submission values, identity, source queue ordering, explicit selected shading. Not a full source Atomic/WorldSector/Clump plugin registry.'},
  {'owner':'NativeRendererStreams','api':'open_memory/open_file/read/close','scope':'Actual byte/file lifecycle. No general game stream-plugin/rights parser registry.'},
  {'owner':'SSF inputs','api':'NativeRetailSsfBundle,NativeArtSectionData,decode_retail_ssf_geometry','scope':'Actual bounded asset ownership and serialized material/Atomic inputs; not runtime registration, conversion, pipeline activation or renderer state.'}],
 'wrong_owner_substitutions':[
  'NativeRetailGameResourceRegistry is actual2173D0 name/loaded-record owner, not this render capability registration.',
  'ContentVolume is native file/security/lifetime ownership, not a game class factory catalogue.',
  'Core base040C metadata registration is not source0x131 Material/Atomic/WorldSector rights registration.',
  'SSf raw right_to_render/plugin_words, or explicit Armory shader policy presence, cannot establish source30EBC0/30EDE0 factory construction.'],
 'first_required_effect':{
  'call':'126428 ->30E5B0 witha0=4 in delay12642C',
  'actual_source_scope_from_peer':'Descriptor owner birth(initial capacity4/count0/inactive), engine0x131 lifetime hooks and three Material/Atomic/WorldSector rights registrations; not class/resourceName registry or GPU startup. Material agent owns full exact ABI/descriptor proof.',
  'five_registration_order':[{'key':'00000002','type':2,'template':'005CBB60'},{'key':'00010026','type':1,'template':'005CBC40'},{'key':'00010006','type':1,'template':'005CBB90'},{'key':'00001001','type':1,'template':'005CBAD0'},{'key':'00000001','type':1,'template':'005CBAD0'}],
  'native_binding_candidate':'A Core-associated render-capability/pipeline catalogue owns typed definitions by value, closed native implementation identity and selected semantic rights. Existing Core factory/lifetime and allocator mechanisms are reusable. It is not a runtime guest pipeline graph, opcode dispatcher or transplanted fixed-capacity registry.',
  'connected_ingress':'Use actual Main/Session/Core at existing continue_first_scene_at126420 after actual notification prefix. Perform source-ordered registrations in the still-open Core, without constructing a diagnostic Scene or invoking EngineOpen early.',
  'required_behavior':'Registration must have real native state/identity consumed by later material/Atomic/sector selection and actual source activation. Cannot insert empty callbacks or record booleans that consumers ignore. Known but unimplemented shader construction must refuse by name at actual activation; no generic guest VU/pipeline interpreter.',
  'next_required_source':'Close source0x131 constructor/destructor,30EA70 activation/rollback,30EBC0/30EDE0 concrete recipe semantics and typed rights selection. Do not assert native pipeline activation from inactive descriptor insertion.',
  'ownership':'Core owns strong typed catalogue; weak Session/Core backlinks avoid cycles. Definitions own required copied data. Runtime objects retain native selected capability identity; stale Core or replacement object identity refuses before mutation. Constructor partial failure and callback reentry retain/resume actual completed prefix.',
  'native_api_gaps':['No native Atomic class/rights selection boundary.','No per-material capability or stream-rights API.','No World leaf-sector capability/lifetime boundary; host BSP values alone are insufficient.','No current0x131 descriptor activation/cleanup state. Existing Core destructor callbacks are noexcept; any new source callout/reentry requirement must be proved before adopting that interface unchanged.']},
 'remaining_calls':rows,
 'anchors':[anchor('runtime/src/native/retail_renderer_core.cpp','if(sealed_)'),anchor('runtime/src/native/retail_renderer_core.cpp','initialized_=true;return true;'),
            anchor('runtime/src/native/retail_renderer_core.cpp','sealed_=true;Busy guard'),anchor('runtime/include/mka/retail_renderer_frames.hpp','Nonempty game plugins/attached objects/clone'),
            anchor('runtime/include/mka/retail_ssf_geometry.hpp','Serialized895303 v5 fields')],
 'limits':['No canonical edits/builds/oracle/model/device runs. Original functions queried only read-only; no Ghidra mutations.',
           'No whole126420/native startup/game admission or credit.14 later effect mappings remain unestablished until source bodies close; address-name absence is not proof that no reusable low-level operation exists.',
           'librw was not used to assign these classes. Structural upstream names cannot override the original words and concrete consumers.'],
 'review_corrections':['Mistyped wildcard/guessed source-file reads failed before data access; final pins use existing named files.','Earlier Clump/Geometry orientation for three0x131 source object registries superseded by original Material/Atomic/World leaf-sector proof.']}
save(out/'NATIVE_COVERAGE_REVIEW01.json',review)
save(out/'DELIVERY01.json',{'class_proof':pin(out/'REGISTRY_CLASS_PROOF01.json'),'native_review':pin(out/'NATIVE_COVERAGE_REVIEW01.json'),'controller':pin(Path(__file__)),'body_count':len(joined),'words':proof['word_count'],'canonical_edits':0,'new_builds':0,'new_runs':0})
print(json.dumps(read(out/'DELIVERY01.json'),indent=2))
