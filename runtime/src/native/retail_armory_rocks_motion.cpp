#include "mka/retail_armory_rocks_motion.hpp"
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
    const auto x_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x3F19999Au),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!x_sample)return refuse_random(failure);
    std::uint32_t x=word(*x_sample);
    const auto z_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x3F19999Au),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!z_sample)return refuse_random(failure);
    std::uint32_t z=word(*z_sample);

    { // Ordered stored field arithmetic, source 29217C.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0xC1640000u, right=(z);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"29217C finite result");
      z=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    const auto sx_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x41200000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!sx_sample)return refuse_random(failure);
    std::uint32_t sx=word(*sx_sample);
    const auto sz_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x41200000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!sz_sample)return refuse_random(failure);
    std::uint32_t sz=word(*sz_sample);
    const auto sy_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x41200000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!sy_sample)return refuse_random(failure);
    std::uint32_t sy=word(*sy_sample);
    const auto size_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::nonnegative,value(0x40840000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!size_sample)return refuse_random(failure);
    std::uint32_t size=word(*size_sample);

    { // Ordered stored field arithmetic, source 292210.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3FF00000u, right=(size);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"292210 finite result");
      size=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    return RetailArmoryRockParticle{RetailArmoryRockMode::flight,2,
      {value(x),value(0x40E40000u),value(z)},
      {value(0),value(0xBB449BA6u),value(0)},
      {value(size),value(size),value(size)},
      {value(sx),value(sz),value(sy)},{},RetailArmoryRockPoseStage::placement_reset};
}

std::optional<RetailArmoryRockParticle> make_retail_armory_rock_fragment(
 RetailRendererPoint3 impact,NativeRetailRandom& random,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!point_valid(impact))return refuse(failure,RetailArmoryRocksMotionError::invalid_value,"fragment impact finite normal-or-zero");
    const auto x_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x3F000000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!x_sample)return refuse_random(failure);
    std::uint32_t x=word(*x_sample);

    { // Ordered stored field arithmetic, source 2926B0.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(impact.x), right=(x);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2926B0 finite result");
      x=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    const auto dx_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x3D4CCCCDu),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!dx_sample)return refuse_random(failure);
    std::uint32_t dx=word(*dx_sample);
    const auto dy_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::nonnegative,value(0x3DCCCCCDu),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!dy_sample)return refuse_random(failure);
    std::uint32_t dy=word(*dy_sample);

    { // Ordered stored field arithmetic, source 292704.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3DCCCCCDu, right=(dy);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"292704 finite result");
      dy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    const auto dz_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::nonnegative,value(0x3DCCCCCDu),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!dz_sample)return refuse_random(failure);
    std::uint32_t dz=word(*dz_sample);

    { // Ordered stored field arithmetic, source 29272C.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3E19999Au, right=(dz);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"29272C finite result");
      dz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    const auto sx_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x41A00000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!sx_sample)return refuse_random(failure);
    std::uint32_t sx=word(*sx_sample);
    const auto sz_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x41A00000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!sz_sample)return refuse_random(failure);
    std::uint32_t sz=word(*sz_sample);
    const auto sy_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x41A00000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!sy_sample)return refuse_random(failure);
    std::uint32_t sy=word(*sy_sample);
    const auto size_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::nonnegative,value(0x40400000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!size_sample)return refuse_random(failure);
    std::uint32_t size=word(*size_sample);

    { // Ordered stored field arithmetic, source 292780.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(size);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"292780 finite result");
      size=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    return RetailArmoryRockParticle{RetailArmoryRockMode::flight,0,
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

    { // Ordered stored field arithmetic, source 2927D0 position x.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.position.x), right=(word(p.displacement_per_update.x));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2927D0 position x finite result");
      px=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if((px&0x7fffffffu)==0)px=0; // final +0 translation normalizes either signed zero

    { // Ordered stored field arithmetic, source 2927D0 position y.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.position.y), right=(word(p.displacement_per_update.y));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2927D0 position y finite result");
      py=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if((py&0x7fffffffu)==0)py=0; // final +0 translation normalizes either signed zero

    { // Ordered stored field arithmetic, source 2927D0 position z.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.position.z), right=(word(p.displacement_per_update.z));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2927D0 position z finite result");
      pz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if((pz&0x7fffffffu)==0)pz=0; // final +0 translation normalizes either signed zero

    { // Ordered stored field arithmetic, source 2927D0 angle x.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.angle_parameters_degrees.about_x), right=(word(p.spin_per_update.about_x));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2927D0 angle x finite result");
      ax=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 2927D0 angle z.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.angle_parameters_degrees.about_z), right=(word(p.spin_per_update.about_z));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2927D0 angle z finite result");
      az=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 2927D0 angle y.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.angle_parameters_degrees.about_y), right=(word(p.spin_per_update.about_y));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2927D0 angle y finite result");
      ay=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if(value(ax)>=360.0f){

    { // Ordered stored field arithmetic, source 2928CC first angle wrap.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ax, right=(0x43B40000u)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2928CC first angle wrap finite result");
      ax=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }
    if(p.spin_per_update.about_z>=360.0f){

    { // Ordered stored field arithmetic, source 2928F0 second angle wrap.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=az, right=(0x43B40000u)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2928F0 second angle wrap finite result");
      az=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }
    if(p.spin_per_update.about_y>=360.0f){std::uint32_t spin;

    { // Ordered stored field arithmetic, source 292914 THIRD SPIN wrap.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.spin_per_update.about_y), right=(0x43B40000u)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"292914 THIRD SPIN wrap finite result");
      spin=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    p.spin_per_update.about_y=value(spin);}
    p.position={value(px),value(py),value(pz)};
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
    const auto sx_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x41700000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!sx_sample)return refuse_random(failure);
    std::uint32_t sx=word(*sx_sample);
    const auto sz_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x41700000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!sz_sample)return refuse_random(failure);
    std::uint32_t sz=word(*sz_sample);
    const auto sy_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x41700000u),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!sy_sample)return refuse_random(failure);
    std::uint32_t sy=word(*sy_sample);
    const auto rx_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x3ECCCCCDu),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!rx_sample)return refuse_random(failure);
    std::uint32_t rx=word(*rx_sample);
    const auto rz_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::offset,value(0x3E4CCCCDu),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!rz_sample)return refuse_random(failure);
    std::uint32_t rz=word(*rz_sample);
        std::uint32_t dx,dz;
    { // Count-after is exactly one in the admitted source creation domain.
      const auto sign=rx&0x80000000u;auto exponent=int((rx>>23)&255u);
      if(!exponent){dx=sign;}else{
        const auto m=(rx&0x7fffffu)|0x800000u;
        // Ordered 1*offset: the second significand supplies the source correction.
        const std::uint64_t p=std::uint64_t(0x800000u)*m-((m>>1)&1u);
        const auto corrected=std::uint32_t(p>>23);
        // Divide by three: normalize to [1,2), then nearest with odd denominator.
        std::uint64_t numerator=std::uint64_t(corrected)<<1;
        if(corrected<0xC00000u){numerator<<=1;exponent-=2;}else --exponent;
        std::uint32_t q=std::uint32_t(numerator/3u);
        if((numerator%3u)*2u>3u)++q;
        if(q==0x1000000u){q>>=1;++exponent;}
        dx=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(q&0x7fffffu);
      }
    }
    { // Count-after is exactly one in the admitted source creation domain.
      const auto sign=rz&0x80000000u;auto exponent=int((rz>>23)&255u);
      if(!exponent){dz=sign;}else{
        const auto m=(rz&0x7fffffu)|0x800000u;
        // Ordered 1*offset: the second significand supplies the source correction.
        const std::uint64_t p=std::uint64_t(0x800000u)*m-((m>>1)&1u);
        const auto corrected=std::uint32_t(p>>23);
        // Divide by three: normalize to [1,2), then nearest with odd denominator.
        std::uint64_t numerator=std::uint64_t(corrected)<<1;
        if(corrected<0xC00000u){numerator<<=1;exponent-=2;}else --exponent;
        std::uint32_t q=std::uint32_t(numerator/3u);
        if((numerator%3u)*2u>3u)++q;
        if(q==0x1000000u){q>>=1;++exponent;}
        dz=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(q&0x7fffffu);
      }
    }
        p.spin_per_update={value(sx),value(sz),value(sy)};
        p.displacement_per_update={value(dx),value(reflected),value(dz)};
      }
    }else{std::uint32_t gravity;

    { // Ordered stored field arithmetic, source 292A78 gravity.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.displacement_per_update.y), right=(0x3C23D70Au)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"292A78 gravity finite result");
      gravity=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
      p.displacement_per_update.y=value(gravity);
    }
    return RetailArmoryRockMotionResult{p,pose(p),hit,false};
}

std::optional<RetailArmoryRockMotionResult> advance_retail_armory_rock_falling(
 RetailArmoryRockParticle p,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 if(!policy_bound(policy,failure)||!particle_valid(p,failure))return std::nullopt;
 if(p.mode!=RetailArmoryRockMode::falling)return refuse(failure,RetailArmoryRocksMotionError::invalid_mode,"falling particle mode");
 if(p.bounce_count < -1 || p.bounce_count > 0)return refuse(failure,RetailArmoryRocksMotionError::unadmitted_domain,"source-created falling bounce count");
 std::uint32_t px,py,pz;

    { // Ordered stored field arithmetic, source 2923E0 position x.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.position.x), right=(word(p.displacement_per_update.x));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2923E0 position x finite result");
      px=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if((px&0x7fffffffu)==0)px=0;

    { // Ordered stored field arithmetic, source 2923E0 position y.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.position.y), right=(word(p.displacement_per_update.y));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2923E0 position y finite result");
      py=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if((py&0x7fffffffu)==0)py=0;

    { // Ordered stored field arithmetic, source 2923E0 position z.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.position.z), right=(word(p.displacement_per_update.z));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"2923E0 position z finite result");
      pz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if((pz&0x7fffffffu)==0)pz=0;
    p.position={value(px),value(py),value(pz)};p.pose_stage=RetailArmoryRockPoseStage::scaled_euler;
    return RetailArmoryRockMotionResult{p,pose(p),false,p.position.z<value(0xC1A80000u)};
}

std::optional<RetailArmoryRocksEmissionTimerResult> advance_retail_armory_rocks_emission_timer(
 float remaining,float step,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!finite_normal_or_zero(remaining)||!finite_normal_or_zero(step))return refuse(failure,RetailArmoryRocksMotionError::invalid_value,"rocks timer finite normal-or-zero");
 std::uint32_t next;

    { // Ordered stored field arithmetic, source 292090 emission timer.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(remaining), right=(word(step))^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"292090 emission timer finite result");
      next=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    return RetailArmoryRocksEmissionTimerResult{value(next),value(next)<=0.0f};
}

std::optional<float> sample_retail_armory_rocks_impact_height(
 float base,NativeRetailRandom& random,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!finite_normal_or_zero(base))return refuse(failure,RetailArmoryRocksMotionError::invalid_value,"rocks impact captured base finite normal-or-zero");
    const auto offset_sample=sample_retail_armory_rocks_random(random,RetailArmoryRocksRandomAdapter::nonnegative,value(0x3E4CCCCDu),RetailArmoryRocksRandomPolicy::pinned_aot_finite,failure.random);
    if(!offset_sample)return refuse_random(failure);
    std::uint32_t offset=word(*offset_sample);

    { // Ordered stored field arithmetic, source 292500 captured base + impact draw.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(base), right=(offset);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"292500 captured base + impact draw finite result");
      offset=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    return value(offset);
}
} // namespace mka::retail
