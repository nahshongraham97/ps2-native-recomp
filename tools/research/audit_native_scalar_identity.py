"""Replay bounded direct-GP/ELF birth evidence; does not infer source-wide roles.

No original bytes, instruction words, function bodies or payload are emitted.
The selected static instruction-candidate interval matches the retained original
audit. Executable PT_LOAD flags alone also include data and cannot prove code.
"""
import argparse,bisect,csv,hashlib,json,struct
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':str(p),'sha256':sha(p)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--parent',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 f=a.parent/'external/forks/ps2-native-recomp';elf=a.parent/'research/inputs/SLUS_214.10';b=elf.read_bytes()
 assert sha(elf)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
 assert b[:6]==b'\x7fELF\x01\x01'
 header=f/'runtime/include/mka/retail_scalar_values.hpp'
 import re
 addresses=sorted({int(x,16)for x in re.findall(r'word_([0-9a-f]{6})',header.read_text())}|{0x64e860})
 assert len(addresses)==72 and 0x64e860 not in {int(x,16)for x in re.findall(r'word_([0-9a-f]{6})',header.read_text())}
 ph=struct.unpack_from('<I',b,28)[0];size,count=struct.unpack_from('<HH',b,42)
 segments=[]
 for i in range(count):
  t,off,v,physical,fs,ms,flags,align=struct.unpack_from('<8I',b,ph+i*size)
  if t==1:segments.append(dict(file_offset=off,vaddr=v,file_size=fs,memory_size=ms,flags=flags))
 entries=sorted({int(r['address'],16)for r in csv.DictReader((f/'research/ledger/functions.csv').open())if r['module']=='SLUS_214.10'})
 widths={0x20:1,0x24:1,0x28:1,0x21:2,0x25:2,0x29:2,0x23:4,0x27:4,0x2b:4,0x31:4,0x39:4,0x37:8,0x3f:8,0x1e:16,0x1f:16}
 names={0x20:'LB',0x24:'LBU',0x28:'SB',0x21:'LH',0x25:'LHU',0x29:'SH',0x23:'LW',0x27:'LWU',0x2b:'SW',0x31:'LWC1',0x39:'SWC1',0x37:'LD',0x3f:'SD',0x1e:'LQ',0x1f:'SQ'}
 gp=0x6540f0;lo,hi=0x100000,0x54de80
 refs={n:[]for n in addresses};overlaps=[]
 for seg in segments:
  if not seg['flags']&1:continue
  for delta in range(0,seg['file_size']-3,4):
   pc=seg['vaddr']+delta
   if not lo<=pc<hi:continue
   w=struct.unpack_from('<I',b,seg['file_offset']+delta)[0];op=w>>26
   if (w>>21)&31!=28 or op not in widths:continue
   imm=w&65535;imm=imm-65536 if imm&32768 else imm;addr=(gp+imm)&0xffffffff
   nearest=bisect.bisect_right(entries,pc)-1
   row=dict(pc=f'{pc:08x}',nearest_catalogue_function_orientation_only=f'{entries[nearest]:08x}'if nearest>=0 else None,opcode=names[op],width=widths[op],register=(w>>16)&31,instruction_sha256=hashlib.sha256(struct.pack('<I',w)).hexdigest())
   if addr in refs:refs[addr].append(row)
   for n in addresses:
    if n<addr+widths[op]and addr<n+4 and(addr!=n or widths[op]!=4):overlaps.append(dict(field=f'{n:08x}',access_address=f'{addr:08x}',**row))
 fields=[]
 for n in addresses:
  owning=[s for s in segments if s['vaddr']<=n and n+4<=s['vaddr']+s['memory_size']]
  assert len(owning)==1
  seg=owning[0];zero=n>=seg['vaddr']+seg['file_size'];assert zero
  assert refs[n] and all(x['width']==4 and x['opcode']in {'LW','LWU','SW'}for x in refs[n])
  fields.append(dict(address=f'{n:08x}',width_bytes=4,segment=seg,birth='PT_LOAD zero-fill (entire word beyond p_filesz and inside p_memsz)',direct_gp_sites=refs[n],direct_word_eligibility=True,existing_owner_alias='NativeRetailAuxiliaryTexture.gate_word_'if n==0x64e860 else None,source_wide_semantic_identity_proved=False,unclosed=['absolute/indirect accesses and cross-call aliases','loaded-word role beyond bounded direct-GP instruction candidates','full reaching-definition/control-flow provenance']))
 assert not overlaps
 source_files=['runtime/include/mka/retail_scalar_values.hpp','runtime/src/native/retail_game_session.cpp','runtime/include/mka/retail_auxiliary_texture.hpp','runtime/src/native/retail_auxiliary_texture.cpp','runtime/src/native/retail_renderer_core.cpp','runtime/src/native/retail_renderer_texture_context.cpp','runtime/src/native/retail_specular_resources.cpp','runtime/src/native/retail_renderer_rasters.cpp','runtime/src/native/retail_renderer_textures.cpp']
 result=dict(schema='mkar.scalar-identity.bounded-audit.v1',status='BOUNDED_DIRECT_WORD_ELIGIBILITY_NOT_SOURCE_WIDE_IDENTITY',elf=pin(elf),script=pin(__file__),gp=f'{gp:08x}',instruction_candidate_interval=[f'{lo:08x}',f'{hi:08x}'],interval_limitation='Static bounded candidates, not proof every word is executed code. Whole executable PT_LOAD includes data; out-of-interval byte patterns excluded.',fields=fields,field_count=72,independent_native_fields=71,confirmed_existing_owner_aliases=['0064e860'],additional_confirmed_aliases=[],nonexact_width_or_overlaps=overlaps,source_files=[pin(f/x)for x in source_files],publication_provenance={'commit':'30c23bf5','published_strict_proof_scope':'compiled transformation/ABI and executable checks; not per-field source-wide role/alias proof','retained_earlier_candidate_audit':'D-only audit_clean_scalars.py; bounded window heuristics, runtime source address regex missed source64E860 annotation','missing_original_public_provenance':'No per-field identity/alias proof or source-site audit controller in the published proof06 alone. This authored replayable projection supplies exact selected direct sites and birth metadata; unclosed roles remain named.'},destructor_review={'host_borrow':'0408 path retains texture/dictionary close guards; final Raster destruction still refuses actual residency/subview/release-callout conflicts. in_destructor_ permits expired Session cleanup only; not arbitrary borrow bypass.','main_transfer':'checked close retains row until true; NativeMainReentry remains rethrown. Explicit live-Session close can resume. Core destructor terminates on transfer/refusal; no resumed Main continuation from destructor.','concrete_limit':'FF admit first requires core_.lock(); during actual final Core destruction weak lock cannot acquire a new strong Core, so later in_destructor_ FF branch cannot provide a general destructor-only cleanup guarantee. Explicit checked close remains required while Core/Session live. No executed destructor-only FF case claimed.','scope':'Read-only literal source review. No new lifetime execution or whole-shutdown success claimed.'},credit=0)
 a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(path=str(a.out),sha256=sha(a.out),fields=len(fields),sites=sum(len(x)for x in refs.values()),confirmed_aliases=['0064e860'],nonexact_width_or_overlap_count=len(overlaps))))
if __name__=='__main__':main()
