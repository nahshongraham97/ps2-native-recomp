#include "native_typed_retail_v2.hpp"
#include <cstdio>
#include <cstdint>
#include <type_traits>
using namespace mka::retail::generated_v2;
static_assert(std::is_same_v<decltype(or_return(0,0)),std::uint64_t>);
static_assert(std::is_same_v<decltype(addu_word(0,0)),std::uint32_t>);
static_assert(std::is_same_v<decltype(lwu_field({})),std::uint64_t>);
int main() {
    std::size_t checks=0;
    const auto eq=[&](auto value,std::uint64_t expected,const char* name){++checks;if(std::uint64_t(value)!=expected){std::fprintf(stderr,"FAIL %s got=%llx expected=%llx\n",name,(unsigned long long)value,(unsigned long long)expected);return false;}return true;};
#define CHECK(v,e) if(!eq((v),(e),#v))return 1
    constexpr std::uint64_t high=0x1234567880000000ull;
    CHECK(or_return(high,0x55),high|0x55);CHECK(and_return(high,~0ull),high);
    CHECK(xor_return(high,0x55),high^0x55);CHECK(nor_return(high,0),~high);
    CHECK(or_move_return(high),high);
    CHECK(movz_return(high,0),high);CHECK(movz_return(high,0x100000000ull),7);
    CHECK(movn_return(high,0x100000000ull),high);CHECK(movn_return(high,0),7);
    CHECK(hi_return(high),high);CHECK(lo_return(high),high);
    CHECK(addu_word(high,1),0x80000001u);CHECK(subu_word(high,1),0x7fffffffu);
    CHECK(sll_word(high),0x80000000u);CHECK(srl_word(high),0x40000000u);
    CHECK(sra_word(high),0xc0000000u);CHECK(addiu_word(high),0x80000001u);
    CHECK(andi_word(high|0xabcd),0xabcdu);CHECK(ori_return(high),high|1);CHECK(xori_return(high),high^1);
    CHECK(lui_word(),0x80000000u);CHECK(slt_word(0x100000000ull,0),0);
    CHECK(daddiu_return(high),high+1);CHECK(wide_then_word(high),0x80000001u);CHECK(word_then_wide(high),high);
    CHECK(multiply_word(0x100000002ull,3),6);
    CHECK(spill64_return(high),high);CHECK(spill32_word(high),0x80000000u);CHECK(spill32_unsigned(high),0x80000000ull);
    CHECK(word_spill64_word(high),0x80000000u);
    CHECK(lwu_field({0x80000000u}),0x80000000ull);CHECK(lw_field({0x80000000u}),0x80000000u);CHECK(ld_field({high}),high);
    CHECK(branch_zero(0),2);CHECK(branch_zero(0x100000000ull),1);
    CHECK(branch_sign(0x80000000ull),1);CHECK(branch_sign(0xffffffff80000000ull),2);
    CHECK(join_mixed(high,0),high);CHECK(join_mixed(high,1),7);
    CHECK(join_word(high,0),0x80000000u);CHECK(join_word(high,1),7);
    CHECK(meet_mixed(high,0),7);CHECK(meet_mixed(high,1),high);
    CHECK(meet_word(high,0),7);CHECK(meet_word(high,1),0x80000000u);
    CHECK(explicit_word_copy(0x80000000u),0x80000000u);
    CHECK(tail_wide(high),high);CHECK(tail_word(high),0x80000000u);
    CHECK(addiu_branch(0xffffffffull),2);CHECK(addiu_branch(0x100000000ull),1);
    CHECK(sll_sign_branch(0x80000000ull),2);CHECK(sll_sign_branch(0x100000000ull),1);
    CHECK(word_bits_to_wide(0x80000000ull,0),0xffffffff80000000ull);
    CHECK(plzcw_value(0),0x1f0000001full);
    CHECK(plzcw_value(~0ull),0x1f0000001full);
    CHECK(plzcw_value(0x800000007fffffffull),0ull);
    CHECK(plzcw_value(0xffffffff00000001ull),0x1f0000001eull);
    CHECK(plzcw_value(0x0000000180000000ull),0x1e00000000ull);
    CHECK(lw_daddu_word({0x80000000u}),0x80000000u);
    CHECK(lw_dadd_word({0x80000000u}),0x80000000u);
    std::printf("PASS emitted width controls=%zu native_credit=0\n",checks);return 0;
}
