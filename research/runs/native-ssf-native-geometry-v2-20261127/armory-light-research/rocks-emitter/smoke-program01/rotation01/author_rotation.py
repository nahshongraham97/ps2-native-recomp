"""Specialized whole smoke sprite rotation program after frozen full reference."""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parent;E=R.parent.parent
sys.path.insert(0,str(E/'smoke-program01'));from author_smoke_program import plus,product
P=R/'proposal';H=P/'runtime/include/mka/retail_armory_smoke_rotation.hpp';C=P/'runtime/src/native/retail_armory_smoke_rotation.cpp'
def main():
 assert json.loads((R/'ROTATION_REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text())['status']=='FROZEN_FULL_UNCHANGED_SMOKE_ROTATION_REFERENCE_BEFORE_CANDIDATE'
 H.parent.mkdir(parents=True,exist_ok=True);C.parent.mkdir(parents=True,exist_ok=True)
 H.write_text('''#pragma once
#include "mka/retail_armory_smoke_program.hpp"
namespace mka::retail {
struct RetailArmorySmokeRotation {float sine,cosine;};
// Fixed smoke angle domain0..source40C90FD9, normal-or-zero. Direct source
// 26DD20 phase fold and polynomial under the retained scalar/ACC convention.
// No host trigonometry, degree conversion, cache sentinel or identity fallback.
std::optional<RetailArmorySmokeRotation> evaluate_retail_armory_smoke_rotation(
 float angle,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
}
''')
 c='''#include "mka/retail_armory_smoke_rotation.hpp"
#include <bit>
#include <limits>
namespace mka::retail {
static_assert(sizeof(float)==4&&std::numeric_limits<float>::is_iec559&&std::numeric_limits<float>::digits==24);
namespace {
float value(std::uint32_t x) noexcept{return std::bit_cast<float>(x);}
std::uint32_t word(float x) noexcept{return std::bit_cast<std::uint32_t>(x);}
std::nullopt_t refuse(RetailArmorySmokeProgramFailure& f,RetailArmorySmokeProgramError kind,const char* operation) noexcept{f.kind=kind;f.operation=operation;return std::nullopt;}
}
std::optional<RetailArmorySmokeRotation> evaluate_retail_armory_smoke_rotation(
 float angle,RetailArmorySmokeNumericPolicy policy,RetailArmorySmokeProgramFailure& failure) noexcept {
 failure={};if(policy!=RetailArmorySmokeNumericPolicy::retained_aot_finite)return refuse(failure,RetailArmorySmokeProgramError::unbound_policy,"smoke rotation numeric policy");
 const auto bits=word(angle),magnitude=bits&0x7fffffffu,exponent=(bits>>23)&255u;
 if(exponent==255u||(!exponent&&magnitude))return refuse(failure,RetailArmorySmokeProgramError::invalid_value,"smoke rotation finite normal-or-zero");
 if((bits>>31)&&magnitude)return refuse(failure,RetailArmorySmokeProgramError::unadmitted_domain,"smoke rotation negative source angle");
 if(magnitude>0x40C90FD9u)return refuse(failure,RetailArmorySmokeProgramError::unadmitted_domain,"smoke rotation fixed source range");
 // End-to-end source degree-free phase production. The exact24x24 product
 // retains the ordered second-operand correction, then stored truncation and
 // bounded positive CVTtruncate. Every phase is0..FFFFF for this input range.
 std::uint32_t phase=0;
 if(magnitude){
  const auto significand=(magnitude&0x7fffffu)|0x800000u;
  std::uint64_t scaled=std::uint64_t(0xA2F983u)*significand-((significand>>1)&1u);
  int e=144+int(exponent)-127;
  if(scaled>>47){scaled>>=24;++e;}else scaled>>=23;
  if(e>=127){if(e>146)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"smoke rotation phase exponent");phase=std::uint32_t(scaled)>>(150-e);}
 }
 if(phase>0xfffffu)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"smoke rotation phase bound");
 auto folded=phase&0x3ffffu;if(phase&0x40000u)folded=0x40000u-folded;
 std::uint32_t folded_float=0;
 if(folded){const auto leading=31u-std::countl_zero(folded);folded_float=((127u+leading)<<23)|((folded<<(23u-leading))&0x7fffffu);}
 const auto signed_step=(phase&0x80000u)?0xB6C90FDBu:0x36C90FDBu;
 std::uint32_t reduced,square,sine_polynomial,cosine_polynomial,sine,cosine;
'''
 c+=product('reduced','folded_float','signed_step','26DD80/90 signed reduced phase')+product('square','reduced','reduced','26DDB4 square')
 c+=product('sine_polynomial','0xB9491414u','square','26DDCC sine polynomial')+plus('sine_polynomial','sine_polynomial','0x3C088889u','26DDD8')
 c+=product('cosine_polynomial','0xBAAE3D41u','square','26DDE8 cosine polynomial')+plus('cosine_polynomial','cosine_polynomial','0x3D2AAAABu','26DDF4')
 c+=product('sine_polynomial','sine_polynomial','square','26DE00')+plus('sine_polynomial','sine_polynomial','0xBE2AAAABu','26DE0C')
 c+=product('cosine_polynomial','cosine_polynomial','square','26DE10')+plus('cosine_polynomial','cosine_polynomial','0xBF000000u','26DE1C')
 c+=product('sine_polynomial','sine_polynomial','square','26DE20')+plus('sine_polynomial','sine_polynomial','0x3F800000u','26DE2C')
 c+=product('cosine_polynomial','cosine_polynomial','square','26DE30')+product('sine','sine_polynomial','reduced','26DE34')+plus('cosine','cosine_polynomial','0x3F800000u','26DE3C JRbranch delay')
 c+=''' if(((phase<<1)^phase)&0x80000u)cosine^=0x80000000u;
 return RetailArmorySmokeRotation{value(sine),value(cosine)};
}
}
''';C.write_text(c);print('rotationlines',len(c.splitlines()))
if __name__=='__main__':main()
