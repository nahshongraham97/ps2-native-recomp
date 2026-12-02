#include "native_typed_v2.hpp"
#include <algorithm>
#include <cstdio>
#include <fstream>
#include <stdexcept>
#include <string>
#include <tuple>
#include <unordered_set>

// Constructed source-word controls: no retail/reference execution and no
// architectural-state interpreter. Exercise the actual public strict analyzer
// and emitter, including both reachable CFG arms and ordinary/likely delays.
using namespace recomp::typed_v2;
int main(int argc, char** argv) try {
    struct Case {
        std::uint32_t entry;
        const char* name;
        std::vector<std::uint32_t> words;
        bool expected;
        const char* abi;
    };
    const std::vector<Case> cases{
        {0x00100000u, "unbound_f0_mfc1", {0x44020000u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00100100u, "unbound_f3_arithmetic", {0x46031800u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00100200u, "defined_mtc1_mfc1", {0x44840000u, 0x44020000u, 0x03e00008u, 0x00000000u}, true, "arg4"},
        {0x00100300u, "incoming_f12_move", {0x46006006u, 0x03e00008u, 0x00000000u}, true, "fpr12"},
        {0x00100400u, "sqrt_uses_ft_only", {0x460c0004u, 0x03e00008u, 0x00000000u}, true, "fpr12"},
        {0x00100500u, "wrong_destination_keep_arg4", {0x44802000u, 0x44082000u, 0x34820000u, 0x03e00008u, 0x00000000u}, true, "arg4"},
        {0x00100600u, "wrong_destination_cannot_define_gpr3", {0x44801800u, 0x44081800u, 0x0060102du, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00100700u, "unbound_condition", {0x45010001u, 0x24020007u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00100800u, "defined_condition_CF", {0x46000030u, 0x45010001u, 0x24020007u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00100900u, "defined_compare_consumed", {0x460e6032u, 0x45010001u, 0x24020007u, 0x03e00008u, 0x00000000u}, true, "fpr12"},
        {0x00100a00u, "unbound_accumulator", {0x460e601cu, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00100b00u, "defined_accumulator", {0x460e601au, 0x460e601cu, 0x03e00008u, 0x00000000u}, true, "fpr12"},
        {0x00100c00u, "unbound_lo", {0x00001012u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00100d00u, "unbound_hi", {0x00001010u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00100e00u, "mult_lo", {0x00850018u, 0x00001012u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00100f00u, "div_hi", {0x0085001au, 0x00001010u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00101000u, "mthi_not_lo", {0x00800011u, 0x00001012u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00101100u, "mtlo_lo", {0x00800013u, 0x00001012u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00101200u, "bank0_not_bank1", {0x00850018u, 0x70001012u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00101300u, "bank1_mult_lo", {0x70850018u, 0x70001012u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00101400u, "madd_needs_hi_lo", {0x70850000u, 0x00001012u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00101500u, "madd_initialized", {0x00800011u, 0x00a00013u, 0x70850000u, 0x00001012u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00101600u, "madd_hi_edge", {0x00800011u, 0x00a00013u, 0x70c70000u, 0x00001010u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00101700u, "madd1_hi_edge", {0x70800011u, 0x70a00013u, 0x70c70020u, 0x70001010u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00101800u, "unbound_stack_lwc1", {0x27bdfff0u, 0xc7a00000u, 0x27bd0010u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00101900u, "defined_stack_swc1", {0x27bdfff0u, 0xe7ac0000u, 0xc7a00000u, 0x27bd0010u, 0x03e00008u, 0x00000000u}, true, "fpr12"},
        {0x00101a00u, "partial_stack_bytes", {0x27bdfff0u, 0xa7a00000u, 0xc7a00000u, 0x27bd0010u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00101b00u, "all_stack_bytes", {0x27bdfff0u, 0xa7a00000u, 0xa7a00002u, 0xc7a00000u, 0x27bd0010u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00101c00u, "param_field_lwc1", {0xc4800000u, 0x03e00008u, 0x00000000u}, true, "struct4"},
        {0x00101d00u, "stack_address_scalarized", {0x449d0000u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00101e00u, "spilled_stack_address", {0x27bdfff0u, 0xafbd0000u, 0xc7a00000u, 0x27bd0010u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00101f00u, "unbound_fcr31", {0x4442f800u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00102000u, "defined_fcr31", {0x44c0f800u, 0x4442f800u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00102100u, "unproved_fcr0", {0x44420000u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00102200u, "fpr_one_arm", {0x10800002u, 0x00000000u, 0x44800000u, 0x44020000u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00102300u, "fpr_both_arms", {0x10800004u, 0x00000000u, 0x44800000u, 0x10000002u, 0x00000000u, 0x44840000u, 0x44020000u, 0x03e00008u, 0x00000000u}, true, "arg4"},
        {0x00102400u, "likely_delay_only_definition", {0x50800001u, 0x44800000u, 0x44020000u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00102500u, "likely_prior_definition", {0x44800000u, 0x50800001u, 0x44840000u, 0x44020000u, 0x03e00008u, 0x00000000u}, true, "arg4"},
        {0x00102600u, "f0_return_one_arm", {0x10800002u, 0x00000000u, 0x44840000u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00102700u, "condition_one_arm", {0x10800002u, 0x00000000u, 0x46000030u, 0x45010001u, 0x24020007u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00102800u, "stack_one_arm", {0x27bdfff0u, 0x10800002u, 0x00000000u, 0xe7ac0000u, 0xc7a00000u, 0x27bd0010u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00102920u, "backwards_true_entry", {0x03e00008u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x00000000u, 0x44800000u, 0x08040a40u, 0x00000000u}, true, ""},
        {0x00102a00u, "call_clobbers_f12", {0x27bdfff0u, 0xffbf0000u, 0x0c043c40u, 0x00000000u, 0x44026000u, 0xdfbf0000u, 0x27bd0010u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00102b00u, "call_defines_return_f0", {0x27bdfff0u, 0xffbf0000u, 0x0c043c00u, 0x00000000u, 0x44020000u, 0xdfbf0000u, 0x27bd0010u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00102c00u, "call_arg_cannot_reuse_entry_f12", {0x27bdfff0u, 0xffbf0000u, 0x0c043c40u, 0x00000000u, 0x0c043c80u, 0x00000000u, 0x24020007u, 0xdfbf0000u, 0x27bd0010u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00102d00u, "call_arg_redefined_f12", {0x27bdfff0u, 0xffbf0000u, 0x0c043c40u, 0x00000000u, 0x44806000u, 0x0c043c80u, 0x00000000u, 0x24020007u, 0xdfbf0000u, 0x27bd0010u, 0x03e00008u, 0x00000000u}, true, ""},
        {0x00102e00u, "unbound_stack_identity_return", {0x03a0102du, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00102f00u, "unbound_global_identity_return", {0x0380102du, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00103000u, "unbound_stack_identity_branch", {0x13a00003u, 0x24020001u, 0x03e00008u, 0x00000000u, 0x03e00008u, 0x24020002u}, false, ""},
        {0x00103100u, "unbound_stack_identity_store", {0xac9d0000u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00103200u, "unbound_global_identity_store", {0xac9c0000u, 0x03e00008u, 0x00000000u}, false, ""},
        {0x00103300u, "opaque_f20_roundtrip", {0x27bdfff0u, 0xe7b40000u, 0x4484a000u, 0x4402a000u, 0xc7b40000u, 0x27bd0010u, 0x03e00008u, 0u}, true, "arg4"},
        {0x00103400u, "opaque_f20_unchanged_roundtrip", {0x27bdfff0u, 0xe7b40000u, 0xc7b40000u, 0x24020007u, 0x27bd0010u, 0x03e00008u, 0u}, true, "no_fpr20"},
        {0x00103500u, "restored_opaque_f20_is_not_data", {0x27bdfff0u, 0xe7b40000u, 0x4484a000u, 0xc7b40000u, 0x4402a000u, 0x27bd0010u, 0x03e00008u, 0u}, false, ""},
        {0x00103600u, "opaque_f20_spill_is_not_integer_data", {0x27bdfff0u, 0xe7b40000u, 0x8fa20000u, 0xc7b40000u, 0x27bd0010u, 0x03e00008u, 0u}, false, ""},
        {0x00103700u, "opaque_f20_external_store_refused", {0xe4940000u, 0x24020007u, 0x03e00008u, 0u}, false, ""},
        {0x00103800u, "opaque_f20_restore_wrong_register", {0x27bdfff0u, 0xe7b40000u, 0xc7b50000u, 0x24020007u, 0x27bd0010u, 0x03e00008u, 0u}, false, ""},
        {0x00103900u, "opaque_f20_partial_overwrite_refused", {0x27bdfff0u, 0xe7b40000u, 0xa7a00002u, 0xc7b40000u, 0x24020007u, 0x27bd0010u, 0x03e00008u, 0u}, false, ""},
        {0x00103a00u, "opaque_f20_one_arm_save_refused", {0x27bdfff0u, 0x10800002u, 0u, 0xe7b40000u, 0xc7b40000u, 0x24020007u, 0x27bd0010u, 0x03e00008u, 0u}, false, ""},
        {0x00103b00u, "written_f20_source_proved_preserved", {0x27bdfff0u, 0xffbf0008u, 0xe7b40000u, 0x4484a000u, 0x0c043c40u, 0u, 0x4402a000u, 0xc7b40000u, 0xdfbf0008u, 0x27bd0010u, 0x03e00008u, 0u}, true, "arg4"},
        {0x00103c00u, "written_f20_unproved_callee_refused", {0x27bdfff0u, 0xffbf0008u, 0xe7b40000u, 0x4484a000u, 0x0c043c00u, 0u, 0x4402a000u, 0xc7b40000u, 0xdfbf0008u, 0x27bd0010u, 0x03e00008u, 0u}, false, ""},
        {0x00103d00u, "unresolved_stack_alias_lwc1_refused", {0x27bdfff0u, 0xe7ac0000u, 0x10800004u, 0u, 0x27a80000u, 0x10000002u, 0u, 0x27a80004u, 0xc5000000u, 0x27bd0010u, 0x03e00008u, 0u}, false, ""},
        {0x00103e00u, "unresolved_stack_store_kills_opaque_restore", {0x27bdfff0u, 0xe7b40000u, 0x10800004u, 0u, 0x27a80000u, 0x10000002u, 0u, 0x27a80004u, 0xe50c0000u, 0xc7b40000u, 0x24020007u, 0x27bd0010u, 0x03e00008u, 0u}, false, ""},
        {0x00103f00u, "context_ra_sd_valid", {0x27bdfff0u,0xffbf0000u,0x0c043c40u,0x00000000u,0xdfbf0000u,0x24020007u,0x03e00008u,0x27bd0010u}, true, ""},
        {0x00104000u, "context_ra_sq_valid", {0x27bdffe0u,0x7fbf0000u,0x0c043c40u,0x00000000u,0x7bbf0000u,0x24020007u,0x03e00008u,0x27bd0020u}, true, ""},
        {0x00104100u, "context_tail_valid", {0x27bdfff0u,0xffbf0000u,0xdfbf0000u,0x08043c40u,0x27bd0010u}, true, ""},
        {0x00104200u, "context_sp_both_arms_valid", {0x27bdfff0u,0x10800004u,0x00000000u,0x27bd0010u,0x08041087u,0x00000000u,0x27bd0010u,0x03e00008u,0x24020007u}, true, ""},
        {0x00104300u, "context_wrong_sp_delay", {0x27bdfff0u,0x24020007u,0x03e00008u,0x27bd0008u}, false, ""},
        {0x00104400u, "context_deferred_sp_after_return", {0x27bdfff0u,0x24020007u,0x03e00008u,0x00000000u,0x27bd0010u}, false, ""},
        {0x00104500u, "context_overwritten_ra_slot", {0x27bdfff0u,0xffbf0000u,0x0c043c40u,0x00000000u,0xffa00000u,0xdfbf0000u,0x24020007u,0x03e00008u,0x27bd0010u}, false, ""},
        {0x00104600u, "context_conditional_ra_restore", {0x27bdffe0u,0xffbf0010u,0xafa40000u,0x0c043c40u,0x00000000u,0x8fa80000u,0x11000002u,0x00000000u,0xdfbf0010u,0x24020007u,0x03e00008u,0x27bd0020u}, false, ""},
        {0x00104700u, "context_call_without_ra_save", {0x27bdfff0u,0x0c043c40u,0x00000000u,0x24020007u,0x03e00008u,0x27bd0010u}, false, ""},
        {0x00104800u, "context_jal_delay_saves_new_link", {0x27bdfff0u,0x0c043c40u,0xffbf0000u,0xdfbf0000u,0x24020007u,0x03e00008u,0x27bd0010u}, false, ""},
        {0x00104900u, "context_jr_delay_restores_too_late", {0x27bdfff0u,0xffbf0000u,0x0c043c40u,0x00000000u,0x27bd0010u,0x24020007u,0x03e00008u,0xdfbffff0u}, false, ""},
        {0x00104a00u, "context_tail_wrong_sp", {0x27bdfff0u,0x08043c40u,0x00000000u}, false, ""},
        {0x00104b00u, "context_sp_disagrees_at_join", {0x27bdfff0u,0x10800004u,0x00000000u,0x27bd0010u,0x10000002u,0x00000000u,0x27bd0008u,0x03e00008u,0x24020007u}, false, ""},
    };
    std::vector<std::uint8_t> bytes(0x10100u);
    auto put = [&](std::size_t at, std::uint32_t word, unsigned count = 4) {
        for (unsigned n = 0; n < count; ++n) bytes.at(at+n) = static_cast<std::uint8_t>(word >> (n*8));
    };
    const std::uint8_t ident[]{0x7f, 'E', 'L', 'F', 1, 1, 1};
    std::copy(std::begin(ident), std::end(ident), bytes.begin());
    put(28, 52); put(40, 52, 2); put(42, 32, 2); put(44, 1, 2);
    const std::uint32_t segment[]{1, 0x100, 0x100000, 0x100000, 0x10000, 0x10000, 7, 16};
    for (unsigned n = 0; n < 8; ++n) put(52+4*n, segment[n]);
    std::unordered_set<std::uint32_t> entries{0x10f000u, 0x10f100u, 0x10f200u};
    for (const auto& value : cases) {
        entries.insert(value.entry);
        const auto body = std::string(value.name) == "backwards_true_entry" ? value.entry-0x20 : value.entry;
        for (std::size_t n = 0; n < value.words.size(); ++n) put(0x100+body-0x100000+4*n, value.words[n]);
    }
    const std::vector<std::pair<std::uint32_t, std::vector<std::uint32_t>>> callees_source{
        {0x10f000u, {0x44800000u, 0x03e00008u, 0u}},
        {0x10f100u, {0x03e00008u, 0u}},
        {0x10f200u, {0x46006006u, 0x03e00008u, 0u}},
    };
    for (const auto& [pc, words] : callees_source)
        for (std::size_t n = 0; n < words.size(); ++n) put(0x100+pc-0x100000+4*n, words[n]);
    std::vector<CalleeSpec> callees;
    for (auto [pc, name, ret] : {
            std::tuple{0x10f000u, "callee_float", ReturnKind::fpr_f32},
            std::tuple{0x10f100u, "callee_void", ReturnKind::none_void},
            std::tuple{0x10f200u, "callee_arg", ReturnKind::fpr_f32}}) {
        CalleeSpec c; c.source_entry = pc; c.native_name = name; c.ret = ret;
        if (pc == 0x10f200u) { ParamSpec p; p.kind = ParamKind::fpr_f32; p.reg_index = 12; c.params.push_back(p); }
        callees.push_back(c);
    }
    ManifestV2 manifest;
    manifest.source_sha256 = "cbad80866a78b11064834d415c7b0a42b503df186b81667f275edc387527a549";
    manifest.strict_stage_b = true;
    unsigned accepted{}, refused{};
    for (const auto& value : cases) {
        FunctionSpec spec; spec.native_name = value.name; spec.source_entry = value.entry;
        spec.strict_stage_b = true; spec.allow_gp_fields = false; spec.all_function_entries = &entries;
        spec.allow_direct_calls = true; spec.callees = callees;
        FailureV2 failure; auto actual = analyze_function_v2(bytes, spec, failure);
        bool match = bool(actual) == value.expected;
        if (actual) {
            ++accepted;
            auto has = [&](ParamKind kind, unsigned reg) {
                return std::any_of(actual->params.begin(), actual->params.end(), [&](const auto& p) { return p.kind == kind && p.reg_index == reg; });
            };
            const std::string abi = value.abi;
            if (abi == "arg4") match &= has(ParamKind::gpr_u64, 4);
            if (abi == "fpr12") match &= has(ParamKind::fpr_f32, 12);
            if (abi == "struct4") match &= has(ParamKind::struct_const, 4);
            if (abi == "no_fpr20") match &= !has(ParamKind::fpr_f32, 20);
            spec.infer_signature = false; spec.params = actual->params; spec.ret = actual->ret;
            spec.ret_mem_param_reg = actual->ret_mem_param_reg; manifest.functions.push_back(spec);
        } else { ++refused; match &= failure.kind == ErrorKind::unbound_memory_provenance; }
        if (!match) throw std::runtime_error(std::string(value.name)+": wrong decision/ABI "+failure.detail);
    }
    for (const auto& c : callees) {
        FunctionSpec spec; spec.source_entry = c.source_entry; spec.native_name = c.native_name;
        spec.strict_stage_b = true; spec.allow_gp_fields = false; spec.all_function_entries = &entries;
        spec.infer_signature = false; spec.params = c.params; spec.ret = c.ret; manifest.functions.push_back(spec);
    }
    FailureV2 failure; auto emitted = emit_native_typed_v2(bytes, manifest, failure);
    if (!emitted) throw std::runtime_error("positive emit: "+failure.detail);
    if (emitted->implementation.find("const std::int64_t acc =") != std::string::npos ||
        emitted->implementation.find("const std::uint64_t prod = acc + static_cast<std::uint64_t>(product)") == std::string::npos)
        throw std::runtime_error("MADD must concatenate/add modulo64 without signed overflow/negative shift");
    // Optional output is useful for separately compiling the actual emitted TU.
    if (argc == 2) {
        std::ofstream(std::string(argv[1])+"/native_typed_retail_v2.hpp") << emitted->header;
        std::ofstream(std::string(argv[1])+"/native_typed_retail_v2.cpp") << emitted->implementation;
    }
    std::printf("PASS strict-definite-state %zu cases accepted=%u refused=%u\n", cases.size(), accepted, refused);
    return 0;
} catch (const std::exception& error) { std::fprintf(stderr, "FAIL %s\n", error.what()); return 1; }
