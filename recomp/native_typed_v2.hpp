#pragma once

#include "native_typed_ir.hpp"

#include <cstdint>
#include <optional>
#include <span>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

namespace recomp::typed_v2 {

enum class ParamKind {
    gpr_u32,
    gpr_u64,
    fpr_f32,
    mem_mut,
    mem_const,
    struct_mut,
    struct_const,
};

enum class StructFieldType : std::uint8_t {
    u8 = 1,
    u16 = 2,
    u32 = 4,
    u64 = 8,
    f32 = 9,
};

struct StructFieldSpec {
    std::uint32_t offset{};
    StructFieldType type{StructFieldType::u32};
    bool operator==(const StructFieldSpec&) const = default;
};

enum class ReturnKind {
    none_void,
    gpr_u32,
    gpr_u64,
    fpr_f32,
    mem_mut,
    mem_const,
};

enum class MemWidth : std::uint8_t {
    u8 = 1,
    s8 = 2,
    u16 = 3,
    s16 = 4,
    u32 = 5,
    s32 = 6,
    u64 = 7,
    f32 = 8,
};

struct ParamSpec {
    std::uint8_t reg_index{}; // GPR 4..11 (a0..t3) or FPR 12..19
    ParamKind kind{ParamKind::gpr_u32};
    bool nullable{false};
    std::vector<StructFieldSpec> struct_fields;
};

struct ConstDataRegion {
    std::uint32_t start_va{};
    std::uint32_t end_va{};
    std::string symbol_name;
};

struct CalleeSpec {
    std::uint32_t source_entry{};
    std::string native_name;
    std::vector<ParamSpec> params;
    ReturnKind ret{ReturnKind::none_void};
    std::uint8_t ret_mem_param_reg{}; // for ReturnKind::mem_mut (source param register 4..11)
    bool needs_session{false};
};

struct FunctionSpec {
    std::string native_name;
    std::uint32_t source_entry{};
    std::uint32_t source_gp{};
    std::vector<ParamSpec> params;
    ReturnKind ret{ReturnKind::none_void};
    std::uint8_t ret_mem_param_reg{};
    bool infer_signature{true};
    bool allow_gp_fields{true};
    bool allow_direct_calls{true};
    bool strict_stage_b{false};
    std::vector<NativeFieldContract> gp_fields;
    const std::unordered_map<std::uint32_t, NativeFieldContract>* shared_gp_fields{};
    std::vector<CalleeSpec> callees;
    const std::unordered_map<std::uint32_t, CalleeSpec>* shared_callees{};
    const std::unordered_set<std::uint32_t>* all_function_entries{};
    std::vector<ConstDataRegion> const_regions;
    const std::vector<ConstDataRegion>* shared_const_regions{};
};

struct ManifestV2 {
    std::string source_sha256;
    std::vector<ConstDataRegion> shared_const_regions;
    std::vector<FunctionSpec> functions;
    bool strict_stage_b{false};
};

enum class ErrorKind {
    none,
    source_identity,
    malformed_contract,
    decode_error,
    unsupported_opcode,
    unsupported_control_flow,
    unsupported_stack_frame,
    unbound_memory_provenance,
    unbound_gp_field,
    unbound_callee,
    signature_mismatch,
    allocation,
    native_exception,
};

struct FailureV2 {
    ErrorKind kind{ErrorKind::none};
    std::uint32_t source_entry{};
    std::uint32_t pc{};
    std::string detail;
};

struct AnalyzedFunction {
    std::string native_name;
    std::uint32_t source_entry{};
    std::vector<ParamSpec> params;
    ReturnKind ret{ReturnKind::none_void};
    std::uint8_t ret_mem_param_reg{}; // for ReturnKind::mem_mut (source param register 4..11)
    bool needs_session{false};
    bool uses_fpu{false};
    bool uses_mem_span{false};
    bool uses_byte_frame{false};
    bool uses_rodata{false};
    std::uint32_t stack_frame_size{};
    std::size_t block_count{};
    std::size_t insn_count{};
    std::vector<std::uint32_t> referenced_callees;
    std::vector<std::int32_t> referenced_gp_offsets;
};

struct SourcesV2 {
    std::string header;
    std::string implementation;
    std::vector<AnalyzedFunction> analyzed;
};

// Analyze a single function from original ELF bytes and infer/validate its typed contract.
std::optional<AnalyzedFunction> analyze_function_v2(
    std::span<const std::uint8_t> original_elf,
    const FunctionSpec& spec,
    FailureV2& failure) noexcept;

// Verify ELF SHA-256 and emit zero-emulation typed C++20 header & implementation.
std::optional<SourcesV2> emit_native_typed_v2(
    std::span<const std::uint8_t> original_elf,
    const ManifestV2& manifest,
    FailureV2& failure) noexcept;

const char* error_kind_name(ErrorKind kind) noexcept;

} // namespace recomp::typed_v2
