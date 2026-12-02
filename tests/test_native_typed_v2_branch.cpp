#include "native_typed_retail_v2.hpp"
#include <array>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <type_traits>
using namespace mka::retail::generated_v2;
int main() {
    static_assert(std::is_same_v<decltype(&null_test_control),std::uint32_t(*)(const null_test_control_arg4*)>);
    static_assert(std::is_same_v<decltype(&cop1_condition_control),std::uint32_t(*)(std::uint64_t)>);
    std::size_t checks=0;
    try {
        if (null_test_control(nullptr)!=1) throw std::runtime_error("null branch did not run conditional delay slot");
        ++checks;
        for (const auto value : std::array<std::uint32_t,5>{0,1,0x80000000u,0xffffffffu,7}) {
            null_test_control_arg4 owner{value};
            if (null_test_control(&owner)!=value || owner.f_0000!=value)
                throw std::runtime_error("nonnull path did not annul conditional delay slot");
            ++checks;
        }
        for (const auto condition : std::array<std::uint32_t,4>{0,0x00800000u,0xffffffffu,0xff7fffffu}) {
            if (cop1_condition_control(condition)!=((condition&0x00800000u)?1u:0u))
                throw std::runtime_error("COP1 likely branch condition/delay order mismatch");
            ++checks;
        }
        std::printf("PASS branch runtime checks=%zu\n",checks); return 0;
    } catch (const std::exception& e) {std::fprintf(stderr,"FAIL branch after %zu: %s\n",checks,e.what());return 1;}
}
