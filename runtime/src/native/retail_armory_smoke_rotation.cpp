#include "mka/retail_armory_smoke_rotation.hpp"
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

    { // 26DD80/90 signed reduced phase ordered game product.
      const std::uint32_t left=folded_float,right=signed_step;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)reduced=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DD80/90 signed reduced phase finite product");
        reduced=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 26DDB4 square ordered game product.
      const std::uint32_t left=reduced,right=reduced;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)square=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DDB4 square finite product");
        square=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 26DDCC sine polynomial ordered game product.
      const std::uint32_t left=0xB9491414u,right=square;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sine_polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DDCC sine polynomial finite product");
        sine_polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 26DDD8.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=sine_polynomial, right=(0x3C088889u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DDD8 finite result");
      sine_polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 26DDE8 cosine polynomial ordered game product.
      const std::uint32_t left=0xBAAE3D41u,right=square;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)cosine_polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DDE8 cosine polynomial finite product");
        cosine_polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 26DDF4.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=cosine_polynomial, right=(0x3D2AAAABu);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DDF4 finite result");
      cosine_polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 26DE00 ordered game product.
      const std::uint32_t left=sine_polynomial,right=square;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sine_polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DE00 finite product");
        sine_polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 26DE0C.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=sine_polynomial, right=(0xBE2AAAABu);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DE0C finite result");
      sine_polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 26DE10 ordered game product.
      const std::uint32_t left=cosine_polynomial,right=square;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)cosine_polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DE10 finite product");
        cosine_polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 26DE1C.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=cosine_polynomial, right=(0xBF000000u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DE1C finite result");
      cosine_polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 26DE20 ordered game product.
      const std::uint32_t left=sine_polynomial,right=square;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sine_polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DE20 finite product");
        sine_polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 26DE2C.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=sine_polynomial, right=(0x3F800000u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DE2C finite result");
      sine_polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 26DE30 ordered game product.
      const std::uint32_t left=cosine_polynomial,right=square;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)cosine_polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DE30 finite product");
        cosine_polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 26DE34 ordered game product.
      const std::uint32_t left=sine_polynomial,right=reduced;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sine=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DE34 finite product");
        sine=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 26DE3C JRbranch delay.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=cosine_polynomial, right=(0x3F800000u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmorySmokeProgramError::numeric_bounds,"26DE3C JRbranch delay finite result");
      cosine=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
 if(((phase<<1)^phase)&0x80000u)cosine^=0x80000000u;
 return RetailArmorySmokeRotation{value(sine),value(cosine)};
}
}
