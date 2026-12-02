#include "native_typed_v2.hpp"

#include <cstdint>
#include <cstdio>
#include <format>
#include <fstream>
#include <stdexcept>
#include <vector>

using namespace recomp::typed_v2;

namespace {

std::vector<std::uint8_t> read_file_bytes(const char* path) {
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    if (!in) throw std::runtime_error("cannot read file");
    const auto sz = in.tellg();
    in.seekg(0, std::ios::beg);
    std::vector<std::uint8_t> d(static_cast<std::size_t>(sz));
    if (sz > 0) in.read(reinterpret_cast<char*>(d.data()), sz);
    return d;
}

void require(bool cond, const char* msg) {
    if (!cond) throw std::runtime_error(msg);
}

} // namespace

int main(int argc, char** argv) {
    try {
        if (argc < 3) {
            std::fprintf(stderr, "usage: test_native_typed_v2 ORIGINAL_ELF SHA256\n");
            return 1;
        }
        const auto elf = read_file_bytes(argv[1]);
        const std::string good_sha = argv[2];

        // 1. Fail-closed: wrong ELF SHA-256
        {
            ManifestV2 m;
            m.source_sha256 = std::string(64, '0');
            FunctionSpec s;
            s.native_name = "bad_sha";
            s.source_entry = 0x00185cb0u;
            m.functions.push_back(s);
            FailureV2 f;
            require(!emit_native_typed_v2(elf, m, f) && f.kind == ErrorKind::source_identity,
                    "wrong SHA256 must fail closed");
        }

        // 2. Fail-closed: unbound $gp field (0x00185cb0 reads gp-25164)
        {
            FunctionSpec s;
            s.native_name = "unbound_gp_test";
            s.source_entry = 0x00185cb0u;
            s.source_gp = 0x006540f0u;
            s.allow_gp_fields = true;
            FailureV2 f;
            require(!analyze_function_v2(elf, s, f) && f.kind == ErrorKind::unbound_gp_field,
                    "unbound $gp offset must fail closed");
        }

        // 3. Fail-closed: setjmp (0x001ddf40 stores uninit $s0..$ra to caller buffer)
        {
            FunctionSpec s;
            s.native_name = "setjmp_refuse";
            s.source_entry = 0x001ddf40u;
            FailureV2 f;
            require(!analyze_function_v2(elf, s, f) && f.kind == ErrorKind::unbound_memory_provenance,
                    "setjmp uninitialized callee-save capture must fail closed");
        }

        // 4. Fail-closed: longjmp (0x001ddf98 overwrites $ra from non-$sp buffer)
        {
            FunctionSpec s;
            s.native_name = "longjmp_refuse";
            s.source_entry = 0x001ddf98u;
            FailureV2 f;
            require(!analyze_function_v2(elf, s, f) && f.kind == ErrorKind::unsupported_control_flow,
                    "longjmp external $ra overwrite must fail closed");
        }

        // 5. Fail-closed: raw hardware register address 0x1000e000 (0x00102580)
        {
            FunctionSpec s;
            s.native_name = "hwreg_refuse";
            s.source_entry = 0x00102580u;
            FailureV2 f;
            require(!analyze_function_v2(elf, s, f) && f.kind == ErrorKind::unbound_memory_provenance,
                    "raw hardware register base must fail closed");
        }

        // 6. Fail-closed: indirect jump / jalr
        {
            FunctionSpec s;
            s.native_name = "bad_pc_refuse";
            s.source_entry = 0x00001000u; // unmapped non-exec address
            FailureV2 f;
            require(!analyze_function_v2(elf, s, f) && f.kind == ErrorKind::decode_error,
                    "unmapped PC must fail closed");
        }

        // 7. Positive admission: verify real multi-block + FPU + loop + stack functions lift & emit cleanly
        {
            ManifestV2 m;
            m.source_sha256 = good_sha;
            m.shared_const_regions.push_back(ConstDataRegion{0x00530000u, 0x00598110u, "kSharedRodata_0"});
            for (const std::uint32_t va : {0x00102440u, 0x00102478u, 0x00186790u, 0x0026df10u, 0x00296d08u}) {
                FunctionSpec s;
                s.native_name = "test_" + std::to_string(va);
                s.source_entry = va;
                s.source_gp = 0x006540f0u;
                s.allow_gp_fields = false;
                m.functions.push_back(s);
            }
            FailureV2 f;
            auto out = emit_native_typed_v2(elf, m, f);
            require(bool(out), "positive v2 emission must succeed");
            require(out->analyzed.size() == 5, "expected 5 emitted functions");
            require(out->implementation.find("g_ram") == std::string::npos, "zero g_ram allowed");
            require(out->implementation.find("c.r[") == std::string::npos, "zero c.r[...] allowed");
        }

        // 8. Strict Stage-B contract: scalar stack lowering + refusal of MemSpan functions
        {
            // Function 0x00102440 uses MemSpan (must fail closed under strict_stage_b)
            FunctionSpec s;
            s.native_name = "mem_span_reject";
            s.source_entry = 0x00102440u;
            s.strict_stage_b = true;
            FailureV2 f;
            require(!analyze_function_v2(elf, s, f) && f.kind == ErrorKind::unbound_memory_provenance,
                    "strict_stage_b must refuse MemSpan provenance");

            // Source00102478 indexes an original-VA ELF window returning DMA
            // addresses. It needs a native device/service replacement, not a
            // typed uint32 table containing the same device addresses.
            FunctionSpec ro;
            ro.native_name = "readonly_address_window_reject";
            ro.source_entry = 0x00102478u;
            ro.source_gp = 0x006540f0u;
            ro.strict_stage_b = true;
            const std::vector<ConstDataRegion> regions{
                ConstDataRegion{0x00530000u, 0x00598110u, "diagnostic_source_bytes"}};
            ro.shared_const_regions = &regions;
            FailureV2 rf;
            const auto rejected_ro = analyze_function_v2(elf, ro, rf);
            // The image-derived address-role gate may reject the LUI/ADDIU
            // observable before the later byte-window gate is reached.
            const bool named_ro_refusal =
                rf.detail.find("original-address readonly window") != std::string::npos ||
                rf.detail.find("unproved original-image address role observable") != std::string::npos;
            if (rejected_ro || rf.kind != ErrorKind::unbound_memory_provenance || !named_ro_refusal) {
                throw std::runtime_error(std::format("opaque source-address refusal mismatch: {} ({})",
                                                     error_kind_name(rf.kind), rf.detail));
            }

            // Native stack/scalar functions emit no byte frames or RAM helpers.
            ManifestV2 mb;
            mb.source_sha256 = good_sha;
            mb.shared_const_regions.push_back(ConstDataRegion{0x00530000u, 0x00598110u, "kSharedRodata_0"});
            mb.strict_stage_b = true;
            for (const std::uint32_t va : {0x00102be0u, 0x00121d30u}) {
                FunctionSpec fn;
                fn.native_name = "sb_" + std::to_string(va);
                fn.source_entry = va;
                fn.source_gp = 0x006540f0u;
                fn.allow_gp_fields = false;
                fn.strict_stage_b = true;
                mb.functions.push_back(fn);
            }
            FailureV2 fb;
            auto outb = emit_native_typed_v2(elf, mb, fb);
            if (!outb) {
                throw std::runtime_error(std::format("strict_stage_b failed at 0x{:08x}: {} ({})",
                                                     fb.source_entry, error_kind_name(fb.kind), fb.detail));
            }
            const std::string all_b = outb->header + "\n" + outb->implementation;
            // This source entry consumes r3 without a proved native input ABI.
            // Earlier lowering substituted zero and incorrectly treated it as
            // a positive stack case. Constructed frame controls cover actual
            // stack scalarization; do not invent this entry binding.
            FunctionSpec unbound;
            unbound.native_name = "source_unbound_r3";
            unbound.source_entry = 0x00296d08u;
            unbound.source_gp = 0x006540f0u;
            unbound.strict_stage_b = true;
            unbound.allow_gp_fields = false;
            FailureV2 input_failure;
            require(!analyze_function_v2(elf, unbound, input_failure) &&
                    input_failure.kind == ErrorKind::unbound_memory_provenance &&
                    input_failure.detail.find("unbound incoming register ABI r3") != std::string::npos,
                    "source00296d08 requires a proved r3 input binding");
            require(all_b.find("sb_1059808_arg4") != std::string::npos || all_b.find("arg_s4.f_0004") != std::string::npos,
                    "expected typed struct arg_s4.f_0004 in 0x00102be0");
            require(all_b.find("arg_s4.f_0000") != std::string::npos, "expected typed struct arg_s4.f_0000 in 0x00102be0");
            require(all_b.find("MemSpan") == std::string::npos, "strict_stage_b forbids MemSpan");
            require(all_b.find("buf_ld") == std::string::npos, "strict_stage_b forbids buf_ld");
            require(all_b.find("buf_st") == std::string::npos, "strict_stage_b forbids buf_st");
            require(all_b.find("frame.data()") == std::string::npos, "strict_stage_b forbids frame.data()");
            require(all_b.find("alignas(16) std::array<std::uint8_t") == std::string::npos, "strict_stage_b forbids byte-array frame");
            require(all_b.find("std::memcpy") == std::string::npos, "strict_stage_b forbids std::memcpy");
            require(all_b.find("0x10000000") == std::string::npos, "strict_stage_b forbids synthetic span tags");

            // Guest ELF/BSS pointer returns must fail closed under strict_stage_b
            for (const std::uint32_t bad_va : {0x00100500u, 0x001534b0u, 0x003be970u}) {
                FunctionSpec sp;
                sp.native_name = "ptr_ret_reject";
                sp.source_entry = bad_va;
                sp.strict_stage_b = true;
                sp.shared_const_regions = &mb.shared_const_regions;
                FailureV2 fp;
                require(!analyze_function_v2(elf, sp, fp) && fp.kind == ErrorKind::unbound_memory_provenance,
                        "strict_stage_b must refuse guest ELF/BSS pointer return");
            }
        }

        // Fixed, proved fields outside the historical test buffer are still
        // ordinary native fields. No source-sized padding or byte frame.
        {
            ManifestV2 far;
            far.source_sha256 = good_sha;
            far.strict_stage_b = true;
            for (const auto entry : {0x0030e1b0u, 0x0014de80u, 0x001317a0u}) {
                FunctionSpec fn;
                fn.native_name = std::format("far_{:08x}", entry);
                fn.source_entry = entry;
                fn.strict_stage_b = true;
                fn.allow_gp_fields = false;
                far.functions.push_back(fn);
            }
            FailureV2 failure;
            const auto result = emit_native_typed_v2(elf, far, failure);
            require(bool(result), "proved large fixed-offset native fields must lower");
            require(result->header.find("f_1fd0") != std::string::npos,
                    "source8144 displacement must become a named native field");
            require(result->header.find("f_0ca8") != std::string::npos,
                    "source3240 displacement must become a named native field");
            const auto output = result->header + result->implementation;
            require(output.find("MemSpan") == std::string::npos &&
                    output.find("buf_ld") == std::string::npos &&
                    output.find("buf_st") == std::string::npos &&
                    output.find("std::array<std::uint8_t") == std::string::npos,
                    "large fields cannot introduce byte buffers or guest-layout padding");
        }

        std::puts("PASS test_native_typed_v2: fail-closed refusals + zero-emulation contract checks passed");
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "FAIL test_native_typed_v2: %s\n", e.what());
        return 1;
    }
}
