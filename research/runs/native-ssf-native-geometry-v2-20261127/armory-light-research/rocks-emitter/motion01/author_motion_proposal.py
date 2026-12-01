"""Authored straight-line native business programs; expansion is authoring only."""
from pathlib import Path
R=Path(__file__).resolve().parent
H=R/'proposal/runtime/include/mka/retail_armory_rocks_motion.hpp'
C=R/'proposal/runtime/src/native/retail_armory_rocks_motion.cpp'
def plus(dst,a,b,pc,minus=False):
 return '''
    { // Ordered stored field arithmetic, source %s.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=%s, right=(%s)%s;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      Term a{left&0x80000000u,int(le),le?((left&0x7fffffu)|0x800000u):0u};
      Term b{right&0x80000000u,int(re),re?((right&0x7fffffu)|0x800000u):0u};
      Term out=a;
      if(!b.magnitude){if(!a.magnitude)out={a.sign&b.sign,0,0};}
      else if(!a.magnitude)out=b;
      else {
        if(b.exponent>a.exponent||(b.exponent==a.exponent&&b.magnitude>a.magnitude)){const auto t=a;a=b;b=t;}
        auto large=a.magnitude<<1;const int gap=a.exponent-b.exponent;
        const auto small=gap>25?0u:(b.magnitude<<1)>>gap;
        int exponent=a.exponent;
        if(a.sign!=b.sign){large-=small;if(!large)out={0,0,0};else{const int shift=std::countl_zero(large)-7;large<<=shift;exponent-=shift;out={a.sign,exponent,large>>1};}}
        else{large+=small;if(large&0x2000000u){large>>=1;++exponent;}out={a.sign,exponent,large>>1};}
      }
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"%s finite result");
      %s=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
'''%(pc,a,b,'^0x80000000u'if minus else'',pc,dst)

def sample(dst,adapter,amp):
 return f'''    const auto {dst}_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::{adapter},value(0x{amp:08X}u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!{dst}_sample)return refuse_random(failure);
    std::uint32_t {dst}=word(*{dst}_sample);
'''

def bounce_horizontal(dst,rnd):
 # Specific source graph CVT(count=1)*offset/3; no generic multiplier/divider.
 return f'''    {{ // Count-after is exactly one in the admitted source creation domain.
      const auto sign={rnd}&0x80000000u;auto exponent=int(({rnd}>>23)&255u);
      if(!exponent){{{dst}=sign;}}else{{
        const auto m=({rnd}&0x7fffffu)|0x800000u;
        // Ordered 1*offset: the second significand supplies the source correction.
        const std::uint64_t p=std::uint64_t(0x800000u)*m-((m>>1)&1u);
        const auto corrected=std::uint32_t(p>>23);
        // Divide by three: normalize to [1,2), then nearest with odd denominator.
        std::uint64_t numerator=std::uint64_t(corrected)<<1;
        if(corrected<0xC00000u){{numerator<<=1;exponent-=2;}}else --exponent;
        std::uint32_t q=std::uint32_t(numerator/3u);
        if((numerator%3u)*2u>3u)++q;
        if(q==0x1000000u){{q>>=1;++exponent;}}
        {dst}=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(q&0x7fffffu);
      }}
    }}
'''

def main():
 assert (R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json').exists()
 h=H.read_text();assert 'advance_retail_armory_rocks_emission_timer'not in h
 h=h.replace('} // namespace mka::retail','''struct RetailArmoryRocksEmissionTimerResult {
    float remaining;
    bool elapsed;
};
// One ordered source subtraction; particles themselves are not step-scaled.
std::optional<RetailArmoryRocksEmissionTimerResult>
advance_retail_armory_rocks_emission_timer(
    float remaining, float current_session_step, RetailArmoryRocksMotionPolicy,
    RetailArmoryRocksMotionFailure&) noexcept;

// Exactly one nonnegative .2 draw, then captured-base plus sampled offset.
std::optional<float> sample_retail_armory_rocks_impact_height(
    float captured_base, NativeRetailRandom&, RetailArmoryRocksMotionPolicy,
    RetailArmoryRocksMotionFailure&) noexcept;

} // namespace mka::retail''');H.write_text(h)
 cpp='''#include "mka/retail_armory_rocks_motion.hpp"
#include <bit>
#include <limits>

namespace mka::retail {
static_assert(sizeof(float)==4 && std::numeric_limits<float>::is_iec559 &&
              std::numeric_limits<float>::digits==24 &&
              std::numeric_limits<float>::max_exponent==128 &&
              std::numeric_limits<float>::min_exponent==-125);
namespace {
std::uint32_t word(float f) noexcept {return std::bit_cast<std::uint32_t>(f);}
float value(std::uint32_t w) noexcept {return std::bit_cast<float>(w);}
bool finite_normal_or_zero(float f) noexcept {
 const auto w=word(f)&0x7fffffffu,e=w>>23;return w==0||(e!=0&&e!=255);
}
bool point_valid(RetailRendererPoint3 p) noexcept {return finite_normal_or_zero(p.x)&&finite_normal_or_zero(p.y)&&finite_normal_or_zero(p.z);}
bool triple_valid(RetailArmoryRockRotationParameters p) noexcept {return finite_normal_or_zero(p.about_x)&&finite_normal_or_zero(p.about_z)&&finite_normal_or_zero(p.about_y);}
std::nullopt_t refuse(RetailArmoryRocksMotionFailure& f,RetailArmoryRocksMotionError k,const char* op) noexcept {f.kind=k;f.operation=op;return std::nullopt;}
std::nullopt_t refuse_random(RetailArmoryRocksMotionFailure& f) noexcept {f.kind=RetailArmoryRocksMotionError::random;f.operation="rocks shared random";return std::nullopt;}
bool policy_bound(RetailArmoryRocksMotionPolicy p,RetailArmoryRocksMotionFailure& f) noexcept {f={};if(p==RetailArmoryRocksMotionPolicy::retained_aot_finite)return true;refuse(f,RetailArmoryRocksMotionError::unbound_policy,"rocks motion numeric policy");return false;}
bool particle_valid(const RetailArmoryRockParticle& p,RetailArmoryRocksMotionFailure& f) noexcept {
 if(!point_valid(p.position)||!point_valid(p.displacement_per_update)||!point_valid(p.scale)||!triple_valid(p.spin_per_update)||!triple_valid(p.angle_parameters_degrees)){
  refuse(f,RetailArmoryRocksMotionError::invalid_value,"rocks finite normal-or-zero fields");return false;}
 if(p.pose_stage!=RetailArmoryRockPoseStage::placement_reset&&p.pose_stage!=RetailArmoryRockPoseStage::scaled_euler){refuse(f,RetailArmoryRocksMotionError::unadmitted_domain,"rocks pose stage");return false;}
 return true;
}
RetailArmoryRockPoseIntent pose(const RetailArmoryRockParticle& p) noexcept {return {p.pose_stage,p.position,p.scale,p.angle_parameters_degrees};}
}

std::optional<RetailArmoryRockParticle> make_retail_armory_primary_rock(
 NativeRetailRandom& random,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
'''
 cpp+=sample('x','offset',0x3F19999A)+sample('z','offset',0x3F19999A)
 cpp+=plus('z','0xC1640000u','z','29217C')
 for n in ['sx','sz','sy']:cpp+=sample(n,'offset',0x41200000)
 cpp+=sample('size','nonnegative',0x40840000)+plus('size','0x3FF00000u','size','292210')
 cpp+='''    return RetailArmoryRockParticle{RetailArmoryRockMode::flight,2,
      {value(x),value(0x40E40000u),value(z)},
      {value(0),value(0xBB449BA6u),value(0)},
      {value(size),value(size),value(size)},
      {value(sx),value(sz),value(sy)},{},RetailArmoryRockPoseStage::placement_reset};
}

std::optional<RetailArmoryRockParticle> make_retail_armory_rock_fragment(
 RetailRendererPoint3 impact,NativeRetailRandom& random,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!point_valid(impact))return refuse(failure,RetailArmoryRocksMotionError::invalid_value,"fragment impact finite normal-or-zero");
'''
 cpp+=sample('x','offset',0x3F000000)+plus('x','word(impact.x)','x','2926B0')
 cpp+=sample('dx','offset',0x3D4CCCCD)+sample('dy','nonnegative',0x3DCCCCCD)+plus('dy','0x3DCCCCCDu','dy','292704')
 cpp+=sample('dz','nonnegative',0x3DCCCCCD)+plus('dz','0x3E19999Au','dz','29272C')
 for n in ['sx','sz','sy']:cpp+=sample(n,'offset',0x41A00000)
 cpp+=sample('size','nonnegative',0x40400000)+plus('size','0x3F800000u','size','292780')
 cpp+='''    return RetailArmoryRockParticle{RetailArmoryRockMode::flight,0,
      {value(x),impact.y,impact.z},{value(dx),value(dy),value(dz)},
      {value(size),value(size),value(size)},{value(sx),value(sz),value(sy)},
      {},RetailArmoryRockPoseStage::placement_reset};
}

std::optional<RetailArmoryRockMotionResult> advance_retail_armory_rock_flight(
 RetailArmoryRockParticle p,NativeRetailRandom& random,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 if(!policy_bound(policy,failure)||!particle_valid(p,failure))return std::nullopt;
 if(p.mode!=RetailArmoryRockMode::flight)return refuse(failure,RetailArmoryRocksMotionError::invalid_mode,"flight particle mode");
 if(p.bounce_count<0||p.bounce_count>2)return refuse(failure,RetailArmoryRocksMotionError::unadmitted_domain,"source-created flight bounce count");
 std::uint32_t px,py,pz,ax,az,ay;
'''
 for n in ['x','y','z']:
  cpp+=plus('p'+n,'word(p.position.'+n+')','word(p.displacement_per_update.'+n+')','2927D0 position '+n)
  cpp+=f'    if((p{n}&0x7fffffffu)==0)p{n}=0; // final +0 translation normalizes either signed zero\n'
 for n in ['x','z','y']:cpp+=plus('a'+n,'word(p.angle_parameters_degrees.about_'+n+')','word(p.spin_per_update.about_'+n+')','2927D0 angle '+n)
 cpp+='    if(value(ax)>=360.0f){\n'+plus('ax','ax','0x43B40000u','2928CC first angle wrap',True)+'    }\n'
 cpp+='    if(p.spin_per_update.about_z>=360.0f){\n'+plus('az','az','0x43B40000u','2928F0 second angle wrap',True)+'    }\n'
 cpp+='    if(p.spin_per_update.about_y>=360.0f){std::uint32_t spin;\n'+plus('spin','word(p.spin_per_update.about_y)','0x43B40000u','292914 THIRD SPIN wrap',True)+'    p.spin_per_update.about_y=value(spin);}\n'
 cpp+='''    p.position={value(px),value(py),value(pz)};
    p.angle_parameters_degrees={value(ax),value(az),value(ay)};
    p.pose_stage=RetailArmoryRockPoseStage::scaled_euler;
    const bool hit=p.position.y<value(0xBF19999Au);
    if(hit){
      p.position.y=value(0xBF19999Au);--p.bounce_count;
      if(p.bounce_count<=0){p.mode=RetailArmoryRockMode::falling;p.displacement_per_update={value(0),value(0),value(0xBE000000u)};}
      else {
        // Compute the deterministic reflected Y before consuming the five draws.
        const auto old=word(p.displacement_per_update.y);std::uint32_t reflected;
        const auto e=(old>>23)&255u,sign=(old^0xBE99999Au)&0x80000000u;
        if(!e)reflected=sign;
        else {
          std::uint64_t product=std::uint64_t((old&0x7fffffu)|0x800000u)*0x99999Au-1u;
          int exponent=int(e)+125-127;
          if(product>>47){product>>=24;++exponent;}else product>>=23;
          reflected=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
        }
'''
 for n in ['sx','sz','sy']:cpp+=sample(n,'offset',0x41700000)
 cpp+=sample('rx','offset',0x3ECCCCCD)+sample('rz','offset',0x3E4CCCCD)
 cpp+='        std::uint32_t dx,dz;\n'+bounce_horizontal('dx','rx')+bounce_horizontal('dz','rz')
 cpp+='''        p.spin_per_update={value(sx),value(sz),value(sy)};
        p.displacement_per_update={value(dx),value(reflected),value(dz)};
      }
    }else{std::uint32_t gravity;
'''+plus('gravity','word(p.displacement_per_update.y)','0x3C23D70Au','292A78 gravity',True)+'''      p.displacement_per_update.y=value(gravity);
    }
    return RetailArmoryRockMotionResult{p,pose(p),hit,false};
}

std::optional<RetailArmoryRockMotionResult> advance_retail_armory_rock_falling(
 RetailArmoryRockParticle p,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 if(!policy_bound(policy,failure)||!particle_valid(p,failure))return std::nullopt;
 if(p.mode!=RetailArmoryRockMode::falling)return refuse(failure,RetailArmoryRocksMotionError::invalid_mode,"falling particle mode");
 if(p.bounce_count < -1 || p.bounce_count > 0)return refuse(failure,RetailArmoryRocksMotionError::unadmitted_domain,"source-created falling bounce count");
 std::uint32_t px,py,pz;
'''
 for n in ['x','y','z']:
  cpp+=plus('p'+n,'word(p.position.'+n+')','word(p.displacement_per_update.'+n+')','2923E0 position '+n)
  cpp+=f'    if((p{n}&0x7fffffffu)==0)p{n}=0;\n'
 cpp+='''    p.position={value(px),value(py),value(pz)};p.pose_stage=RetailArmoryRockPoseStage::scaled_euler;
    return RetailArmoryRockMotionResult{p,pose(p),false,p.position.z<value(0xC1A80000u)};
}

std::optional<RetailArmoryRocksEmissionTimerResult> advance_retail_armory_rocks_emission_timer(
 float remaining,float step,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!finite_normal_or_zero(remaining)||!finite_normal_or_zero(step))return refuse(failure,RetailArmoryRocksMotionError::invalid_value,"rocks timer finite normal-or-zero");
 std::uint32_t next;
'''+plus('next','word(remaining)','word(step)','292090 emission timer',True)+'''    return RetailArmoryRocksEmissionTimerResult{value(next),value(next)<=0.0f};
}

std::optional<float> sample_retail_armory_rocks_impact_height(
 float base,NativeRetailRandom& random,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!finite_normal_or_zero(base))return refuse(failure,RetailArmoryRocksMotionError::invalid_value,"rocks impact captured base finite normal-or-zero");
'''+sample('offset','nonnegative',0x3E4CCCCD)+plus('offset','word(base)','offset','292500 captured base + impact draw')+'''    return value(offset);
}
} // namespace mka::retail
'''
 C.parent.mkdir(parents=True,exist_ok=True);C.write_text(cpp)
 print(str(C),len(cpp.splitlines()))
if __name__=='__main__':main()
