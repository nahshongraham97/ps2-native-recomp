#include "native_typed_retail_v2.hpp"
#include <cstdio>
int main() {
    using namespace mka::retail::generated_v2;
    if (lower_fragment_entry(0) != 9 || lower_fragment_entry(1) != 3 ||
        lower_fragment_entry(0x100000000ull) != 3 ||
        lower_fragment_stack_entry() != 7 || lower_fragment_stack_entry() != 7) {
        std::fprintf(stderr, "FAIL native declared entry/frame order\n"); return 1;
    }
    std::printf("PASS native declared entry/frame checks=5\n"); return 0;
}
