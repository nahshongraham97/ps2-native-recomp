#include "native_typed_retail_v2.hpp"
#include <array>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <string_view>
#include <type_traits>
using namespace mka::retail::generated_v2;
std::size_t checks=0;
std::size_t failures=0;
void check(bool p,const char* s) {++checks;if(!p) {++failures;if(failures<=8)std::fprintf(stderr,"MISMATCH %s\n",s);}}
int main() {
 try {
    // First cohort: word aliases, field order and non-overlap, including extremes.
    for(auto value : std::array<std::uint32_t,8>{0,1,7,0x7fffffffu,0x80000000u,0xffffffffu,0x3f800000u,0x7fc01234u}) {
        same_read_arg4 a{0x12345678u};
        check(same_read(a,0,value)==value && a.f_0000==value,"store must precede aliased read");
        distinct_read_arg4 b{0x11111111u,0x87654321u};
        check(distinct_read(b,0,value)==0x87654321u && b.f_0000==value && b.f_0004==0x87654321u,"distinct fields retain identity");
        same_write_arg4 c{19};
        check(same_write(c,0,value)==value+1u && c.f_0000==value+1u,"ordered alias writes cannot copy back in parameter order");
        distinct_write_arg4 d{11,17};
        check(distinct_write(d,0,value)==value && d.f_0000==value+1u && d.f_0004==value,"separate mutable arguments");
    }
    std::printf("COHORT same checks=%zu mismatches=%zu\n",checks,failures);
    const auto same_failures=failures;
    // Held-out cohort: shifted aliases, tail calls, nested borrows, integer/float
    // bit views, narrow sign extension and a full-width native scalar.
    for(auto value : std::array<std::uint32_t,8>{0u,0x00000080u,0x00008001u,0xffffffffu,0x80000000u,0xff800000u,0x7f801234u,0x7fc01234u}) {
        shifted_read_arg4 shifted{37};
        check(shifted_read(shifted,0,value)==value && shifted.f_0004==value,"shifted whole-field overlap");
        tail_same_read_arg4 tail{51};
        check(tail_same_read(tail,0,value)==value && tail.f_0000==value,"tail call borrows owner field");
        nested_same_arg4 nested{59};
        check(nested_same(nested,0,value)==value && nested.f_0000==value,"nested call retains canonical owner");
        same_float_read_arg4 real{67};
        check(std::bit_cast<std::uint32_t>(same_float_read(real,0,value))==value && real.f_0000==value,"u32 to float alias preserves NaN and signed-zero bits");
        same_float_write_arg4 fw{71};
        const auto f=std::bit_cast<float>(value);
        check(same_float_write(fw,f)==value && fw.f_0000==value,"float store is visible through u32 view");
        same_half_arg4 half{73};
        const auto he=static_cast<std::uint32_t>(static_cast<std::int32_t>(static_cast<std::int16_t>(value)));
        check(same_half(half,0,value)==he && half.f_0000==static_cast<std::uint16_t>(value),"halfword alias sign extension");
        same_byte_arg4 byte{79};
        const auto be=static_cast<std::uint32_t>(static_cast<std::int32_t>(static_cast<std::int8_t>(value)));
        check(same_byte(byte,0,value)==be && byte.f_0000==static_cast<std::uint8_t>(value),"byte alias sign extension");
    }
    for(auto value : std::array<std::uint64_t,5>{0,1,0x8000000000000000ull,0xffffffffffffffffull,0x123456789abcdef0ull}) {
        same_wide_arg4 wide{83};
        // SD/LD transfer the complete incoming64bit scalar. No source word
        // ABI permits discarding its upper bits before this aliased call.
        check(same_wide(wide,0,value)==value && wide.f_0000==value,"wide native scalar alias");
    }
#ifdef NATIVE_VIEW_TESTS
    std::printf("COHORT heldout checks=61 mismatches=%zu\n",failures-same_failures);
    static_assert(!std::is_constructible_v<NativeFieldRef<std::uint16_t,true>,NativeFieldRef<std::uint32_t,true>>);
    static_assert(!std::is_constructible_v<NativeFieldRef<std::uint32_t,true>,NativeFieldRef<std::uint32_t,false>>);
    std::uint32_t actual_owner=0;
    NativeFieldRef<std::uint32_t,true> word{actual_owner};
    NativeFieldRef<float,true> real{word};
    real.set(std::bit_cast<float>(0x80000000u));
    check(actual_owner==0x80000000u && word.get()==0x80000000u,"native view writes original scalar owner");
    const auto result=callee_read_after_store_native_view(
        callee_read_after_store_arg4_view{word,true},
        callee_read_after_store_arg5_view{word,true},0x80000001u);
    check(result==0x80000001u && actual_owner==result,"public borrowed seam represents same owner across distinct parameter types");
    NativeFieldRef<std::uint32_t,true> missing;
    bool refused=false;
    try {(void)missing.get();} catch(const std::logic_error& e) {refused=std::string_view(e.what())=="unbound_native_field_view";}
    check(refused,"missing read owner must fail by name");
    refused=false;
    try {missing.set(9);} catch(const std::logic_error& e) {refused=std::string_view(e.what())=="unbound_native_field_view";}
    check(refused,"missing write owner must fail by name");
    refused=false;actual_owner=23;
    try {(void)callee_ordered_writes_native_view(
        callee_ordered_writes_arg4_view{missing,true},
        callee_ordered_writes_arg5_view{word,true},13);
    } catch(const std::logic_error& e) {refused=std::string_view(e.what())=="unbound_native_field_view";}
    check(refused && actual_owner==13,"native refusal preserves already completed writes in instruction order");
#endif
#ifndef NATIVE_VIEW_TESTS
    std::printf("COHORT heldout checks=61 mismatches=%zu\n",failures-same_failures);
#endif
    std::printf("%s alias calls checks=%zu mismatches=%zu\n",failures?"FAIL":"PASS",checks,failures); return failures?1:0;
 } catch(const std::exception& e) {std::fprintf(stderr,"FAIL alias calls after %zu checks: %s\n",checks,e.what());return 1;}
}
