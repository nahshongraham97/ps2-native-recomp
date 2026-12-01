#include "mka/retail_armory_smoke_definition.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <new>
#include <stdexcept>
#include <type_traits>
#include <vector>

// One deterministic C++ allocation failure reaches the hash object's storage;
// the fixed table walk and successful value capability require no other heap.
static bool fail_next_allocation=false;
void* operator new(std::size_t n) {
    if(fail_next_allocation){fail_next_allocation=false;throw std::bad_alloc{};}
    if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc{};
}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}

using namespace mka::retail;
static unsigned checks=0;
static void check(bool pass,const char* text) {
    ++checks;if(!pass){std::fprintf(stderr,"FAILED %s\n",text);throw std::runtime_error(text);}
}
static void put(std::vector<std::byte>& b,std::size_t at,std::uint32_t v) {
    for(unsigned i=0;i<4;++i)b[at+i]=static_cast<std::byte>((v>>(8*i))&255u);
}
static void rejects(const std::vector<std::byte>& b,RetailArmorySmokeDefinitionError expected,const char* text) {
    RetailArmorySmokeDefinitionFailure f;
    const auto result=NativeRetailArmorySmokeDefinition::decode(b,f);
    check(!result&&f.kind==expected&&f.operation&&f.operation[0],text);
}
int main(int argc,char** argv) try {
    static_assert(!std::is_default_constructible_v<NativeRetailArmorySmokeDefinition>);
    static_assert(!std::is_aggregate_v<NativeRetailArmorySmokeDefinition>);
    static_assert(!std::is_trivially_copyable_v<NativeRetailArmorySmokeDefinition>);
    // The authentic 25536-byte armory_fx.mko is supplied privately by the
    // authenticated PAK/SSF fixture. No original payload is part of this test.
    if(argc!=2){std::fprintf(stderr,"usage: test_retail_armory_smoke_definition authenticated-armory_fx.mko\n");return 2;}
    std::ifstream input(argv[1],std::ios::binary|std::ios::ate);
    if(!input)throw std::runtime_error("authentic smoke module missing");
    const auto length=input.tellg();check(length==25536,"authentic source module extent");
    std::vector<std::byte> original(static_cast<std::size_t>(length));input.seekg(0);
    input.read(reinterpret_cast<char*>(original.data()),static_cast<std::streamsize>(original.size()));
    check(input.good(),"authentic module complete read");
    RetailArmorySmokeDefinitionFailure f{RetailArmorySmokeDefinitionError::invalid_link,"stale failure"};
    auto definition=NativeRetailArmorySmokeDefinition::decode(original,f);
    check(definition&&f.kind==RetailArmorySmokeDefinitionError::none,"authentic fixed profile admitted and failure cleared");
    const auto& v=definition->values();
    // Expected words are independently pinned in original-word/asset receipt06,
    // before this proposal, rather than generated from this decoder's source.
    check(v.emitter_count==6&&v.particle_capacity==12&&v.source_queue_key==52,"source factory six / capacity12 / queue52");
    check(v.emitter_origin_words==std::array<std::uint32_t,3>{0,0,0},"source emitter definition XYZ");
    check(v.position_center_words==std::array<std::uint32_t,3>{0,0,0}&&
          v.position_spread_words==std::array<std::uint32_t,3>{0x3d99999a,0x3d99999a,0x3d99999a},"source position center/spread words");
    check(v.velocity_center_words==std::array<std::uint32_t,3>{0,0x3d19999a,0x3d99999a}&&
          v.velocity_spread_words==std::array<std::uint32_t,3>{0x3d19999a,0x3c99999b,0x3d19999a},"source velocity words including asymmetric Y spread");
    check(v.size_center_word==0x3f800000&&v.size_span_word==0x3fa00000&&
          v.angle_center_word==0x40490fd9&&v.angle_span_word==0x40c90fda,"original center/span words retained without host construction");
    check(v.duration_word==0x40000000&&v.rate_word==0x3f800000,"source duration/rate words");
    check(v.rgba_words==std::array<std::uint32_t,4>{110,76,61,255}&&v.initial_uv_words==std::array<std::uint32_t,2>{0,0},"four source color channels and initial UV");
    check(v.size_delta_word==0x3c75c290&&v.frame_period_word==0x40400000&&v.frame_count==6&&v.frame_mode==0,"source size/UV behavior literals");
    check(v.fade_start_word==0x41900000&&v.fade_duration_word==0x40c00000&&v.fade_from==255&&v.fade_to==0&&v.kill_age_word==0x41c00000,"source fade/strict kill operands");
    check(v.atlas_width_fraction_word==0x3ea8f5c3&&v.atlas_scale_word==0x3f800000&&
          definition->texture_directory_name()=="ARMORY_SMOKEPUFF"&&definition->resource_name()=="rock_crush_smoke","directory texture/resource and actual atlas definition");
    for(const std::size_t cut:{0u,1u,31u,32u,260u,4343u,11088u,14392u,25535u})
        rejects({original.begin(),original.begin()+cut},RetailArmorySmokeDefinitionError::truncated,"truncated authentic module refused");
    auto changed=original;changed.push_back(std::byte{0});rejects(changed,RetailArmorySmokeDefinitionError::unsupported_module,"appended module profile refused");
    for(std::size_t i=0;i<8;++i){changed=original;put(changed,4*i,0xffffffff);rejects(changed,RetailArmorySmokeDefinitionError::unsupported_header,"header/count overflow refused before table arithmetic");}
    changed=original;put(changed,440,0xffffffff);rejects(changed,RetailArmorySmokeDefinitionError::invalid_table_range,"function local-link count overflow");
    changed=original;put(changed,2496,0xffffffff);rejects(changed,RetailArmorySmokeDefinitionError::invalid_table_range,"variable local-link count overflow");
    changed=original;put(changed,428,0xffffffff);rejects(changed,RetailArmorySmokeDefinitionError::invalid_table_range,"function code offset overflow");
    changed=original;put(changed,2488,0xffffffff);rejects(changed,RetailArmorySmokeDefinitionError::invalid_table_range,"variable payload offset overflow");
    changed=original;put(changed,424,0);rejects(changed,RetailArmorySmokeDefinitionError::invalid_name,"one-based function name zero refused");
    changed=original;for(std::size_t i=4344;i<8788;++i)changed[i]=std::byte{'A'};
    rejects(changed,RetailArmorySmokeDefinitionError::invalid_name,"unterminated names remain bounded");
    changed=original;put(changed,10628,1004);rejects(changed,RetailArmorySmokeDefinitionError::invalid_schema,"wrong selected source schema");
    for(const std::uint32_t target:{0u,0x80000013u,0xffffffffu}){changed=original;put(changed,2568,target);rejects(changed,RetailArmorySmokeDefinitionError::invalid_link,"foreign/overflow local variable link refused");}
    changed=original;changed[9876]=std::byte{'X'};rejects(changed,RetailArmorySmokeDefinitionError::invalid_link,"wrong directory texture link refused");
    changed=original;put(changed,14180,0x3fa00001);rejects(changed,RetailArmorySmokeDefinitionError::unsupported_literal,"source size span mutation refused");
    changed=original;put(changed,14384,0x41c80000);rejects(changed,RetailArmorySmokeDefinitionError::unsupported_literal,"source kill threshold mutation refused");
    for(const auto at:{14080u,14256u,21412u}){changed=original;changed[at]^=std::byte{1};rejects(changed,RetailArmorySmokeDefinitionError::unsupported_program,"fixed source instruction mutation refused");}
    changed=original;changed[12928]^=std::byte{1};rejects(changed,RetailArmorySmokeDefinitionError::unsupported_module,"different non-smoke module program refused by full profile gate");
    changed=original;changed.back()=std::byte{1};rejects(changed,RetailArmorySmokeDefinitionError::unsupported_module,"trailing profile mutation refused");
    fail_next_allocation=true;
    const auto allocation=NativeRetailArmorySmokeDefinition::decode(original,f);
    check(!allocation&&f.kind==RetailArmorySmokeDefinitionError::allocation&&!fail_next_allocation,"CNG object storage allocation failure is named");
    check(NativeRetailArmorySmokeDefinition::decode(original,f).has_value(),"allocation refusal leaves later decode usable");
    const auto retained=*definition;original.clear();original.shrink_to_fit();definition.reset();
    check(retained.values().angle_span_word==0x40c90fda&&retained.values().source_queue_key==52,"validated value owns its data after caller input and original capability release");
    std::printf("PASS authentic Armory smoke definition %u checks\n",checks);return 0;
} catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}
