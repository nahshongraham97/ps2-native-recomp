#include "native_typed_retail_v2.hpp"
#include <cstdio>
#include <stdexcept>
#include <string_view>
#include <type_traits>
using namespace mka::retail::generated_v2;
int main() {
    static_assert(std::is_trivially_destructible_v<NativeFieldRef<std::uint32_t,true>>);
    std::size_t checks=0;
    try {
        std::uint32_t owner=3;
        // Returning a projection outlives temporary wrappers, while its actual
        // scalar owner stays alive. This must preserve the same owner identity.
        const auto nested=[&] {
            NativeFieldRef<std::uint32_t,true> outer{owner};
            callee_read_after_store_arg4_view temporary{outer,true};
            return temporary.f_0000;
        }();
        nested.set(13);
        if (owner!=13) throw std::runtime_error("temporary view copied its owner");
        ++checks;
        const NativeFieldRef<std::uint32_t,false> readonly{nested};
        owner=19;
        if (readonly.get()!=19) throw std::runtime_error("readonly projection lost owner identity");
        ++checks;
        bool destroyed=false;
        struct ScopedOwner {
            std::uint32_t scalar{23}; bool& destroyed;
            ~ScopedOwner() {destroyed=true;}
        };
        NativeFieldRef<std::uint32_t,true> borrowed;
        {
            ScopedOwner scoped{23,destroyed}; borrowed=NativeFieldRef<std::uint32_t,true>{scoped.scalar};
            if (borrowed.get()!=23) throw std::runtime_error("live owner unavailable");
        }
        if (!destroyed) throw std::runtime_error("borrow retained a destroyed owner");
        ++checks;
        // A raw typed borrow does not detect owner destruction. Clear it before
        // any further read; no dangling borrow is dereferenced by this test.
        borrowed={}; bool refused=false;
        try {(void)borrowed.get();}
        catch (const std::logic_error& e) {refused=std::string_view(e.what())=="unbound_native_field_view";}
        if (!refused) throw std::runtime_error("released borrow did not refuse by name");
        ++checks;
        std::printf("PASS field lifetime checks=%zu\n",checks); return 0;
    } catch (const std::exception& e) {std::fprintf(stderr,"FAIL field lifetime after %zu: %s\n",checks,e.what());return 1;}
}
