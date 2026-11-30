"""Source-level typed contract/vectors. No emulation or original-program run.

Reconstruct only source MPG payload identity and decode selected instruction
fields for inspection. Equations below operate on native semantic values.
"""
from pathlib import Path
import hashlib,json,math,struct
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
OLD=Path(r'D:\Codex\work\mkar-material-pass-proof\asset-pipeline')
PROFILE=Path(r'D:\Codex\work\mkar-material-light-20261130\profile-selection-02')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
def save(n,x):(R/n).write_text(json.dumps(x,indent=2)+'\n',newline='\n')
def f(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def main():
 joins=json.loads((R/'WORD_JOIN_RECEIPT.json').read_text());assert joins['listed_instruction_count']==8424
 b=(P/'research/inputs/SLUS_214.10').read_bytes();assert sha(b)==joins['elf']['sha256']
 def raw(a,n):
  s=next(s for s in joins['pt_load_segments'] if s['vaddr']<=a and a+n<=s['vaddr']+s['filesz'])
  o=s['file_offset']+a-s['vaddr'];return b[o:o+n],o
 start=0x5818D0;tag,_=raw(start,16);qwc=struct.unpack_from('<I',tag)[0]&65535;packet,_=raw(start,16+16*qwc)
 assert sha(packet)=='e586c8491fe21736917a89fc4b133abb038e5c047ba8bda0155de31df09d348d'
 stream=packet[8:];cur=0;image=bytearray(16384);pc_map={};uploads=[]
 while cur<len(stream):
  command=struct.unpack_from('<I',stream,cur)[0];cur+=4
  if command==0:continue
  assert command>>24==0x4A;count=(command>>16)&255;count=count or 256;pc=(command&65535)*8;size=count*8
  pay=stream[cur:cur+size];assert len(pay)==size;image[pc:pc+size]=pay
  for i in range(0,size,8):pc_map[pc+i]=start+8+cur+i
  uploads.append(dict(vu_start=f'{pc:04X}',end_exclusive=f'{pc+size:04X}',payload_sha256=sha(pay)));cur+=size
 assert sha(image)=='6d61ac69b3748058aa07c64d685da354e9abb4319c14cdf3e65c34268a4a8663'
 # Actual base5818D0, key92A..., never UV variant1810... . The shared
 # prolog alone cannot establish kernel PCs for another program variant.
 semantics={0x0008:'ADDw.z vf5,vf0,vf0 -> vf5.z=1',0x0020:'MULz.w vf2,vf0,vf4 -> matrix right.z to vf2.w',0x0028:'MULz.w vf3,vf0,vf2 -> matrix up.z to vf3.w',0x0030:'MULz.w vf4,vf0,vf6 -> matrix at.z to vf4.w',0x0040:'MULz.w vf5,vf0,vf3 -> matrix position.z to vf5.w',0x0048:'lower LQ.xyz vf13,1015(vi0) -> scale.z',0x0150:'MUL.xyz vf5,vf5,vf13 -> vf5.z=S',0x0168:'ADD.xyzw vf19,vf1,vf19 -> vf19.z=B+q981.z bias',0x0170:'lower MOVE.z vf4,vf0 -> zero matrix at contribution to numerator.z',0x0178:'lower MOVE.z vf2,vf0 -> zero matrix right contribution to numerator.z',0x0FD0:'MULAw.xyzw ACC,vf5,vf0 -> numerator.z=S',0x0FE8:'MADDAy.xyw ACC,vf3,vf26 -> z unchanged; w adds up.z*y',0x0FF0:'MADDAz.xyzw ACC,vf4,vf26 -> w adds at.z*z',0x0FF8:'MADDx.xyzw vf25,vf2,vf26 -> numerator.z=S and denominator.w=camera-space z',0x1018:'lower DIV Q,vf0.w,vf25.w -> reciprocal positive camera z',0x1070:'ADDA.xyz ACC,vf19,vf0 -> numerator additive B+bias',0x1078:'MADDq.xyz vf12,vf25,Q -> projected z=S/z+B+bias',0x0900:'FTOI4.xyz vf12,vf12 in alternate primitive path (quantization monotone; exact output equivalence unclaimed)',0x09B0:'FTOI4.xyz vf12,vf12 in alternate primitive path',0x0920:'lower SQ.xyz vf12,2(vi7) outputs position packet fields'}
 pairs=[]
 for pc,meaning in semantics.items():
  vm=pc_map[pc];d,o=raw(vm,8);assert d==image[pc:pc+8];lo,hi=struct.unpack('<II',d)
  pairs.append(dict(vu_pc=f'{pc:04X}',elf_vma=f'{vm:08X}',file_offset=o,original_pair_sha256=sha(d),upper_fields=dict(mask=(hi>>21)&15,ft=(hi>>16)&31,fs=(hi>>11)&31,fd=(hi>>6)&31,opcode6=hi&63,special_index=(((hi>>6)&31)*4+(hi&3)) if (hi&63)>=60 else None),source_meaning=meaning))
 assert struct.unpack_from('<I',image,0x1078+4)[0]&63==0x21 # MADDq
 assert (struct.unpack_from('<I',image,0x0150+4)[0]>>21)&15==14
 save('DEPTH_SOURCE_PAIR_JOINS.json',dict(schema='mkar.armory.depth.selected-original-pairs.v1',source_packet='005818D0',key='92A9722D25A99A40',packet_sha256=sha(packet),image_sha256=sha(image),uploads=uploads,selected_pairs=pairs,scope='Static instruction-word/dataflow proof only; no original VU execution or comparison',original_program_comparisons=0))
 def coefficients(n,far):
  low=65535.;high=0.;margin=f(f(high-low)*f(.0001));hi=f(high-margin);lo=f(low+margin)
  a=f(1./far);z=f(1./n);s=f(f(hi-lo)/f(a-z));shift=f(f(f(hi+lo)-f(s*f(a+z)))*.5)
  return s,shift
 depth=[]
 for n,far in [(.05,10.),(.1,100.),(1.,16.)]:
  s,shift=coefficients(n,far);assert s>0
  points=[n,math.sqrt(n*far),far];zs=[s/z+shift for z in points];native=[far/(far-n)-far*n/((far-n)*z) for z in points]
  assert zs[0]>zs[1]>zs[2] and native[0]<native[1]<native[2]
  for i,j in [(0,1),(1,0),(1,1),(2,1),(0,0)]:
   assert (zs[i]>=zs[j])==(native[i]<=native[j])
  depth.append(dict(near=n,far=far,source_scale=s,source_shift=shift,camera_z=points,source_depth_before_FTOI=zs,native_normalized_depth=native,tie_passes_inclusive=True,GS_GEQUAL_equals_native_LEQUAL_for_selected_pairs=True))
 classification=[]
 for flags in [0x2504,0x4504,0x2104,0x4104,0x0604]:
  fmt=((flags>>8)&0x9F)|((flags&0x6000)>>8);alpha=(fmt&15) in (1,5)
  classification.append(dict(source_format=f'{flags:04X}',raster_format_byte=f'{fmt:02X}',alpha_capable=alpha,scope='Producer equation vector; native decoder currently admits22504/PAL8 only'))
 raster=[]
 for texture_alpha in [False,True]:
  for ma in [0,1,128,254,255]:
   raster.append(dict(texture_alpha=texture_alpha,live_material_alpha=ma,blend='source_over' if texture_alpha or ma!=255 else 'opaque',alpha_test_ge_one=texture_alpha,depth_test=True,depth_write=True,depth_comparison='less_or_equal',write_alpha=False))
 save('SOURCE_RASTER_VECTORS.json',dict(schema='mkar.armory.source-raster.equation-vectors.v1',depth_order=depth,source_alpha_classification=classification,raster_factory=raster,zero_alpha_reduction=dict(source_compare='alpha>=1',source_fail='framebuffer_only',framebuffer_alpha_writable=False,blend='source_over',failed_alpha_byte=0,rgb_delta_exactly_zero=True,depth_write_on_failure=False,native_discard_observationally_equivalent=True,excluded=['alpha writes enabled','custom blend','destination alpha test','ATE disabled']),limits=['Constructed finite vectors derived from source equations; no original VU/GS run or native GPU measurement here.','Equal source-quantized depths from unequal native floating depths can differ; exact GS integer quantization/interpolation equivalence remains OPEN.']))
 source_profile=PROFILE/'ASSET_PROFILE.txt';assert source_profile.exists()
 contract=dict(schema='mkar.armory.source-raster.contract.v1',status='BOUNDED_SOURCE_SEMANTICS_TYPED_NATIVE_OPT_IN',word_joins=pin(R/'WORD_JOIN_RECEIPT.json'),depth_pairs=pin(R/'DEPTH_SOURCE_PAIR_JOINS.json'),vectors=pin(R/'SOURCE_RASTER_VECTORS.json'),controller=pin(__file__),frozen_checkpoint=pin(R.parent/'raster-source/WORD_JOIN_RECEIPT.json'),authentic_profile=pin(source_profile),authentic_profile_receipt=pin(PROFILE/'ASSET_PROFILE_RECEIPT.json'),matching=pin(R/'matching-small-01/RESULT.json'),native_sources=pin(R/'NATIVE_SOURCE_FREEZE.json'),build_log=pin(R/'native-build01.log'),producer_chains={
 'pass':'126940 enables depth test/write, selects blend5/6, calls21F840 FRAME alpha mask before1816E0/31CE60 deferred object dispatch.',
 'alpha_default':'1B81F0→100B28 creates depth GEQUAL.1B904C OR101B yields TEST5101B:ATE,alphaGEQUAL1,AFAIL framebuffer_only,depthGEQUAL.1AF0E0 comparison setter can later clearAFAIL; no universal KEEP assumption.',
 'texture':'3015E0→229180→229420(low16 header+0C)→1A87F0→standard slot4.1A6C30 installs69F2D8;1B9CF0 request11/1B7060 uses table5A4098{4,1B34C0};1B34C0 calls1B1790. Nonzero type4 format stores ((flags>>8)&9F)|((flags&6000)>>8) to raster+23. Accepted22504 yields25;31AAD0 lowNibble5 enablesATE andABE.',
 'live_material':'31AAD0 reads actual materialRGBA; ABE=(materialAlpha!=255)||textureAlpha. Native factory observes actual material every draw. Native source texture identity is pinned; replacement requires fresh source classification.',
 'bias':'213620 registers materialplugin atDAT64C604;2136D0 version>3 reads serialized float toplugin+C and nextfloat toplugin+10. Authenticated137 records sixthword0 ->scalar_10=+0.31B080 zero branch uploads q981.z=0. Nonzero bias refuses.',
 'depth':'1A4F00 perspective reciprocal endpoints yields S>0 from original device endpoints65535/0.1C10B0 copies camera+8C/+90 to6A4B78/+88.3337D0 uploads q1015.z/q1016.z;5818D0 source formula S/z+B+materialbias decreases with finite positive camera z. Native normalized perspective increases withz; inclusive source GEQUAL corresponds LEQUAL forzero/commonbias.',
 'descriptor':'13BD00 initializes byte9flags0,type42,blend+2C0 for actualB1/B2atomicflags.13BB60 attachesdescriptoratomicplugin+8.31D7B0 reads actual runtime descriptor overrides. Constructor proof does not prove later script mutations absent.',
 'clump_owner':'301840 calls13F440;301850 readsDAT64C5F4;301868addsclump;301870stores returned owner. Thus301700 BACKGROUND returnedowner is sameclumpplugin owner read31CE60; peer151DC0 original callarguments andMKO reloc proof establish actualmask1009, notatomicpluginzeros.'},
 typed_candidate=dict(depth_test=True,depth_write=True,depth_comparison='less_or_equal',write_alpha=False,blend='live material alpha!=255 OR source texture alpha ? source_over : opaque',alpha_test='source texture alpha ? greater_equal_one : disabled',source_texture_alpha='rgba for admitted22504',projection='native normalized perspective finite0<near<far; source device range is proof metadata only',material_bias='zero only',descriptor='explicit typed snapshot with all unsupported overrides inactive'),
 open_limits=['Actual owned descriptor snapshot after all later MKO/script mutations must be supplied by source owner; native opt-in does not autoadmit absent config.','Whole pass ordering and external mutations after inherited baseline remain explicit caller binding obligations.','Source texture supportedPAL4 producer vector is not a new PAL4 native decoder admission.','No original VU execution comparisons; no wholefunction/game equivalence, no ledger/native ownership credit.','Exact GS quantization/filtering/interpolation and unordered/equal-bin pixel cases remain OPEN.'],matching_summary=dict(builds=6,complete_function_comparisons=18,byte_exact=0,mismatch=18,refused=0,historical_helper_placement_refusals=12,historical_light_uploader_byte_exact='0/6',interior_normal_block='not a standalone function; matching not applicable'),retained_failed_hypotheses=['Static callback pair first asserted at5A4068; corrected5A4098 by originaltable and failed join assertion retained.','Initial viewport inspection opened UVkey1810... orientation. Actualbase5818D0 key92A... is used for selected originalpair joins; commonprolog alone is not kernel proof.','Temporary application passes can leave AFAILKEEP; source initialization hasFB_ONLY. No guessed universal default.'],live_owned_process_handles=[])
 contract['native_factory_vectors']=pin(R/'native-factory-vectors01/RESULT.json')
 contract['native_factory_vectors_summary']=dict(status='PASS',vectors=23,library_before_after_unchanged=True,original_program_comparisons=0)
 contract['native_implementation_scope']='Seven assigned files only; source raster explicit opt-in, existingTEST defaults retained. No nativecredit or gameplayowner admission. Other sharedtree changes belong to root.'
 save('SOURCE_RASTER_CONTRACT.json',contract)
 print(json.dumps(dict(contract=pin(R/'SOURCE_RASTER_CONTRACT.json'),vectors=pin(R/'SOURCE_RASTER_VECTORS.json'),depth_pairs=pin(R/'DEPTH_SOURCE_PAIR_JOINS.json')),indent=2))
if __name__=='__main__':main()
