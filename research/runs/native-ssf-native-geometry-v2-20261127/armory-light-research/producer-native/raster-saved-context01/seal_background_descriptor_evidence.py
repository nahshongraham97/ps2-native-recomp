"""Seal bounded evidence. Original states, ELF, and canonical files are read-only."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;B=R.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(n,v):(R/n).write_text(json.dumps(v,indent=2)+'\n')
def main():
 obs=load(R/'BACKGROUND_DESCRIPTOR_OBSERVATIONS.json');join=load(R/'ORIGINAL_WORD_JOIN.json');assert len(obs['states'])==6
 selected=[]
 for state in obs['states']:
  assert pin(state['path'])['sha256']==state['sha256']
  targets=[a for a in state['atomics']if a['atomic_plugin_words'][0]in('000000b1','000000b2')]
  assert len(targets)==2 and {a['atomic_plugin_words'][0]for a in targets}=={'000000b1','000000b2'}
  for a in targets:
   d=a['descriptor_inputs'];assert d['raster_flags_byte9']==0 and d['blend_override']=='00000000' and d['object_type']==56
   assert d['owner_backlink']==state['background_owner'] and d['atomic_backlink']==a['atomic']
   assert a['atomic_plugin_words'][3]=='00000087' and len(a['materials'])==2
   assert not a['source_31db60_render_bit_set']
   assert a['atomic_flags_byte2']==({'000000b1':0,'000000b2':1}[a['atomic_plugin_words'][0]])
   for m in a['materials']:
    assert m['material_selector']=='00000089' and m['bias_bits']=='00000000' and m['rgba_bytes']==[255]*4 and m['raster_format_byte']==0x25
  selected.append(dict(state=state['path'],sha256=state['sha256'],frame=state['frame'],ee_pc=state['ee_pc'],background_owner=state['background_owner'],clump=state['clump'],targets=targets))
 source=load(B/'mko-source/COMMON_1000_DIRECT_CALL_SCAN.json');commands=[c for c in source['commands']if c['offset_in_mko']in(33748,33980)];assert len(commands)==2
 assert all(c['raw_native_code']=='020000e4' and c['callee']=='00237b90' for c in commands)
 assert {c['arguments_hex']for c in commands}=={'b1000000','b2000000'}
 semantics=[
 dict(chain='BACKGROUND owner/clump',proof='301840 calls13F440.13F470 stores incomingclump at returnedowner+1C.301850..301870 storesowner into clump+DAT64C5F4.1C9934..1C9968 walks clump+8 list;callback atomic=node-40. Every savedatomic+3C backlinks sameclump;clump owner plugin backlinks6600AC.'),
 dict(chain='actual descriptor identity',proof='13BB80 loadsDAT64C5FC,13BB88 addsatomic,13BBD0..13BC40 creates/storesdescriptor+8 asneeded.31D7D8..31D7E0 reads exactsamepointer. Descriptors backlinkatomic+14 andBACKGROUNDowner+1C inall12selectedobservations.'),
 dict(chain='conditional wall-hider setup',proof='AuthenticMKO offsets33748/33980 raw020000E4→set2 ordinal228→237B90 withselectorsB1/B2.237B94 J14A240 delay237B98 LWa0,arg+4.14A244 J14A180 delay14A248 LWa1,6600AC.14A1D4 calls13BA20(owner,selector),14A1E0 calls13B670(owner,selector).13B670 matchesdescriptor+C&FFF.14A1F8 JAL13F910 delay14A1FC LIa1,38hex;13F96C/13F970 storetype atdescriptor+10.14A200 thenJAL13FD80 witha0descriptor. This provescommandsemantics/conditionalproducer,notactualnative/taskentryreachability.'),
 dict(chain='draw-eligibility contradiction',proof='13FD88 loadsatomic fromdescriptor+14;13FD8C..13FD94 clearsatomicbyte2bit4.31DBC8 LBU node-3E (=atomic+2);31DBCC ANDI4;31DBD0 BEQzero→31DC20 skips enqueue. Inall6snapshots selectedB1byte2=0,B2byte2=1;bothfalse. No actualdraworpacket claim ispermitted.'),
 dict(chain='queue key consumer',proof='Ifeligible,31DBF8 delayLWa1,10(desc),31DC18 JAL31D230(a0atomic,a1key,f12bias).31D378 storeskey toqueue+10;31D37C calls31D3B0.31D3C4/31D428 signedSLT compareskey;equalkeysuseC.LE.S depth.31CE60 traverses+8subtree,node,+4subtree,sointegerkeyordersascending.31D7B0 comparesdescriptor typeonlyto12 at31D8D4..31D8DC and31DA7C..31DA84;56doesnotselectalocaltype12rasteroverride. This doesnotprovewholepassinheritedstateorqueuevisibility.'),
 dict(chain='material/raster observation scope',proof='306750 loadsatomic+18 geometry andgeometry+20/+24 materiallist/count;1CC2D0 indexesmaterialpointerarray.2136D0 streamproducer+DAT64C604 storesmaterialbias+10 andselector+24.31B0A8/31B0F0 readbias andzero-branchproduceszero. Observedselectedmaterials allbiasbits0,selector89hex;boundedRGBAbytes255andtexture/rasterpointerchainshowsformatbyte25. Existingsource1B1790 formatproducer and31AB64..31AB88 lowNibble1/5 test establish25alpha-capable. These arestoredvalues,notproofthat31AAD0executedatsnapshot.')]
 result=dict(schema='mkar.armory.raster-saved-context.v1',status='BOUNDED_SAVED_BACKGROUND_DESCRIPTOR_PROOF_ACTUAL_DRAW_ADMISSION_OPEN',word_join=pin(R/'ORIGINAL_WORD_JOIN.json'),observations=pin(R/'BACKGROUND_DESCRIPTOR_OBSERVATIONS.json'),source_context=pin(B/'saved-light-context01/ARMORY_LIGHT_CONTEXT_RESULT.json'),producer_ABI=pin(B/'saved-light-context01/PRODUCER_ABI_RECEIPT.json'),existing_native_raster_contract=pin(B/'raster-producers02/SOURCE_RASTER_CONTRACT.json'),profile=pin(Path(r'D:\Codex\work\mkar-material-light-20261130\profile-selection-02\ASSET_PROFILE.txt')),mko_scan=pin(B/'mko-source/COMMON_1000_DIRECT_CALL_SCAN.json'),mko_commands=commands,source_semantics=semantics,selected=selected,
 counts=dict(authenticated_states=6,background_atomics_per_state=107,selected_atomics_per_state=2,selected_descriptor_observations=12,selected_material_observations=24,listed_functions=len(join['functions']),listed_words=join['listed_words'],supplemental_spans=len(join['supplemental_original_spans']),supplemental_listed_words=sum(s['listed_words']for s in join['supplemental_original_spans'])),
 corrected_claims=['Descriptor42isconstructorinitialvalueonly;actualB1/B2typeis56inall6snapshots.','Explicitcomponentvisibilityandplacementdonotproveactualdrawn5818D0orretailrasterstate.','AnameorMKOfunctionpresenceisnotanactualtask/nativeentrybinding.','Runtimeclumplistindex34/37isnotserializedassetindex72/69;profileuniquesourceIDsB2/B1associateadmittedselectors,butfullgeometrybytecomparisonwasnotperformedhere.'],
 actual_snapshot_inputs=dict(descriptor_raster_flags=0,blend_override=0,queue_key=56,material_bias_bits='00000000',material_alpha=255,source_raster_format_byte='25',source_alpha_class='alpha_capable',atomic_render_eligibility=False,source_BACKGROUND_mask='1009'),
 remaining_binding=['Actualentry/continuationthatinvokesarmory_wall_hider_startup(ONEBASEDfunctionID30),andlaterwall-hidervisibilitytaskupdates,remainunproved.','Proveactualsourceobjectbecomesrendereligibleandselected5818D0drawreachesmaterialbridge;thesixsnapshotsproveineligibilityonly.','Bindinheritedpassstateattheactualeligiblequeueposition56,includingearliercallbacks/externalmutations,beforeclaimingretaildepth/alpha/blenddefaults.','Descriptor56isaprovedorderinginput;doNOTsilentlyadmititusingnativeconstructordefault42orforceactivebit.','TheboundedRGBA/texturefieldobservationsdonotreplaceafreshactual31AAD0pipelinecontextcapture.'],
 limits=dict(original_runs=0,replays=0,state_writes=0,canonical_edits=0,original_VU_comparisons=0,native_credit_added=0),live_owned_process_handles=[])
 result['independent_MKO_command_join']=pin(B/'mko-queuekey02/MKO_QUEUEKEY_COMMAND_RECEIPT.json')
 result['source_semantics']=[
  dict(chain='BACKGROUND owner/clump',proof='301840 calls 13F440. 13F470 stores the incoming clump at returned owner+1C. 301850..301870 stores the owner into clump+DAT64C5F4. 1C9934..1C9968 walks the clump+8 list, passing atomic=node-40 to the callback. All observed atomic+3C and clump-owner backlinks agree.'),
  dict(chain='Actual descriptor identity',proof='13BB80 loads DAT64C5FC; 13BB88 adds the atomic. 13BB60 attaches the descriptor at atomic plugin+8. 31D7D8..31D7E0 reads this same pointer. All 12 selected descriptors backlink their atomic at +14 and BACKGROUND owner at +1C.'),
  dict(chain='Conditional wall-hider setup',proof='MKO offsets 33748/33980 contain 020000E4, source set2 ordinal228, targeting 237B90 with selectors B1/B2. 237B94 jumps to 14A240, with delay-slot LW a0,arg+4. 14A244 jumps to 14A180, with delay-slot LW a1,6600AC. 14A1D4 calls 13BA20(owner,selector); 14A1E0 calls 13B670(owner,selector). 13B670 matches descriptor+C & FFF. 14A1F8 calls 13F910 with delay-slot a1=38hex; 13F96C/13F970 store descriptor+10. 14A200 then calls 13FD80(descriptor). This proves command meaning and conditional producer behavior; actual native/task entry reachability remains OPEN.'),
  dict(chain='Draw eligibility contradiction',proof='13FD88 loads the atomic from descriptor+14; 13FD8C..13FD94 clears atomic byte2 bit4. 31DBC8 loads node-3E, which is atomic+2. 31DBCC ANDI4 and 31DBD0 BEQ zero skip to 31DC20, bypassing enqueue. All six snapshots have B1 byte2=0 and B2 byte2=1. Neither is draw eligible through this producer.'),
  dict(chain='Queue key consumer',proof='When eligible, 31DBF8 loads a1 from descriptor+10 in a delay slot. 31DC18 calls 31D230(a0=atomic,a1=key,f12=bias). 31D378 stores the key at queue+10; 31D37C calls 31D3B0. Signed SLT at 31D3C4/31D428 compares keys; equal keys use C.LE.S depth. 31CE60 visits +8 subtree, node, then +4 subtree, ordering integer keys ascending. 31D7B0 compares descriptor type only to12 at 31D8D4..31D8DC and 31DA7C..31DA84. Key56 does not select that local type12 override, but inherited pass state at its queue position remains unproved.'),
  dict(chain='Material/raster observations',proof='306750 reads atomic+18 geometry and geometry+20/+24 material list/count; 1CC2D0 indexes the material pointer array. 2136D0 stores streamed bias at material plugin+10 and selector at +24. 31B0A8/31B0F0 reads bias and selects the zero branch. All selected materials have bias bits0, selector89hex, RGBA bytes255, and raster format byte25 on the retained texture/raster chain. The existing 1B1790 producer and 31AB64..31AB88 low-nibble1/5 test classify25 as alpha capable. These stored observations do not prove execution of 31AAD0 at capture.')]
 result['corrected_claims']=[
  'Descriptor42 is a constructor value only; actual selected B1/B2 descriptor type is56 in all six snapshots.',
  'Explicit component visibility and placement do not prove an actual drawn5818D0 path or retail raster state.',
  'An MKO function name or command presence does not establish its actual native/task entry binding.',
  'Runtime list indices34/37 are not serialized asset indices72/69. Unique source IDs B2/B1 associate the admitted selectors with the profile; full geometry byte comparison was not performed here.']
 result['remaining_binding']=[
  'Bind the actual entry/continuation invoking armory_wall_hider_startup, ONEBASED functionID30, and the later wall-hider visibility updates.',
  'Prove the actual object becomes render eligible and its selected5818D0 draw reaches the material bridge. These snapshots establish ineligibility only.',
  'Bind inherited pass state at eligible queue position56, including earlier callbacks and external mutations, before asserting retail depth/alpha/blend defaults.',
  'Do not admit queue key56 using constructor default42 or force the active bit to fit a component fixture.',
  'Stored RGBA/texture observations do not replace a source-bound actual31AAD0 pipeline context.']
 save('RESULT.json',result)
 publish=['RESULT.json','ORIGINAL_WORD_JOIN.json','BACKGROUND_DESCRIPTOR_OBSERVATIONS.json','inspect_background_descriptors.py','seal_background_descriptor_evidence.py']
 save('MANIFEST.json',dict(status='SEALED_BOUNDED_SOURCE_AND_SAVED_CONTEXT_EVIDENCE',publishable_authored=[pin(R/n)for n in publish],private_original_listing_inputs=[pin(p)for p in sorted(R.glob('*.json'))if p.name.startswith(('ins_','dec_','meta_','refs_'))]+[pin(p)for p in R.glob('*.private.objdump.txt')],no_original_payload_bytes_in_authored_receipt=True,source_states_rechecked=True))
 print(json.dumps(dict(result=pin(R/'RESULT.json'),manifest=pin(R/'MANIFEST.json'),counts=result['counts']),indent=2))
if __name__=='__main__':main()
