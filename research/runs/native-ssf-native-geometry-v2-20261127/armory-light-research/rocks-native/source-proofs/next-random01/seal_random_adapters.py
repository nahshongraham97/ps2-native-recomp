"""Bounded eight-body original-word proof. No compiler or source execution."""
from pathlib import Path
from fractions import Fraction
import hashlib,json,struct
R=Path(__file__).resolve().parent;B=R.parent.parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
OLD=P/'research/runs/native-retail-startup-20261120/connected-retail-entry-01/native-retail-random-12'
S=R.parent/'invocation/rocks-boundary';C=R.parent/'invocation/callback31'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(n,x):(R/n).write_text(json.dumps(x,indent=2)+'\n')
def main():
 e=P/'research/inputs/SLUS_214.10';eb=e.read_bytes();assert sha(eb)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
 assert load(R/'PROGRAM_INFO.json')['sha256']==sha(eb)
 h=struct.unpack_from('<16sHHIIIIIHHHHHH',eb);segments=[]
 for i in range(h[10]):
  s=struct.unpack_from('<8I',eb,h[5]+i*h[9])
  if s[0]==1:segments.append(dict(file_offset=s[1],vaddr=s[2],filesz=s[4],memsz=s[5]))
 def raw(a,n):
  s=next(s for s in segments if s['vaddr']<=a and a+n<=s['vaddr']+s['filesz']);o=s['file_offset']+a-s['vaddr'];return eb[o:o+n],o
 bodies=[(S,'00185b70'),(S,'00185be0'),(R,'0026d4a0'),(R,'00185c30'),(C,'00292090'),(S,'002923e0'),(S,'00292620'),(S,'002927d0')]
 rows=[];calls=[];index={}
 for d,a in bodies:
  ip=d/('ins_'+a+'.json');mp=d/('meta_'+a+'.json');v=load(ip);m=load(mp);assert not v.get('has_more',True);seen=set();seq=bytearray();lines=[]
  for w in v['items']:
   pc=int(w['address'],16);b=bytes.fromhex(w['bytes']);assert raw(pc,4)[0]==b and pc not in seen;seen.add(pc);seq+=b;index[pc]=w
   lines.append(f"{pc:08X} {w['bytes']} {w['instruction']}")
   n=int.from_bytes(b,'little')
   if n>>26==3:calls.append(dict(function=a,pc=f'{pc:08X}',target=f'{((pc+4)&0xF0000000)|((n&0x3FFFFFF)<<2):08X}'))
  start=int(m['body_start'],16);end=int(m['body_end'],16)+1;span,off=raw(start,end-start);missing=sorted(set(range(start,end,4))-seen)
  assert all(raw(pc,4)[0]==bytes(4)for pc in missing)
  lines += [f'{pc:08X} 00000000 [original zero omitted by listing]'for pc in missing];lines.sort();(R/(a+'.joined.private.txt')).write_text('\n'.join(lines)+'\n')
  rows.append(dict(entry=a,listing=pin(ip),metadata=pin(mp),start=f'{start:08X}',end_exclusive=f'{end:08X}',span_bytes=end-start,file_offset=off,span_sha256=sha(span),listed_words=len(seen),listed_sequence_sha256=sha(seq),omitted_zero_pcs=[f'{pc:08X}'for pc in missing],all_original_words_accounted=True))
 assert len(rows)==8 and struct.unpack('<f',struct.pack('<I',0x477FFF00))[0]==65535
 old=load(OLD/'INDEPENDENT_NATIVE_REVIEW.json');current=[]
 for p,digest in old['source_sha256'].items():
  assert pin(p)['sha256']==digest;current.append(pin(p))
 save('WORD_JOINS.json',dict(status='EIGHT_BODIES_ORIGINAL_WORD_JOINED',elf=pin(e),program_info=pin(R/'PROGRAM_INFO.json'),segments=segments,body_count=8,listed_words=sum(x['listed_words']for x in rows),bodies=rows,direct_calls=calls,controller=pin(__file__),source_execution_comparisons=0))
 # Expected real-number equations, deliberately not a new floating implementation.
 vectors=[]
 for abits,av in [('00000000',Fraction(0)),('3F800000',Fraction(1)),('BF800000',Fraction(-1)),('40000000',Fraction(2))]:
  for word in [0,1,32767,32768,65534,65535,0xFFFF0000,0xFFFFFFFF]:
   u=word&65535;positive=abs(av)*u/Fraction(65535);signed=abs(2*av)*u/Fraction(65535)-av
   vectors.append(dict(amplitude_bits=abits,raw_word=f'{word:08X}',u16=u,draws_consumed=1,positive_unrounded=str(positive),offset_unrounded=str(signed)))
 save('UNROUNDED_EXPECTATIONS.json',dict(status='EXACT_RATIONAL_EQUATION_EXPECTATIONS_ONLY',vectors=vectors,warning='Not binary32 endpoint or original execution results. Every MUL/DIV/SUB boundary in the source graph still applies.',source_execution_comparisons=0))
 sites=[]
 manual={0x292148:('3F19999A','emission X displacement'),0x292164:('3F19999A','emission Z displacement before constant addition'),0x2921CC:('41200000','spin X'),0x2921DC:('41200000','spin Y'),0x2921EC:('41200000','spin Z'),0x2921FC:('40840000','scale before addition1.875'),0x292254:('LIVE:SUB(data+34,data+30)','next timer before additiondata+30'),0x2924E8:('3E4CCCCD','impact owner field+34 addition'),0x29269C:('3F000000','fragment X displacement'),0x2926DC:('3D4CCCCD','fragment component+8'),0x2926F0:('3DCCCCCD','fragment component+C before addition0.1'),0x29270C:('3DCCCCCD','fragment component+10 before addition0.15'),0x29273C:('41A00000','fragment spin X'),0x29274C:('41A00000','fragment spin Y'),0x29275C:('41A00000','fragment spin Z'),0x29276C:('40400000','fragment scale before addition1'),0x2929A8:('41700000','bounce spin X'),0x2929C0:('41700000','bounce spin Y'),0x2929D0:('41700000','bounce spin Z'),0x2929EC:('3ECCCCCD','bounce horizontal component before count multiplication/div3'),0x292A1C:('3E4CCCCD','bounce other component before count multiplication/div3')}
 for c in calls:
  if c['target']not in('00185B70','00185BE0')or c['function']in('00185b70','00185be0'):continue
  pc=int(c['pc'],16);bits,label=manual[pc];sites.append(dict(**c,amplitude=bits,use=label,delay_slot=index[pc+4]['instruction'],call_word_sha256=sha(raw(pc,4)[0])))
 assert len(sites)==21
 result=dict(schema='mkar.armory.random-float-adapters.source.v1',status='SOURCE_MAPPING_PROVEN_BINARY32_ADAPTER_BINDING_OPEN',word_joins=pin(R/'WORD_JOINS.json'),existing_rocks_boundary=pin(S/'ROCKS_BOUNDARY_CONTRACT.json'),
 source_ABI=dict(adapters='185B70 and185BE0 take amplitude in f12 and return scalar float in f0. Each calls26D4A0 once; next returns the random word in v0. Save/restore f20/f21 and return delay slots are included in original bodies.',low_bits='ANDI v1,v0,FFFF zero-extends the low16 bits to0..65535 before MTC1/CVT.S.W. This signed conversion is exact throughout that range because all integers fit binary32 exactly.',denominator_bits='477FFF00',denominator_value=65535,amplitude_sign='185B70 subtracts ORIGINAL signed f12, not ABS(f12). Negative amplitudes are not symmetric around zero.'),
 graphs=dict(adapter185B70=[dict(pc='185B88',operation='twice=MUL(binary32bits40000000,originalAmplitude)'),dict(pc='185B90/94',operation='One next draw; delay-slot range=ABS(twice).'),dict(pc='185B98..BA8',operation='u=CVT.S.W(nextWord & FFFF)'),dict(pc='185BB0',operation='product=MUL(range,u)'),dict(pc='185BBC',operation='quotient=DIV(product,binary32bits477FFF00)'),dict(pc='185BC0',operation='result=SUB(quotient,originalAmplitude)')],adapter185BE0=[dict(pc='185BEC/BF0',operation='One next draw; delay-slot range=ABS(originalAmplitude).'),dict(pc='185BF4..5C04',operation='u=CVT.S.W(nextWord & FFFF)'),dict(pc='185C0C',operation='product=MUL(range,u)'),dict(pc='185C18',operation='result=DIV(product,binary32bits477FFF00)')]),
 draws=dict(per_adapter_call=1,zero_amplitude_still_consumes=True,no_rejection_sampling=True,no_local_seed=True,high16_discarded=True,shared_native_service='Use the Session-owned NativeRetailRandom.next once in original call order. Do not create a private generator, reseed, substitute low16_range, use uniform_real_distribution, divide by65536, or clamp/retry.'),
 nominal_ranges=dict(adapter185BE0='Real-number graph: [0,abs(a)] over u16=0..65535.',adapter185B70_nonnegative_a='Real-number graph: [-a,a].',adapter185B70_negative_a='For a=-A<0: [A,3A], not[-A,A].',endpoints='Input samples include u16=0 and65535; source has no upper-end exclusion or output clamp. Do not claim exact rounded endpoint bits for arbitrary amplitude from this real-number range.',timer='The caller computes low+ABS(high-low)*u/65535. It does not sort or swap low/high when high<low.'),
 numeric_contract=dict(exact='The raw RNG word, ANDI result, signed integer-to-float conversion and constant65535 are proved exactly.',ordered='Keep MUL, DIV and final SUB as distinct source operations. Multiplying by reciprocal, normalizing u first, reassociation, host FMA and abs(a) subtraction are not proved equivalent.',finite_domain='For an initial bounded numeric provider, zero or normal amplitudes with 2^-100<=abs(a)<=2^100 avoid nonzero intermediate under/overflow in these graphs; callers have small positive literal amplitudes except the live timer difference. This is an analysis domain, not an implementation admission.',unbound='Exact EE MUL/DIV/SUB rounding, sign-zero behavior and exceptional/subnormal/clamped paths are not established by the existing integer RNG component. They require an explicit typed numeric policy and independent adapter comparisons before native source-equivalence claims.'),
 caller_sites=sites,
 conditional_direct_draw_counts=[dict(function='292090',condition='New emission allowed: data+44==0, timer<=0, selected pool has space.',count=7,note='2displacements,3spins,1scale,1timer; suppressed/full/not-due skips these7 but existing objects still update.'),dict(function='292620',condition='For each fragment actually admitted before capacity check returns.',count=8,note='Zero requested count or no room consumes no direct adapter draws; no forced fixed8*n beyond actual admissions.'),dict(function='2927D0',condition='Floor-hit branch and decremented bounce counter remains>=1.',count=5,note='3spins plus2velocity components; exhausted/no-hit branch has0direct adapter calls.'),dict(function='2923E0',condition='Below removal height and caller arg a2!=0.',count=1,note='Then invokes292620(request7), contributing8 per admitted fragment; extra FX callees are not proved RNG-free. a2==0 skips impact random/fragment creation.')],
 composition_with_native=dict(service_source=[pin(F/'runtime/include/mka/retail_random.hpp'),pin(F/'runtime/src/native/retail_random.cpp')],historical_reference=pin(OLD/'INDEPENDENT_NATIVE_REVIEW.json'),current_source_and_fixture_pins_rechecked=current,historical_scope='Existing20252 original-AOT CPP/native integer RNG operations, including16202NEXT,4025RANGE16,25SEED. No new run and no floating-adapter comparison is implied.',failure='Native next is thread-affine and returns an optional word. Wrong-thread refusal does not advance its state. Production composition needs a validated total numeric mapping for admitted inputs; no random fallback or silent resampling on failure.'),
 matching_review=dict(existing_private_evidence=[pin(B/'light-matching01/MATCHING_SUMMARY.json'),pin(Path(r'D:\Codex\work\mkar-material-light-20261130\matching\matrix-01\RESULT.json'))],finding='Existing bounded CodeWarrior light-helper matrices were inspected before new source work; their results do not apply to these two adapters. No adapter byte-match evidence or new compiler run is claimed.'),
 expectations=pin(R/'UNROUNDED_EXPECTATIONS.json'),retained_failed_hypotheses=['Symmetric-adapter naming is conditional on nonnegative amplitude; negative-a graph is offset positive.','Native low16_range uses integer product >>16 and truncated limit; it is not this float divisor65535 graph.','Rounded endpoints cannot be inferred by rewriting the graph as abs(a)*(u/65535) or by clamping.'],limits=['Eight original bodies only; no expansion into generic FX RNG call closure.','Direct caller counts do not prove the full callback has no other RNG consumption in unexamined callees.','Actual Session seed chronology, shared callers, source timebase/task cadence, FX geometry and complete ARMORY_ROCKS integration remain separately bound.','No compiler/build/game/oracle execution, no runtime implementation, no native credit.'],original_runs=0,builds=0,source_execution_comparisons=0,native_adapter_comparisons=0,canonical_edits=0,native_credit=0,live_process_handles=[])
 save('RANDOM_ADAPTER_SOURCE_CONTRACT.json',result)
 files=['PROGRAM_INFO.json','WORD_JOINS.json','UNROUNDED_EXPECTATIONS.json','RANDOM_ADAPTER_SOURCE_CONTRACT.json','seal_random_adapters.py']
 save('MANIFEST.json',dict(status='SEALED_BOUNDED_RANDOM_ADAPTER_SOURCE_RESEARCH',authored=[pin(R/n)for n in files],private_inputs='Joined instruction listings remain D-only private inspection. No executable, matching C draft, compiler binary or original payload output is included.'))
 print(json.dumps(dict(contract=pin(R/'RANDOM_ADAPTER_SOURCE_CONTRACT.json'),manifest=pin(R/'MANIFEST.json'),bodies=8,listed_words=sum(x['listed_words']for x in rows)),indent=2))
if __name__=='__main__':main()
