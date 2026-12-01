"""Current unbuilt revision receipt; retain the separately measured revision."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p):return json.loads(Path(p).read_bytes())
def save(n,x):(R/n).write_text(json.dumps(x,indent=2)+'\n')
def main():
 old=R/'proposal-before-static-assert01/retail_armory_rocks_random.cpp';cpp=R/'proposal/runtime/src/native/retail_armory_rocks_random.cpp';header=R/'proposal/runtime/include/mka/retail_armory_rocks_random.hpp';test=R/'proposal/tests/test_retail_armory_rocks_random.cpp'
 oldtext=old.read_text();newtext=cpp.read_text()
 assertion='static_assert(sizeof(float) == sizeof(std::uint32_t) &&\n              std::numeric_limits<float>::is_iec559 &&\n              std::numeric_limits<float>::digits == 24 &&\n              std::numeric_limits<float>::max_exponent == 128 &&\n              std::numeric_limits<float>::min_exponent == -125);\n'
 assert newtext.count(assertion)==1
 assert newtext.replace('#include <limits>\n','',1).replace(assertion,'',1)==oldtext
 assert pin(old)['sha256']=='7b7db0c4d1c95e36227aff15c17e94c0acdbe621e26fb1e07c359ac165e00d5b'
 previous=load(R/'NUMERIC_PROPOSAL_RECEIPT.json');current=dict(previous)
 current.update(status='CURRENT_PRIVATE_PROPOSAL_UNBUILT_FLOAT_ASSERT_AND_PORTABLE_UNIT_ADDED',proposal=dict(header=pin(header),implementation=pin(cpp),portable_unit=pin(test),automatic_installation=False),previous_measured_receipt=pin(R/'NUMERIC_PROPOSAL_RECEIPT.json'),measured_implementation_archived=pin(old),current_change_from_measured='Only include<limits> and compile-time binary32 format assertion were added to implementation. All numeric/runtime statements are text-identical. The new portable test and current implementation revision were NOT built or run.',portable_expectations=pin(R/'PORTABLE_TEST_EXPECTATIONS.json'),canonical_SHA_helper=pin(F/'tests/native_test_sha256.hpp'),new_builds=0,new_runs=0)
 current['no_integer_undefined_behavior']=[
  'Resolution admits only fixed positive normal coefficients or signed zero. Zero amplitude/span and sample0 return before product normalization. All other paths have 1<=sample<=65535 and 2^23<=spanSignificand<2^24.',
  'P=uint64(spanSignificand)*sample is nonzero and <2^40. Thus countl_zero(P) is24..40, product_shift=40-countl_zero(P) is0..16, and the right shift is defined. Cast of P>>shift fits24 bits.',
  'The fixed comparison65535u<<8 equals0xFFFF00 and fits32 bits. ratio_shift is15 or16. uint64(productSignificand)<<ratio_shift is<2^40, so division/remainder by the nonzero constant65535 cannot overflow. Twice-remainder<2^17. Quotient rounding produces at most2^24 before one carry normalization.',
  'Product/division exponents use small signed integers, conservatively107..134 after division; conversion to unsigned and exponent<<23 are therefore defined, positive and within binary32 exponent range.',
  'The ratio and fixed amplitude are positive normal numbers. Unsigned bit-pattern order agrees with magnitude order. larger exponent>=smaller exponent, so unsigned separation does not wrap. The explicit separation<=16 check precedes the right shift.',
  'Each significand<<1 is<2^25. Magnitude ordering and alignment make their difference nonnegative without unsigned wrap. Difference0 returns before cancellation normalization. For nonzero difference<2^25, countl_zero(difference)-7 is0..24.',
  'The cancellation left shift moves the leading bit only tobit24. Its result remains<2^25, then shift>>1 fits24 bits. Since the larger magnitude is at least the fixed amplitude, its exponent>=122; subtracting at most24 gives a result exponent>=98, so unsigned exponent subtraction cannot wrap. Result exponent<=134; exponent<<23 and sign/mantissa OR fituint32.',
  'No floating arithmetic, generic ISA/FPU operations, pointer reinterpretation, signed-overflow dependence, allocation or mutable shared numeric state is present in the mapping. float ingress/egress uses bit_cast, guarded by the explicit IEC55932-bit format assertion.'
 ]
 current['portable_unit_scope']=dict(expected_data='All13SHA256LE32streams are sliced solely from pre-candidate frozen vector. Wrapper sample goldens index that same vector using the first seed1raw word from the independent historical integer-RNG fixture.',coverage='26streamdigests: all65536values for13pairs in nearest mode and again downward with high16=A5A5. Three explicit reference-vs-ordinary-nearest differences; signed-zero bits; actual shared sampling outputs/count1; named refusal/no-draw controls; thread ownership/no-draw.',external_link_requirement='Existing tests/native_test_sha256.hpp uses Windows BCrypt; the root-owned test target must link bcrypt.',test_argument_count=0,no_original_private_headers_or_state=True,physical_EE_equivalence='OPEN')
 save('NUMERIC_PROPOSAL_REVISION02.json',current)
 files=[header,cpp,test,R/'PORTABLE_TEST_EXPECTATIONS.json',R/'NUMERIC_PROPOSAL_REVISION02.json',R/'prepare_portable_test.py',Path(__file__)]
 save('DELIVERABLES_REVISION02.json',dict(status='THREE_PROPOSED_CANONICAL_FILES_READY_ROOT_REVIEW_UNBUILT',files=[pin(p)for p in files],historical_executed_proposal=pin(R/'DELIVERABLES.json'),canonical_edits=0,private_binaries_and_original_AOT_helpers_not_for_adoption=True))
 print(json.dumps(dict(header=pin(header),cpp=pin(cpp),test=pin(test),receipt=pin(R/'NUMERIC_PROPOSAL_REVISION02.json'),deliverables=pin(R/'DELIVERABLES_REVISION02.json')),indent=2))
if __name__=='__main__':main()
