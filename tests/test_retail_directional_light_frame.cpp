#include "mka/retail_directional_light_frame.hpp"
#include <array>
#include <bit>
#include <cfenv>
#include <cstdint>
#include <cstdio>
#include <string_view>
#include <type_traits>

using namespace mka::retail;
namespace {
constexpr auto policy=RetailDirectionalLightFramePolicy::bounded_truncating_binary32;
std::size_t checks{};
bool check(bool condition,const char* message){
    ++checks;if(!condition)std::fprintf(stderr,"DIRECTIONAL_FRAME_ASSERTION: %s\n",message);return condition;
}
float value(std::uint32_t x){return std::bit_cast<float>(x);}
std::uint32_t bits(float x){return std::bit_cast<std::uint32_t>(x);}
std::array<float,3> values(std::array<std::uint32_t,3> x){return {value(x[0]),value(x[1]),value(x[2])};}
std::array<std::uint32_t,3> words(std::array<float,3> x){return {bits(x[0]),bits(x[1]),bits(x[2])};}
std::array<std::uint32_t,3> words(RetailRendererPoint3 x){return {bits(x.x),bits(x.y),bits(x.z)};}

// Independent retained source/saved evidence, never computed by this helper.
// Original ELF a2d205b4...cff7f:13C540/157C10/26DD20/1A7580/1A90B0.
// Frame-consumer03 context receipt24a06a1e...1f6b8c8 authenticates sourceMKO,
// scene0 and six read-only snapshots. Each light root has parent0/rootself/
// child0, flags0F. Source dirty refresh copies model64B to world before AT.
// Saved world already equals model; source controlflow, rather than that
// equality alone, proves refresh. These cases establish no scheduler timing.
struct Snapshot {
    std::uint64_t frame;
    std::uint32_t character_y;
    std::array<std::uint32_t,3> character_at;
};
constexpr std::array<Snapshot,6> snapshots{{
    {17793,0x40c48544,{0x3df839c7,0xbf03f87d,0xbf59282f}},
    {12355,0x40c489ed,{0x3df73c9a,0xbf03f87d,0xbf592cb2}},
    {8330,0x40c487ea,{0x3df7a9e0,0xbf03f87d,0xbf592ac1}},
    {43759,0x40c489ed,{0x3df73c9a,0xbf03f87d,0xbf592cb2}},
    {72144,0x40c489ed,{0x3df73c9a,0xbf03f87d,0xbf592cb2}},
    {96669,0x40c4829d,{0x3df8c9af,0xbf03f87d,0xbf59259c}}
}};
constexpr std::array<std::uint32_t,3> character_one_euler{0x3efffff9,0x4048f5bc,0};
constexpr std::array<std::uint32_t,3> character_one_at{0x3ab807ea,0xbef57690,0xbf60a96d};
constexpr std::array<std::uint32_t,3> specular_euler{0x3ecccc77,0x401ffffc,0};
constexpr std::array<std::uint32_t,3> specular_at{0x3f0d1dd8,0xbec760d0,0xbf3ce74e};

bool expect(std::array<std::uint32_t,3> input,RetailDirectionalLightEulerStage stage,
    std::array<std::uint32_t,3> euler,std::array<std::uint32_t,3> at,const char* assertion){
    RetailSceneLightingFailure failure{RetailSceneLightingError::invalid_value,"stale failure"};
    const auto result=evaluate_retail_directional_light_frame(values(input),stage,policy,failure);
    if(!check(result.has_value(),"bounded frame evaluation accepts measured input"))return false;
    return check(failure.kind==RetailSceneLightingError::none,"successful frame evaluation clears failure")&&
        check(words(result->normalized_euler)==euler,assertion)&&check(words(result->world_at)==at,assertion);
}
bool measured(){
    for(const auto& snapshot:snapshots){
        if(!expect(character_one_euler,RetailDirectionalLightEulerStage::normalized_snapshot,character_one_euler,character_one_at,
            "saved Armory fixed directional AT matches exact refreshed model bits"))return false;
        if(!expect({0x40266653,snapshot.character_y,0},RetailDirectionalLightEulerStage::normalized_snapshot,
            {0x40266653,snapshot.character_y,0},snapshot.character_at,
            "saved Armory updated directional AT matches exact refreshed model bits"))return false;
        if(!expect(specular_euler,RetailDirectionalLightEulerStage::normalized_snapshot,specular_euler,specular_at,
            "saved Armory specular directional AT matches exact refreshed model bits"))return false;
        // Original MKO record Euler -> measured fixed-owner produced Euler/AT.
        if(!expect({0x3f000000,0x4048f5c2,0},RetailDirectionalLightEulerStage::authored,character_one_euler,character_one_at,
            "source fixed Armory Euler normalization matches saved exact bits"))return false;
        if(!expect({0x3ecccccd,0x40200000,0},RetailDirectionalLightEulerStage::authored,specular_euler,specular_at,
            "source specular Armory Euler normalization matches saved exact bits"))return false;
    }
    // These retain both host-policy counterexamples independently of the
    // selected policy. Host-nearest/CVTtruncate gave char1AT3AB807EB/...96E
    // and Euler3EFFFFFA/4048F5BD; both miss the measured values above.
    return check(character_one_at!=std::array<std::uint32_t,3>{0x3ab807eb,0xbef57690,0xbf60a96e},
        "ordinary host nearest arithmetic is not the selected saved-bit policy");
}
bool refusals(){
    constexpr std::array<std::uint32_t,8> invalid{0x7fc00000,0x7f800000,0xff800000,1,0x80000001,0x4f000000,0xcf000000,0x7f7fffff};
    for(auto word:invalid)for(auto stage:{RetailDirectionalLightEulerStage::authored,RetailDirectionalLightEulerStage::normalized_snapshot}){
        RetailSceneLightingFailure failure;
        if(!check(!evaluate_retail_directional_light_frame(values({word,0,0}),stage,policy,failure)&&
            failure.kind==RetailSceneLightingError::invalid_value&&!std::string_view(failure.operation).empty(),
            "exceptional or saturating Euler is refused by name"))return false;
    }
    for(auto word:{0xbdcccccdu,0x80000000u,0x42c80000u}){
        RetailSceneLightingFailure failure;
        if(!check(!evaluate_retail_directional_light_frame(values({word,0,0}),RetailDirectionalLightEulerStage::normalized_snapshot,policy,failure)&&
            std::string_view(failure.operation)=="FrameBinding produced Euler outside source quantization range",
            "normalized snapshot outside source range is refused"))return false;
    }
    RetailSceneLightingFailure failure;
    if(!check(!evaluate_retail_directional_light_frame({},RetailDirectionalLightEulerStage::authored,policy,
        RetailDirectionalLightFrameTopology::unsupported,failure)&&failure.kind==RetailSceneLightingError::unbound_frame,
        "parented or child topology requires a separate binding"))return false;
    if(!check(!evaluate_retail_directional_light_frame({},static_cast<RetailDirectionalLightEulerStage>(99),policy,failure)&&
        failure.kind==RetailSceneLightingError::unbound_frame,"unknown Euler stage is refused"))return false;
    return check(!evaluate_retail_directional_light_frame({},RetailDirectionalLightEulerStage::authored,
        static_cast<RetailDirectionalLightFramePolicy>(99),failure)&&failure.kind==RetailSceneLightingError::unbound_frame,
        "unbound numeric policy never selects a fallback");
}
bool adapter(){
    static_assert(!std::is_default_constructible_v<NativeRetailBoundedSceneLightFrameProvider>);
    NativeRetailBoundedSceneLightFrameProvider provider(policy);RetailSceneLightingFailure failure;
    const auto result=provider.evaluate(values({0x3f000000,0x4048f5c2,0}),failure);
    if(!check(result&&words(result->normalized_euler)==character_one_euler&&words(result->world_at)==character_one_at,
        "explicit provider evaluates pre-update Euler once"))return false;
    // Ordered1514B0 ADD /151550 SUB then ADD. Source PI40490FDB is joined
    // from original15159C/1515A0. Expected words use the separately derived
    // integer policy; callback scheduling/captured task state is not inferred.
    struct YawCase{std::uint32_t player,offset,follow,opposed;};
    constexpr std::array<YawCase,5> cases{{
        {0x3f800000,0x40000000,0x40400000,0xbe10fdb0},
        {0x40490a8c,0x403ffffb,0x40c48543,0x403ffaac},
        {0,0x3f800000,0x3f800000,0xc0090fdb},
        {0x40490fdb,0,0x40490fdb,0},
        {0,0,0,0xc0490fdb}
    }};
    for(auto c:cases)for(bool opposed:{false,true}){
        const auto yaw=provider.compose_player_yaw(value(c.player),value(c.offset),opposed,failure);
        if(!check(yaw&&bits(*yaw)==(opposed?c.opposed:c.follow),
            "player yaw composition preserves source integer arithmetic and operation order"))return false;
    }
    const auto rounded=provider.compose_player_yaw(value(0x3f800000),value(0x34400000),false,failure);
    if(!check(rounded&&bits(*rounded)==0x3f800001,"player yaw addition truncates rather than host rounding"))return false;
    for(auto invalid:{0x7fc00000u,1u,0xbdcccccdu,0x42c80000u}){
        if(!check(!provider.compose_player_yaw(value(invalid),1.0f,false,failure)&&failure.kind==RetailSceneLightingError::invalid_value,
            "unbound player yaw numeric domain is refused"))return false;
        if(!check(!provider.compose_player_yaw(1.0f,value(invalid),true,failure)&&failure.kind==RetailSceneLightingError::invalid_value,
            "unbound captured offset numeric domain is refused"))return false;
    }
    NativeRetailBoundedSceneLightFrameProvider unbound(static_cast<RetailDirectionalLightFramePolicy>(99));
    return check(!unbound.compose_player_yaw(0,0,false,failure)&&failure.kind==RetailSceneLightingError::unbound_frame,
        "provider yaw composition requires explicit valid policy");
}
}
int main(){
    std::puts("RETAIL_DIRECTIONAL_FRAME_READY");
    const int original=std::fegetround();
    struct Restore{int mode;~Restore(){if(mode!=-1)std::fesetround(mode);}} restore{original};
    for(int mode:{FE_TONEAREST,FE_DOWNWARD}){
        if(!check(std::fesetround(mode)==0,"host rounding mode set for policy independence check")||!measured()||!refusals()||!adapter())return 1;
        for(auto input:{std::array<std::uint32_t,3>{0,0,0},std::array<std::uint32_t,3>{0x80000000,0,0x80000000},
            std::array<std::uint32_t,3>{0x00800000,0,0},std::array<std::uint32_t,3>{0x80800000,0,0}}){
            if(!expect(input,RetailDirectionalLightEulerStage::authored,{0,0,0},{0,0x80000000,0x3f800000},
                "zero-phase and signed-zero output matches source projection"))return 1;
        }
    }
    std::printf("RETAIL_DIRECTIONAL_FRAME_PASS checks=%zu savedAT=18 fixedInitialEuler=12 hardwareEquivalence=OPEN\n",checks);
    return 0;
}
