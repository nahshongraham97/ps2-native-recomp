#include "mka/retail_armory_rocks_transform.hpp"
#include <array>
#include <bit>
#include <limits>
namespace mka::retail {
static_assert(sizeof(float)==4&&std::numeric_limits<float>::is_iec559&&std::numeric_limits<float>::digits==24);
namespace {
float value(std::uint32_t x) noexcept{return std::bit_cast<float>(x);}
std::uint32_t word(float x) noexcept{return std::bit_cast<std::uint32_t>(x);}
bool finite_field(float x) noexcept {const auto a=word(x)&0x7fffffffu;return !a||((a>>23)!=0&&(a>>23)!=255);}
bool point_finite(RetailRendererPoint3 p) noexcept{return finite_field(p.x)&&finite_field(p.y)&&finite_field(p.z);}
std::nullopt_t refuse(RetailArmoryRocksMotionFailure& f,RetailArmoryRocksMotionError k,const char* op) noexcept{f.kind=k;f.operation=op;return std::nullopt;}
struct RockAngleComponents{std::uint32_t sine,cosine;};
// Fixed polynomial and compensation graph from the source reduced sine kernel.
std::optional<std::uint32_t> reduced_rock_sine(std::uint32_t x,std::uint32_t tail,bool compensated,RetailArmoryRocksMotionFailure& failure) noexcept {
 if((x&0x7fffffffu)<=0x31ffffffu)return x;
    std::uint32_t square,cube,polynomial,scalar_work_a,scalar_work_b,result;

    { // 120C44 ordered game product.
      const std::uint32_t left=x,right=x;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)square=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120C44 finite product");
        square=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 120C60 ordered game product.
      const std::uint32_t left=square,right=x;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)cube=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120C60 finite product");
        cube=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 120C58 ordered game product.
      const std::uint32_t left=square,right=0x2F2EC9D2u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120C58 finite product");
        polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 120C polynomial coefficient 0.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=polynomial, right=(0xB2D72F34u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120C polynomial coefficient 0 finite result");
      polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 120C polynomial stage 0 ordered game product.
      const std::uint32_t left=square,right=polynomial;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120C polynomial stage 0 finite product");
        polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 120C polynomial coefficient 1.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=polynomial, right=(0x3638EF1Au);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120C polynomial coefficient 1 finite result");
      polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 120C polynomial stage 1 ordered game product.
      const std::uint32_t left=square,right=polynomial;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120C polynomial stage 1 finite product");
        polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 120C polynomial coefficient 2.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=polynomial, right=(0xB9500D01u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120C polynomial coefficient 2 finite result");
      polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 120C polynomial stage 2 ordered game product.
      const std::uint32_t left=square,right=polynomial;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120C polynomial stage 2 finite product");
        polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 120C polynomial coefficient 3.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=polynomial, right=(0x3C088889u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120C polynomial coefficient 3 finite result");
      polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if(!compensated){

    { // 120CAC ordered game product.
      const std::uint32_t left=square,right=polynomial;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120CAC finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 120CBC.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(0xBE2AAAAAu);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120CBC finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 120CC0 ordered game product.
      const std::uint32_t left=cube,right=scalar_work_a;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120CC0 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 120CC8.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=x, right=(scalar_work_a);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120CC8 finite result");
      result=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }else{

    { // 120CD8 ordered game product.
      const std::uint32_t left=tail,right=0x3F000000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120CD8 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 120CE0.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, factor_a=cube,factor_b=polynomial;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120CE0 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 120CEC ordered game product.
      const std::uint32_t left=square,right=scalar_work_a;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120CEC finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 120CF0.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(tail)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120CF0 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 120CF4.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, factor_a=cube,factor_b=0xBE2AAAAAu;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120CF4 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 120CF8.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=x, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120CF8 finite result");
      result=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }return result;
}
// Fixed polynomial and correction graph from the source reduced cosine.
std::optional<std::uint32_t> reduced_rock_cosine(std::uint32_t x,std::uint32_t tail,RetailArmoryRocksMotionFailure& failure) noexcept {
 const auto magnitude=x&0x7fffffffu;if(magnitude<=0x31ffffffu)return 0x3F800000u;
    std::uint32_t square,polynomial,scalar_work_a,scalar_work_b,correction,result;

    { // 1202D8 ordered game product.
      const std::uint32_t left=x,right=x;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)square=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202D8 finite product");
        square=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1202F4 ordered game product.
      const std::uint32_t left=square,right=0xAD47D74Eu;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202F4 finite product");
        polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1202 cosine coefficient 0.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=polynomial, right=(0x310F74F5u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202 cosine coefficient 0 finite result");
      polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1202 cosine stage 0 ordered game product.
      const std::uint32_t left=square,right=polynomial;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202 cosine stage 0 finite product");
        polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1202 cosine coefficient 1.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=polynomial, right=(0xB493F27Bu);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202 cosine coefficient 1 finite result");
      polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1202 cosine stage 1 ordered game product.
      const std::uint32_t left=square,right=polynomial;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202 cosine stage 1 finite product");
        polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1202 cosine coefficient 2.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=polynomial, right=(0x37D00D00u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202 cosine coefficient 2 finite result");
      polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1202 cosine stage 2 ordered game product.
      const std::uint32_t left=square,right=polynomial;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202 cosine stage 2 finite product");
        polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1202 cosine coefficient 3.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=polynomial, right=(0xBAB60B60u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202 cosine coefficient 3 finite result");
      polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1202 cosine stage 3 ordered game product.
      const std::uint32_t left=square,right=polynomial;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202 cosine stage 3 finite product");
        polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1202 cosine coefficient 4.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=polynomial, right=(0x3D2AAAAAu);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202 cosine coefficient 4 finite result");
      polynomial=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1202 cosine stage 4 ordered game product.
      const std::uint32_t left=square,right=polynomial;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)polynomial=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1202 cosine stage 4 finite product");
        polynomial=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 120364/1203AC ordered game product.
      const std::uint32_t left=square,right=polynomial;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120364/1203AC finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 12036C/1203D0.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, factor_a=x,factor_b=tail;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"12036C/1203D0 finite result");
      correction=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 12037C/1203C0 ordered game product.
      const std::uint32_t left=square,right=0x3F000000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"12037C/1203C0 finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }
    if(magnitude<=0x3E999999u){

    { // Ordered stored field arithmetic, source 120380.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_b, right=(correction)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"120380 finite result");
      scalar_work_b=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 12038C.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(scalar_work_b)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"12038C finite result");
      result=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }else{
    const std::uint32_t quarter=magnitude<=0x3F480000u?magnitude-0x1000000u:0x3E900000u;

    { // Ordered stored field arithmetic, source 1203CC.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_b, right=(quarter)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1203CC finite result");
      scalar_work_b=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1203D8.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_b, right=(correction)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1203D8 finite result");
      scalar_work_b=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1203DC.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(quarter)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1203DC finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1203E0.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(scalar_work_b)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1203E0 finite result");
      result=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }return result;
}
// Degree production and source small/medium quadrant reduction, not host trig.
std::optional<RockAngleComponents> rock_angle_components(float degrees,RetailArmoryRocksMotionFailure& failure) noexcept {
    std::uint32_t radian,head,tail,scalar_work_a,scalar_work_b,r,w,multiple,estimate,refined;

    { // 1A06D8 degree second operand ordered game product.
      const std::uint32_t left=0x3C8EFA35u,right=word(degrees);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)radian=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A06D8 degree second operand finite product");
        radian=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }
    const auto magnitude=radian&0x7fffffffu;
    if(magnitude>=0x43490F81u)return refuse(failure,RetailArmoryRocksMotionError::unadmitted_domain,"rocks large-angle reduction unbound");
    int quadrant=0;bool compensated=false;
    if(magnitude<=0x3F490FD8u){head=radian;tail=0;}
    else if(magnitude<=0x4016CBE3u){
      compensated=true;const bool negative=(radian>>31)!=0;quadrant=negative?-1:1;
    if(!negative){

    { // Ordered stored field arithmetic, source 11F2B0.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=radian, right=(0x3FC90F80u)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F2B0 finite result");
      r=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }else{

    { // Ordered stored field arithmetic, source 11F324.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=radian, right=(0x3FC90F80u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F324 finite result");
      r=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }
    w=0x37354442u;
    if((magnitude&0xfffffff0u)==0x3FC90FD0u){
      if(!negative){

    { // Ordered stored field arithmetic, source 11F300.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(0x373543FFu)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F300 finite result");
      r=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
      }else{

    { // Ordered stored field arithmetic, source 11F370.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(0x373543FFu);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F370 finite result");
      r=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
      }w=0x2E85A308u;
    }
    if(!negative){

    { // Ordered stored field arithmetic, source 11F2C8.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(w)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F2C8 finite result");
      head=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F2D4.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(head)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F2D4 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F2DC.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(w)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F2DC finite result");
      tail=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }else{

    { // Ordered stored field arithmetic, source 11F33C.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(w);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F33C finite result");
      head=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F348.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(head)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F348 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F354.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(w);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F354 finite result");
      tail=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }
    }else{compensated=true;

    { // 11F3B8 ordered game product.
      const std::uint32_t left=magnitude,right=0x3F22F984u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)estimate=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F3B8 finite product");
        estimate=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 11F3C8.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=estimate, right=(0x3F000000u);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F3C8 finite result");
      estimate=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    // Positive estimate <129: exact source truncation, then exact small-int conversion.
    const auto estimate_exponent=(estimate>>23)&255u;
    if(estimate_exponent<127u||estimate_exponent>134u)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"rocks reduction quadrant bounds");
    const auto n=((estimate&0x7fffffu)|0x800000u)>>(150u-estimate_exponent);
    if(!n||n>128u)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"rocks reduction quadrant");
    multiple=word(static_cast<float>(n));quadrant=int(n);

    { // 11F3E8 ordered game product.
      const std::uint32_t left=multiple,right=0x3FC90F80u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F3E8 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 11F3EC ordered game product.
      const std::uint32_t left=multiple,right=0x37354442u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)w=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F3EC finite product");
        w=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 11F3F4.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=magnitude, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F3F4 finite result");
      r=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F418/448.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(w)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F418/448 finite result");
      head=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    constexpr std::array<std::uint32_t,32> multiples_head{{0x3FC90F00u,0x40490F00u,0x4096CB00u,0x40C90F00u,0x40FB5300u,0x4116CB00u,0x412FED00u,0x41490F00u,0x41623100u,0x417B5300u,0x418A3A00u,0x4196CB00u,0x41A35C00u,0x41AFED00u,0x41BC7E00u,0x41C90F00u,0x41D5A000u,0x41E23100u,0x41EEC200u,0x41FB5300u,0x4203F200u,0x420A3A00u,0x42108300u,0x4216CB00u,0x421D1400u,0x42235C00u,0x4229A500u,0x422FED00u,0x42363600u,0x423C7E00u,0x4242C700u,0x42490F00u}};
    if(n>=32u||(magnitude&0xffffff00u)==multiples_head[n-1]){
      const int original_exponent=int(magnitude>>23);
      if(original_exponent-int((head>>23)&255u)>8){
    refined=r;

    { // 11F488 ordered game product.
      const std::uint32_t left=multiple,right=0x373543FFu;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F488 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 11F48C ordered game product.
      const std::uint32_t left=multiple,right=0x2E85A308u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F48C finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 11F490.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F490 finite result");
      r=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F494.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=refined, right=(r)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F494 finite result");
      w=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F498.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=w, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F498 finite result");
      w=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F49C.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_b, right=(w)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F49C finite result");
      w=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F4A0.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(w)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F4A0 finite result");
      head=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if(original_exponent-int((head>>23)&255u)>25){refined=r;

    { // 11F4DC ordered game product.
      const std::uint32_t left=multiple,right=0x2E85A300u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F4DC finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 11F4E0 ordered game product.
      const std::uint32_t left=multiple,right=0x248D3131u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F4E0 finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 11F4E4.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F4E4 finite result");
      r=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F4E8.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=refined, right=(r)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F4E8 finite result");
      w=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F4EC.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=w, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F4EC finite result");
      w=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F4F0.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_b, right=(w)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F4F0 finite result");
      w=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F4F4.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(w)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F4F4 finite result");
      head=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    }}}

    { // Ordered stored field arithmetic, source 11F424.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=r, right=(head)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F424 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 11F428.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(w)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"11F428 finite result");
      tail=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    if(radian>>31){head^=0x80000000u;tail^=0x80000000u;quadrant=-quadrant;}
    }
    auto sine=reduced_rock_sine(head,tail,compensated,failure);if(!sine)return std::nullopt;
    auto cosine=reduced_rock_cosine(head,tail,failure);if(!cosine)return std::nullopt;
    switch(unsigned(quadrant)&3u){
      case 0:return RockAngleComponents{*sine,*cosine};
      case 1:return RockAngleComponents{*cosine,*sine^0x80000000u};
      case 2:return RockAngleComponents{*sine^0x80000000u,*cosine^0x80000000u};
      default:return RockAngleComponents{*cosine^0x80000000u,*sine};
    }
}
struct RockBasisWords{std::uint32_t xx,xy,xz,yx,yy,yz,zx,zy,zz;};
std::optional<RockBasisWords> rock_rotation_x(RockAngleComponents angle,RetailArmoryRocksMotionFailure& failure) noexcept {
    RockBasisWords basis;
    std::uint32_t t,scalar_work_a,scalar_work_b,ab,bc,ca,sa,sb,sc;

    { // Ordered stored field arithmetic, source 1A0770 one-minus-cosine.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(angle.cosine)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0770 one-minus-cosine finite result");
      t=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A0500/52C/540.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, factor_a=0x3F800000u,factor_b=0x3F800000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0500/52C/540 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0504/530/544 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0504/530/544 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0508/534/548.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0508/534/548 finite result");
      basis.xx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A0500/52C/540.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, factor_a=0x00000000u,factor_b=0x00000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0500/52C/540 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0504/530/544 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0504/530/544 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0508/534/548.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0508/534/548 finite result");
      basis.yy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A0500/52C/540.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, factor_a=0x00000000u,factor_b=0x00000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0500/52C/540 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0504/530/544 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0504/530/544 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0508/534/548.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0508/534/548 finite result");
      basis.zz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0550/558/55C ordered game product.
      const std::uint32_t left=0x00000000u,right=0x00000000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0550/558/55C finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0554/560/564 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)bc=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0554/560/564 finite product");
        bc=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0550/558/55C ordered game product.
      const std::uint32_t left=0x3F800000u,right=0x00000000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0550/558/55C finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0554/560/564 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)ab=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0554/560/564 finite product");
        ab=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0550/558/55C ordered game product.
      const std::uint32_t left=0x00000000u,right=0x3F800000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0550/558/55C finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0554/560/564 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)ca=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0554/560/564 finite product");
        ca=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0514/568/574 ordered game product.
      const std::uint32_t left=0x3F800000u,right=angle.sine;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sa=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0514/568/574 finite product");
        sa=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0514/568/574 ordered game product.
      const std::uint32_t left=0x00000000u,right=angle.sine;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sb=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0514/568/574 finite product");
        sb=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0514/568/574 ordered game product.
      const std::uint32_t left=0x00000000u,right=angle.sine;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sc=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0514/568/574 finite product");
        sc=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A056C..599 xy.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ab, right=(sc);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 xy finite result");
      basis.xy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 yx.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ab, right=(sc)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 yx finite result");
      basis.yx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 xz.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ca, right=(sb)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 xz finite result");
      basis.xz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 zx.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ca, right=(sb);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 zx finite result");
      basis.zx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 yz.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=bc, right=(sa);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 yz finite result");
      basis.yz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 zy.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=bc, right=(sa)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 zy finite result");
      basis.zy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    return basis;
}
std::optional<RockBasisWords> rock_rotation_z(RockAngleComponents angle,RetailArmoryRocksMotionFailure& failure) noexcept {
    RockBasisWords basis;
    std::uint32_t t,scalar_work_a,scalar_work_b,ab,bc,ca,sa,sb,sc;

    { // Ordered stored field arithmetic, source 1A0770 one-minus-cosine.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(angle.cosine)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0770 one-minus-cosine finite result");
      t=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A0500/52C/540.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, factor_a=0x00000000u,factor_b=0x00000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0500/52C/540 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0504/530/544 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0504/530/544 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0508/534/548.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0508/534/548 finite result");
      basis.xx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A0500/52C/540.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, factor_a=0x00000000u,factor_b=0x00000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0500/52C/540 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0504/530/544 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0504/530/544 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0508/534/548.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0508/534/548 finite result");
      basis.yy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A0500/52C/540.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, factor_a=0x3F800000u,factor_b=0x3F800000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0500/52C/540 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0504/530/544 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0504/530/544 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0508/534/548.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0508/534/548 finite result");
      basis.zz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0550/558/55C ordered game product.
      const std::uint32_t left=0x00000000u,right=0x3F800000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0550/558/55C finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0554/560/564 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)bc=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0554/560/564 finite product");
        bc=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0550/558/55C ordered game product.
      const std::uint32_t left=0x00000000u,right=0x00000000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0550/558/55C finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0554/560/564 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)ab=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0554/560/564 finite product");
        ab=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0550/558/55C ordered game product.
      const std::uint32_t left=0x3F800000u,right=0x00000000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0550/558/55C finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0554/560/564 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)ca=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0554/560/564 finite product");
        ca=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0514/568/574 ordered game product.
      const std::uint32_t left=0x00000000u,right=angle.sine;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sa=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0514/568/574 finite product");
        sa=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0514/568/574 ordered game product.
      const std::uint32_t left=0x00000000u,right=angle.sine;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sb=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0514/568/574 finite product");
        sb=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0514/568/574 ordered game product.
      const std::uint32_t left=0x3F800000u,right=angle.sine;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sc=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0514/568/574 finite product");
        sc=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A056C..599 xy.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ab, right=(sc);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 xy finite result");
      basis.xy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 yx.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ab, right=(sc)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 yx finite result");
      basis.yx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 xz.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ca, right=(sb)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 xz finite result");
      basis.xz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 zx.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ca, right=(sb);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 zx finite result");
      basis.zx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 yz.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=bc, right=(sa);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 yz finite result");
      basis.yz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 zy.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=bc, right=(sa)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 zy finite result");
      basis.zy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    return basis;
}
std::optional<RockBasisWords> rock_rotation_y(RockAngleComponents angle,RetailArmoryRocksMotionFailure& failure) noexcept {
    RockBasisWords basis;
    std::uint32_t t,scalar_work_a,scalar_work_b,ab,bc,ca,sa,sb,sc;

    { // Ordered stored field arithmetic, source 1A0770 one-minus-cosine.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(angle.cosine)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0770 one-minus-cosine finite result");
      t=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A0500/52C/540.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, factor_a=0x00000000u,factor_b=0x00000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0500/52C/540 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0504/530/544 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0504/530/544 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0508/534/548.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0508/534/548 finite result");
      basis.xx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A0500/52C/540.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, factor_a=0x3F800000u,factor_b=0x3F800000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0500/52C/540 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0504/530/544 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0504/530/544 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0508/534/548.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0508/534/548 finite result");
      basis.yy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A0500/52C/540.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, factor_a=0x00000000u,factor_b=0x00000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0500/52C/540 finite result");
      scalar_work_a=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0504/530/544 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0504/530/544 finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0508/534/548.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=0x3F800000u, right=(scalar_work_a)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0508/534/548 finite result");
      basis.zz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0550/558/55C ordered game product.
      const std::uint32_t left=0x3F800000u,right=0x00000000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0550/558/55C finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0554/560/564 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)bc=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0554/560/564 finite product");
        bc=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0550/558/55C ordered game product.
      const std::uint32_t left=0x00000000u,right=0x3F800000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0550/558/55C finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0554/560/564 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)ab=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0554/560/564 finite product");
        ab=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0550/558/55C ordered game product.
      const std::uint32_t left=0x00000000u,right=0x00000000u;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0550/558/55C finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0554/560/564 ordered game product.
      const std::uint32_t left=scalar_work_a,right=t;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)ca=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0554/560/564 finite product");
        ca=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0514/568/574 ordered game product.
      const std::uint32_t left=0x00000000u,right=angle.sine;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sa=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0514/568/574 finite product");
        sa=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0514/568/574 ordered game product.
      const std::uint32_t left=0x3F800000u,right=angle.sine;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sb=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0514/568/574 finite product");
        sb=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0514/568/574 ordered game product.
      const std::uint32_t left=0x00000000u,right=angle.sine;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)sc=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0514/568/574 finite product");
        sc=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A056C..599 xy.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ab, right=(sc);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 xy finite result");
      basis.xy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 yx.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ab, right=(sc)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 yx finite result");
      basis.yx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 xz.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ca, right=(sb)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 xz finite result");
      basis.xz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 zx.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=ca, right=(sb);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 zx finite result");
      basis.zx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 yz.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=bc, right=(sa);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 yz finite result");
      basis.yz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // Ordered stored field arithmetic, source 1A056C..599 zy.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=bc, right=(sa)^0x80000000u;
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A056C..599 zy finite result");
      basis.zy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    return basis;
}
std::optional<RockBasisWords> compose_rock_rotation(const RockBasisWords& next,const RockBasisWords& prior,RetailArmoryRocksMotionFailure& failure) noexcept {
 RockBasisWords result;
    std::uint32_t scalar_work_a,scalar_work_b,stage;

    { // 1A0440 first composition term ordered game product.
      const std::uint32_t left=prior.xx,right=next.xx;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 first composition term finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0440 second composition term ordered game product.
      const std::uint32_t left=prior.yx,right=next.xy;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 second composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition sum finite result");
      stage=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 third composition term ordered game product.
      const std::uint32_t left=prior.zx,right=next.xz;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 third composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=stage, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition sum finite result");
      result.xx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 first composition term ordered game product.
      const std::uint32_t left=prior.xy,right=next.xx;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 first composition term finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0440 second composition term ordered game product.
      const std::uint32_t left=prior.yy,right=next.xy;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 second composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition sum finite result");
      stage=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 third composition term ordered game product.
      const std::uint32_t left=prior.zy,right=next.xz;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 third composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=stage, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition sum finite result");
      result.xy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 first composition term ordered game product.
      const std::uint32_t left=prior.xz,right=next.xx;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 first composition term finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0440 second composition term ordered game product.
      const std::uint32_t left=prior.yz,right=next.xy;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 second composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition sum finite result");
      stage=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 third composition term ordered game product.
      const std::uint32_t left=prior.zz,right=next.xz;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 third composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=stage, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition sum finite result");
      result.xz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 first composition term ordered game product.
      const std::uint32_t left=prior.xx,right=next.yx;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 first composition term finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0440 second composition term ordered game product.
      const std::uint32_t left=prior.yx,right=next.yy;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 second composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition sum finite result");
      stage=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 third composition term ordered game product.
      const std::uint32_t left=prior.zx,right=next.yz;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 third composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=stage, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition sum finite result");
      result.yx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 first composition term ordered game product.
      const std::uint32_t left=prior.xy,right=next.yx;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 first composition term finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0440 second composition term ordered game product.
      const std::uint32_t left=prior.yy,right=next.yy;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 second composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition sum finite result");
      stage=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 third composition term ordered game product.
      const std::uint32_t left=prior.zy,right=next.yz;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 third composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=stage, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition sum finite result");
      result.yy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 first composition term ordered game product.
      const std::uint32_t left=prior.xz,right=next.yx;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 first composition term finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0440 second composition term ordered game product.
      const std::uint32_t left=prior.yz,right=next.yy;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 second composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition sum finite result");
      stage=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 third composition term ordered game product.
      const std::uint32_t left=prior.zz,right=next.yz;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 third composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=stage, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition sum finite result");
      result.yz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 first composition term ordered game product.
      const std::uint32_t left=prior.xx,right=next.zx;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 first composition term finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0440 second composition term ordered game product.
      const std::uint32_t left=prior.yx,right=next.zy;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 second composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition sum finite result");
      stage=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 third composition term ordered game product.
      const std::uint32_t left=prior.zx,right=next.zz;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 third composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=stage, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition sum finite result");
      result.zx=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 first composition term ordered game product.
      const std::uint32_t left=prior.xy,right=next.zx;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 first composition term finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0440 second composition term ordered game product.
      const std::uint32_t left=prior.yy,right=next.zy;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 second composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition sum finite result");
      stage=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 third composition term ordered game product.
      const std::uint32_t left=prior.zy,right=next.zz;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 third composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=stage, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition sum finite result");
      result.zy=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 first composition term ordered game product.
      const std::uint32_t left=prior.xz,right=next.zx;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_a=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 first composition term finite product");
        scalar_work_a=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0440 second composition term ordered game product.
      const std::uint32_t left=prior.yz,right=next.zy;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 second composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=scalar_work_a, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 second composition sum finite result");
      stage=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }

    { // 1A0440 third composition term ordered game product.
      const std::uint32_t left=prior.zz,right=next.zz;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)scalar_work_b=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition term finite product");
        scalar_work_b=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // Ordered stored field arithmetic, source 1A0440 third composition sum.
      struct Term { std::uint32_t sign; int exponent; std::uint32_t magnitude; };
      const std::uint32_t left=stage, right=(scalar_work_b);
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
      if(out.magnitude&&out.exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0440 third composition sum finite result");
      result.zz=(!out.magnitude||out.exponent<=0)?out.sign:out.sign|(std::uint32_t(out.exponent)<<23)|(out.magnitude&0x7fffffu);
    }
    return result;
}
} // namespace
std::optional<RetailRendererMatrixValue> evaluate_retail_armory_rock_pose(
 const RetailArmoryRockPoseIntent& pose,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 failure={};
 if(policy!=RetailArmoryRocksMotionPolicy::retained_aot_finite)return refuse(failure,RetailArmoryRocksMotionError::unbound_policy,"rocks transform numeric policy");
 if(!point_finite(pose.position)||!point_finite(pose.scale)||!finite_field(pose.angle_parameters_degrees.about_x)||!finite_field(pose.angle_parameters_degrees.about_z)||!finite_field(pose.angle_parameters_degrees.about_y))return refuse(failure,RetailArmoryRocksMotionError::invalid_value,"rocks transform finite normal-or-zero fields");
 if(pose.stage==RetailArmoryRockPoseStage::placement_reset){
  // This identity BASIS is source158050/1A0B30 mode0, not a missing-math fallback.
  return RetailRendererMatrixValue{{{1,0,0},{0,1,0},{0,0,1},pose.position},3};
 }
 if(pose.stage!=RetailArmoryRockPoseStage::scaled_euler)return refuse(failure,RetailArmoryRocksMotionError::unadmitted_domain,"rocks transform pose stage");
 const auto x=rock_angle_components(pose.angle_parameters_degrees.about_x,failure);if(!x)return std::nullopt;
 const auto z=rock_angle_components(pose.angle_parameters_degrees.about_z,failure);if(!z)return std::nullopt;
 const auto y=rock_angle_components(pose.angle_parameters_degrees.about_y,failure);if(!y)return std::nullopt;
 const auto rx=rock_rotation_x(*x,failure);if(!rx)return std::nullopt;
 const auto rz=rock_rotation_z(*z,failure);if(!rz)return std::nullopt;
 const auto ry=rock_rotation_y(*y,failure);if(!ry)return std::nullopt;
 const auto zx=compose_rock_rotation(*rz,*rx,failure);if(!zx)return std::nullopt;
 auto result=compose_rock_rotation(*ry,*zx,failure);if(!result)return std::nullopt;

    { // 1A0900 row scale second operand ordered game product.
      const std::uint32_t left=result->xx,right=word(pose.scale.x);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)result->xx=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0900 row scale second operand finite product");
        result->xx=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0900 row scale second operand ordered game product.
      const std::uint32_t left=result->xy,right=word(pose.scale.x);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)result->xy=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0900 row scale second operand finite product");
        result->xy=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0900 row scale second operand ordered game product.
      const std::uint32_t left=result->xz,right=word(pose.scale.x);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)result->xz=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0900 row scale second operand finite product");
        result->xz=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0900 row scale second operand ordered game product.
      const std::uint32_t left=result->yx,right=word(pose.scale.y);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)result->yx=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0900 row scale second operand finite product");
        result->yx=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0900 row scale second operand ordered game product.
      const std::uint32_t left=result->yy,right=word(pose.scale.y);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)result->yy=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0900 row scale second operand finite product");
        result->yy=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0900 row scale second operand ordered game product.
      const std::uint32_t left=result->yz,right=word(pose.scale.y);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)result->yz=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0900 row scale second operand finite product");
        result->yz=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0900 row scale second operand ordered game product.
      const std::uint32_t left=result->zx,right=word(pose.scale.z);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)result->zx=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0900 row scale second operand finite product");
        result->zx=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0900 row scale second operand ordered game product.
      const std::uint32_t left=result->zy,right=word(pose.scale.z);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)result->zy=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0900 row scale second operand finite product");
        result->zy=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }

    { // 1A0900 row scale second operand ordered game product.
      const std::uint32_t left=result->zz,right=word(pose.scale.z);
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)result->zz=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)-((((right&0x7fffffu)|0x800000u)>>1)&1u);
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"1A0900 row scale second operand finite product");
        result->zz=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }
 const auto position=RetailRendererPoint3{
  value((word(pose.position.x)&0x7fffffffu)?word(pose.position.x):0u),
  value((word(pose.position.y)&0x7fffffffu)?word(pose.position.y):0u),
  value((word(pose.position.z)&0x7fffffffu)?word(pose.position.z):0u)};
 return RetailRendererMatrixValue{{
  {value(result->xx),value(result->xy),value(result->xz)},
  {value(result->yx),value(result->yy),value(result->yz)},
  {value(result->zx),value(result->zy),value(result->zz)},position},0};
}
} // namespace mka::retail
