"""Native fixed smoke programs after independent range+small reference freezes."""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parent;E=R.parent
sys.path.insert(0,str(E/'motion01'));from author_motion_proposal import plus as motion_plus
sys.path.insert(0,str(E/'motion01/basis01'));from author_transform import mul,msub
P=R/'proposal';H=P/'runtime/include/mka/retail_armory_smoke_program.hpp';C=P/'runtime/src/native/retail_armory_smoke_program.cpp'
def plus(dst,a,b,pc,minus=False):
 return motion_plus(dst,a,b,pc,minus).replace('RetailArmoryRocksMotionError','RetailArmorySmokeProgramError')
def product(dst,a,b,pc):return mul(dst,a,b,pc).replace('RetailArmoryRocksMotionError','RetailArmorySmokeProgramError')
def fused(dst,acc,a,b,pc,subtract=False):
 s=msub(dst,acc,a,b,pc).replace('RetailArmoryRocksMotionError','RetailArmorySmokeProgramError')
 if not subtract:s=s.replace('((factor_a^factor_b)&0x80000000u)^0x80000000u','(factor_a^factor_b)&0x80000000u')
 return s
def sample(name,range):
 return f''' auto {name}_sample=sample_retail_armory_smoke_range(RetailArmorySmokeRange::{range},random,policy,failure);if(!{name}_sample)return std::nullopt;
 std::uint32_t {name}=word(*{name}_sample);
'''
def main():
 assert json.loads((R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text())['status']=='FROZEN_SMALL_SOURCE_NUMERIC_REFERENCE_BEFORE_CANDIDATE'
 H.parent.mkdir(parents=True,exist_ok=True);C.parent.mkdir(parents=True,exist_ok=True)
 H.write_text('''#pragma once
#include "mka/retail_fx_random.hpp"
#include "mka/retail_renderer_math.hpp"
#include <array>
#include <cstdint>
#include <optional>
namespace mka::retail {
enum class RetailArmorySmokeNumericPolicy {retained_aot_finite};
enum class RetailArmorySmokeRange {duration,position_component,velocity_x,velocity_y,velocity_z,size,rotation};
enum class RetailArmorySmokeProgramError {none,unbound_policy,invalid_range,invalid_value,unadmitted_domain,numeric_bounds,random};
struct RetailArmorySmokeProgramFailure {RetailArmorySmokeProgramError kind{RetailArmorySmokeProgramError::none};const char* operation{""};RetailFxRandomFailure random{};};
// Only the authenticated fixed effect's seven source-constructed ranges.
std::optional<float> map_retail_armory_smoke_range(RetailArmorySmokeRange,std::uint32_t unit_mantissa,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
std::optional<float> sample_retail_armory_smoke_range(RetailArmorySmokeRange,NativeRetailFxRandom&,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
struct RetailArmorySmokeParticle {
 RetailRendererPoint3 position{},velocity{};
 float size{},rotation{},age{};
 std::array<std::uint32_t,4> rgba{};
 std::uint32_t uv_frame{}; // source hold animation frame0..5; atlas layout is separate
};
struct RetailArmorySmokeParticleUpdate {RetailArmorySmokeParticle particle;bool kill;};
// Owner admits capacity first. Exactly eight shared FX draws, then separate
// source origin additions. Only the proved fixed definition without a local
// optional transform is admitted. No matrix/default transform is manufactured.
std::optional<RetailArmorySmokeParticle> make_retail_armory_smoke_particle(RetailRendererPoint3 emitter_position,NativeRetailFxRandom&,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
// Existing particles only: AGE FIRST, then ordered position MADD, size, UV,
// alpha and strict age>24 kill. Caller supplies the SAME Session step snapshot;
// this function does not refresh a clock or choose scheduling cadence.
std::optional<RetailArmorySmokeParticleUpdate> advance_retail_armory_smoke_particle(RetailArmorySmokeParticle,float current_session_step,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
struct RetailArmorySmokeEmitterProgress {
 // Source residual is in(-1,epsilon], epsilon word3727C5AC. Small positive
 // carry is retained rather than rounded up to another birth.
 float emitted_time{},elapsed{},emission_carry{},chosen_duration{};
 std::uint32_t emitted_particles{},completed_repeats{};
 bool inactive{},emission_started{};
};
struct RetailArmorySmokeEmissionProgress {
 RetailArmorySmokeEmitterProgress emitter;
 std::uint32_t requested_particles{};
 bool emission_finished{};
};
// Fresh native owner initializes progress fields to zero. Reset consumes one
// shared draw even for fixed duration2, preserves cumulative emitted_time, and
// clears the source reset counters, sets inactive and clears started.
std::optional<RetailArmorySmokeEmitterProgress> reset_retail_armory_smoke_emitter(RetailArmorySmokeEmitterProgress,NativeRetailFxRandom&,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
// Fixed rate1,duration2,repeats1. available_particles is native shared capacity,
// not a private per-slot pool. Budget clipping occurs AFTER source carry/time
// advancement. Owner commits actual births to emitted_particles and marks
// emission_started only after births, preserving original2E2350 ordering.
std::optional<RetailArmorySmokeEmissionProgress> advance_retail_armory_smoke_emission(RetailArmorySmokeEmitterProgress,float current_session_step,std::uint32_t available_particles,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
}
''')
 c='''#include "mka/retail_armory_smoke_program.hpp"
#include <bit>
#include <limits>
namespace mka::retail {
static_assert(sizeof(float)==4&&std::numeric_limits<float>::is_iec559&&std::numeric_limits<float>::digits==24);
namespace {
float value(std::uint32_t w) noexcept{return std::bit_cast<float>(w);}std::uint32_t word(float f) noexcept{return std::bit_cast<std::uint32_t>(f);}
std::nullopt_t refuse(RetailArmorySmokeProgramFailure& f,RetailArmorySmokeProgramError kind,const char* operation) noexcept{f.kind=kind;f.operation=operation;return std::nullopt;}
bool policy_bound(RetailArmorySmokeNumericPolicy policy,RetailArmorySmokeProgramFailure& failure) noexcept{failure={};if(policy==RetailArmorySmokeNumericPolicy::retained_aot_finite)return true;refuse(failure,RetailArmorySmokeProgramError::unbound_policy,"smoke retained numeric policy");return false;}
bool finite_field(float f) noexcept {const auto m=word(f)&0x7fffffffu,e=m>>23;return !m||(e&&e!=255);}
bool finite_point(RetailRendererPoint3 p) noexcept{return finite_field(p.x)&&finite_field(p.y)&&finite_field(p.z);}
struct SmokeRangeBinding {std::uint32_t lower,width;};
constexpr std::array<SmokeRangeBinding,7> bindings{{
 {0x40000000u,0u},{0xBD199999u,0x3D99999Au},
 {0xBC999999u,0x3D19999Au},{0x3CE66667u,0x3C99999Bu},
 {0x3D666668u,0x3D19999Au},{0x3EC00000u,0x3FA00000u},
 {0u,0x40C90FD9u}}};
}
std::optional<float> map_retail_armory_smoke_range(RetailArmorySmokeRange range,std::uint32_t unit,RetailArmorySmokeNumericPolicy policy,RetailArmorySmokeProgramFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 const auto index=static_cast<unsigned>(range);if(index>=bindings.size())return refuse(failure,RetailArmorySmokeProgramError::invalid_range,"fixed smoke source range");
 if(unit>0x7fffffu)return refuse(failure,RetailArmorySmokeProgramError::unadmitted_domain,"smoke unit mantissa23");
 const auto binding=bindings[index];
 if(!binding.width||!unit)return value(binding.lower);
 // End-to-end source scalar range mapping. unit/2^23 is exact, so its
 // normalized significand and the fixed source width form a bounded48bit
 // product. Preserve its exponent through the lower+product accumulation.
 struct Term{std::uint32_t sign;int exponent;std::uint32_t magnitude;};
 const auto top=31u-std::countl_zero(unit);
 const auto unit_significand=unit<<(23u-top);
 const auto width_significand=(binding.width&0x7fffffu)|0x800000u;
 std::uint64_t product=std::uint64_t(unit_significand)*width_significand-((width_significand>>1)&1u);
 int product_exponent=int(104u+top)+int(binding.width>>23)-127;
 if(product>>47){product>>=24;++product_exponent;}else product>>=23;
 const auto le=(binding.lower>>23)&255u;
 Term large{binding.lower&0x80000000u,int(le),le?((binding.lower&0x7fffffu)|0x800000u):0u};
 Term small{0,product_exponent,std::uint32_t(product)};
 Term out=small;
 if(large.magnitude){
  if(small.exponent>large.exponent||(small.exponent==large.exponent&&small.magnitude>large.magnitude)){const auto t=large;large=small;small=t;}
  auto ma=large.magnitude<<1;const int gap=large.exponent-small.exponent;const auto mb=gap>25?0u:(small.magnitude<<1)>>gap;int exponent=large.exponent;
  if(large.sign!=small.sign){ma-=mb;if(!ma)out={0,0,0};else{const int shift=std::countl_zero(ma)-7;ma<<=shift;exponent-=shift;out={large.sign,exponent,ma>>1};}}
  else{ma+=mb;if(ma&0x2000000u){ma>>=1;++exponent;}out={large.sign,exponent,ma>>1};}
 }
 const auto result=!out.magnitude||out.exponent<=0?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
 return value(result);
}
std::optional<float> sample_retail_armory_smoke_range(RetailArmorySmokeRange range,NativeRetailFxRandom& random,RetailArmorySmokeNumericPolicy policy,RetailArmorySmokeProgramFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(static_cast<unsigned>(range)>=bindings.size())return refuse(failure,RetailArmorySmokeProgramError::invalid_range,"fixed smoke source range");
 const auto unit=random.next_unit_mantissa(failure.random);if(!unit)return refuse(failure,RetailArmorySmokeProgramError::random,"smoke Session shared random");
 return map_retail_armory_smoke_range(range,*unit,policy,failure);
}
std::optional<RetailArmorySmokeParticle> make_retail_armory_smoke_particle(RetailRendererPoint3 origin,NativeRetailFxRandom& random,RetailArmorySmokeNumericPolicy policy,RetailArmorySmokeProgramFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!finite_point(origin))return refuse(failure,RetailArmorySmokeProgramError::invalid_value,"smoke emitter origin finite normal-or-zero");
'''
 for n in ['x','y','z']:
  c+=sample('p'+n,'position_component')+plus('p'+n,'p'+n,'word(origin.'+n+')','2E4D08/18/28 origin '+n)
 for n in ['x','y','z']:c+=sample('v'+n,'velocity_'+n)
 c+=sample('size','size')+sample('rotation','rotation')
 c+=''' return RetailArmorySmokeParticle{{value(px),value(py),value(pz)},{value(vx),value(vy),value(vz)},value(size),value(rotation),value(0),{110,76,61,255},0};
}
std::optional<RetailArmorySmokeParticleUpdate> advance_retail_armory_smoke_particle(RetailArmorySmokeParticle p,float step,RetailArmorySmokeNumericPolicy policy,RetailArmorySmokeProgramFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!finite_point(p.position)||!finite_point(p.velocity)||!finite_field(p.size)||!finite_field(p.rotation)||!finite_field(p.age)||!finite_field(step))return refuse(failure,RetailArmorySmokeProgramError::invalid_value,"smoke finite normal-or-zero particle/step");
 if(p.age<0||step<0||p.size<0||p.uv_frame>5)return refuse(failure,RetailArmorySmokeProgramError::unadmitted_domain,"fixed smoke nonnegative age/step/size and UVframe");
 for(auto channel:p.rgba)if(channel>255u)return refuse(failure,RetailArmorySmokeProgramError::unadmitted_domain,"smoke RGBA8 channels");
 std::uint32_t age,px,py,pz,size,increment,fade,alpha;
'''
 c+=plus('age','word(p.age)','word(step)','2E6B0C AGE FIRST')
 for n in ['x','y','z']:
  c+=f' std::uint32_t accumulator_{n}=(word(p.position.{n})&0x7fffffffu)?word(p.position.{n}):0u;\n'
  c+=fused('p'+n,'accumulator_'+n,'word(p.velocity.'+n+')','word(step)','2E6534..6558 position '+n)
 c+=product('increment','0x3C75C290u','word(step)','2E6BA0 actual authored size literal')+plus('size','word(p.size)','increment','2E6BB4 size')
 c+=plus('fade','age','0x41900000u','2E6970 age-minus18',True)
 c+='    if(value(fade)<=0)fade=0;else if(value(fade)>6)fade=0x40C00000u;\n'
 c+=fused('alpha','0x437F0000u','fade','0x422A0000u','2E6984 alpha255-minus-fade42.5',True)
 c+=''' const auto ae=(alpha>>23)&255u;
 const std::uint32_t alpha_integer=ae<127u?0u:((alpha&0x7fffffu)|0x800000u)>>(150u-ae);
 // Nonnegative age divided by3 then nearest, CVTtruncate andhold6 reduces
 // exactly to these thresholds: adjacent binary32 values below3/6/9/12/15
 // stay farther below the integer quotient than its nearest-round half-ulp.
 const auto age_value=value(age);const std::uint32_t frame=age_value<3?0u:age_value<6?1u:age_value<9?2u:age_value<12?3u:age_value<15?4u:5u;
 p.position={value(px),value(py),value(pz)};p.size=value(size);p.age=age_value;p.uv_frame=frame;p.rgba[3]=alpha_integer;
 return RetailArmorySmokeParticleUpdate{p,age_value>24};
}
std::optional<RetailArmorySmokeEmitterProgress> reset_retail_armory_smoke_emitter(RetailArmorySmokeEmitterProgress p,NativeRetailFxRandom& random,RetailArmorySmokeNumericPolicy policy,RetailArmorySmokeProgramFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!finite_field(p.emitted_time)||p.emitted_time<0)return refuse(failure,RetailArmorySmokeProgramError::invalid_value,"smoke cumulative emitted time");
 const auto duration=sample_retail_armory_smoke_range(RetailArmorySmokeRange::duration,random,policy,failure);if(!duration)return std::nullopt;
 return RetailArmorySmokeEmitterProgress{p.emitted_time,value(0),value(0),*duration,0,0,true,false};
}
std::optional<RetailArmorySmokeEmissionProgress> advance_retail_armory_smoke_emission(RetailArmorySmokeEmitterProgress p,float step,std::uint32_t available,RetailArmorySmokeNumericPolicy policy,RetailArmorySmokeProgramFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!finite_field(p.emitted_time)||!finite_field(p.elapsed)||!finite_field(p.emission_carry)||!finite_field(step))return refuse(failure,RetailArmorySmokeProgramError::invalid_value,"smoke emission progress finite normal-or-zero");
 if(p.emitted_time<0||p.elapsed<0||p.emission_carry<=-1||p.emission_carry>value(0x3727C5ACu)||step<0||word(p.chosen_duration)!=0x40000000u||available>12u||p.emitted_particles>12u||p.completed_repeats>1u)return refuse(failure,RetailArmorySmokeProgramError::unadmitted_domain,"fixed smoke emission source domain");
 const bool finished=p.elapsed>=2;
 if(p.inactive||finished)return RetailArmorySmokeEmissionProgress{p,0,finished};
 std::uint32_t effective,elapsed,emitted_time,combined,fraction;
'''
 c+=plus('effective','0x40000000u','word(p.elapsed)','2E286C duration remainder',True)
 c+=''' if(value(effective)<=step)elapsed=0x40000000u;
 else{
'''+plus('elapsed','word(p.elapsed)','word(step)','2E287C elapsed')+''' effective=word(step);
 }
'''
 c+=plus('emitted_time','word(p.emitted_time)','effective','2E2898 cumulative time')
 # sourceACC is ADD(+0,carry); normalizedzero separate thenMADD(rate1,effective)
 c+=' const auto carry=(word(p.emission_carry)&0x7fffffffu)?word(p.emission_carry):0u;\n'
 c+=fused('combined','carry','0x3F800000u','effective','2E2904/2908 carry+rate1*effective')
 c+=''' // Fixed duration means effective in[0,2] and carry in(-1,epsilon], hence
 // combined in(-1,2+epsilon]. Source CVTtruncate yields only0,1or2.
 const auto total=value(combined);std::int32_t count=total>=2?2:total>=1?1:0;
 const auto integer=word(static_cast<float>(count));
'''+plus('fraction','combined','integer','2E2920 source carryfraction',True)
 c+=''' if(value(fraction)>value(0x3727C5ACu)){++count;
'''+plus('fraction','fraction','0x3F800000u','2E2944 ceil-minus1 carry',True)+''' }
 if(count<0||count>3)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"smoke bounded birth budget");
 p.elapsed=value(elapsed);p.emitted_time=value(emitted_time);p.emission_carry=value(fraction);
 const auto budget=std::uint32_t(count)<available?std::uint32_t(count):available;
 return RetailArmorySmokeEmissionProgress{p,budget,p.elapsed>=2};
}
} // namespace mka::retail
'''
 C.write_text(c);print('smoke CPP lines',len(c.splitlines()))
if __name__=='__main__':main()
