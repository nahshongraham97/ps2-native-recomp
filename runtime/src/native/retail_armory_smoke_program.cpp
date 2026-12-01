#include "mka/retail_armory_smoke_program.hpp"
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
 auto px_sample=sample_retail_armory_smoke_range(RetailArmorySmokeRange::position_component,random,policy,failure);if(!px_sample)return std::nullopt;
 std::uint32_t px=word(*px_sample);

    { // Ordered stored field arithmetic, source 2E4D08/18/28 origin x.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=px, right=(word(origin.x));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E4D08/18/28 origin x finite result");
      px=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 auto py_sample=sample_retail_armory_smoke_range(RetailArmorySmokeRange::position_component,random,policy,failure);if(!py_sample)return std::nullopt;
 std::uint32_t py=word(*py_sample);

    { // Ordered stored field arithmetic, source 2E4D08/18/28 origin y.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=py, right=(word(origin.y));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E4D08/18/28 origin y finite result");
      py=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 auto pz_sample=sample_retail_armory_smoke_range(RetailArmorySmokeRange::position_component,random,policy,failure);if(!pz_sample)return std::nullopt;
 std::uint32_t pz=word(*pz_sample);

    { // Ordered stored field arithmetic, source 2E4D08/18/28 origin z.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=pz, right=(word(origin.z));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E4D08/18/28 origin z finite result");
      pz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 auto vx_sample=sample_retail_armory_smoke_range(RetailArmorySmokeRange::velocity_x,random,policy,failure);if(!vx_sample)return std::nullopt;
 std::uint32_t vx=word(*vx_sample);
 auto vy_sample=sample_retail_armory_smoke_range(RetailArmorySmokeRange::velocity_y,random,policy,failure);if(!vy_sample)return std::nullopt;
 std::uint32_t vy=word(*vy_sample);
 auto vz_sample=sample_retail_armory_smoke_range(RetailArmorySmokeRange::velocity_z,random,policy,failure);if(!vz_sample)return std::nullopt;
 std::uint32_t vz=word(*vz_sample);
 auto size_sample=sample_retail_armory_smoke_range(RetailArmorySmokeRange::size,random,policy,failure);if(!size_sample)return std::nullopt;
 std::uint32_t size=word(*size_sample);
 auto rotation_sample=sample_retail_armory_smoke_range(RetailArmorySmokeRange::rotation,random,policy,failure);if(!rotation_sample)return std::nullopt;
 std::uint32_t rotation=word(*rotation_sample);
 return RetailArmorySmokeParticle{{value(px),value(py),value(pz)},{value(vx),value(vy),value(vz)},value(size),value(rotation),value(0),{110,76,61,255},0};
}
std::optional<RetailArmorySmokeParticleUpdate> advance_retail_armory_smoke_particle(RetailArmorySmokeParticle p,float step,RetailArmorySmokeNumericPolicy policy,RetailArmorySmokeProgramFailure& failure) noexcept {
 if(!policy_bound(policy,failure))return std::nullopt;
 if(!finite_point(p.position)||!finite_point(p.velocity)||!finite_field(p.size)||!finite_field(p.rotation)||!finite_field(p.age)||!finite_field(step))return refuse(failure,RetailArmorySmokeProgramError::invalid_value,"smoke finite normal-or-zero particle/step");
 if(p.age<0||step<0||p.size<0||p.uv_frame>5)return refuse(failure,RetailArmorySmokeProgramError::unadmitted_domain,"fixed smoke nonnegative age/step/size and UVframe");
 for(auto channel:p.rgba)if(channel>255u)return refuse(failure,RetailArmorySmokeProgramError::unadmitted_domain,"smoke RGBA8 channels");
 std::uint32_t age,px,py,pz,size,increment,fade,alpha;

    { // Ordered stored field arithmetic, source 2E6B0C AGE FIRST.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.age), right=(word(step));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E6B0C AGE FIRST finite result");
      age=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 std::uint32_t accumulator_x=(word(p.position.x)&0x7fffffffu)?word(p.position.x):0u;

    { // Ordered stored field arithmetic, source 2E6534..6558 position x.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=accumulator_x, factor_a=word(p.velocity.x),factor_b=word(step);
      const auto le=(left>>23)&255u,ae=(factor_a>>23)&255u,be=(factor_b>>23)&255u;
      Term a{left&0x80000000u,int(le),le?((left&0x7fffffu)|0x800000u):0u};
      Term b{(factor_a^factor_b)&0x80000000u,0,0};
      if(ae&&be){
        std::uint64_t product=std::uint64_t((factor_a&0x7fffffu)|0x800000u)*((factor_b&0x7fffffu)|0x800000u)-((((factor_b&0x7fffffu)|0x800000u)>>1)&1u);
        b.exponent=int(ae)+int(be)-127;
        if(product>>47){product>>=24;++b.exponent;}else product>>=23;
        b.magnitude=std::uint32_t(product);
      }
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E6534..6558 position x finite result");
      px=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 std::uint32_t accumulator_y=(word(p.position.y)&0x7fffffffu)?word(p.position.y):0u;

    { // Ordered stored field arithmetic, source 2E6534..6558 position y.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=accumulator_y, factor_a=word(p.velocity.y),factor_b=word(step);
      const auto le=(left>>23)&255u,ae=(factor_a>>23)&255u,be=(factor_b>>23)&255u;
      Term a{left&0x80000000u,int(le),le?((left&0x7fffffu)|0x800000u):0u};
      Term b{(factor_a^factor_b)&0x80000000u,0,0};
      if(ae&&be){
        std::uint64_t product=std::uint64_t((factor_a&0x7fffffu)|0x800000u)*((factor_b&0x7fffffu)|0x800000u)-((((factor_b&0x7fffffu)|0x800000u)>>1)&1u);
        b.exponent=int(ae)+int(be)-127;
        if(product>>47){product>>=24;++b.exponent;}else product>>=23;
        b.magnitude=std::uint32_t(product);
      }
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E6534..6558 position y finite result");
      py=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 std::uint32_t accumulator_z=(word(p.position.z)&0x7fffffffu)?word(p.position.z):0u;

    { // Ordered stored field arithmetic, source 2E6534..6558 position z.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=accumulator_z, factor_a=word(p.velocity.z),factor_b=word(step);
      const auto le=(left>>23)&255u,ae=(factor_a>>23)&255u,be=(factor_b>>23)&255u;
      Term a{left&0x80000000u,int(le),le?((left&0x7fffffu)|0x800000u):0u};
      Term b{(factor_a^factor_b)&0x80000000u,0,0};
      if(ae&&be){
        std::uint64_t product=std::uint64_t((factor_a&0x7fffffu)|0x800000u)*((factor_b&0x7fffffu)|0x800000u)-((((factor_b&0x7fffffu)|0x800000u)>>1)&1u);
        b.exponent=int(ae)+int(be)-127;
        if(product>>47){product>>=24;++b.exponent;}else product>>=23;
        b.magnitude=std::uint32_t(product);
      }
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E6534..6558 position z finite result");
      pz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 2E6BA0 actual authored size literal ordered game product.
      const std::uint32_t left=0x3C75C290u,right=word(step);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)increment=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E6BA0 actual authored size literal finite product");
        increment=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 2E6BB4 size.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.size), right=(increment);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E6BB4 size finite result");
      size=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 2E6970 age-minus18.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=age, right=(0x41900000u)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E6970 age-minus18 finite result");
      fade=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if(value(fade)<=0)fade=0;else if(value(fade)>6)fade=0x40C00000u;

    { // Ordered stored field arithmetic, source 2E6984 alpha255-minus-fade42.5.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x437F0000u, factor_a=fade,factor_b=0x422A0000u;
      const auto le=(left>>23)&255u,ae=(factor_a>>23)&255u,be=(factor_b>>23)&255u;
      Term a{left&0x80000000u,int(le),le?((left&0x7fffffu)|0x800000u):0u};
      Term b{((factor_a^factor_b)&0x80000000u)^0x80000000u,0,0};
      if(ae&&be){
        std::uint64_t product=std::uint64_t((factor_a&0x7fffffu)|0x800000u)*((factor_b&0x7fffffu)|0x800000u)-((((factor_b&0x7fffffu)|0x800000u)>>1)&1u);
        b.exponent=int(ae)+int(be)-127;
        if(product>>47){product>>=24;++b.exponent;}else product>>=23;
        b.magnitude=std::uint32_t(product);
      }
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E6984 alpha255-minus-fade42.5 finite result");
      alpha=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 const auto ae=(alpha>>23)&255u;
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

    { // Ordered stored field arithmetic, source 2E286C duration remainder.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x40000000u, right=(word(p.elapsed))^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E286C duration remainder finite result");
      effective=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 if(value(effective)<=step)elapsed=0x40000000u;
 else{

    { // Ordered stored field arithmetic, source 2E287C elapsed.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.elapsed), right=(word(step));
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E287C elapsed finite result");
      elapsed=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 effective=word(step);
 }

    { // Ordered stored field arithmetic, source 2E2898 cumulative time.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=word(p.emitted_time), right=(effective);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E2898 cumulative time finite result");
      emitted_time=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 const auto carry=(word(p.emission_carry)&0x7fffffffu)?word(p.emission_carry):0u;

    { // Ordered stored field arithmetic, source 2E2904/2908 carry+rate1*effective.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=carry, factor_a=0x3F800000u,factor_b=effective;
      const auto le=(left>>23)&255u,ae=(factor_a>>23)&255u,be=(factor_b>>23)&255u;
      Term a{left&0x80000000u,int(le),le?((left&0x7fffffu)|0x800000u):0u};
      Term b{(factor_a^factor_b)&0x80000000u,0,0};
      if(ae&&be){
        std::uint64_t product=std::uint64_t((factor_a&0x7fffffu)|0x800000u)*((factor_b&0x7fffffu)|0x800000u)-((((factor_b&0x7fffffu)|0x800000u)>>1)&1u);
        b.exponent=int(ae)+int(be)-127;
        if(product>>47){product>>=24;++b.exponent;}else product>>=23;
        b.magnitude=std::uint32_t(product);
      }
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E2904/2908 carry+rate1*effective finite result");
      combined=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 // Fixed duration means effective in[0,2] and carry in(-1,epsilon], hence
 // combined in(-1,2+epsilon]. Source CVTtruncate yields only0,1or2.
 const auto total=value(combined);std::int32_t count=total>=2?2:total>=1?1:0;
 const auto integer=word(static_cast<float>(count));

    { // Ordered stored field arithmetic, source 2E2920 source carryfraction.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=combined, right=(integer)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E2920 source carryfraction finite result");
      fraction=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 if(value(fraction)>value(0x3727C5ACu)){++count;

    { // Ordered stored field arithmetic, source 2E2944 ceil-minus1 carry.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=fraction, right=(0x3F800000u)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"2E2944 ceil-minus1 carry finite result");
      fraction=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 }
 if(count<0||count>3)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"smoke bounded birth budget");
 p.elapsed=value(elapsed);p.emitted_time=value(emitted_time);p.emission_carry=value(fraction);
 const auto budget=std::uint32_t(count)<available?std::uint32_t(count):available;
 return RetailArmorySmokeEmissionProgress{p,budget,p.elapsed>=2};
}
} // namespace mka::retail
