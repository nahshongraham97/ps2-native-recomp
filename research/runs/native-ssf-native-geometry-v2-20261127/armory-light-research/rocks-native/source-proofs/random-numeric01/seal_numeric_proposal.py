"""Seal the measured, source-domain-specific proposal; no further execution."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parent
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p):return json.loads(Path(p).read_bytes())
def save(n,x):(R/n).write_text(json.dumps(x,indent=2)+'\n')
def main():
 ref=load(R/'REFERENCE_HOST_RESULT.json');candidate=load(R/'candidate-run01/RESULT.json');freeze=load(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json')
 assert candidate['status']=='PASS_CLOSED_ADAPTER_POLICY'and'TOTAL 851968 MISMATCHES 0'in candidate['result_stdout']
 assert pin(freeze['vector']['path'])==freeze['vector']
 header=R/'proposal/runtime/include/mka/retail_armory_rocks_random.hpp';cpp=R/'proposal/runtime/src/native/retail_armory_rocks_random.cpp';text=cpp.read_text()
 assert not any(s in text for s in ('ps2/','fp::','Reg128','g_ram','unit_005B','FCR31','__asm'))
 derived=[]
 for mode,a,s in re.findall(r'\{(offset|nonnegative), 0x([0-9A-F]+)u, 0x([0-9A-F]+)u\}',text):
  amplitude=int(a,16);span=int(s,16);mantissa=(amplitude&0x7fffff)|0x800000;exponent=amplitude>>23
  if mode=='offset':
   p=mantissa*0x800000-((mantissa>>1)&1);assert not(p>>47)
   expected=((exponent+1)<<23)|((p>>23)&0x7fffff)
  else:expected=amplitude
  assert expected==span
  derived.append(dict(adapter=mode,amplitude_bits=a,span_bits=s,initial_range_adjustment=int(mode=='offset'and((mantissa>>1)&1)!=0)))
 assert len(derived)==13
 proof=dict(schema='mkar.armory.rocks.random.numeric-proposal.v1',status='PRIVATE_COMPILED_COMPONENT_EXHAUSTIVELY_MATCHES_PINNED_AOT_POLICY',
 proposal=dict(header=pin(header),implementation=pin(cpp),automatic_installation=False),reference=pin(R/'REFERENCE_HOST_RESULT.json'),frozen_before_candidate=pin(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),candidate=pin(R/'candidate-run01/RESULT.json'),input_source=ref['input_source_contract'],
 measured=dict(reference_host_samples=851968,ordinary_host_differences=236148,candidate_independent_comparisons=851968,candidate_differences=0,adapter_amplitude_pairs=13,low16_samples_per_pair=65536,zero_signed_reference_controls=16,shared_random_zero_sampling_controls=4,named_parameter_refusals=9,host_rounding_controls=52,wrong_thread_control=True),
 range_derivation=dict(table=derived,source='185B70 initial f0=2 and f21=amplitude, MULf0,f0,f21. The retained AOT calls its pinned multiply policy with amplitude as the second operand. 185BE0 starts from the absolute amplitude.',retained_policy='Pinned fpu.hpp mul_value subtracts ((second_significand>>1)&1) from the exact significand product before truncation. For the initial positive constant2 this makes span mantissa M_a-bit1(M_a), exponent E_a+1. Only actual .6 has that bit set; range becomes3F999999. This is a retained software policy, not hardware proof from its comment.'),
 closed_algorithm=[
 'Resolve only the13 authenticated adapter/amplitude pairs, plus both signed-zero amplitudes. Refuse unknown policy, adapter, nonnormal/nonfinite value, negative nonzero amplitude and other finite amplitudes before sampling.',
 'The exact low16 integer conversion has normalized significand u<<(23-floor(log2(u))). For1<=u<=65535 it has at least8 trailing zero bits. Therefore the retained second-operand product adjustment is zero in every sample multiply.',
 'Form exact integer P=spanSignificand*u in uint64. Its highest-bit index is23..39. Keep its leading24 bits, which performs the source sample-product truncation without an emulated floating operator.',
 'The sole divisor is65535. Normalize the product-significand rational with shift16, or15 for the top small interval. Divide a <=40-bit integer by65535 and round using twice the remainder. Because65535 is odd, this rational cannot land on a half-integer tie.',
 'For the offset adapter only, compare this positive ratio with its fixed positive amplitude. Align the smaller24-bit significand with one guard bit, subtract integer magnitudes, normalize and attach the result sign. This is the proved fixed-amplitude offset projection, not an exported generic ADD/SUB operation.',
 'Zero sample returns -amplitude for offset or+0 for nonnegative. Either signed-zero amplitude maps to+0, matching the test-only retained AOT controls. The sampling wrapper still consumes exactly one Session-owned NativeRetailRandom.next call for zero amplitudes.'
 ],
 mechanical_bounds=[
 'For nonzero u, (2^23)*u<=P<(2^24)*(2^16)=2^40. P is nonzero, so countl_zero and right shifts are defined; product_shift is0..16.',
 'The retained product significand is in[2^23,2^24). The normalized division numerator is below2^40; remainder<65535 and twice-remainder<2^17. The quotient requires at most one normalization carry.',
 'All span exponents are123..132. Before fixed division the product exponent is123..148; after division the conservative bound107..134 is normal and far from overflow.',
 'For nonzero u the ratio lies between approximately amplitude*2^-15 and2*amplitude. Its separation from the fixed amplitude is at most16 exponent steps; the code has a named defensive refusal if this closed bound is violated.',
 'The nonzero guarded magnitude difference is an integer below2^25. Its cancellation shift is0..24, and normalization moves its leading bit only tobit24, so the left shift remains within25 bits. The larger operand has exponent at least122; the final exponent is therefore at least98 and at most134. There are no subnormal, exceptional or overflow paths in the admitted table domain.'
 ],
 native_API=dict(policy='RetailArmoryRocksRandomPolicy::pinned_aot_finite, explicit argument; no default installation.',pure_mapping='map_retail_armory_rocks_random_word(adapter,floatAmplitude,uint32Word,policy,failure)->optional<float>',shared_sampling='sample_retail_armory_rocks_random(NativeRetailRandom&,adapter,floatAmplitude,policy,failure)->optional<float>',failures='Named unbound policy, invalid adapter/value, negative amplitude, unadmitted amplitude, Random service failure and defensive numeric bound failure.',production_dependencies='Only ordinary C++ standard integer/bit/optional facilities and the existing typed NativeRetailRandom service. No Cpu, source address map, instruction decoder, device, generic FPU implementation or runtime code generation.'),
 reference_provenance_limits=[
 'All851968 expected values were generated and hash-frozen before candidate authoring by the unchanged two retained AOT bodies and pinned protected CPU/FPU headers. The only callee replacement supplies one chosen raw random word under the separately proved26D4A0 return contract.',
 'The private test-only original CPU/stack ABI and numerical policy remain in the reference driver only. They are not candidate dependencies.',
 'The reference source policy is not a physical console measurement. No original ELF/PE/game or machine runtime was launched. Agreement with these outputs does not resolve the separate physical EE equivalence gate.',
 'The field source_program_execution=false in the first candidate controller receipt means no original ELF execution. It does not deny the16 test-only retained-AOT zero evaluations in that driver; all expected exhaustive outputs came from the earlier source-only reference experiment.'
 ],
 retained_failure=dict(receipt=pin(R/'loader-failure01/RECEIPT.json'),meaning='The first reference binary launch failed before main due to absent compiler runtime DLL directory. The same binary then ran with compiler/bin prepended in that child environment. No numerical expectation was changed.'),
 open_bindings=[
 'Unknown live timer amplitudes remain a named source binding gap. Initial source timer low0/high10 uses the admitted nonnegative10 pair; any later owner change to a different difference is not silently accepted.',
 'Caller arithmetic surrounding the adapters, emission/update cadence, current time step, FX ownership, transforms and source seed chronology require their connected source/native contracts.',
 'General negative, subnormal, exceptional, saturating or unlisted-amplitude mappings are not implemented by this proposal.',
 'Whole-function admission, physical EE equivalence, full ARMORY_ROCKS integration and native gameplay acceptance remain OPEN. No native or ownership credit is added.'
 ],source_compilation_jobs=2,reference_loader_retry_same_binary=True,candidate_compilation_jobs=1,maximum_process_affinity='0xF0 (four logical CPUs)',all_working_output='D:',canonical_edits=0,game_runs=0,original_executable_runs=0,native_credit_added=0,live_process_handles=[])
 save('NUMERIC_PROPOSAL_RECEIPT.json',proof)
 authored=[R/'REFERENCE_HOST_RESULT.json',R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json',R/'NUMERIC_PROPOSAL_RECEIPT.json',R/'candidate-run01/RESULT.json',R/'run_reference_host_probe.py',R/'run_closed_candidate.py',Path(__file__),header,cpp,R/'compile.stdout.log',R/'compile.stderr.log',R/'run02.stdout.log',R/'run02.stderr.log',R/'candidate-run01/compile.stdout.log',R/'candidate-run01/compile.stderr.log',R/'candidate-run01/run.stdout.log',R/'candidate-run01/run.stderr.log',R/'loader-failure01/RECEIPT.json']
 save('DELIVERABLES.json',dict(status='D_ONLY_READY_FOR_ROOT_REVIEW_NO_CANONICAL_ADOPTION',authored=[pin(p)for p in authored],private_only=['probe.private.cpp','adapter_bodies.private.cpp.txt','probe.exe','reference-outputs.private.bin','candidate-run01/reference_support.private.inc','candidate-run01/candidate_driver.private.cpp','candidate-run01/candidate.exe'],protected_inputs_unchanged=True))
 print(json.dumps(dict(receipt=pin(R/'NUMERIC_PROPOSAL_RECEIPT.json'),header=pin(header),implementation=pin(cpp),deliverables=pin(R/'DELIVERABLES.json')),indent=2))
if __name__=='__main__':main()
