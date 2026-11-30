#include "mka/retail_scene_lighting.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <limits>
#include <new>
#include <string_view>
#include <vector>

// This single-thread component client injects only ordinary allocations made
// by the pure decoder. Injection is disabled during content-volume operations,
// assertions and diagnostics. The decoded types have no over-aligned storage.
namespace {
std::ptrdiff_t fail_after=-1;
std::size_t live_allocations{};
void* allocate(std::size_t bytes) {
    if(fail_after==0)throw std::bad_alloc();
    if(fail_after>0)--fail_after;
    if(void* p=std::malloc(bytes?bytes:1)){++live_allocations;return p;}
    throw std::bad_alloc();
}
void release(void* p) noexcept {if(p){--live_allocations;std::free(p);}}
}
void* operator new(std::size_t bytes){return allocate(bytes);}
void* operator new[](std::size_t bytes){return allocate(bytes);}
void operator delete(void* p) noexcept {release(p);}
void operator delete[](void* p) noexcept {release(p);}
void operator delete(void* p,std::size_t) noexcept {release(p);}
void operator delete[](void* p,std::size_t) noexcept {release(p);}

using namespace mka::retail;
namespace {
std::size_t checks{};
bool check(bool condition,const char* message) {
    ++checks;
    if(!condition)std::fprintf(stderr,"SCENE_LIGHTING_ASSERTION: %s\n",message);
    return condition;
}
struct ExpectedLight {
    std::string_view key;
    RetailWorldLightType kind;
    RetailSceneLightBehavior behavior;
    std::uint64_t mask;
    std::array<std::uint32_t,4> rgba;
    std::array<std::uint32_t,3> euler;
};
// Independent original MKO typed records, not results from the codec/exporter.
// ARMORY_TYPED_MKO_DATA: MKO ef477b4b...1c44; record offsets
// 7832/7876/7920/7952/8044/8088. Retain authored ambient mask3 here;
// 128140 does not consume it when constructing the ambient owner.
constexpr std::array<ExpectedLight,6> expected{{
    {"armory_char_light1",RetailWorldLightType::directional,RetailSceneLightBehavior::fixed,1,
     {0x3f028f5c,0x3ef126e9,0x3ef126e9,0x3f800000},{0x3f000000,0x4048f5c2,0}},
    {"armory_char_light2",RetailWorldLightType::directional,RetailSceneLightBehavior::follow_player_zero,1,
     {0x3f000000,0x3ecccccd,0x3ecccccd,0x3f800000},{0x40266666,0x40400000,0}},
    {"armory_char_ambient_light",RetailWorldLightType::ambient,RetailSceneLightBehavior::fixed,3,
     {0x3e800000,0x3e6147ae,0x3e6147ae,0},{0,0,0}},
    {"armory_bgnd_spec_light",RetailWorldLightType::directional,RetailSceneLightBehavior::fixed,1,
     {0x3f800000,0x3f3a9fbe,0x3e9cac09,0x3f800000},{0x3ecccccd,0x40200000,0}},
    {"armory_skinned_obj_light_def",RetailWorldLightType::directional,RetailSceneLightBehavior::oppose_player_zero,1,
     {0x3ecccccd,0x3eb33334,0x3e99999a,0x3f800000},{0x3ecc49bb,0x40200000,0}},
    {"armory_skinned_obj_ambient_light_def",RetailWorldLightType::ambient,RetailSceneLightBehavior::fixed,3,
     {0x3f23d70b,0x3ee66667,0x3e800000,0x3f800000},{0,0,0}}
}};
// MKARLIT1's documented field widths plus independent source keys locate
// malformed controls. The implementation under test supplies no offsets.
constexpr auto definition_offsets=[] {
    std::array<std::size_t,6> result{};std::size_t at=28;
    for(std::size_t i=0;i<expected.size();++i){result[i]=at;at+=48+expected[i].key.size();}
    return result;
}();
constexpr auto group_offset=definition_offsets.back()+48+expected.back().key.size();
constexpr auto required_offset=group_offset+3*24;
static_assert(required_offset+2*8==551);

template<std::size_t N>
bool equal_bits(const std::array<float,N>& actual,const std::array<std::uint32_t,N>& words) {
    for(std::size_t i=0;i<N;++i)if(std::bit_cast<std::uint32_t>(actual[i])!=words[i])return false;
    return true;
}
bool verify_asset(const RetailSceneLightingAsset& asset) {
    if(!check(asset.definitions.size()==6,"six original light definitions retained")||
       !check(asset.background_mask==0x1009,"BACKGROUND mask selects authored1 plus common8/1000")||
       !check(asset.groups.size()==3,"three authored groups, including empty background group")||
       !check(asset.required_common_groups==std::vector<std::uint64_t>{8,0x1000},
              "common8/1000 remain explicitly required, not synthesized"))return false;
    for(std::size_t i=0;i<expected.size();++i){
        const auto& a=asset.definitions[i];const auto& e=expected[i];
        if(!check(a.key==e.key&&a.kind==e.kind&&a.behavior==e.behavior&&a.object_light_mask==e.mask,
                  "original light identity, kind, semantic behavior and authored mask")||
           !check(equal_bits(a.color,e.rgba),"original MKO RGBA float words")||
           !check(equal_bits(a.initial_euler,e.euler),"original Euler words or native ambient no-frame zeros"))return false;
    }
    // Source151DC0 executes spec100, character4, background1 in that order.
    constexpr std::array<std::uint64_t,3> masks{0x100,4,1};
    constexpr std::array<std::array<int,3>,3> slots{{{-1,3,-1},{2,0,1},{-1,-1,-1}}};
    for(std::size_t group=0;group<masks.size();++group){
        const auto& actual=asset.groups[group];
        if(!check(actual.mask==masks[group]&&actual.definitions.size()==3,
                  "source group execution order and triplet extent"))return false;
        for(std::size_t slot=0;slot<3;++slot){
            const auto wanted=slots[group][slot];const auto& ref=actual.definitions[slot];
            if(!check(wanted<0?!ref:(ref&&*ref==std::size_t(wanted)),
                      "triplet order, native references and explicit null slots"))return false;
        }
    }
    return true;
}
void word(std::vector<std::byte>& bytes,std::size_t at,std::uint32_t value) {
    for(unsigned i=0;i<4;++i)bytes[at+i]=std::byte((value>>(8*i))&255);
}
bool contains_word(std::span<const std::byte> bytes,std::uint32_t value) {
    for(std::size_t at=0;at+4<=bytes.size();++at){
        std::uint32_t found{};
        for(unsigned i=0;i<4;++i)found|=std::uint32_t(std::to_integer<unsigned char>(bytes[at+i]))<<(8*i);
        if(found==value)return true;
    }
    return false;
}
}

int main(int argc,char** argv) {
    if(argc!=2){std::fputs("usage: test_retail_scene_lighting <native_asset_volume>\n",stderr);return 2;}
    std::puts("NATIVE_LIGHTING_ASSET_INPUT_READY");std::fflush(stdout);
    mka::content::ContentVolumeFailure cf;
    auto volume=mka::content::NativeContentVolume::open(std::filesystem::path(argv[1]),cf);
    if(!check(bool(volume),"explicit read-only native asset volume"))return 1;
    RetailSceneLightingFailure failure;
    auto loaded=load_retail_scene_lighting_asset(*volume,"armory.lit",failure);
    if(!check(loaded&&failure.kind==RetailSceneLightingError::none,"actual armory.lit content-volume load")||
       !verify_asset(*loaded))return 1;
    auto file=volume->open_resource("armory.lit",cf);
    const auto length=file?file->length(cf):std::optional<std::uint64_t>{};
    if(!check(length&&*length==551,"independently pinned portable fixture extent"))return 1;
    std::vector<std::byte> bytes(static_cast<std::size_t>(*length));
    const auto read=file->read(bytes.data(),bytes.size(),cf);
    if(!check(cf.kind==mka::content::ContentVolumeError::none&&read.bytes==bytes.size(),
              "fixture bytes read through same retained native volume"))return 1;
    if(!check(!contains_word(bytes,0x0100004e)&&!contains_word(bytes,0x0100004d),
              "original MKO callback tokens are absent from native input")||
       !check(!contains_word(bytes,0x001514b0)&&!contains_word(bytes,0x00151550),
              "original callback code addresses are absent from native input"))return 1;

    auto refused=[&](std::span<const std::byte> input,RetailSceneLightingError kind,const char* reason){
        const auto result=decode_retail_scene_lighting_asset(input,failure);
        return check(!result&&failure.kind==kind&&failure.operation&&*failure.operation,reason);
    };
    auto mutation=[&](std::size_t at,std::uint32_t value,RetailSceneLightingError kind,const char* reason){
        auto changed=bytes;word(changed,at,value);return refused(changed,kind,reason);
    };
    auto bad_magic=bytes;bad_magic[0]^=std::byte{1};
    if(!refused(bad_magic,RetailSceneLightingError::format,"unknown magic/version refused"))return 1;
    for(auto at:{8u,12u,16u})
        if(!mutation(at,0xffffffff,RetailSceneLightingError::bounds,"count bounded before allocation"))return 1;
    if(!mutation(28,3,RetailSceneLightingError::unsupported_kind,"point or unknown kind refused")||
       !mutation(32,3,RetailSceneLightingError::unsupported_behavior,"unknown semantic behavior refused")||
       !mutation(32,0x0100004e,RetailSceneLightingError::unsupported_behavior,"MKO callback token cannot replace native behavior")||
       !mutation(definition_offsets[2]+4,1,RetailSceneLightingError::unsupported_behavior,"ambient update behavior refused")||
       !mutation(28+16,0x7fc00000,RetailSceneLightingError::invalid_value,"NaN color refused")||
       !mutation(28+20,0x7f800000,RetailSceneLightingError::invalid_value,"infinite color refused")||
       !mutation(28+24,0xbf800000,RetailSceneLightingError::invalid_value,"negative color refused")||
       !mutation(28+32,0x7fc00000,RetailSceneLightingError::invalid_value,"NaN Euler refused")||
       !mutation(definition_offsets[2]+32,0x3f800000,RetailSceneLightingError::invalid_value,"ambient frame refused")||
       !mutation(28+44,0,RetailSceneLightingError::invalid_value,"empty native owner key refused"))return 1;
    auto invalid_key=bytes;invalid_key[28+48]=std::byte{0};
    if(!refused(invalid_key,RetailSceneLightingError::invalid_value,"nonprintable owner key refused"))return 1;
    auto duplicate_key=bytes;
    std::copy(bytes.begin()+definition_offsets[0]+48,bytes.begin()+definition_offsets[0]+48+expected[0].key.size(),
              duplicate_key.begin()+definition_offsets[1]+48);
    if(!refused(duplicate_key,RetailSceneLightingError::duplicate_key,"duplicate native owner key refused")||
       !mutation(group_offset+16,7,RetailSceneLightingError::invalid_group,"definition reference outside six records refused")||
       !mutation(group_offset+24,0x100,RetailSceneLightingError::invalid_group,"duplicate group identity refused")||
       !mutation(group_offset,3,RetailSceneLightingError::invalid_group,"combined group mask refused")||
       !mutation(group_offset+8,0xffffffff,RetailSceneLightingError::bounds,"slot count bounded by resource")||
       !mutation(required_offset+8,8,RetailSceneLightingError::invalid_group,"duplicate common requirement refused")||
       !mutation(required_offset,1,RetailSceneLightingError::invalid_group,"authored/common group conflict refused")||
       !mutation(20,0,RetailSceneLightingError::unbound_common,"absent background mask refused")||
       !mutation(20,0x100b,RetailSceneLightingError::unbound_common,"undeclared background group refused"))return 1;
    auto trailing=bytes;trailing.push_back(std::byte{0});
    if(!refused(trailing,RetailSceneLightingError::format,"trailing data refused"))return 1;
    for(std::size_t length=0;length<bytes.size();++length){
        const auto result=decode_retail_scene_lighting_asset(std::span<const std::byte>(bytes).first(length),failure);
        if(!check(!result&&failure.kind!=RetailSceneLightingError::none&&failure.operation&&*failure.operation,
                  "every truncated prefix fails with named error"))return 1;
    }

    bool reached_success=false;std::size_t allocation_failures{};
    for(std::ptrdiff_t budget=0;budget<64;++budget){
        const auto before=live_allocations;bool success=false,allocation_failure=false;
        {
            fail_after=budget;
            auto result=decode_retail_scene_lighting_asset(bytes,failure);
            fail_after=-1;
            success=bool(result);allocation_failure=failure.kind==RetailSceneLightingError::allocation;
        }
        if(!check(live_allocations==before,"allocation failure/success destroys all partial decoder ownership"))return 1;
        if(success){reached_success=true;break;}
        if(!check(allocation_failure,"injected allocation failure is classified"))return 1;
        ++allocation_failures;
    }
    if(!check(reached_success&&allocation_failures>0,"all decoder allocation sites fail cleanly before eventual success"))return 1;
    const auto recovered=decode_retail_scene_lighting_asset(bytes,failure);
    if(!check(recovered&&failure.kind==RetailSceneLightingError::none,"valid decode resets previous failure")||
       !verify_asset(*recovered)||!verify_asset(*loaded))return 1;
    if(!check(!load_retail_scene_lighting_asset(*volume,"missing-armory.lit",failure)&&
              failure.kind==RetailSceneLightingError::content,"missing native resource is a content error")||
       !check(!load_retail_scene_lighting_asset(*volume,"../armory.lit",failure)&&
              failure.kind==RetailSceneLightingError::content,"resource-key traversal is refused")||
       !check(volume->validate(cf),"retained volume remains valid after refusals"))return 1;
    const auto reloaded=load_retail_scene_lighting_asset(*volume,"armory.lit",failure);
    if(!check(reloaded&&failure.kind==RetailSceneLightingError::none,"native resource loads again after failures")||
       !verify_asset(*reloaded))return 1;
    std::printf("PASS_NATIVE_SCENE_LIGHTING checks=%zu definitions=6 groups=3 explicit_background_null_slots=3 common_required=2 allocation_failures=%zu\n",checks,allocation_failures);
    return std::fflush(stdout)||std::ferror(stdout)?1:0;
}
