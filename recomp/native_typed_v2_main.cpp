#include "native_typed_v2.hpp"
#include "native_source_boundary_contracts.hpp"

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <format>
#include <fstream>
#include <iterator>
#include <limits>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <unordered_set>
#include <vector>

using namespace recomp::typed_v2;
namespace fs = std::filesystem;

namespace {

std::vector<std::uint8_t> read_bytes(const fs::path& path) {
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    if (!in) throw std::runtime_error("cannot open input file: " + path.string());
    const auto sz = in.tellg();
    in.seekg(0, std::ios::beg);
    std::vector<std::uint8_t> data(static_cast<std::size_t>(sz));
    if (sz > 0) in.read(reinterpret_cast<char*>(data.data()), sz);
    if (in.bad()) throw std::runtime_error("cannot read input file: " + path.string());
    return data;
}

std::string read_text(const fs::path& path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) throw std::runtime_error("cannot open existing output: " + path.string());
    return std::string(std::istreambuf_iterator<char>(in), {});
}

void publish(const fs::path& path, const std::string& bytes) {
    if (fs::exists(path)) {
        if (read_text(path) == bytes) return;
    }
    std::ofstream out(path, std::ios::binary);
    if (!out) throw std::runtime_error("cannot create generated output: " + path.string());
    out.write(bytes.data(), static_cast<std::streamsize>(bytes.size()));
    out.close();
    if (!out) throw std::runtime_error("cannot finish generated output: " + path.string());
}

std::vector<std::uint32_t> load_slus_addrs(const fs::path& csv_path) {
    std::ifstream in(csv_path);
    if (!in) throw std::runtime_error("cannot open ledger CSV: " + csv_path.string());
    std::vector<std::uint32_t> addrs;
    std::string line;
    std::getline(in, line);
    while (std::getline(in, line)) {
        if (line.rfind("SLUS_214.10,", 0) != 0) continue;
        const auto p1 = line.find(',');
        const auto p2 = line.find(',', p1 + 1);
        if (p1 == std::string::npos || p2 == std::string::npos) continue;
        addrs.push_back(static_cast<std::uint32_t>(std::stoul(line.substr(p1 + 1, p2 - p1 - 1), nullptr, 16)));
    }
    return addrs;
}

} // namespace

int main(int argc, char** argv) {
    try {
        if (argc < 5) {
            std::fprintf(stderr, "usage: native_typed_v2_recomp ELF FUNCTIONS_CSV OUT_DIR ELF_SHA256 [--strict-stage-b] [--with-session-gp]\n");
            return 2;
        }
        const auto elf = read_bytes(argv[1]);
        const auto addrs = load_slus_addrs(argv[2]);
        const fs::path out_dir = argv[3];
        const std::string sha = argv[4];
        bool strict_stage_b = false;
        bool with_session_gp = false;
        for (int i = 5; i < argc; ++i) {
            const std::string_view arg = argv[i];
            if (arg == "--strict-stage-b") strict_stage_b = true;
            else if (arg == "--with-session-gp") with_session_gp = true;
        }

        FailureV2 boundary_failure;
        const auto source_boundaries = authenticate_native_typed_v2_source_boundaries(
            elf, sha, retail_source_boundary_contracts(), boundary_failure);
        if (!source_boundaries) throw std::runtime_error("source boundary authentication refused: " + boundary_failure.detail);

        std::unordered_set<std::uint32_t> all_entries(addrs.begin(), addrs.end());
        std::vector<ConstDataRegion> ro_regions = {
            ConstDataRegion{0x00500000u, 0x00598110u, "kSharedRodata_0"}
        };
        std::unordered_map<std::uint32_t, recomp::NativeFieldContract> session_gp;
        if (with_session_gp) {
            session_gp[0x0064dea4u] = recomp::NativeFieldContract{
                0x0064dea4u,
                "mka::retail::NativeRetailGameSession",
                "scalar_mode",
                "store_scalar_mode_from_source",
                "RetailGameSessionFailure",
                recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064e990u] = recomp::NativeFieldContract{
                0x0064e990u,
                "mka::retail::NativeRetailGameSession",
                "auxiliary_first",
                "store_auxiliary_first_from_source",
                "RetailGameSessionFailure",
                recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064e9a8u] = recomp::NativeFieldContract{
                0x0064e9a8u,
                "mka::retail::NativeRetailGameSession",
                "auxiliary_second",
                "store_auxiliary_second_from_source",
                "RetailGameSessionFailure",
                recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064e180u] = recomp::NativeFieldContract{
                0x0064e180u,
                "mka::retail::NativeRetailGameSession",
                "record_word_64e180",
                "store_record_word_64e180_from_source",
                "RetailGameSessionFailure",
                recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064e1f0u] = recomp::NativeFieldContract{
                0x0064e1f0u,
                "mka::retail::NativeRetailGameSession",
                "record_word_64e1f0",
                "store_record_word_64e1f0_from_source",
                "RetailGameSessionFailure",
                recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064e290u] = recomp::NativeFieldContract{
                0x0064e290u,
                "mka::retail::NativeRetailGameSession",
                "record_word_64e290",
                "store_record_word_64e290_from_source",
                "RetailGameSessionFailure",
                recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064e2a0u] = recomp::NativeFieldContract{
                0x0064e2a0u,
                "mka::retail::NativeRetailGameSession",
                "record_word_64e2a0",
                "store_record_word_64e2a0_from_source",
                "RetailGameSessionFailure",
                recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064eac0u] = recomp::NativeFieldContract{
                0x0064eac0u,
                "mka::retail::NativeRetailGameSession",
                "record_word_64eac0",
                "store_record_word_64eac0_from_source",
                "RetailGameSessionFailure",
                recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064eac4u] = recomp::NativeFieldContract{
                0x0064eac4u,
                "mka::retail::NativeRetailGameSession",
                "record_word_64eac4",
                "store_record_word_64eac4_from_source",
                "RetailGameSessionFailure",
                recomp::NativeValueType::signed_word,
            };
            // Existing Session-owned numeric words. Original addresses are
            // compiler evidence only; generated code calls typed accessors.
            session_gp[0x0064deb8u] = recomp::NativeFieldContract{
                0x0064deb8u, "mka::retail::NativeRetailGameSession",
                "record_word_64deb8", "store_record_word_64deb8_from_source",
                "RetailGameSessionFailure", recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064e500u] = recomp::NativeFieldContract{
                0x0064e500u, "mka::retail::NativeRetailGameSession",
                "record_word_64e500", "store_record_word_64e500_from_source",
                "RetailGameSessionFailure", recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064e0dcu] = recomp::NativeFieldContract{
                0x0064e0dcu, "mka::retail::NativeRetailGameSession",
                "record_word_64e0dc", "store_record_word_64e0dc_from_source",
                "RetailGameSessionFailure", recomp::NativeValueType::signed_word,
            };
            session_gp[0x0064c808u] = recomp::NativeFieldContract{
                0x0064c808u, "mka::retail::NativeRetailGameSession",
                "fx_random_state_word", "store_fx_random_state_word_from_source",
                "RetailGameSessionFailure", recomp::NativeValueType::signed_word,
            };
            static constexpr std::uint32_t kAuditedGpScalars[] = {
                0x0064deb0u, 0x0064deb4u, 0x0064dfa8u, 0x0064dfacu, 0x0064dfccu, 0x0064dfd0u,
                0x0064dfd4u, 0x0064e09cu, 0x0064e0acu, 0x0064e0b4u, 0x0064e0bcu, 0x0064e0c4u,
                0x0064e0e0u, 0x0064e148u, 0x0064e1ccu, 0x0064e1d0u, 0x0064e1e8u, 0x0064e2a4u,
                0x0064e2a8u, 0x0064e2acu, 0x0064e6acu, 0x0064e784u, 0x0064e788u, 0x0064e78cu,
                0x0064e790u, 0x0064e7a0u, 0x0064e7fcu, 0x0064e85cu, 0x0064e860u, 0x0064e874u,
                0x0064e878u, 0x0064e904u, 0x0064e908u, 0x0064e9ccu, 0x0064ea04u, 0x0064ea80u,
                0x0064eae0u, 0x0064eb34u, 0x0064eb54u, 0x0064eb70u, 0x0064eb7cu, 0x0064eb80u,
                0x0064eb84u, 0x0064eb88u, 0x0064ecfcu, 0x0064ed04u, 0x0064ed8cu, 0x0064ed98u,
                0x0064edf4u, 0x0064edfcu, 0x0064eee4u, 0x0064ef04u, 0x0064ef08u, 0x0064ef10u,
                0x0064ef20u, 0x0064ef44u, 0x0064ef60u, 0x0064ef6cu, 0x0064ef70u, 0x0064ef84u,
                0x0064f080u, 0x0064f094u, 0x0064f098u, 0x0064f0a8u, 0x0064f140u, 0x0064f218u,
                0x0064f270u, 0x0064f3acu, 0x0064f3b0u, 0x0064f3fcu, 0x0064f400u, 0x0064f408u
            };
            for (const std::uint32_t addr : kAuditedGpScalars) {
                session_gp[addr] = recomp::NativeFieldContract{
                    addr, "mka::retail::NativeRetailGameSession",
                    std::format("record_word_{:06x}", addr),
                    std::format("store_record_word_{:06x}_from_source", addr),
                    "RetailGameSessionFailure", recomp::NativeValueType::signed_word,
                };
            }
        }

        std::unordered_map<std::uint32_t, CalleeSpec> known_callees;
        if (with_session_gp) {
            known_callees[0x00185C30u] = CalleeSpec{
                0x00185C30u, "retail_random_low16_range_185c30",
                {ParamSpec{4, ParamKind::gpr_u32, false, {}}}, ReturnKind::gpr_u32, 0, true};
            known_callees[0x0026D4A0u] = CalleeSpec{
                0x0026D4A0u, "retail_random_next_26d4a0",
                {}, ReturnKind::gpr_u32, 0, true};
            known_callees[0x0026D8E0u] = CalleeSpec{
                0x0026D8E0u, "retail_random_seed_26d8e0",
                {ParamSpec{4, ParamKind::gpr_u32, false, {}}}, ReturnKind::none_void, 0, true};
        }
        std::vector<FunctionSpec> specs;
        std::map<std::uint32_t, AnalyzedFunction> lifted_by_entry;

        for (int wave = 1; wave <= 12; ++wave) {
            std::vector<AnalyzedFunction> wave_new;
            for (const std::uint32_t va : addrs) {
                if (lifted_by_entry.count(va)) continue;
                FunctionSpec spec;
                spec.native_name = std::format("fn_{:08x}", va);
                spec.source_entry = va;
                spec.source_boundaries = &*source_boundaries;
                spec.source_gp = 0x006540f0u;
                spec.infer_signature = true;
                spec.allow_gp_fields = with_session_gp;
                if (with_session_gp) spec.shared_gp_fields = &session_gp;
                spec.allow_direct_calls = (wave > 1);
                spec.strict_stage_b = strict_stage_b;
                spec.all_function_entries = &all_entries;
                spec.shared_const_regions = &ro_regions;
                if (wave > 1) spec.shared_callees = &known_callees;
                FailureV2 f;
                auto a = analyze_function_v2(elf, spec, f);
                if (a) wave_new.push_back(*a);
            }
            if (wave_new.empty()) break;
            for (const auto& a : wave_new) {
                lifted_by_entry[a.source_entry] = a;
                known_callees[a.source_entry] = CalleeSpec{
                    a.source_entry, a.native_name, a.params, a.ret, a.ret_mem_param_reg, a.needs_session, true
                };
                FunctionSpec fs;
                fs.native_name = a.native_name;
                fs.source_entry = a.source_entry;
                fs.source_boundaries = &*source_boundaries;
                fs.source_gp = 0x006540f0u;
                fs.params = a.params;
                fs.ret = a.ret;
                fs.ret_mem_param_reg = a.ret_mem_param_reg;
                fs.infer_signature = false;
                fs.allow_gp_fields = with_session_gp;
                if (with_session_gp) fs.shared_gp_fields = &session_gp;
                fs.allow_direct_calls = true;
                fs.strict_stage_b = strict_stage_b;
                fs.all_function_entries = &all_entries;
                fs.shared_callees = &known_callees;
                specs.push_back(std::move(fs));
            }
        }

        ManifestV2 manifest;
        manifest.source_sha256 = sha;
        manifest.shared_const_regions = ro_regions;
        manifest.functions = std::move(specs);
        manifest.strict_stage_b = strict_stage_b;

        FailureV2 emit_fail;
        auto sources = emit_native_typed_v2(elf, manifest, emit_fail);
        if (!sources) {
            std::fprintf(stderr, "native_typed_v2_recomp failed: %s at 0x%08x (pc 0x%08x): %s\n",
                         error_kind_name(emit_fail.kind), emit_fail.source_entry,
                         emit_fail.pc, emit_fail.detail.c_str());
            return 1;
        }

        if (strict_stage_b) {
            const std::string both = sources->header + "\n" + sources->implementation;
            const char* forbidden[] = {
                "MemSpan", "ConstMemSpan", "buf_ld", "buf_st", "buf_lwl", "buf_swl",
                "frame.data()", "alignas(16) std::array<std::uint8_t", "0x10000000",
                "std::memcpy", "g_ram", "g_spr", "c.r[", "ld32(", "st32("
            };
            for (const char* pat : forbidden) {
                if (both.find(pat) != std::string::npos) {
                    std::fprintf(stderr, "STRICT STAGE-B VIOLATION: found forbidden token '%s'\n", pat);
                    return 3;
                }
            }
        }

        std::ostringstream e2;
        e2 << "// Generated E2 differential verification dispatch table\n";
        auto field_bytes = [](StructFieldType t) -> unsigned {
            return (t == StructFieldType::f32) ? 4u : static_cast<unsigned>(t);
        };
        std::vector<std::size_t> pure_indices;
        for (std::size_t idx = 0; idx < sources->analyzed.size(); ++idx) {
            const auto& a = sources->analyzed[idx];
            if (a.needs_session) continue;
            pure_indices.push_back(idx);
            e2 << "static E2Result invoke_" << idx << "(std::uint64_t* gpr, float* fpr, E2SpanArg* spans) {\n"
               << "    (void)gpr; (void)fpr; (void)spans;\n"
               << "    E2Result res{};\n"
               << "    res.ret_kind = " << int(a.ret) << ";\n";
            std::ostringstream call_args;
            std::vector<const ParamSpec*> mut_structs;
            for (std::size_t pi = 0; pi < a.params.size(); ++pi) {
                if (pi) call_args << ", ";
                const auto& p = a.params[pi];
                switch (p.kind) {
                case ParamKind::gpr_u32: call_args << "static_cast<std::uint32_t>(gpr[" << unsigned(p.reg_index) << "])"; break;
                case ParamKind::gpr_u64: call_args << "gpr[" << unsigned(p.reg_index) << "]"; break;
                case ParamKind::fpr_f32: call_args << "fpr[" << unsigned(p.reg_index) << "]"; break;
                case ParamKind::mem_mut:
                    if (!strict_stage_b) call_args << "spans[" << unsigned(p.reg_index - 4) << "]";
                    break;
                case ParamKind::mem_const:
                    if (!strict_stage_b) call_args << "mka::retail::generated_v2::ConstMemSpan(spans[" << unsigned(p.reg_index - 4) << "])";
                    break;
                case ParamKind::struct_mut:
                case ParamKind::struct_const: {
                    const unsigned k = p.reg_index - 4u;
                    const std::string sname = std::format("sarg_{}", unsigned(p.reg_index));
                    e2 << "    mka::retail::generated_v2::" << a.native_name << "_arg" << unsigned(p.reg_index) << ' ' << sname << "{};\n";
                    for (const auto& sf : p.struct_fields) {
                        const unsigned nbytes = field_bytes(sf.type);
                        e2 << "    { std::uint64_t raw = 0; for (unsigned bi = 0; bi < " << nbytes << "u; ++bi) raw |= static_cast<std::uint64_t>(spans[" << k << "].data[" << sf.offset << "u + bi]) << (bi * 8u); "
                           << sname << '.' << std::format("f_{:04x}", sf.offset) << " = ";
                        if (sf.type == StructFieldType::f32) e2 << "std::bit_cast<float>(static_cast<std::uint32_t>(raw)); }\n";
                        else if (sf.type == StructFieldType::u8) e2 << "static_cast<std::uint8_t>(raw); }\n";
                        else if (sf.type == StructFieldType::u16) e2 << "static_cast<std::uint16_t>(raw); }\n";
                        else if (sf.type == StructFieldType::u32) e2 << "static_cast<std::uint32_t>(raw); }\n";
                        else e2 << "raw; }\n";
                    }
                    call_args << (p.nullable ? ("&" + sname) : sname);
                    if (p.kind == ParamKind::struct_mut) mut_structs.push_back(&p);
                    break;
                }
                }
            }
            switch (a.ret) {
            case ReturnKind::none_void:
                e2 << "    mka::retail::generated_v2::" << a.native_name << "(" << call_args.str() << ");\n";
                break;
            case ReturnKind::gpr_u32:
            case ReturnKind::gpr_u64:
                e2 << "    res.ret_u64 = mka::retail::generated_v2::" << a.native_name << "(" << call_args.str() << ");\n";
                break;
            case ReturnKind::fpr_f32:
                e2 << "    res.ret_f32 = std::bit_cast<std::uint32_t>(mka::retail::generated_v2::" << a.native_name << "(" << call_args.str() << "));\n";
                break;
            case ReturnKind::mem_mut:
            case ReturnKind::mem_const:
                if (!strict_stage_b) {
                    const unsigned k = a.ret_mem_param_reg - 4u;
                    e2 << "    { const auto rs = mka::retail::generated_v2::" << a.native_name << "(" << call_args.str() << ");\n"
                       << "      res.ret_u64 = rs.empty() ? 0ull : (0x" << std::format("{:08x}", 0x10000000u * (k + 1u))
                       << "ull + static_cast<std::uint32_t>(rs.data - spans[" << k << "].data)); }\n";
                }
                break;
            }
            for (const ParamSpec* mp : mut_structs) {
                const unsigned k = mp->reg_index - 4u;
                const std::string sname = std::format("sarg_{}", unsigned(mp->reg_index));
                for (const auto& sf : mp->struct_fields) {
                    const unsigned nbytes = field_bytes(sf.type);
                    const std::string fval = sname + '.' + std::format("f_{:04x}", sf.offset);
                    e2 << "    { const std::uint64_t raw = "
                       << (sf.type == StructFieldType::f32 ? std::format("std::bit_cast<std::uint32_t>({})", fval) : std::format("static_cast<std::uint64_t>({})", fval))
                       << "; for (unsigned bi = 0; bi < " << nbytes << "u; ++bi) spans[" << k << "].data[" << sf.offset << "u + bi] = static_cast<std::uint8_t>(raw >> (bi * 8u)); }\n";
                }
            }
            e2 << "    return res;\n}\n";
        }
        e2 << "const E2Entry kE2Entries[] = {\n";
        for (const std::size_t idx : pure_indices) {
            const auto& a = sources->analyzed[idx];
            std::uint32_t mem_mask = 0, gpr_u64_mask = 0;
            std::array<std::uint32_t, 8> span_bytes{};
            span_bytes.fill(512u); // Preserve the existing seed domain.
            for (const auto& p : a.params) {
                if (p.kind == ParamKind::gpr_u64) gpr_u64_mask |= (1u << (p.reg_index - 4u));
                if (p.kind == ParamKind::mem_mut || p.kind == ParamKind::mem_const ||
                    p.kind == ParamKind::struct_mut || p.kind == ParamKind::struct_const) {
                    mem_mask |= (1u << (p.reg_index - 4));
                }
                for (const auto& field : p.struct_fields) {
                    const std::uint64_t end = std::uint64_t(field.offset) + field_bytes(field.type);
                    if (end > std::numeric_limits<std::uint32_t>::max()) {
                        throw std::runtime_error("E2 field extent overflow");
                    }
                    span_bytes[p.reg_index - 4u] = std::max(span_bytes[p.reg_index - 4u], static_cast<std::uint32_t>(end));
                }
            }
            e2 << "    {0x" << std::format("{:08x}", a.source_entry) << "u, \"" << a.native_name << "\", "
               << a.stack_frame_size << "u, " << mem_mask << "u, " << int(a.ret) << ", &invoke_" << idx << ", {";
            for (std::size_t k=0;k<span_bytes.size();++k) {
                if (k) e2 << ", ";
                e2 << span_bytes[k] << "u";
            }
            e2 << "}, " << gpr_u64_mask << "u},\n";
        }
        e2 << "};\n";

        fs::create_directories(out_dir);
        publish(out_dir / "native_typed_retail_v2.hpp", sources->header);
        publish(out_dir / "native_typed_retail_v2.cpp", sources->implementation);
        publish(out_dir / "e2_dispatch.inc", e2.str());
        std::printf("native_typed_v2_recomp: emitted %zu functions (strict_stage_b=%d)\n",
                    sources->analyzed.size(), strict_stage_b ? 1 : 0);
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "native_typed_v2_recomp error: %s\n", e.what());
        return 1;
    }
}
