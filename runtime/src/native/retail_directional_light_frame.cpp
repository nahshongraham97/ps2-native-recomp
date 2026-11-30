#include "mka/retail_directional_light_frame.hpp"
#include <bit>
#include <cstdint>
#include <limits>
#include <utility>

namespace mka::retail {
namespace {
static_assert(sizeof(float)==4&&std::numeric_limits<float>::is_iec559);
constexpr std::uint32_t sign_bit=0x80000000u,abs_bits=0x7fffffffu;
std::uint32_t bits(float x) noexcept{return std::bit_cast<std::uint32_t>(x);}
float value(std::uint32_t x) noexcept{return std::bit_cast<float>(x);}
unsigned exponent(std::uint32_t x) noexcept{return (x>>23)&255u;}
std::uint32_t mantissa(std::uint32_t x) noexcept{return (x&0x7fffffu)|0x800000u;}
// Narrow finite render-math policy derived from the pinned scalar integer
// helper. Ingress bounds keep every reachable result below overflow and
// exclude exponent255/subnormal inputs. This is not a generic FP service.
std::uint32_t pack(std::uint32_t sign,int e,std::uint32_t m) noexcept {
    if(e>254)return sign|0x7f7fffffu; // Unreachable within the admitted domain.
    if(e<=0)return sign;
    return sign|(std::uint32_t(e)<<23)|(m&0x7fffffu);
}
std::uint32_t mul(std::uint32_t a,std::uint32_t b) noexcept {
    const auto sign=(a^b)&sign_bit;
    const int ea=int(exponent(a)),eb=int(exponent(b));
    if(!ea||!eb)return sign;
    std::uint64_t m=std::uint64_t(mantissa(a))*mantissa(b);
    int e=ea+eb-127;
    if(m>>47){m>>=24;++e;}else m>>=23;
    return pack(sign,e,std::uint32_t(m));
}
std::uint32_t add(std::uint32_t a,std::uint32_t b) noexcept {
    if(!exponent(a))a&=sign_bit;
    if(!exponent(b))b&=sign_bit;
    auto aa=a&abs_bits,ba=b&abs_bits;
    if(!ba)return aa?a:(a&b);
    if(!aa)return b;
    if(ba>aa){std::swap(a,b);std::swap(aa,ba);}
    int e=int(aa>>23);const int diff=e-int(ba>>23);
    std::uint32_t ma=mantissa(aa)<<1;
    const std::uint32_t mb=diff>25?0u:(mantissa(ba)<<1)>>diff;
    if((a^b)&sign_bit){
        ma-=mb;if(!ma)return 0;
        const int shift=std::countl_zero(ma)-7;ma<<=shift;e-=shift;
    }else{ma+=mb;if(ma&0x2000000u){ma>>=1;++e;}}
    return pack(a&sign_bit,e,ma>>1);
}
std::uint32_t truncate_to_word(std::uint32_t x) noexcept {
    const int e=int(exponent(x));if(e<=126)return 0;
    const int shift=e-150;const auto m=mantissa(x);
    const auto n=shift>=0?m<<shift:m>>-shift;
    return x&sign_bit?0u-n:n;
}
std::uint32_t exact_small_unsigned(std::uint32_t n) noexcept {
    if(!n)return 0;
    const unsigned lead=31u-std::countl_zero(n);
    return ((lead+127u)<<23)|((n<<(23u-lead))&0x7fffffu);
}
std::uint32_t maximum_produced() noexcept{return mul(0x36c90fdau,exact_small_unsigned(0xfffffu));}
bool finite_input(std::uint32_t x,RetailSceneLightingFailure& failure) noexcept {
    if(exponent(x)==255){failure={RetailSceneLightingError::invalid_value,"FrameBinding finite Euler input required"};return false;}
    if(!exponent(x)&&(x&0x7fffffu)){failure={RetailSceneLightingError::invalid_value,"FrameBinding subnormal Euler input outside bounded policy"};return false;}
    return true;
}
bool produced_input(std::uint32_t x,RetailSceneLightingFailure& failure) noexcept {
    if(!finite_input(x,failure))return false;
    if((x&sign_bit)||x>maximum_produced()){
        failure={RetailSceneLightingError::invalid_value,"FrameBinding produced Euler outside source quantization range"};return false;
    }
    return true;
}
struct SinCos{std::uint32_t sine,cosine;};
SinCos reduced_sin_cos(std::uint32_t angle) noexcept {
    const auto phase=truncate_to_word(mul(0x4822f983u,angle));
    auto folded=phase&0x3ffffu;if(phase&0x40000u)folded=0x40000u-folded;
    const auto t=mul(exact_small_unsigned(folded),(phase&0x80000u)?0xb6c90fdbu:0x36c90fdbu);
    const auto t2=mul(t,t);
    auto cosine=add(mul(add(mul(add(mul(0xbaae3d41u,t2),0x3d2aaaabu),t2),0xbf000000u),t2),0x3f800000u);
    if(((phase<<1)^phase)&0x80000u)cosine^=sign_bit;
    const auto sine=mul(add(mul(add(mul(add(mul(0xb9491414u,t2),0x3c088889u),t2),0xbe2aaaabu),t2),0x3f800000u),t);
    return {sine,cosine};
}
bool policy_bound(RetailDirectionalLightFramePolicy policy,RetailSceneLightingFailure& failure) noexcept {
    if(policy==RetailDirectionalLightFramePolicy::bounded_truncating_binary32)return true;
    failure={RetailSceneLightingError::unbound_frame,"FrameBinding numeric policy is unbound"};return false;
}
}

std::optional<RetailSceneDirectionalLightFrame> evaluate_retail_directional_light_frame(
    const std::array<float,3>& euler,RetailDirectionalLightEulerStage stage,
    RetailDirectionalLightFramePolicy policy,RetailSceneLightingFailure& failure) noexcept {
    return evaluate_retail_directional_light_frame(euler,stage,policy,
        RetailDirectionalLightFrameTopology::unparented_without_children,failure);
}
std::optional<RetailSceneDirectionalLightFrame> evaluate_retail_directional_light_frame(
    const std::array<float,3>& euler,RetailDirectionalLightEulerStage stage,
    RetailDirectionalLightFramePolicy policy,RetailDirectionalLightFrameTopology topology,
    RetailSceneLightingFailure& failure) noexcept {
    failure={};if(!policy_bound(policy,failure))return {};
    if(topology!=RetailDirectionalLightFrameTopology::unparented_without_children){
        failure={RetailSceneLightingError::unbound_frame,"FrameBinding unsupported parent or child topology"};return {};
    }
    if(stage!=RetailDirectionalLightEulerStage::authored&&stage!=RetailDirectionalLightEulerStage::normalized_snapshot){
        failure={RetailSceneLightingError::unbound_frame,"FrameBinding unsupported Euler input stage"};return {};
    }
    std::array<std::uint32_t,3> n{};
    for(unsigned i=0;i<3;++i){
        const auto x=bits(euler[i]);if(!finite_input(x,failure))return {};
        if(stage==RetailDirectionalLightEulerStage::normalized_snapshot){
            if(!produced_input(x,failure))return {};n[i]=x;
        }else{
            if(exponent(x)>141){failure={RetailSceneLightingError::invalid_value,"FrameBinding Euler quantization outside signed32 finite domain"};return {};}
            const auto scaled=mul(0x4822f986u,x);
            if(exponent(scaled)>=158){failure={RetailSceneLightingError::invalid_value,"FrameBinding Euler quantization outside signed32 finite domain"};return {};}
            const auto phase=truncate_to_word(scaled);
            n[i]=mul(0x36c90fdau,exact_small_unsigned(phase&0xfffffu));
        }
    }
    const auto x=reduced_sin_cos(n[0]),y=reduced_sin_cos(n[1]);
    RetailSceneDirectionalLightFrame out;
    for(unsigned i=0;i<3;++i)out.normalized_euler[i]=value(n[i]);
    out.world_at={value(mul(y.sine,x.cosine)),value(x.sine^sign_bit),value(mul(y.cosine,x.cosine))};
    return out;
}
std::optional<RetailSceneDirectionalLightFrame> NativeRetailBoundedSceneLightFrameProvider::evaluate(
    const std::array<float,3>& euler,RetailSceneLightingFailure& failure) noexcept {
    return evaluate_retail_directional_light_frame(euler,RetailDirectionalLightEulerStage::authored,policy_,failure);
}
std::optional<float> NativeRetailBoundedSceneLightFrameProvider::compose_player_yaw(
    float player_yaw,float captured_offset,bool opposed,RetailSceneLightingFailure& failure) noexcept {
    failure={};if(!policy_bound(policy_,failure))return {};
    const auto yaw=bits(player_yaw),offset=bits(captured_offset);
    if(!produced_input(yaw,failure)||!produced_input(offset,failure))return {};
    // Original15159C/1515A0 builds40490FDB.1515AC subtracts it before
    //1515B0 adds the captured post-normalization initial light Y.
    const auto relative=opposed?add(yaw,0xc0490fdbu):yaw;
    return value(add(relative,offset));
}
}
