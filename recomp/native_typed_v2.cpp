#include "native_typed_v2.hpp"

#include "native_closure_codegen.hpp"
#include "r5900.hpp"

#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <deque>
#include <format>
#include <limits>
#include <map>
#include <set>
#include <sstream>
#include <unordered_map>
#include <unordered_set>

namespace recomp::typed_v2 {

const char* error_kind_name(ErrorKind kind) noexcept {
    switch (kind) {
    case ErrorKind::none: return "none";
    case ErrorKind::source_identity: return "source_identity";
    case ErrorKind::malformed_contract: return "malformed_contract";
    case ErrorKind::decode_error: return "decode_error";
    case ErrorKind::unsupported_opcode: return "unsupported_opcode";
    case ErrorKind::unsupported_control_flow: return "unsupported_control_flow";
    case ErrorKind::unsupported_stack_frame: return "unsupported_stack_frame";
    case ErrorKind::unbound_memory_provenance: return "unbound_memory_provenance";
    case ErrorKind::unbound_gp_field: return "unbound_gp_field";
    case ErrorKind::unbound_callee: return "unbound_callee";
    case ErrorKind::signature_mismatch: return "signature_mismatch";
    case ErrorKind::allocation: return "allocation";
    case ErrorKind::native_exception: return "native_exception";
    }
    return "unknown";
}

namespace {

using enum recomp::Op;

void set_fail(FailureV2& f, ErrorKind kind, std::uint32_t entry, std::uint32_t pc, std::string detail) {
    if (f.kind == ErrorKind::none) {
        f = FailureV2{kind, entry, pc, std::move(detail)};
    }
}

std::uint32_t le32(std::span<const std::uint8_t> b, std::size_t off) {
    return std::uint32_t(b[off]) | (std::uint32_t(b[off + 1]) << 8) |
           (std::uint32_t(b[off + 2]) << 16) | (std::uint32_t(b[off + 3]) << 24);
}

struct ElfSegment {
    std::uint32_t vaddr{};
    std::uint32_t filesz{};
    std::uint32_t fileoff{};
    std::uint32_t flags{};
};

struct ElfImage {
    std::vector<ElfSegment> segments;

    static std::optional<ElfImage> parse(std::span<const std::uint8_t> b) {
        if (b.size() < 52 || b[0] != 0x7f || b[1] != 'E' || b[2] != 'L' || b[3] != 'F' ||
            b[4] != 1 || b[5] != 1) {
            return {};
        }
        const std::uint32_t phoff = le32(b, 28);
        const std::uint32_t sizes = le32(b, 40);
        const std::uint32_t phent = sizes >> 16;
        const std::uint32_t phnum = le32(b, 44) & 0xFFFFu;
        if (phent < 32) return {};
        ElfImage img;
        for (std::uint32_t i = 0; i < phnum; ++i) {
            const std::uint64_t at = std::uint64_t(phoff) + std::uint64_t(i) * phent;
            if (at + 32 > b.size()) return {};
            const std::size_t p = static_cast<std::size_t>(at);
            if (le32(b, p) != 1) continue; // PT_LOAD
            const std::uint32_t off = le32(b, p + 4);
            const std::uint32_t vaddr = le32(b, p + 8);
            const std::uint32_t filesz = le32(b, p + 16);
            const std::uint32_t flags = le32(b, p + 24);
            if (std::uint64_t(off) + filesz > b.size()) return {};
            img.segments.push_back(ElfSegment{vaddr, filesz, off, flags});
        }
        return img;
    }

    std::optional<std::uint32_t> word(std::span<const std::uint8_t> b, std::uint32_t va) const {
        if ((va & 3u) != 0) return {};
        for (const auto& s : segments) {
            if (va >= s.vaddr && std::uint64_t(va) - s.vaddr + 4 <= s.filesz) {
                return le32(b, s.fileoff + (va - s.vaddr));
            }
        }
        return {};
    }

    bool executable(std::uint32_t va) const {
        if ((va & 3u) != 0) return false;
        for (const auto& s : segments) {
            if ((s.flags & 1u) != 0 && va >= s.vaddr && std::uint64_t(va) - s.vaddr + 4 <= s.filesz) {
                return true;
            }
        }
        return false;
    }

    std::optional<std::vector<std::uint8_t>> bytes(std::span<const std::uint8_t> b,
                                                   std::uint32_t start_va,
                                                   std::uint32_t end_va) const {
        if (start_va >= end_va) return {};
        const std::uint32_t len = end_va - start_va;
        for (const auto& s : segments) {
            if (start_va >= s.vaddr && std::uint64_t(end_va) - s.vaddr <= s.filesz) {
                const auto p = s.fileoff + (start_va - s.vaddr);
                return std::vector<std::uint8_t>(b.begin() + p, b.begin() + p + len);
            }
        }
        return {};
    }
};

std::string sha256_hex(std::span<const std::uint8_t> b) {
    constexpr std::uint32_t k[] = {
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
    };
    std::array<std::uint32_t, 8> h = {
        0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19
    };
    const std::size_t blocks = b.size() / 64 + 1 + (b.size() % 64 >= 56);
    const std::uint64_t bits = std::uint64_t(b.size()) * 8;
    for (std::size_t block = 0; block < blocks; ++block) {
        std::array<std::uint8_t, 64> data{};
        for (std::size_t j = 0; j < 64; ++j) {
            const std::size_t at = block * 64 + j;
            if (at < b.size()) data[j] = b[at];
            else if (at == b.size()) data[j] = 0x80;
        }
        if (block + 1 == blocks) {
            for (unsigned j = 0; j < 8; ++j) data[63 - j] = std::uint8_t(bits >> (j * 8));
        }
        std::uint32_t w[64]{};
        for (unsigned j = 0; j < 16; ++j) {
            w[j] = std::uint32_t(data[4 * j]) << 24 | std::uint32_t(data[4 * j + 1]) << 16 |
                   std::uint32_t(data[4 * j + 2]) << 8 | data[4 * j + 3];
        }
        for (unsigned j = 16; j < 64; ++j) {
            const auto a = w[j - 15], z = w[j - 2];
            w[j] = w[j - 16] + (std::rotr(a, 7) ^ std::rotr(a, 18) ^ (a >> 3)) + w[j - 7] +
                   (std::rotr(z, 17) ^ std::rotr(z, 19) ^ (z >> 10));
        }
        auto a = h[0], q = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], z = h[7];
        for (unsigned j = 0; j < 64; ++j) {
            const auto t = z + (std::rotr(e, 6) ^ std::rotr(e, 11) ^ std::rotr(e, 25)) +
                           ((e & f) ^ (~e & g)) + k[j] + w[j];
            const auto u = (std::rotr(a, 2) ^ std::rotr(a, 13) ^ std::rotr(a, 22)) +
                           ((a & q) ^ (a & c) ^ (q & c));
            z = g; g = f; f = e; e = d + t; d = c; c = q; q = a; a = t + u;
        }
        h[0] += a; h[1] += q; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += z;
    }
    std::string out;
    out.reserve(64);
    constexpr char hex[] = "0123456789abcdef";
    for (auto x : h) {
        for (int i = 7; i >= 0; --i) out.push_back(hex[(x >> (i * 4)) & 15]);
    }
    return out;
}

bool is_supported_op(Op op) {
    switch (op) {
    case Sll: case Srl: case Sra: case Sllv: case Srlv: case Srav:
    case Dsll: case Dsrl: case Dsra: case Dsll32: case Dsrl32: case Dsra32:
    case Dsllv: case Dsrlv: case Dsrav:
    case Movz: case Movn:
    case Mfhi: case Mflo: case Mthi: case Mtlo:
    case Mfhi1: case Mflo1: case Mthi1: case Mtlo1:
    case Mult: case Multu: case Div: case Divu: case Madd: case Maddu:
    case Mult1: case Multu1: case Div1: case Divu1: case Madd1: case Maddu1:
    case Plzcw:
    case Add: case Addu: case Sub: case Subu: case Addi: case Addiu:
    case Dadd: case Daddu: case Dsub: case Dsubu: case Daddi: case Daddiu:
    case And: case Or: case Xor: case Nor: case Andi: case Ori: case Xori: case Lui:
    case Slt: case Sltu: case Slti: case Sltiu:
    case Lb: case Lbu: case Lh: case Lhu: case Lw: case Lwu: case Ld: case Lq:
    case Lwl: case Lwr: case Ldl: case Ldr:
    case Sb: case Sh: case Sw: case Sd: case Sq:
    case Swl: case Swr: case Sdl: case Sdr:
    case Beq: case Bne: case Blez: case Bgtz: case Bltz: case Bgez:
    case Beql: case Bnel: case Blezl: case Bgtzl: case Bltzl: case Bgezl:
    case J: case Jal: case Jr:
    case Mfc1: case Mtc1: case Cfc1: case Ctc1: case Lwc1: case Swc1:
    case AddS: case SubS: case MulS: case DivS: case SqrtS: case AbsS: case MovS: case NegS: case RsqrtS:
    case AddaS: case SubaS: case MulaS: case MaddS: case MsubS: case MaddaS: case MsubaS:
    case CvtWS: case CvtSW: case MaxS: case MinS:
    case CF: case CEq: case CLt: case CLe:
    case Bc1f: case Bc1t: case Bc1fl: case Bc1tl:
    case Sync: case Pref: case Cache:
        return true;
    default:
        return false;
    }
}

bool is_mem_load(Op op) {
    switch (op) {
    case Lb: case Lbu: case Lh: case Lhu: case Lw: case Lwu: case Ld: case Lq:
    case Lwl: case Lwr: case Ldl: case Ldr: case Lwc1:
        return true;
    default:
        return false;
    }
}

bool is_mem_store(Op op) {
    switch (op) {
    case Sb: case Sh: case Sw: case Sd: case Sq:
    case Swl: case Swr: case Sdl: case Sdr: case Swc1:
        return true;
    default:
        return false;
    }
}

bool is_mem_op(Op op) { return is_mem_load(op) || is_mem_store(op); }

std::uint32_t mem_width_bytes(Op op) {
    switch (op) {
    case Lb: case Lbu: case Sb: return 1;
    case Lh: case Lhu: case Sh: return 2;
    case Lw: case Lwu: case Sw: case Lwc1: case Swc1:
    case Lwl: case Lwr: case Swl: case Swr: return 4;
    case Ld: case Sd: case Ldl: case Ldr: case Sdl: case Sdr: return 8;
    case Lq: case Sq: return 16;
    default: return 0;
    }
}

struct SwitchTableInfo {
    std::uint8_t index_reg{};
    std::uint32_t load_pc{};
    std::vector<std::uint32_t> targets;
};

struct BasicBlock {
    std::uint32_t start_pc{};
    std::vector<Insn> body;
    std::optional<Insn> term;
    std::optional<Insn> delay;
    std::uint32_t taken_pc{};
    std::uint32_t fall_pc{};
    bool has_taken{false};
    bool has_fall{false};
    bool returns{false};
    bool calls{false};
    bool is_switch{false};
    std::uint8_t switch_reg{};
    std::uint32_t switch_load_pc{};
    std::vector<std::uint32_t> switch_targets;
};

struct Cfg {
    std::vector<BasicBlock> blocks;
    std::unordered_map<std::uint32_t, std::size_t> pc_to_block;
    std::size_t insn_count{};
};

std::uint32_t insn_dst_gpr(const Insn& i) {
    const std::uint32_t op_hi = i.word >> 26;
    if (flow(i.op) != Flow::None) return 0;
    if (is_mem_load(i.op) && i.op != Lwc1) return i.rt();
    if (is_mem_op(i.op)) return 0;
    if (op_hi == 17) {
        const std::uint32_t fmt = (i.word >> 21) & 31u;
        return (fmt == 0 || fmt == 2) ? i.rt() : 0;
    }
    if (op_hi == 0 || op_hi == 28) {
        return (i.op != Div && i.op != Divu && i.op != Div1 && i.op != Divu1 &&
                i.op != Mthi && i.op != Mtlo && i.op != Mthi1 && i.op != Mtlo1 &&
                i.op != Sync) ? i.rd() : 0;
    }
    return i.rt();
}

std::optional<SwitchTableInfo> try_detect_switch(
    const ElfImage& elf,
    std::span<const std::uint8_t> elf_bytes,
    std::uint32_t source_entry,
    std::uint32_t jr_pc,
    std::uint32_t jr_reg,
    const std::map<std::uint32_t, Insn>& decoded) {
    if (jr_pc < source_entry + 20u) return {};
    // Walk straight backward from jr_pc - 4 in already-decoded sequence.
    std::vector<Insn> window;
    for (std::uint32_t cur = jr_pc - 4; cur >= source_entry && window.size() < 24; cur -= 4) {
        auto it = decoded.find(cur);
        if (it == decoded.end()) break;
        window.push_back(it->second);
        if (cur == source_entry) break;
    }
    if (window.size() < 5) return {};

    // 1. Locate lw/lwu r_jmp, lw_off(r_addr) closest before jr.
    std::size_t lw_pos = window.size();
    for (std::size_t k = 0; k < window.size(); ++k) {
        const auto& insn = window[k];
        if ((insn.op == Lw || insn.op == Lwu) && insn.rt() == jr_reg) {
            lw_pos = k;
            break;
        }
        if (insn_dst_gpr(insn) == jr_reg) return {};
    }
    if (lw_pos == window.size()) return {};
    const Insn& lw_insn = window[lw_pos];
    const std::uint32_t addr_reg = lw_insn.rs();

    // 2. Locate addu/daddu r_addr, r_a, r_b before lw.
    std::size_t add_pos = window.size();
    for (std::size_t k = lw_pos + 1; k < window.size(); ++k) {
        const auto& insn = window[k];
        if ((insn.op == Addu || insn.op == Daddu || insn.op == Add || insn.op == Dadd) && insn.rd() == addr_reg) {
            add_pos = k;
            break;
        }
        if (insn_dst_gpr(insn) == addr_reg) return {};
    }
    if (add_pos == window.size()) return {};
    const Insn& add_insn = window[add_pos];
    const std::uint32_t ra = add_insn.rs(), rb = add_insn.rt();
    if (ra == 0 || rb == 0) return {};

    auto trace_sll2 = [&](std::uint32_t reg) -> std::optional<std::pair<std::uint8_t, std::size_t>> {
        for (std::size_t k = add_pos + 1; k < window.size(); ++k) {
            const auto& insn = window[k];
            if (insn.op == Sll && insn.rd() == reg && insn.sa() == 2) {
                return std::pair{static_cast<std::uint8_t>(insn.rt()), k};
            }
            if (insn_dst_gpr(insn) == reg) return {};
        }
        return {};
    };
    auto trace_const_va = [&](std::uint32_t reg) -> std::optional<std::pair<std::uint32_t, std::size_t>> {
        std::uint32_t lo_val = 0;
        bool is_ori = false;
        std::size_t pos = add_pos + 1;
        std::uint32_t cur_reg = reg;
        for (; pos < window.size(); ++pos) {
            const auto& insn = window[pos];
            if (insn.op == Lui && insn.rt() == cur_reg) {
                const std::uint32_t hi = insn.uimm() << 16;
                const std::uint32_t base = is_ori ? (hi | lo_val) : (hi + lo_val);
                return std::pair{base, pos};
            }
            if ((insn.op == Addiu || insn.op == Daddiu) && insn.rt() == cur_reg && lo_val == 0 && !is_ori) {
                lo_val = static_cast<std::uint32_t>(insn.simm());
                cur_reg = insn.rs();
                continue;
            }
            if (insn.op == Ori && insn.rt() == cur_reg && lo_val == 0 && !is_ori) {
                lo_val = insn.uimm();
                is_ori = true;
                cur_reg = insn.rs();
                continue;
            }
            if (insn_dst_gpr(insn) == cur_reg) return {};
        }
        return {};
    };

    std::uint8_t idx_reg = 0;
    std::uint32_t tbl_base = 0;
    std::size_t earliest = 0;
    if (auto s = trace_sll2(ra)) {
        if (auto b = trace_const_va(rb)) {
            idx_reg = s->first;
            tbl_base = b->first;
            earliest = std::max(s->second, b->second);
        } else {
            return {};
        }
    } else if (auto s2 = trace_sll2(rb)) {
        if (auto b2 = trace_const_va(ra)) {
            idx_reg = s2->first;
            tbl_base = b2->first;
            earliest = std::max(s2->second, b2->second);
        } else {
            return {};
        }
    } else {
        return {};
    }
    const std::uint32_t tbl_va = tbl_base + static_cast<std::uint32_t>(lw_insn.simm());
    if (tbl_va < 0x00500000u || (tbl_va & 3u) != 0) return {};

    // Ensure idx_reg is untouched between sltiu guard and jr_pc.
    std::uint32_t bound = 0;
    std::size_t br_pos = window.size();
    for (std::size_t k = add_pos + 1; k < window.size(); ++k) {
        const auto& insn = window[k];
        if ((insn.op == Beq || insn.op == Beql) && (insn.rs() == 0 || insn.rt() == 0) &&
            insn.rs() != insn.rt()) {
            const std::uint32_t cmp_reg = insn.rs() ? insn.rs() : insn.rt();
            for (std::size_t m = k + 1; m < window.size() && m <= k + 4; ++m) {
                const auto& prev = window[m];
                if (prev.op == Sltiu && prev.rt() == cmp_reg && prev.rs() == idx_reg) {
                    bound = prev.uimm();
                    br_pos = m;
                    break;
                }
                if (insn_dst_gpr(prev) == cmp_reg) break;
            }
            if (bound != 0) break;
        }
    }
    (void)earliest;
    if (bound == 0 || bound > 256 || br_pos == window.size()) return {};
    for (std::size_t k = 0; k < br_pos; ++k) {
        if (insn_dst_gpr(window[k]) == idx_reg) return {};
    }

    std::vector<std::uint32_t> targets;
    targets.reserve(bound);
    for (std::uint32_t idx = 0; idx < bound; ++idx) {
        const auto target_w = elf.word(elf_bytes, tbl_va + idx * 4u);
        if (!target_w) return {};
        const std::uint32_t t = *target_w;
        if (!elf.executable(t) || t < source_entry || t >= source_entry + 0x10000u) return {};
        targets.push_back(t);
    }
    return SwitchTableInfo{idx_reg, lw_insn.pc, std::move(targets)};
}

std::optional<Cfg> build_cfg(const ElfImage& elf,
                             std::span<const std::uint8_t> elf_bytes,
                             const FunctionSpec& spec,
                             FailureV2& failure) {
    constexpr std::size_t kMaxInsns = 4096;
    std::map<std::uint32_t, Insn> decoded;
    std::set<std::uint32_t> leaders{spec.source_entry};
    std::set<std::uint32_t> slot_pcs;
    std::unordered_map<std::uint32_t, SwitchTableInfo> switch_tables;
    std::deque<std::uint32_t> work{spec.source_entry};
    const CalleeSpec* find_callee = nullptr;
    auto get_callee = [&](std::uint32_t target) -> const CalleeSpec* {
        if (spec.shared_callees) {
            auto it = spec.shared_callees->find(target);
            if (it != spec.shared_callees->end()) return &it->second;
        }
        for (const auto& c : spec.callees) {
            if (c.source_entry == target) return &c;
        }
        return nullptr;
    };
    (void)find_callee;

    while (!work.empty()) {
        std::uint32_t pc = work.front();
        work.pop_front();
        while (true) {
            if (decoded.count(pc)) break;
            if (decoded.size() >= kMaxInsns) {
                set_fail(failure, ErrorKind::unsupported_control_flow, spec.source_entry, pc,
                         "function CFG exceeds instruction limit");
                return {};
            }
            if (!elf.executable(pc)) {
                set_fail(failure, ErrorKind::decode_error, spec.source_entry, pc,
                         "PC outside executable ELF segment");
                return {};
            }
            const auto word = elf.word(elf_bytes, pc);
            if (!word) {
                set_fail(failure, ErrorKind::decode_error, spec.source_entry, pc, "unreadable ELF word");
                return {};
            }
            const Insn insn = decode(*word, pc);
            if (insn.op == Invalid || !is_supported_op(insn.op)) {
                set_fail(failure, ErrorKind::unsupported_opcode, spec.source_entry, pc,
                         std::string("unsupported opcode: ") + name(insn.op));
                return {};
            }
            decoded[pc] = insn;
            const Flow f = flow(insn.op);
            if (f == Flow::None) {
                pc += 4;
                continue;
            }
            if (f == Flow::Stop || f == Flow::CallRegister) {
                set_fail(failure, ErrorKind::unsupported_control_flow, spec.source_entry, pc,
                         std::string("unsupported control flow: ") + name(insn.op));
                return {};
            }
            // Delay slot at pc + 4
            const std::uint32_t dsp = pc + 4;
            if (!elf.executable(dsp)) {
                set_fail(failure, ErrorKind::decode_error, spec.source_entry, dsp,
                         "delay slot outside executable ELF segment");
                return {};
            }
            const auto ds_word = elf.word(elf_bytes, dsp);
            if (!ds_word) {
                set_fail(failure, ErrorKind::decode_error, spec.source_entry, dsp,
                         "unreadable delay slot word");
                return {};
            }
            const Insn ds = decode(*ds_word, dsp);
            if (ds.op == Invalid || !is_supported_op(ds.op) || flow(ds.op) != Flow::None) {
                set_fail(failure, ErrorKind::unsupported_control_flow, spec.source_entry, dsp,
                         "unsupported or control-flow delay slot");
                return {};
            }
            slot_pcs.insert(dsp);
            decoded[dsp] = ds;

            if (f == Flow::JumpRegister) {
                if (insn.rs() != 31) {
                    auto sw = try_detect_switch(elf, elf_bytes, spec.source_entry, pc, insn.rs(), decoded);
                    if (!sw) {
                        set_fail(failure, ErrorKind::unsupported_control_flow, spec.source_entry, pc,
                                 "indirect jr non-ra");
                        return {};
                    }
                    for (const std::uint32_t t : sw->targets) {
                        leaders.insert(t);
                        work.push_back(t);
                    }
                    switch_tables[pc] = std::move(*sw);
                }
                break;
            }
            if (f == Flow::Call) {
                if (!spec.allow_direct_calls) {
                    set_fail(failure, ErrorKind::unbound_callee, spec.source_entry, pc,
                             "direct call disabled");
                    return {};
                }
                const std::uint32_t target = insn.branch_target_of();
                if (!get_callee(target)) {
                    set_fail(failure, ErrorKind::unbound_callee, spec.source_entry, pc,
                             std::format("unbound direct callee 0x{:08X}", target));
                    return {};
                }
                leaders.insert(pc + 8);
                pc += 8;
                continue;
            }
            if (f == Flow::Jump) {
                const std::uint32_t target = insn.branch_target_of();
                const bool is_external_fn =
                    target != spec.source_entry &&
                    (get_callee(target) ||
                     (spec.all_function_entries && spec.all_function_entries->count(target)));
                if (is_external_fn) {
                    if (!spec.allow_direct_calls || !get_callee(target)) {
                        set_fail(failure, ErrorKind::unbound_callee, spec.source_entry, pc,
                                 std::format("unbound tail callee 0x{:08X}", target));
                        return {};
                    }
                } else {
                    leaders.insert(target);
                    work.push_back(target);
                }
                break;
            }
            if (f == Flow::Branch || f == Flow::BranchLikely) {
                const std::uint32_t target = insn.branch_target_of();
                leaders.insert(target);
                leaders.insert(pc + 8);
                work.push_back(target);
                pc += 8;
                continue;
            }
        }
    }

    for (const std::uint32_t l : leaders) {
        if (slot_pcs.count(l)) {
            set_fail(failure, ErrorKind::unsupported_control_flow, spec.source_entry, l,
                     "branch targets delay slot");
            return {};
        }
    }

    Cfg cfg;
    cfg.insn_count = decoded.size();
    for (const std::uint32_t l : leaders) {
        BasicBlock bb;
        bb.start_pc = l;
        std::uint32_t pc = l;
        while (true) {
            auto it = decoded.find(pc);
            if (it == decoded.end()) {
                set_fail(failure, ErrorKind::unsupported_control_flow, spec.source_entry, pc,
                         "unexpected CFG block end");
                return {};
            }
            const Insn insn = it->second;
            const Flow f = flow(insn.op);
            if (f == Flow::None) {
                bb.body.push_back(insn);
                const std::uint32_t next_pc = pc + 4;
                if (leaders.count(next_pc)) {
                    bb.has_fall = true;
                    bb.fall_pc = next_pc;
                    break;
                }
                pc = next_pc;
                continue;
            }
            bb.term = insn;
            bb.delay = decoded.at(pc + 4);
            if (f == Flow::JumpRegister) {
                auto sw_it = switch_tables.find(pc);
                if (sw_it != switch_tables.end()) {
                    bb.is_switch = true;
                    bb.switch_reg = sw_it->second.index_reg;
                    bb.switch_load_pc = sw_it->second.load_pc;
                    bb.switch_targets = sw_it->second.targets;
                } else {
                    bb.returns = true;
                }
            } else if (f == Flow::Call) {
                bb.calls = true;
                bb.taken_pc = insn.branch_target_of();
                bb.has_fall = true;
                bb.fall_pc = pc + 8;
            } else if (f == Flow::Jump) {
                const std::uint32_t target = insn.branch_target_of();
                if (get_callee(target) && target != spec.source_entry) {
                    bb.calls = true;
                    bb.returns = true;
                    bb.taken_pc = target;
                } else {
                    bb.has_taken = true;
                    bb.taken_pc = target;
                }
            } else {
                bb.has_taken = true;
                bb.taken_pc = insn.branch_target_of();
                bb.has_fall = true;
                bb.fall_pc = pc + 8;
            }
            break;
        }
        cfg.pc_to_block[bb.start_pc] = cfg.blocks.size();
        cfg.blocks.push_back(std::move(bb));
    }
    return cfg;
}

// Abstract register value for provenance + constant propagation
enum class Prov : std::uint8_t {
    uninit = 0,
    scalar = 1,
    stack_ptr = 2,
    gp_reg = 3,
    param_ptr = 4,
    rodata_ptr = 5,
    unknown = 6,
    guest_data_ptr = 7,
};

struct AbsVal {
    Prov prov{Prov::uninit};
    std::int32_t offset{};
    std::uint8_t param_reg{};   // for param_ptr: 4..11
    std::int32_t ro_region_idx{-1}; // for rodata_ptr
    bool const_known{false};
    std::uint32_t const_u32{};

    bool operator==(const AbsVal& o) const = default;
};

AbsVal join_abs(const AbsVal& a, const AbsVal& b) {
    if (a.prov == Prov::uninit) return b;
    if (b.prov == Prov::uninit) return a;
    if (a == b) return a;
    if (a.prov == b.prov) {
        if (a.prov == Prov::scalar) {
            return AbsVal{Prov::scalar, 0, 0, -1, false, 0};
        }
        if (a.prov == Prov::param_ptr && a.param_reg == b.param_reg) {
            if (a.const_known && b.const_known && a.offset == b.offset) {
                return AbsVal{Prov::param_ptr, a.offset, a.param_reg, -1, true, 0};
            }
            return AbsVal{Prov::param_ptr, 0, a.param_reg, -1, false, 0};
        }
        if (a.prov == Prov::rodata_ptr && a.ro_region_idx == b.ro_region_idx) {
            return AbsVal{Prov::rodata_ptr, 0, 0, a.ro_region_idx, false, 0};
        }
        if (a.prov == Prov::gp_reg) {
            return AbsVal{Prov::gp_reg, 0, 0, -1, false, 0};
        }
        if (a.prov == Prov::stack_ptr) {
            return AbsVal{Prov::stack_ptr, 0, 0, -1, false, 0};
        }
        if (a.prov == Prov::guest_data_ptr) {
            return AbsVal{Prov::guest_data_ptr, 0, 0, -1, false, 0};
        }
    }
    if (a.prov == Prov::scalar && a.const_known && a.const_u32 == 0 &&
        (b.prov == Prov::rodata_ptr || b.prov == Prov::guest_data_ptr)) {
        return AbsVal{b.prov, 0, 0, b.ro_region_idx, false, 0};
    }
    if (b.prov == Prov::scalar && b.const_known && b.const_u32 == 0 &&
        (a.prov == Prov::rodata_ptr || a.prov == Prov::guest_data_ptr)) {
        return AbsVal{a.prov, 0, 0, a.ro_region_idx, false, 0};
    }
    if (a.prov == Prov::guest_data_ptr || b.prov == Prov::guest_data_ptr ||
        a.prov == Prov::rodata_ptr || b.prov == Prov::rodata_ptr) {
        return AbsVal{Prov::guest_data_ptr, 0, 0, -1, false, 0};
    }
    return AbsVal{Prov::unknown, 0, 0, -1, false, 0};
}

struct AbsState {
    std::array<AbsVal, 32> r{};
    // Track constants for GPRs derived cleanly; $zero=0 always scalar const 0
};

struct StackAccessInfo {
    std::uint32_t offset{};
    bool is_u64{false};
    bool is_u32{false};
    bool is_sub{false};
};

struct ParamStructAcc {
    std::uint8_t param_reg{};
    std::uint32_t offset{};
    std::uint32_t width{};
    bool is_fpu{false};
};

struct ParamFieldMerge {
    std::uint32_t width{};
    bool all_fpu{true};
};

struct ProvenanceResult {
    std::uint32_t frame_size{};
    bool needs_session{false};
    bool uses_fpu{false};
    bool uses_mem_span{false};
    bool uses_byte_frame{false};
    bool stack_requires_byte_frame{false};
    bool uses_rodata{false};
    bool returns_guest_addr{false};
    std::unordered_set<std::uint32_t> switch_load_pcs;
    std::unordered_map<std::uint32_t, StackAccessInfo> stack_insn_info;
    std::map<std::uint32_t, std::uint8_t> stack_word_kinds; // (off & ~3u): 1=u32, 2=sub, 4=u64
    std::set<std::uint32_t> stack_u64_slots;
    std::set<std::uint32_t> stack_u32_slots;
    std::set<std::uint8_t> mut_param_regs;
    std::set<std::uint8_t> const_param_regs;
    std::array<bool, 12> param_ptr_disqualified{};
    std::array<bool, 12> param_ptr_null_tested{};
    std::unordered_map<std::uint32_t, ParamStructAcc> param_mem_access;
    std::array<std::map<std::uint32_t, ParamFieldMerge>, 12> param_field_map;
    std::array<std::vector<StructFieldSpec>, 12> param_struct_fields;
    std::unordered_map<std::uint32_t, std::int32_t> param_call_offset; // (call_pc<<5)|arg_reg -> offset
    std::set<std::uint8_t> read_gpr_params;  // r4..r11
    std::set<std::uint8_t> read_fpr_params;  // f12..f19
    bool returns_v0{false};
    bool returns_v0_64{false};
    bool returns_f0{false};
    int last_ret_reg{0}; // 0=none, 1=v0, 2=f0 (tracked to distinguish f0 funcs that use v0 as scratch)
    std::uint8_t ret_mem_param_reg{};
    bool ret_mem_ambiguous{false};
    std::set<std::uint32_t> gp_reads_or_writes; // unique offsets
    std::vector<std::int32_t> gp_offsets_list;
    std::vector<std::uint32_t> callee_entries;
    std::unordered_map<std::uint32_t, Prov> mem_insn_prov;
    std::unordered_map<std::uint32_t, std::uint8_t> mem_insn_param_reg;
    std::unordered_map<std::uint32_t, std::int32_t> mem_insn_ro_region;
    std::unordered_map<std::uint32_t, const NativeFieldContract*> gp_insn_field;
    std::unordered_map<std::uint32_t, std::pair<Prov, std::uint8_t>> call_arg_prov; // (call_pc<<5)|arg_reg -> (Prov, src_param_reg)
    std::array<bool, 32> used_gprs{};
    std::array<bool, 32> used_fprs{};
    bool uses_hilo{false};
    bool uses_facc{false};
};

const std::vector<ConstDataRegion>& get_const_regions(const FunctionSpec& spec) {
    return spec.shared_const_regions ? *spec.shared_const_regions : spec.const_regions;
}

std::int32_t find_rodata_region(std::uint32_t va, const FunctionSpec& spec) {
    const auto& regions = get_const_regions(spec);
    for (std::size_t i = 0; i < regions.size(); ++i) {
        if (va >= regions[i].start_va && va < regions[i].end_va) {
            return static_cast<std::int32_t>(i);
        }
    }
    return -1;
}

const NativeFieldContract* find_gp_field(const FunctionSpec& spec, Op op, std::int32_t offset) {
    const std::uint32_t target_addr = spec.source_gp + static_cast<std::uint32_t>(offset);
    auto match = [&](const NativeFieldContract& f) -> bool {
        if (f.source_address != target_addr || f.value_type != NativeValueType::signed_word) return false;
        if (is_mem_load(op) && (op == Lw || op == Lwu) && !f.read_method.empty()) return true;
        if (is_mem_store(op) && (op == Sw) && !f.write_method.empty()) return true;
        return false;
    };
    if (spec.shared_gp_fields) {
        auto it = spec.shared_gp_fields->find(target_addr);
        if (it != spec.shared_gp_fields->end() && match(it->second)) return &it->second;
    }
    for (const auto& f : spec.gp_fields) {
        if (match(f)) return &f;
    }
    return nullptr;
}

std::optional<ProvenanceResult> analyze_cfg(const Cfg& cfg,
                                            const FunctionSpec& spec,
                                            FailureV2& failure) {
    ProvenanceResult res;
    for (const auto& bb : cfg.blocks) {
        if (bb.is_switch) res.switch_load_pcs.insert(bb.switch_load_pc);
    }

    // Step 1: Detect stack frame allocation in entry block (optional)
    // Only allow a constant frame adjustment in entry (e.g. addiu sp, sp, -N or daddiu sp, sp, -N)
    if (!cfg.blocks.empty()) {
        const auto& b0 = cfg.blocks[0];
        for (const auto& i : b0.body) {
            if ((i.op == Addiu || i.op == Daddiu) && i.rt() == 29 && i.rs() == 29) {
                const std::int32_t imm = i.simm();
                if (imm < 0 && (-imm) <= 4096 && ((-imm) % 4) == 0) {
                    if (res.frame_size == 0) {
                        res.frame_size = static_cast<std::uint32_t>(-imm);
                    }
                }
            }
        }
    }

    // Track register read/write and abstract provenance across CFG
    std::vector<AbsState> in_states(cfg.blocks.size());
    std::vector<AbsState> out_states(cfg.blocks.size());
    std::vector<bool> visited(cfg.blocks.size(), false);

    auto init_entry_state = [&]() {
        AbsState s;
        for (int r = 0; r < 32; ++r) s.r[r] = AbsVal{Prov::scalar, 0, 0, -1, r == 0, 0};
        s.r[28] = AbsVal{Prov::gp_reg, 0, 0, -1, spec.source_gp != 0, spec.source_gp};
        s.r[29] = AbsVal{Prov::stack_ptr, static_cast<std::int32_t>(res.frame_size), 0, -1, false, 0};
        for (std::uint8_t r = 4; r <= 11; ++r) {
            s.r[r] = AbsVal{Prov::param_ptr, 0, r, -1, true, 0};
        }
        // Uninitialized callee-saved regs (s0..s7, fp, ra) must never leak outside local stack spills
        for (int r = 16; r <= 23; ++r) s.r[r] = AbsVal{Prov::uninit, 0, 0, -1, false, 0};
        s.r[30] = AbsVal{Prov::uninit, 0, 0, -1, false, 0};
        s.r[31] = AbsVal{Prov::uninit, 0, 0, -1, false, 0};
        return s;
    };

    // Wait: what if explicit spec.params are given? Use those hints for param_ptr vs scalar!
    AbsState entry_state = init_entry_state();
    if (!spec.infer_signature && !spec.params.empty()) {
        for (std::uint8_t r = 4; r <= 11; ++r) entry_state.r[r] = AbsVal{Prov::scalar, 0, 0, -1, false, 0};
        for (const auto& p : spec.params) {
            if (p.reg_index >= 4 && p.reg_index <= 11 &&
                (p.kind == ParamKind::mem_mut || p.kind == ParamKind::mem_const ||
                 p.kind == ParamKind::struct_mut || p.kind == ParamKind::struct_const)) {
                entry_state.r[p.reg_index] = AbsVal{Prov::param_ptr, 0, p.reg_index, -1, true, 0};
            }
        }
    }

    in_states[0] = entry_state;
    visited[0] = true;

    const CalleeSpec* find_callee = nullptr;
    auto get_callee = [&](std::uint32_t target) -> const CalleeSpec* {
        if (spec.shared_callees) {
            auto it = spec.shared_callees->find(target);
            if (it != spec.shared_callees->end()) return &it->second;
        }
        for (const auto& c : spec.callees) {
            if (c.source_entry == target) return &c;
        }
        return nullptr;
    };
    (void)find_callee;

    auto step_insn = [&](const Insn& i, AbsState& st, bool record_errors) -> bool {
        auto reg_val = [&](std::uint32_t r) -> AbsVal {
            return r == 0 ? AbsVal{Prov::scalar, 0, 0, -1, true, 0} : st.r[r];
        };
        auto set_reg = [&](std::uint32_t r, const AbsVal& v) {
            if (r != 0) st.r[r] = v;
        };

        const std::uint32_t rs = i.rs(), rt = i.rt(), rd = i.rd();
        const AbsVal vs = reg_val(rs), vt = reg_val(rt);

        if (record_errors && res.switch_load_pcs.count(i.pc)) {
            if (is_mem_load(i.op) && i.op != Lwc1) {
                set_reg(rt, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
            }
            return true;
        }
        if (!record_errors && res.switch_load_pcs.count(i.pc)) {
            set_reg(rt, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
            return true;
        }

        if (is_mem_op(i.op)) {
            if (is_mem_load(i.op) && i.op != Lwc1 && i.rt() == 31 && vs.prov != Prov::stack_ptr) {
                if (record_errors) {
                    set_fail(failure, ErrorKind::unsupported_control_flow, spec.source_entry, i.pc,
                             "overwrites return address outside stack frame");
                }
                return false;
            }
            if (vs.prov == Prov::stack_ptr) {
                if (!vs.const_known && res.frame_size == 0) {
                    if (record_errors) set_fail(failure, ErrorKind::unsupported_stack_frame, spec.source_entry, i.pc, "dynamic stack access without static frame");
                    return false;
                }
                const std::int64_t off = std::int64_t(vs.offset) + i.simm();
                const std::uint32_t w = mem_width_bytes(i.op);
                // Require static offset inside [0, frame_size] when offset is tracked cleanly
                if (vs.prov == Prov::stack_ptr && (off < 0 || off + w > res.frame_size)) {
                    if (record_errors) {
                        set_fail(failure, ErrorKind::unsupported_stack_frame, spec.source_entry, i.pc,
                                 std::format("stack access offset {} size {} outside frame [0, {})", off, w, res.frame_size));
                    }
                    return false;
                }
                if (record_errors) {
                    res.mem_insn_prov[i.pc] = Prov::stack_ptr;
                    if (!vs.const_known ||
                        i.op == Lwl || i.op == Lwr || i.op == Ldl || i.op == Ldr ||
                        i.op == Swl || i.op == Swr || i.op == Sdl || i.op == Sdr) {
                        res.stack_requires_byte_frame = true;
                    } else {
                        const std::uint32_t uoff = static_cast<std::uint32_t>(off);
                        StackAccessInfo sinfo{};
                        if (i.op == Ld || i.op == Sd || i.op == Lq || i.op == Sq) {
                            const std::uint32_t eff_off = (i.op == Lq || i.op == Sq) ? (uoff & ~15u) : uoff;
                            if ((eff_off & 7u) != 0) {
                                res.stack_requires_byte_frame = true;
                            } else {
                                sinfo = StackAccessInfo{eff_off, true, false, false};
                                res.stack_word_kinds[eff_off] |= 4u;
                                res.stack_word_kinds[eff_off + 4u] |= 4u;
                            }
                        } else if (i.op == Lw || i.op == Lwu || i.op == Sw || i.op == Lwc1 || i.op == Swc1) {
                            if ((uoff & 3u) != 0) {
                                res.stack_requires_byte_frame = true;
                            } else {
                                sinfo = StackAccessInfo{uoff, false, true, false};
                                res.stack_word_kinds[uoff] |= 1u;
                            }
                        } else {
                            // Subword Lb/Lbu/Lh/Lhu/Sb/Sh
                            const std::uint32_t w_off = uoff & ~3u;
                            if ((i.op == Lh || i.op == Lhu || i.op == Sh) && (uoff & 3u) == 3u) {
                                res.stack_requires_byte_frame = true;
                            } else {
                                sinfo = StackAccessInfo{uoff, false, false, true};
                                res.stack_word_kinds[w_off] |= 2u;
                            }
                        }
                        if (!res.stack_requires_byte_frame) {
                            auto it_prev = res.stack_insn_info.find(i.pc);
                            if (it_prev != res.stack_insn_info.end() &&
                                (it_prev->second.offset != sinfo.offset || it_prev->second.is_u64 != sinfo.is_u64)) {
                                res.stack_requires_byte_frame = true;
                            } else {
                                res.stack_insn_info[i.pc] = sinfo;
                            }
                        }
                    }
                }
            } else if (vs.prov == Prov::gp_reg) {
                if (!spec.allow_gp_fields) {
                    if (record_errors) set_fail(failure, ErrorKind::unbound_gp_field, spec.source_entry, i.pc, "$gp access disabled");
                    return false;
                }
                const auto* fld = find_gp_field(spec, i.op, vs.offset + i.simm());
                if (!fld) {
                    if (record_errors) {
                        set_fail(failure, ErrorKind::unbound_gp_field, spec.source_entry, i.pc,
                                 std::format("unbound $gp field offset {}", vs.offset + i.simm()));
                    }
                    return false;
                }
                if (record_errors) {
                    const std::int32_t gp_off = vs.offset + i.simm();
                    res.needs_session = true;
                    res.mem_insn_prov[i.pc] = Prov::gp_reg;
                    res.gp_insn_field[i.pc] = fld;
                    if (res.gp_reads_or_writes.insert(fld->source_address).second) {
                        res.gp_offsets_list.push_back(gp_off);
                    }
                }
            } else if (vs.prov == Prov::param_ptr) {
                if (is_mem_store(i.op) && i.op != Swc1 && vt.prov == Prov::uninit) {
                    if (record_errors) {
                        set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, i.pc,
                                 std::format("store of uninitialized callee-save reg r{} outside stack frame", rt));
                    }
                    return false;
                }
                if (spec.strict_stage_b && is_mem_store(i.op) && i.op != Swc1 &&
                    (vt.prov == Prov::guest_data_ptr || vt.prov == Prov::rodata_ptr)) {
                    if (record_errors) {
                        set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, i.pc,
                                 "strict_stage_b disallows storing raw guest ELF/BSS pointer into struct");
                    }
                    return false;
                }
                if (record_errors) {
                    const std::uint8_t preg = vs.param_reg;
                    if (is_mem_store(i.op) && i.op != Swc1 && vt.prov == Prov::param_ptr) {
                        res.param_ptr_disqualified[vt.param_reg] = true;
                    }
                    const std::int64_t off = std::int64_t(vs.offset) + i.simm();
                    const std::uint32_t w = mem_width_bytes(i.op);
                    const bool unaligned_op =
                        i.op == Lwl || i.op == Lwr || i.op == Ldl || i.op == Ldr ||
                        i.op == Swl || i.op == Swr || i.op == Sdl || i.op == Sdr ||
                        i.op == Lq || i.op == Sq;
                    const bool aligned = (w == 1) || (w == 2 && (off & 1) == 0) ||
                                         (w == 4 && (off & 3) == 0) || (w == 8 && (off & 7) == 0);
                    // Original offsets identify recovered fields, not native
                    // storage positions. Sparse native structs do not inherit
                    // the old differential fixture's 512-byte capacity.
                    if (!vs.const_known || unaligned_op || !aligned || off < 0 ||
                        off > std::int64_t(std::numeric_limits<std::uint32_t>::max()) - w) {
                        res.param_ptr_disqualified[preg] = true;
                        res.uses_mem_span = true;
                    } else {
                        const std::uint32_t uoff = static_cast<std::uint32_t>(off);
                        const bool is_fpu = (i.op == Lwc1 || i.op == Swc1);
                        res.param_mem_access[i.pc] = ParamStructAcc{preg, uoff, w, is_fpu};
                        auto& fmap = res.param_field_map[preg];
                        bool conflict = false;
                        for (const auto& [foff, fval] : fmap) {
                            if (foff == uoff) {
                                if (fval.width != w) { conflict = true; break; }
                            } else if (uoff < foff + fval.width && foff < uoff + w) {
                                conflict = true;
                                break;
                            }
                        }
                        if (conflict) {
                            res.param_ptr_disqualified[preg] = true;
                            res.uses_mem_span = true;
                        } else {
                            auto itf = fmap.find(uoff);
                            if (itf == fmap.end()) fmap[uoff] = ParamFieldMerge{w, is_fpu};
                            else itf->second.all_fpu = itf->second.all_fpu && is_fpu;
                        }
                    }
                    res.mem_insn_prov[i.pc] = Prov::param_ptr;
                    res.mem_insn_param_reg[i.pc] = preg;
                    if (is_mem_store(i.op)) res.mut_param_regs.insert(preg);
                    else res.const_param_regs.insert(preg);
                }
            } else if (vs.prov == Prov::rodata_ptr) {
                if (is_mem_store(i.op)) {
                    if (record_errors) {
                        set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, i.pc,
                                 "write to read-only ELF region");
                    }
                    return false;
                }
                if (record_errors) {
                    res.uses_rodata = true;
                    res.mem_insn_prov[i.pc] = Prov::rodata_ptr;
                    res.mem_insn_ro_region[i.pc] = vs.ro_region_idx;
                }
            } else {
                if (record_errors) {
                    set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, i.pc,
                             std::format("unbound memory base provenance (reg {})", rs));
                }
                return false;
            }
            if (is_mem_load(i.op) && i.op != Lwc1) {
                set_reg(rt, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
            }
            return true;
        }

        auto is_guest_elf_data_ptr = [](std::uint32_t va) -> bool {
            return va >= 0x00500000u && va < 0x00800000u;
        };

        // Non-memory instructions updating GPRs
        switch (i.op) {
        case Lui: {
            const std::uint32_t val = i.uimm() << 16;
            const auto ro = find_rodata_region(val, spec);
            if (ro >= 0) set_reg(rt, AbsVal{Prov::rodata_ptr, 0, 0, ro, true, val});
            else if (is_guest_elf_data_ptr(val)) set_reg(rt, AbsVal{Prov::guest_data_ptr, 0, 0, -1, true, val});
            else set_reg(rt, AbsVal{Prov::scalar, 0, 0, -1, true, val});
            break;
        }
        case Addiu: case Daddiu: {
            if (vs.prov == Prov::stack_ptr) {
                if (vs.const_known || rs == 29) {
                    set_reg(rt, AbsVal{Prov::stack_ptr, vs.offset + i.simm(), 0, -1, true, 0});
                } else {
                    set_reg(rt, AbsVal{Prov::stack_ptr, 0, 0, -1, false, 0});
                }
            } else if (vs.prov == Prov::param_ptr) {
                if (vs.const_known) {
                    set_reg(rt, AbsVal{Prov::param_ptr, vs.offset + i.simm(), vs.param_reg, -1, true, 0});
                } else {
                    set_reg(rt, AbsVal{Prov::param_ptr, 0, vs.param_reg, -1, false, 0});
                }
            } else if (vs.prov == Prov::rodata_ptr) {
                set_reg(rt, AbsVal{Prov::rodata_ptr, 0, 0, vs.ro_region_idx, vs.const_known,
                                   vs.const_u32 + static_cast<std::uint32_t>(i.simm())});
            } else if (vs.prov == Prov::guest_data_ptr) {
                set_reg(rt, AbsVal{Prov::guest_data_ptr, 0, 0, -1, vs.const_known,
                                   vs.const_u32 + static_cast<std::uint32_t>(i.simm())});
            } else if (vs.prov == Prov::scalar && vs.const_known) {
                const std::uint32_t val = vs.const_u32 + static_cast<std::uint32_t>(i.simm());
                const auto ro = find_rodata_region(val, spec);
                if (ro >= 0) set_reg(rt, AbsVal{Prov::rodata_ptr, 0, 0, ro, true, val});
                else if (is_guest_elf_data_ptr(val)) set_reg(rt, AbsVal{Prov::guest_data_ptr, 0, 0, -1, true, val});
                else set_reg(rt, AbsVal{Prov::scalar, 0, 0, -1, true, val});
            } else {
                set_reg(rt, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
            }
            break;
        }
        case Ori: {
            if (vs.prov == Prov::scalar && vs.const_known) {
                const std::uint32_t val = vs.const_u32 | i.uimm();
                const auto ro = find_rodata_region(val, spec);
                if (ro >= 0) set_reg(rt, AbsVal{Prov::rodata_ptr, 0, 0, ro, true, val});
                else if (is_guest_elf_data_ptr(val)) set_reg(rt, AbsVal{Prov::guest_data_ptr, 0, 0, -1, true, val});
                else set_reg(rt, AbsVal{Prov::scalar, 0, 0, -1, true, val});
            } else if (vs.prov == Prov::rodata_ptr && vs.const_known) {
                set_reg(rt, AbsVal{Prov::rodata_ptr, 0, 0, vs.ro_region_idx, true, vs.const_u32 | i.uimm()});
            } else if (vs.prov == Prov::guest_data_ptr && vs.const_known) {
                set_reg(rt, AbsVal{Prov::guest_data_ptr, 0, 0, -1, true, vs.const_u32 | i.uimm()});
            } else {
                set_reg(rt, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
            }
            break;
        }
        case Or: case Addu: case Daddu: case Add: case Dadd: {
            // Handle move (rd = rs | zero, rd = rs + zero) preserving provenance!
            if (rt == 0) {
                set_reg(rd, vs);
            } else if (rs == 0) {
                set_reg(rd, vt);
            } else if ((i.op == Addu || i.op == Daddu || i.op == Add || i.op == Dadd)) {
                if (vs.prov == Prov::param_ptr && vt.prov == Prov::scalar) {
                    set_reg(rd, AbsVal{Prov::param_ptr, 0, vs.param_reg, -1, false, 0});
                } else if (vt.prov == Prov::param_ptr && vs.prov == Prov::scalar) {
                    set_reg(rd, AbsVal{Prov::param_ptr, 0, vt.param_reg, -1, false, 0});
                } else if (vs.prov == Prov::rodata_ptr && vt.prov == Prov::scalar) {
                    set_reg(rd, AbsVal{Prov::rodata_ptr, 0, 0, vs.ro_region_idx, false, 0});
                } else if (vt.prov == Prov::rodata_ptr && vs.prov == Prov::scalar) {
                    set_reg(rd, AbsVal{Prov::rodata_ptr, 0, 0, vt.ro_region_idx, false, 0});
                } else if (vs.prov == Prov::guest_data_ptr && vt.prov == Prov::scalar) {
                    set_reg(rd, AbsVal{Prov::guest_data_ptr, 0, 0, -1, false, 0});
                } else if (vt.prov == Prov::guest_data_ptr && vs.prov == Prov::scalar) {
                    set_reg(rd, AbsVal{Prov::guest_data_ptr, 0, 0, -1, false, 0});
                } else {
                    set_reg(rd, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
                }
            } else {
                set_reg(rd, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
            }
            break;
        }
        case Sll: case Srl: case Sra: case Sllv: case Srlv: case Srav:
        case Dsll: case Dsrl: case Dsra: case Dsll32: case Dsrl32: case Dsra32:
        case Dsllv: case Dsrlv: case Dsrav:
            if (i.op == Sll && i.word == 0) break;
            if (i.op == Sll && i.sa() == 0 && vt.prov == Prov::param_ptr) {
                set_reg(rd, vt);
            } else {
                set_reg(rd, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
            }
            break;
        case Movz: case Movn:
            set_reg(rd, join_abs(reg_val(rd), vs));
            break;
        case Sub: case Subu: case Dsub: case Dsubu:
        case And: case Xor: case Nor: case Slt: case Sltu:
        case Mfhi: case Mflo: case Mfhi1: case Mflo1: case Mfc1: case Cfc1:
        case Plzcw:
            set_reg(rd ? rd : rt, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
            break;
        case Mult: case Multu: case Madd: case Maddu:
        case Mult1: case Multu1: case Madd1: case Maddu1:
            if (rd) set_reg(rd, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
            break;
        case Addi: case Daddi: case Slti: case Sltiu: case Andi: case Xori:
            set_reg(rt, AbsVal{Prov::scalar, 0, 0, -1, false, 0});
            break;
        default:
            break;
        }
        return true;
    };

    // Fixed-point worklist over blocks
    std::deque<std::size_t> q;
    q.push_back(0);
    while (!q.empty()) {
        const std::size_t bidx = q.front();
        q.pop_front();
        const auto& bb = cfg.blocks[bidx];
        AbsState st = in_states[bidx];

        auto apply = [&](const Insn& insn) {
            step_insn(insn, st, false);
        };
        for (const auto& i : bb.body) apply(i);
        // For Call: delay slot runs before call, then caller-clobbered v0/v1/at/t*/a* invalidated except preserved s*
        if (bb.calls) {
            if (bb.delay) apply(*bb.delay);
            // Clobber caller-saved regs per ABI: r1..r15, r24, r25, r31
            for (int r = 1; r <= 15; ++r) st.r[r] = AbsVal{Prov::scalar, 0, 0, -1, false, 0};
            st.r[24] = AbsVal{Prov::scalar, 0, 0, -1, false, 0};
            st.r[25] = AbsVal{Prov::scalar, 0, 0, -1, false, 0};
        } else if (bb.delay && (!bb.term || flow(bb.term->op) != Flow::BranchLikely)) {
            apply(*bb.delay);
        }

        out_states[bidx] = st;

        auto propagate = [&](std::uint32_t target_pc, const AbsState& edge_st) {
            auto it = cfg.pc_to_block.find(target_pc);
            if (it == cfg.pc_to_block.end()) return;
            const std::size_t tidx = it->second;
            if (!visited[tidx]) {
                visited[tidx] = true;
                in_states[tidx] = edge_st;
                q.push_back(tidx);
            } else {
                AbsState merged = in_states[tidx];
                bool changed = false;
                for (int r = 1; r < 32; ++r) {
                    const AbsVal j = join_abs(merged.r[r], edge_st.r[r]);
                    if (j != merged.r[r]) {
                        merged.r[r] = j;
                        changed = true;
                    }
                }
                if (changed) {
                    in_states[tidx] = merged;
                    q.push_back(tidx);
                }
            }
        };

        if (bb.is_switch) {
            for (const std::uint32_t tpc : bb.switch_targets) propagate(tpc, st);
        } else if (bb.term && flow(bb.term->op) == Flow::BranchLikely) {
            // Taken path runs delay slot; fallthrough skips it
            AbsState taken_st = st;
            if (bb.delay) step_insn(*bb.delay, taken_st, false);
            if (bb.has_taken) propagate(bb.taken_pc, taken_st);
            if (bb.has_fall) propagate(bb.fall_pc, st);
        } else {
            if (bb.has_taken) propagate(bb.taken_pc, st);
            if (bb.has_fall) propagate(bb.fall_pc, st);
        }
    }

    // Verification pass recording errors & collecting metadata
    std::set<std::uint32_t> callee_set;
    std::unordered_set<std::uint32_t> read_before_write_gpr;
    std::unordered_set<std::uint32_t> written_gpr;

    for (std::size_t bidx = 0; bidx < cfg.blocks.size(); ++bidx) {
        const auto& bb = cfg.blocks[bidx];
        AbsState st = in_states[bidx];

        auto check_and_mark = [&](const Insn& insn) -> bool {
            // Check register usage, FPU usage, HI/LO, and provenance
            const Flow f = flow(insn.op);
            auto mark_gpr_read = [&](std::uint32_t r) {
                if (r) {
                    res.used_gprs[r] = true;
                    if (r >= 4 && r <= 11 && !written_gpr.count(r)) {
                        res.read_gpr_params.insert(static_cast<std::uint8_t>(r));
                    }
                }
            };
            auto mark_gpr_write = [&](std::uint32_t r) {
                if (r) {
                    res.used_gprs[r] = true;
                    written_gpr.insert(r);
                    if (r == 2) {
                        res.returns_v0 = true;
                        res.last_ret_reg = 1;
                        if (insn.op == Daddu || insn.op == Dadd || insn.op == Dsub || insn.op == Dsubu ||
                            insn.op == Daddi || insn.op == Daddiu || insn.op == Dsll || insn.op == Dsrl ||
                            insn.op == Dsra || insn.op == Dsll32 || insn.op == Dsrl32 || insn.op == Dsra32 ||
                            insn.op == Dsllv || insn.op == Dsrlv || insn.op == Dsrav || insn.op == Ld) {
                            res.returns_v0_64 = true;
                        }
                    }
                }
            };

            const std::uint32_t op_hi = insn.word >> 26;
            if (res.switch_load_pcs.count(insn.pc)) {
                return step_insn(insn, st, true);
            }
            if (op_hi == 17) { // COP1
                res.uses_fpu = true;
                const std::uint32_t fmt = (insn.word >> 21) & 31u;
                if (fmt == 0 || fmt == 2) { // mfc1 / cfc1
                    res.used_fprs[insn.fs()] = true;
                    mark_gpr_write(insn.rt());
                } else if (fmt == 4 || fmt == 6) { // mtc1 / ctc1
                    mark_gpr_read(insn.rt());
                    res.used_fprs[insn.fs()] = true;
                    if (fmt == 4 && insn.fs() == 0) {
                        res.returns_f0 = true;
                        res.last_ret_reg = 2;
                    }
                } else if (fmt == 16 || fmt == 20) {
                    res.used_fprs[insn.fs()] = true;
                    res.used_fprs[insn.ft()] = true;
                    if (insn.op == CF || insn.op == CEq || insn.op == CLt || insn.op == CLe) {
                        // sets condition bit
                    } else if (insn.op == AddaS || insn.op == SubaS || insn.op == MulaS ||
                               insn.op == MaddaS || insn.op == MsubaS) {
                        res.uses_facc = true;
                    } else {
                        if (insn.op == MaddS || insn.op == MsubS) res.uses_facc = true;
                        res.used_fprs[insn.fd()] = true;
                        if (insn.fd() == 0) {
                            res.returns_f0 = true;
                            res.last_ret_reg = 2;
                        }
                    }
                }
            } else if (is_mem_op(insn.op)) {
                mark_gpr_read(insn.rs());
                if (insn.op == Lwc1) {
                    res.uses_fpu = true;
                    res.used_fprs[insn.ft()] = true;
                    if (insn.ft() == 0) {
                        res.returns_f0 = true;
                        res.last_ret_reg = 2;
                    }
                } else if (insn.op == Swc1) {
                    res.uses_fpu = true;
                    res.used_fprs[insn.ft()] = true;
                } else if (is_mem_load(insn.op)) {
                    if (insn.op == Lwl || insn.op == Lwr || insn.op == Ldl || insn.op == Ldr) {
                        mark_gpr_read(insn.rt());
                    }
                    mark_gpr_write(insn.rt());
                } else {
                    // Store to sp of $s*/$ra/$fp does NOT make it an input param
                    if (insn.rs() != 29) mark_gpr_read(insn.rt());
                    else if (insn.rt() != 31 && (insn.rt() < 16 || insn.rt() > 23) && insn.rt() != 30) {
                        mark_gpr_read(insn.rt());
                    }
                }
            } else {
                // Standard integer ALU / Branch
                if (insn.op == Mult || insn.op == Multu || insn.op == Div || insn.op == Divu ||
                    insn.op == Madd || insn.op == Maddu || insn.op == Mfhi || insn.op == Mflo ||
                    insn.op == Mthi || insn.op == Mtlo ||
                    insn.op == Mult1 || insn.op == Multu1 || insn.op == Div1 || insn.op == Divu1 ||
                    insn.op == Madd1 || insn.op == Maddu1 || insn.op == Mfhi1 || insn.op == Mflo1 ||
                    insn.op == Mthi1 || insn.op == Mtlo1) {
                    res.uses_hilo = true;
                }
                if (f == Flow::Branch || f == Flow::BranchLikely) {
                    mark_gpr_read(insn.rs());
                    if (insn.op == Beq || insn.op == Bne || insn.op == Beql || insn.op == Bnel) {
                        mark_gpr_read(insn.rt());
                    }
                    auto check_br_param = [&](std::uint32_t reg, std::uint32_t other) {
                        if (reg && st.r[reg].prov == Prov::param_ptr) {
                            const bool is_eq0 = (insn.op == Beq || insn.op == Bne || insn.op == Beql || insn.op == Bnel) && other == 0;
                            if (is_eq0 && st.r[reg].const_known && st.r[reg].offset == 0) {
                                res.param_ptr_null_tested[st.r[reg].param_reg] = true;
                            } else {
                                res.param_ptr_disqualified[st.r[reg].param_reg] = true;
                            }
                        }
                    };
                    check_br_param(insn.rs(), insn.rt());
                    if (insn.op == Beq || insn.op == Bne || insn.op == Beql || insn.op == Bnel) {
                        check_br_param(insn.rt(), insn.rs());
                    }
                } else if (f == Flow::None && !(insn.op == Sll && insn.word == 0)) {
                    auto check_alu_param = [&](std::uint32_t reg) {
                        if (!reg || st.r[reg].prov != Prov::param_ptr) return;
                        const bool ok_move = ((insn.op == Or || insn.op == Addu || insn.op == Daddu || insn.op == Add || insn.op == Dadd) &&
                                              (insn.rs() == 0 || insn.rt() == 0)) ||
                                             (insn.op == Addiu || insn.op == Daddiu) ||
                                             (insn.op == Sll && insn.sa() == 0);
                        if (!ok_move) res.param_ptr_disqualified[st.r[reg].param_reg] = true;
                    };
                    check_alu_param(insn.rs());
                    check_alu_param(insn.rt());
                    // R-type vs I-type
                    if (op_hi == 0 || op_hi == 28) {
                        if (insn.op != Sll && insn.op != Srl && insn.op != Sra &&
                            insn.op != Dsll && insn.op != Dsrl && insn.op != Dsra &&
                            insn.op != Dsll32 && insn.op != Dsrl32 && insn.op != Dsra32 &&
                            insn.op != Mfhi && insn.op != Mflo) {
                            mark_gpr_read(insn.rs());
                        }
                        if (insn.op != Mthi && insn.op != Mtlo) mark_gpr_read(insn.rt());
                        if (insn.op != Div && insn.op != Divu && insn.op != Mthi && insn.op != Mtlo) {
                            mark_gpr_write(insn.rd());
                        }
                    } else {
                        if (insn.op != Lui) mark_gpr_read(insn.rs());
                        mark_gpr_write(insn.rt());
                    }
                }
            }
            return step_insn(insn, st, true);
        };

        for (const auto& i : bb.body) {
            if (!check_and_mark(i)) return {};
        }
        if (bb.term) {
            if (flow(bb.term->op) != Flow::BranchLikely) {
                if (!check_and_mark(*bb.term)) return {};
            } else {
                // Only check branch condition regs cleanly before delay slot
                auto mark_br = [&](std::uint32_t r) {
                    if (r) {
                        res.used_gprs[r] = true;
                        if (r >= 4 && r <= 11 && !written_gpr.count(r)) {
                            res.read_gpr_params.insert(static_cast<std::uint8_t>(r));
                        }
                    }
                };
                mark_br(bb.term->rs());
                if (bb.term->op == Beql || bb.term->op == Bnel) mark_br(bb.term->rt());
                if (bb.term->op == Bc1fl || bb.term->op == Bc1tl) res.uses_fpu = true;
            }
        }
        if (bb.delay) {
            if (!check_and_mark(*bb.delay)) return {};
        }
        if (bb.is_switch) {
            res.used_gprs[bb.switch_reg] = true;
            if (bb.switch_reg >= 4 && bb.switch_reg <= 11 && !written_gpr.count(bb.switch_reg)) {
                res.read_gpr_params.insert(bb.switch_reg);
            }
        }
        if (bb.calls) {
            if (callee_set.insert(bb.taken_pc).second) res.callee_entries.push_back(bb.taken_pc);
            const auto* callee = get_callee(bb.taken_pc);
            const std::uint32_t call_pc = bb.term ? bb.term->pc : bb.start_pc;
            for (const auto& cp : callee->params) {
                if (cp.kind == ParamKind::fpr_f32) {
                    res.uses_fpu = true;
                    res.used_fprs[cp.reg_index] = true;
                    res.read_fpr_params.insert(cp.reg_index);
                } else {
                    res.used_gprs[cp.reg_index] = true;
                    if (cp.reg_index >= 4 && cp.reg_index <= 11 && !written_gpr.count(cp.reg_index)) {
                        res.read_gpr_params.insert(cp.reg_index);
                    }
                    if (cp.kind == ParamKind::mem_mut || cp.kind == ParamKind::mem_const) {
                        const AbsVal& av = st.r[cp.reg_index];
                        if (av.prov == Prov::param_ptr) {
                            res.uses_mem_span = true;
                            res.param_ptr_disqualified[av.param_reg] = true;
                            res.call_arg_prov[(call_pc << 5) | cp.reg_index] = {Prov::param_ptr, av.param_reg};
                            if (cp.kind == ParamKind::mem_mut) res.mut_param_regs.insert(av.param_reg);
                            else res.const_param_regs.insert(av.param_reg);
                        } else if (av.prov == Prov::stack_ptr && res.frame_size > 0) {
                            res.uses_mem_span = true;
                            res.stack_requires_byte_frame = true;
                            res.call_arg_prov[(call_pc << 5) | cp.reg_index] = {Prov::stack_ptr, 0};
                        } else {
                            set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, call_pc,
                                     std::format("callee mem param r{} has unbound provenance", unsigned(cp.reg_index)));
                            return {};
                        }
                    } else if (cp.kind == ParamKind::struct_mut || cp.kind == ParamKind::struct_const) {
                        const AbsVal& av = st.r[cp.reg_index];
                        const bool is_mut = (cp.kind == ParamKind::struct_mut);
                        if (av.prov == Prov::param_ptr && av.const_known && av.offset >= 0 &&
                            !cp.nullable && !cp.struct_fields.empty()) {
                            const std::uint8_t preg = av.param_reg;
                            auto& fmap = res.param_field_map[preg];
                            bool ok = !res.param_ptr_disqualified[preg];
                            for (const auto& cf : cp.struct_fields) {
                                const std::uint32_t w = (cf.type == StructFieldType::f32) ? 4u : static_cast<std::uint32_t>(cf.type);
                                const std::uint64_t field_offset = std::uint64_t(av.offset) + cf.offset;
                                if (field_offset > std::uint64_t(std::numeric_limits<std::uint32_t>::max()) - w) { ok = false; break; }
                                const std::uint32_t off = static_cast<std::uint32_t>(field_offset);
                                for (const auto& [foff, fval] : fmap) {
                                    if (foff == off) { if (fval.width != w) { ok = false; break; } }
                                    else if (off < foff + fval.width && foff < off + w) { ok = false; break; }
                                }
                                if (!ok) break;
                                const bool cf_fpu = (cf.type == StructFieldType::f32);
                                auto itf = fmap.find(off);
                                if (itf == fmap.end()) fmap[off] = ParamFieldMerge{w, cf_fpu};
                                else itf->second.all_fpu = itf->second.all_fpu && cf_fpu;
                            }
                            if (!ok) {
                                res.param_ptr_disqualified[preg] = true;
                                res.uses_mem_span = true;
                            } else {
                                res.call_arg_prov[(call_pc << 5) | cp.reg_index] = {Prov::param_ptr, preg};
                                res.param_call_offset[(call_pc << 5) | cp.reg_index] = av.offset;
                            }
                            if (is_mut) res.mut_param_regs.insert(preg);
                            else res.const_param_regs.insert(preg);
                        } else {
                            if (av.prov == Prov::param_ptr) res.param_ptr_disqualified[av.param_reg] = true;
                            set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, call_pc,
                                     std::format("callee struct param r{} has unbound provenance", unsigned(cp.reg_index)));
                            return {};
                        }
                    } else if (st.r[cp.reg_index].prov == Prov::guest_data_ptr ||
                               st.r[cp.reg_index].prov == Prov::rodata_ptr) {
                        if (spec.strict_stage_b) {
                            set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, call_pc,
                                     "strict_stage_b disallows passing raw guest ELF/BSS pointer to scalar parameter");
                            return {};
                        }
                    } else if (st.r[cp.reg_index].prov == Prov::param_ptr) {
                        res.param_ptr_disqualified[st.r[cp.reg_index].param_reg] = true;
                    }
                }
            }
            if (callee->needs_session) res.needs_session = true;
            if (callee->ret == ReturnKind::mem_mut || callee->ret == ReturnKind::mem_const) {
                res.returns_v0 = true;
                res.last_ret_reg = 1;
                res.used_gprs[2] = true;
                res.uses_mem_span = true;
                const std::uint32_t call_pc = bb.term ? bb.term->pc : bb.start_pc;
                const auto it = res.call_arg_prov.find((call_pc << 5) | callee->ret_mem_param_reg);
                if (it != res.call_arg_prov.end() && it->second.first == Prov::param_ptr) {
                    res.call_arg_prov[(call_pc << 5) | 2u] = it->second;
                    if (res.ret_mem_param_reg == 0) res.ret_mem_param_reg = it->second.second;
                    else if (res.ret_mem_param_reg != it->second.second) res.ret_mem_ambiguous = true;
                    // Also record returned provenance in st.r[2] so downstream returns see it!
                    st.r[2] = AbsVal{Prov::param_ptr, 0, it->second.second, -1, false, 0};
                } else {
                    set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, call_pc,
                             "returned callee mem span has unbound caller provenance");
                    return {};
                }
            } else if (callee->ret == ReturnKind::gpr_u32 || callee->ret == ReturnKind::gpr_u64) {
                res.returns_v0 = true;
                res.last_ret_reg = 1;
                res.used_gprs[2] = true;
                if (callee->ret == ReturnKind::gpr_u64) res.returns_v0_64 = true;
            } else if (callee->ret == ReturnKind::fpr_f32) {
                res.returns_f0 = true;
                res.last_ret_reg = 2;
                res.used_fprs[0] = true;
                res.uses_fpu = true;
            }
        }
        if (bb.returns && !bb.calls && st.r[2].prov == Prov::param_ptr) {
            if (res.ret_mem_param_reg == 0) res.ret_mem_param_reg = st.r[2].param_reg;
            else if (res.ret_mem_param_reg != st.r[2].param_reg) res.ret_mem_ambiguous = true;
            res.param_ptr_disqualified[st.r[2].param_reg] = true;
            res.uses_mem_span = true;
        }
        if (bb.returns && !bb.calls && (st.r[2].prov == Prov::rodata_ptr || st.r[2].prov == Prov::guest_data_ptr)) {
            res.returns_guest_addr = true;
        }
    }
    if (res.ret_mem_param_reg != 0 &&
        !res.mut_param_regs.count(res.ret_mem_param_reg) &&
        !res.const_param_regs.count(res.ret_mem_param_reg)) {
        // Param was never dereferenced or passed as MemSpan, so it is a plain scalar param!
        res.ret_mem_param_reg = 0;
    }
    if (res.ret_mem_ambiguous) {
        set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, spec.source_entry,
                 "ambiguous multiple param pointer return provenances");
        return {};
    }

    // Also include $f12/$f14 parameter reads cleanly if used before written
    // Simplified sound heuristic: check entry block + global used_fprs in 12..19
    for (std::uint8_t fr = 12; fr <= 19; ++fr) {
        if (res.used_fprs[fr]) res.read_fpr_params.insert(fr);
    }

    // Partition static $sp accesses into disjoint scalar local slots or require byte frame
    if (!res.stack_requires_byte_frame && !res.stack_insn_info.empty()) {
        for (const auto& [w_off, mask] : res.stack_word_kinds) {
            if ((mask & 4u) != 0 && (mask & ~4u) != 0) {
                res.stack_requires_byte_frame = true;
                break;
            }
        }
        if (!res.stack_requires_byte_frame) {
            for (const auto& [pc, info] : res.stack_insn_info) {
                (void)pc;
                if (info.is_u64) {
                    if (res.stack_word_kinds[info.offset] != 4u || res.stack_word_kinds[info.offset + 4u] != 4u) {
                        res.stack_requires_byte_frame = true;
                        break;
                    }
                    res.stack_u64_slots.insert(info.offset);
                } else {
                    const std::uint32_t w_off = info.offset & ~3u;
                    res.stack_u32_slots.insert(w_off);
                }
            }
        }
        if (res.stack_requires_byte_frame) {
            res.stack_u64_slots.clear();
            res.stack_u32_slots.clear();
        }
    }
    res.uses_byte_frame = res.stack_requires_byte_frame && res.frame_size > 0;

    for (std::uint8_t r = 4; r <= 11; ++r) {
        if (!res.mut_param_regs.count(r) && !res.const_param_regs.count(r)) continue;
        if (!spec.strict_stage_b || res.param_ptr_disqualified[r] || res.param_field_map[r].empty()) {
            res.uses_mem_span = true;
            res.param_struct_fields[r].clear();
        } else {
            for (const auto& [off, fm] : res.param_field_map[r]) {
                StructFieldType ft = StructFieldType::u32;
                if (fm.width == 1) ft = StructFieldType::u8;
                else if (fm.width == 2) ft = StructFieldType::u16;
                else if (fm.width == 8) ft = StructFieldType::u64;
                else if (fm.width == 4) ft = fm.all_fpu ? StructFieldType::f32 : StructFieldType::u32;
                res.param_struct_fields[r].push_back(StructFieldSpec{off, ft});
            }
        }
    }

    if (spec.strict_stage_b) {
        if (res.uses_mem_span || res.ret_mem_param_reg != 0) {
            set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, spec.source_entry,
                     "strict_stage_b disallows MemSpan memory provenance");
            return {};
        }
        if (res.returns_guest_addr) {
            set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, spec.source_entry,
                     "strict_stage_b disallows returning raw guest ELF/BSS pointer");
            return {};
        }
        if (res.uses_byte_frame || res.stack_requires_byte_frame) {
            set_fail(failure, ErrorKind::unsupported_stack_frame, spec.source_entry, spec.source_entry,
                     "strict_stage_b requires statically scalarizable stack slots");
            return {};
        }
    }
    return res;
}

std::vector<ParamSpec> infer_params(const ProvenanceResult& prov) {
    std::vector<ParamSpec> params;
    std::uint8_t max_gpr = 0;
    for (std::uint8_t r = 4; r <= 11; ++r) {
        if (prov.read_gpr_params.count(r) || prov.mut_param_regs.count(r) || prov.const_param_regs.count(r)) {
            max_gpr = r;
        }
    }
    for (std::uint8_t r = 4; r <= max_gpr; ++r) {
        ParamSpec ps;
        ps.reg_index = r;
        ps.kind = ParamKind::gpr_u32;
        if (prov.mut_param_regs.count(r)) {
            if (!prov.param_struct_fields[r].empty()) {
                ps.kind = ParamKind::struct_mut;
                ps.nullable = prov.param_ptr_null_tested[r];
                ps.struct_fields = prov.param_struct_fields[r];
            } else {
                ps.kind = ParamKind::mem_mut;
            }
        } else if (prov.const_param_regs.count(r)) {
            if (!prov.param_struct_fields[r].empty()) {
                ps.kind = ParamKind::struct_const;
                ps.nullable = prov.param_ptr_null_tested[r];
                ps.struct_fields = prov.param_struct_fields[r];
            } else {
                ps.kind = ParamKind::mem_const;
            }
        }
        params.push_back(std::move(ps));
    }
    for (std::uint8_t fr = 12; fr <= 19; ++fr) {
        if (prov.read_fpr_params.count(fr)) {
            ParamSpec fps;
            fps.reg_index = fr;
            fps.kind = ParamKind::fpr_f32;
            params.push_back(std::move(fps));
        }
    }
    return params;
}

ReturnKind infer_return(const ProvenanceResult& prov) {
    if (prov.returns_f0 && (!prov.returns_v0 || prov.last_ret_reg == 2)) return ReturnKind::fpr_f32;
    if (prov.ret_mem_param_reg != 0 && prov.returns_v0) {
        return prov.mut_param_regs.count(prov.ret_mem_param_reg) ? ReturnKind::mem_mut : ReturnKind::mem_const;
    }
    if (prov.returns_v0_64) return ReturnKind::gpr_u64;
    if (prov.returns_v0) return ReturnKind::gpr_u32;
    return ReturnKind::none_void;
}

std::string reg_var(std::uint32_t r) { return r ? std::format("r{}", r) : "0ull"; }
std::string u32_expr(std::uint32_t r) { return r ? std::format("static_cast<std::uint32_t>(r{})", r) : "0u"; }
std::string s32_expr(std::uint32_t r) { return r ? std::format("static_cast<std::int32_t>(static_cast<std::uint32_t>(r{}))", r) : "0"; }
std::string s64_expr(std::uint32_t r) { return r ? std::format("static_cast<std::int64_t>(r{})", r) : "0ll"; }

std::string span_tag_of(std::uint8_t param_reg) {
    return std::format("0x{:08X}u", 0x10000000u * (static_cast<std::uint32_t>(param_reg - 4) + 1u));
}

void emit_preamble(std::ostringstream& hdr, bool any_fpu, bool any_mem_span, bool any_session) {
    hdr << "#pragma once\n";
    if (any_mem_span) {
        hdr << "#include <array>\n";
    }
    hdr << "#include <bit>\n"
        << "#include <cstdint>\n";
    if (any_mem_span) {
        hdr << "#include <cstring>\n";
    }
    hdr << "#include <optional>\n";
    if (any_mem_span) {
        hdr << "#include <span>\n";
    }
    if (any_fpu) hdr << "#include \"ps2/fpu.hpp\"\n";
    if (any_session) hdr << "#include \"mka/retail_game_session.hpp\"\n";
    hdr << "\nnamespace mka::retail::generated_v2 {\n\n";
    if (any_mem_span) {
        hdr << "struct MemSpan {\n"
            << "    std::uint8_t* data{};\n"
            << "    std::uint32_t size{};\n"
            << "    MemSpan() = default;\n"
            << "    MemSpan(std::uint8_t* d, std::uint32_t sz) : data(d), size(sz) {}\n"
            << "    explicit MemSpan(std::span<std::uint8_t> s) : data(s.data()), size(static_cast<std::uint32_t>(s.size())) {}\n"
            << "    bool empty() const noexcept { return data == nullptr || size == 0; }\n"
            << "    MemSpan slice(std::uint32_t off) const noexcept {\n"
            << "        if (empty() || off >= size) return {};\n"
            << "        return MemSpan{data + off, size - off};\n"
            << "    }\n"
            << "};\n\n"
            << "struct ConstMemSpan {\n"
            << "    const std::uint8_t* data{};\n"
            << "    std::uint32_t size{};\n"
            << "    ConstMemSpan() = default;\n"
            << "    ConstMemSpan(const std::uint8_t* d, std::uint32_t sz) : data(d), size(sz) {}\n"
            << "    ConstMemSpan(MemSpan m) : data(m.data), size(m.size) {}\n"
            << "    explicit ConstMemSpan(std::span<const std::uint8_t> s) : data(s.data()), size(static_cast<std::uint32_t>(s.size())) {}\n"
            << "    bool empty() const noexcept { return data == nullptr || size == 0; }\n"
            << "    ConstMemSpan slice(std::uint32_t off) const noexcept {\n"
            << "        if (empty() || off >= size) return {};\n"
            << "        return ConstMemSpan{data + off, size - off};\n"
            << "    }\n"
            << "};\n\n";
    }
}

void emit_impl_helpers(std::ostringstream& impl,
                       bool emit_rw_mem_helpers,
                       bool emit_rodata_helpers,
                       const std::vector<ConstDataRegion>& shared_regions,
                       const ElfImage& elf,
                       std::span<const std::uint8_t> elf_bytes) {
    impl << "namespace {\n\n"
         << "[[maybe_unused]] inline std::uint64_t sext32(std::uint32_t v) noexcept {\n"
         << "    return static_cast<std::uint64_t>(static_cast<std::int64_t>(static_cast<std::int32_t>(v)));\n"
         << "}\n\n"
         << "[[maybe_unused]] inline std::uint32_t plzcw32(std::uint32_t x) noexcept {\n"
         << "    return static_cast<std::uint32_t>(std::countl_zero(static_cast<std::int32_t>(x) < 0 ? ~x : x)) - 1u;\n"
         << "}\n\n";

    if (emit_rw_mem_helpers || emit_rodata_helpers) {
        impl << "[[maybe_unused]] constexpr std::uint64_t mask_below(std::uint32_t bits) noexcept {\n"
             << "    return bits >= 64u ? ~0ull : ((1ull << bits) - 1ull);\n"
             << "}\n\n";
    }

    if (emit_rodata_helpers) {
        impl << "template <typename T>\n"
             << "[[maybe_unused]] inline T rodata_ld(const std::uint8_t* base, std::uint32_t size, std::uint32_t off) noexcept {\n"
             << "    if (!base || off > size || size - off < sizeof(T)) return T{};\n"
             << "    std::uint64_t raw = 0;\n"
             << "    for (std::size_t k = 0; k < sizeof(T); ++k) {\n"
             << "        raw |= static_cast<std::uint64_t>(base[off + k]) << (k * 8u);\n"
             << "    }\n"
             << "    if constexpr (sizeof(T) == 1) return static_cast<T>(static_cast<std::uint8_t>(raw));\n"
             << "    else if constexpr (sizeof(T) == 2) return static_cast<T>(static_cast<std::uint16_t>(raw));\n"
             << "    else if constexpr (sizeof(T) == 4) return static_cast<T>(static_cast<std::uint32_t>(raw));\n"
             << "    else return static_cast<T>(raw);\n"
             << "}\n\n"
             << "[[maybe_unused]] inline std::uint64_t rodata_lwl(const std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint32_t rt_w) noexcept {\n"
             << "    const std::uint32_t sh = (3u - (a & 3u)) * 8u;\n"
             << "    const std::uint32_t mem = rodata_ld<std::uint32_t>(base, size, a & ~3u);\n"
             << "    return sext32((mem << sh) | (rt_w & static_cast<std::uint32_t>(mask_below(sh))));\n"
             << "}\n\n"
             << "[[maybe_unused]] inline std::uint64_t rodata_lwr(const std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint64_t rt_d) noexcept {\n"
             << "    const std::uint32_t sh = (a & 3u) * 8u;\n"
             << "    const std::uint32_t mem = rodata_ld<std::uint32_t>(base, size, a & ~3u);\n"
             << "    const std::uint32_t v = (mem >> sh) | (static_cast<std::uint32_t>(rt_d) & ~static_cast<std::uint32_t>(mask_below(32u - sh)));\n"
             << "    return sh == 0u ? sext32(v) : ((rt_d & ~0xFFFFFFFFull) | v);\n"
             << "}\n\n"
             << "[[maybe_unused]] inline std::uint64_t rodata_ldl(const std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint64_t rt_d) noexcept {\n"
             << "    const std::uint32_t sh = (7u - (a & 7u)) * 8u;\n"
             << "    const std::uint64_t mem = rodata_ld<std::uint64_t>(base, size, a & ~7u);\n"
             << "    return (mem << sh) | (rt_d & mask_below(sh));\n"
             << "}\n\n"
             << "[[maybe_unused]] inline std::uint64_t rodata_ldr(const std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint64_t rt_d) noexcept {\n"
             << "    const std::uint32_t sh = (a & 7u) * 8u;\n"
             << "    const std::uint64_t mem = rodata_ld<std::uint64_t>(base, size, a & ~7u);\n"
             << "    return (mem >> sh) | (rt_d & ~mask_below(64u - sh));\n"
             << "}\n\n";
    }

    if (emit_rw_mem_helpers) {
        impl << "template <typename T>\n"
         << "[[maybe_unused]] inline T buf_ld(const std::uint8_t* base, std::uint32_t size, std::uint32_t off) noexcept {\n"
         << "    if (!base || off > size || size - off < sizeof(T)) return T{};\n"
         << "    T v{};\n"
         << "    std::memcpy(&v, base + off, sizeof(T));\n"
         << "    return v;\n"
         << "}\n\n"
         << "template <typename T>\n"
         << "[[maybe_unused]] inline void buf_st(std::uint8_t* base, std::uint32_t size, std::uint32_t off, T v) noexcept {\n"
         << "    if (!base || off > size || size - off < sizeof(T)) return;\n"
         << "    std::memcpy(base + off, &v, sizeof(T));\n"
         << "}\n\n"
         << "[[maybe_unused]] inline std::uint64_t buf_lwl(const std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint32_t rt_w) noexcept {\n"
         << "    const std::uint32_t sh = (3u - (a & 3u)) * 8u;\n"
         << "    const std::uint32_t mem = buf_ld<std::uint32_t>(base, size, a & ~3u);\n"
         << "    return sext32((mem << sh) | (rt_w & static_cast<std::uint32_t>(mask_below(sh))));\n"
         << "}\n\n"
         << "[[maybe_unused]] inline std::uint64_t buf_lwr(const std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint64_t rt_d) noexcept {\n"
         << "    const std::uint32_t sh = (a & 3u) * 8u;\n"
         << "    const std::uint32_t mem = buf_ld<std::uint32_t>(base, size, a & ~3u);\n"
         << "    const std::uint32_t v = (mem >> sh) | (static_cast<std::uint32_t>(rt_d) & ~static_cast<std::uint32_t>(mask_below(32u - sh)));\n"
         << "    return sh == 0u ? sext32(v) : ((rt_d & ~0xFFFFFFFFull) | v);\n"
         << "}\n\n"
         << "[[maybe_unused]] inline std::uint64_t buf_ldl(const std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint64_t rt_d) noexcept {\n"
         << "    const std::uint32_t sh = (7u - (a & 7u)) * 8u;\n"
         << "    const std::uint64_t mem = buf_ld<std::uint64_t>(base, size, a & ~7u);\n"
         << "    return (mem << sh) | (rt_d & mask_below(sh));\n"
         << "}\n\n"
         << "[[maybe_unused]] inline std::uint64_t buf_ldr(const std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint64_t rt_d) noexcept {\n"
         << "    const std::uint32_t sh = (a & 7u) * 8u;\n"
         << "    const std::uint64_t mem = buf_ld<std::uint64_t>(base, size, a & ~7u);\n"
         << "    return (mem >> sh) | (rt_d & ~mask_below(64u - sh));\n"
         << "}\n\n"
         << "[[maybe_unused]] inline void buf_swl(std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint32_t rt_w) noexcept {\n"
         << "    const std::uint32_t sh = (3u - (a & 3u)) * 8u;\n"
         << "    const std::uint32_t mem = buf_ld<std::uint32_t>(base, size, a & ~3u);\n"
         << "    buf_st<std::uint32_t>(base, size, a & ~3u, (rt_w >> sh) | (mem & ~static_cast<std::uint32_t>(mask_below(32u - sh))));\n"
         << "}\n\n"
         << "[[maybe_unused]] inline void buf_swr(std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint32_t rt_w) noexcept {\n"
         << "    const std::uint32_t sh = (a & 3u) * 8u;\n"
         << "    const std::uint32_t mem = buf_ld<std::uint32_t>(base, size, a & ~3u);\n"
         << "    buf_st<std::uint32_t>(base, size, a & ~3u, (rt_w << sh) | (mem & static_cast<std::uint32_t>(mask_below(sh))));\n"
         << "}\n\n"
         << "[[maybe_unused]] inline void buf_sdl(std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint64_t rt_d) noexcept {\n"
         << "    const std::uint32_t sh = (7u - (a & 7u)) * 8u;\n"
         << "    const std::uint64_t mem = buf_ld<std::uint64_t>(base, size, a & ~7u);\n"
         << "    buf_st<std::uint64_t>(base, size, a & ~7u, (rt_d >> sh) | (mem & ~mask_below(64u - sh)));\n"
         << "}\n\n"
         << "[[maybe_unused]] inline void buf_sdr(std::uint8_t* base, std::uint32_t size, std::uint32_t a, std::uint64_t rt_d) noexcept {\n"
         << "    const std::uint32_t sh = (a & 7u) * 8u;\n"
         << "    const std::uint64_t mem = buf_ld<std::uint64_t>(base, size, a & ~7u);\n"
         << "    buf_st<std::uint64_t>(base, size, a & ~7u, (rt_d << sh) | (mem & mask_below(sh)));\n"
         << "}\n\n";
    }

    for (std::size_t ri = 0; ri < shared_regions.size(); ++ri) {
        const auto& cr = shared_regions[ri];
        const auto bytes = elf.bytes(elf_bytes, cr.start_va, cr.end_va);
        if (!bytes) continue;
        impl << "[[maybe_unused]] const std::array<std::uint8_t, " << bytes->size() << "> kSharedRodata_" << ri << " = {\n";
        for (std::size_t k = 0; k < bytes->size(); ++k) {
            if (k && (k % 32) == 0) impl << '\n';
            impl << unsigned((*bytes)[k]) << ',';
        }
        impl << "\n};\n\n";
    }
    impl << "} // namespace\n\n";
}

std::string return_type_cpp(ReturnKind ret, bool needs_session) {
    std::string inner;
    switch (ret) {
    case ReturnKind::none_void: inner = "void"; break;
    case ReturnKind::gpr_u32: inner = "std::uint32_t"; break;
    case ReturnKind::gpr_u64: inner = "std::uint64_t"; break;
    case ReturnKind::fpr_f32: inner = "float"; break;
    case ReturnKind::mem_mut: inner = "MemSpan"; break;
    case ReturnKind::mem_const: inner = "ConstMemSpan"; break;
    }
    if (!needs_session) return inner;
    if (ret == ReturnKind::none_void) return "bool";
    return std::format("std::optional<{}>", inner);
}

std::string struct_type_name(const std::string& fn_name, std::uint8_t reg_index) {
    return std::format("{}_arg{}", fn_name, unsigned(reg_index));
}

const char* struct_field_cpp_type(StructFieldType t) {
    switch (t) {
    case StructFieldType::u8:  return "std::uint8_t";
    case StructFieldType::u16: return "std::uint16_t";
    case StructFieldType::u32: return "std::uint32_t";
    case StructFieldType::u64: return "std::uint64_t";
    case StructFieldType::f32: return "float";
    }
    return "std::uint32_t";
}

void emit_struct_defs(const AnalyzedFunction& fn, std::ostringstream& hdr) {
    for (const auto& p : fn.params) {
        if (p.kind != ParamKind::struct_mut && p.kind != ParamKind::struct_const) continue;
        hdr << "struct " << struct_type_name(fn.native_name, p.reg_index) << " {\n";
        for (const auto& f : p.struct_fields) {
            hdr << "    " << struct_field_cpp_type(f.type) << ' ' << std::format("f_{:04x}", f.offset) << "{};\n";
        }
        hdr << "};\n";
    }
}

std::string param_list_cpp(const AnalyzedFunction& fn) {
    std::ostringstream ss;
    bool first = true;
    auto sep = [&]() { if (!first) ss << ", "; first = false; };
    if (fn.needs_session) {
        sep();
        ss << "mka::retail::NativeRetailGameSession& session, mka::retail::RetailGameSessionFailure& failure";
    }
    for (const auto& p : fn.params) {
        sep();
        switch (p.kind) {
        case ParamKind::gpr_u32: ss << "std::uint32_t arg_r" << unsigned(p.reg_index); break;
        case ParamKind::gpr_u64: ss << "std::uint64_t arg_r" << unsigned(p.reg_index); break;
        case ParamKind::fpr_f32: ss << "float arg_f" << unsigned(p.reg_index); break;
        case ParamKind::mem_mut: ss << "MemSpan arg_m" << unsigned(p.reg_index); break;
        case ParamKind::mem_const: ss << "ConstMemSpan arg_m" << unsigned(p.reg_index); break;
        case ParamKind::struct_mut:
            ss << struct_type_name(fn.native_name, p.reg_index) << (p.nullable ? "* arg_s" : "& arg_s")
               << unsigned(p.reg_index);
            break;
        case ParamKind::struct_const:
            ss << "const " << struct_type_name(fn.native_name, p.reg_index) << (p.nullable ? "* arg_s" : "& arg_s")
               << unsigned(p.reg_index);
            break;
        }
    }
    return ss.str();
}

void emit_function_body(const FunctionSpec& spec,
                        const AnalyzedFunction& meta,
                        const Cfg& cfg,
                        const ProvenanceResult& prov,
                        const ElfImage& elf,
                        std::span<const std::uint8_t> elf_bytes,
                        std::ostringstream& impl) {
    impl << return_type_cpp(meta.ret, meta.needs_session) << ' ' << meta.native_name
         << '(' << param_list_cpp(meta) << ") {\n";
    if (meta.needs_session) {
        impl << "    failure = {};\n"
             << "    if (!session.validate_current_thread(failure)) return "
             << (meta.ret == ReturnKind::none_void ? "false" : "{}") << ";\n";
    }

    // Emit per-function ConstDataRegion slices only if not using shared manifest regions
    if (!spec.shared_const_regions) {
        for (std::size_t ri = 0; ri < spec.const_regions.size(); ++ri) {
            const auto& cr = spec.const_regions[ri];
            const auto bytes = elf.bytes(elf_bytes, cr.start_va, cr.end_va);
            if (!bytes) continue;
            impl << "    static constexpr std::array<std::uint8_t, " << bytes->size() << "> rodata_" << ri << " = {";
            for (std::size_t k = 0; k < bytes->size(); ++k) {
                if (k) impl << ',';
                impl << unsigned((*bytes)[k]);
            }
            impl << "};\n";
        }
    }

    // Collect param regs and goto target PCs so we emit zero unused vars/labels
    std::array<bool, 32> decl_gpr = prov.used_gprs;
    std::array<bool, 32> decl_fpr = prov.used_fprs;
    for (const auto& p : meta.params) {
        if (p.kind == ParamKind::fpr_f32) decl_fpr[p.reg_index] = true;
        else decl_gpr[p.reg_index] = true;
    }
    if (prov.frame_size > 0) decl_gpr[29] = true;
    std::set<std::uint32_t> label_targets;
    for (const auto& bb : cfg.blocks) {
        if (bb.has_taken) label_targets.insert(bb.taken_pc);
        if (bb.has_fall) label_targets.insert(bb.fall_pc);
        for (const std::uint32_t t : bb.switch_targets) label_targets.insert(t);
    }

    // Local typed register state (zero c.r[...])
    for (int r = 1; r < 32; ++r) {
        if (decl_gpr[r]) {
            impl << "    [[maybe_unused]] std::uint64_t r" << r << " = 0;\n";
        }
    }
    if (prov.uses_hilo) {
        impl << "    [[maybe_unused]] std::uint64_t hi = 0, lo = 0, hi1 = 0, lo1 = 0;\n";
    }
    if (prov.uses_fpu || std::any_of(decl_fpr.begin(), decl_fpr.end(), [](bool v){ return v; })) {
        for (int fr = 0; fr < 32; ++fr) {
            if (decl_fpr[fr] || fr == 0) impl << "    [[maybe_unused]] std::uint32_t f" << fr << " = 0;\n";
        }
        impl << "    [[maybe_unused]] std::uint32_t fcr31 = 0;\n";
        if (prov.uses_facc) impl << "    [[maybe_unused]] std::uint32_t facc = 0;\n";
        impl << "    [[maybe_unused]] bool fp_cond = false;\n";
    }
    if (prov.frame_size > 0) {
        if (prov.uses_byte_frame) {
            impl << "    [[maybe_unused]] alignas(16) std::array<std::uint8_t, " << prov.frame_size << "> frame{};\n";
        }
        impl << "    r29 = " << prov.frame_size << "ull;\n";
    }
    for (const std::uint32_t off : prov.stack_u32_slots) {
        impl << "    [[maybe_unused]] std::uint32_t stk_w_" << off << " = 0;\n";
    }
    for (const std::uint32_t off : prov.stack_u64_slots) {
        impl << "    [[maybe_unused]] std::uint64_t stk_d_" << off << " = 0;\n";
    }

    // Bind incoming typed parameters
    for (const auto& p : meta.params) {
        const unsigned r = p.reg_index;
        switch (p.kind) {
        case ParamKind::gpr_u32:
            impl << "    r" << r << " = sext32(arg_r" << r << ");\n";
            break;
        case ParamKind::gpr_u64:
            impl << "    r" << r << " = arg_r" << r << ";\n";
            break;
        case ParamKind::fpr_f32:
            impl << "    f" << r << " = std::bit_cast<std::uint32_t>(arg_f" << r << ");\n";
            break;
        case ParamKind::mem_mut:
        case ParamKind::mem_const:
            impl << "    r" << r << " = arg_m" << r << ".empty() ? 0ull : std::uint64_t("
                 << span_tag_of(p.reg_index) << ");\n";
            break;
        case ParamKind::struct_mut:
        case ParamKind::struct_const:
            impl << "    r" << r << (p.nullable ? std::format(" = arg_s{} ? 1ull : 0ull;\n", r) : " = 1ull;\n");
            break;
        }
    }

    auto find_param_spec = [&](std::uint8_t reg) -> const ParamSpec* {
        for (const auto& p : meta.params) {
            if (p.reg_index == reg && p.kind != ParamKind::fpr_f32) return &p;
        }
        return nullptr;
    };
    auto find_struct_field = [&](const ParamSpec& ps, std::uint32_t off) -> StructFieldType {
        for (const auto& sf : ps.struct_fields) {
            if (sf.offset == off) return sf.type;
        }
        return StructFieldType::u32;
    };

    const CalleeSpec* find_callee = nullptr;
    auto get_callee = [&](std::uint32_t target) -> const CalleeSpec* {
        if (spec.shared_callees) {
            auto it = spec.shared_callees->find(target);
            if (it != spec.shared_callees->end()) return &it->second;
        }
        for (const auto& c : spec.callees) {
            if (c.source_entry == target) return &c;
        }
        return nullptr;
    };
    (void)find_callee;

    auto emit_ret = [&]() {
        auto emit_val = [&]() {
            switch (meta.ret) {
            case ReturnKind::none_void: impl << (meta.needs_session ? "    return true;\n" : "    return;\n"); break;
            case ReturnKind::gpr_u32: impl << "    return static_cast<std::uint32_t>(r2);\n"; break;
            case ReturnKind::gpr_u64: impl << "    return r2;\n"; break;
            case ReturnKind::fpr_f32: impl << "    return std::bit_cast<float>(f0);\n"; break;
            case ReturnKind::mem_mut:
            case ReturnKind::mem_const:
                impl << "    return (r2 == 0ull) ? " << (meta.ret == ReturnKind::mem_mut ? "MemSpan{}" : "ConstMemSpan{}")
                     << " : arg_m" << unsigned(meta.ret_mem_param_reg)
                     << ".slice(static_cast<std::uint32_t>(r2) - " << span_tag_of(meta.ret_mem_param_reg) << ");\n";
                break;
            }
        };
        emit_val();
    };

    auto fail_ret = [&]() -> std::string {
        return meta.ret == ReturnKind::none_void ? "false" : "{}";
    };

    auto emit_simple = [&](const Insn& i, const char* indent) {
        if (prov.switch_load_pcs.count(i.pc)) return;
        const std::uint32_t rs = i.rs(), rt = i.rt(), rd = i.rd(), sa = i.sa();
        auto wr32 = [&](std::uint32_t dst, const std::string& expr) {
            if (dst) impl << indent << "r" << dst << " = sext32(" << expr << ");\n";
        };
        auto wr64 = [&](std::uint32_t dst, const std::string& expr) {
            if (dst) impl << indent << "r" << dst << " = (" << expr << ");\n";
        };

        if (is_mem_op(i.op)) {
            const Prov p = prov.mem_insn_prov.at(i.pc);
            const std::int32_t simm = i.simm();
            const std::string addr_u32 = std::format("static_cast<std::uint32_t>(static_cast<std::uint32_t>({}) + static_cast<std::uint32_t>({}))",
                                                     u32_expr(rs), simm);
            if (p == Prov::param_ptr && prov.param_mem_access.count(i.pc)) {
                const auto& pacc = prov.param_mem_access.at(i.pc);
                if (const auto* ps = find_param_spec(pacc.param_reg);
                    ps && (ps->kind == ParamKind::struct_mut || ps->kind == ParamKind::struct_const)) {
                    const StructFieldType ft = find_struct_field(*ps, pacc.offset);
                    const std::string field_acc = ps->nullable
                        ? std::format("arg_s{}->f_{:04x}", unsigned(pacc.param_reg), pacc.offset)
                        : std::format("arg_s{}.f_{:04x}", unsigned(pacc.param_reg), pacc.offset);
                    const std::string rval = ps->nullable
                        ? std::format("(arg_s{} ? {} : {}{{}})", unsigned(pacc.param_reg), field_acc, struct_field_cpp_type(ft))
                        : field_acc;
                    if (is_mem_load(i.op)) {
                        switch (i.op) {
                        case Lb:  wr64(rt, std::format("static_cast<std::uint64_t>(static_cast<std::int64_t>(static_cast<std::int8_t>({})))", rval)); break;
                        case Lbu: wr64(rt, std::format("static_cast<std::uint64_t>({})", rval)); break;
                        case Lh:  wr64(rt, std::format("static_cast<std::uint64_t>(static_cast<std::int64_t>(static_cast<std::int16_t>({})))", rval)); break;
                        case Lhu: wr64(rt, std::format("static_cast<std::uint64_t>({})", rval)); break;
                        case Lw:  wr32(rt, rval); break;
                        case Lwu: wr64(rt, std::format("static_cast<std::uint64_t>({})", rval)); break;
                        case Ld:  wr64(rt, rval); break;
                        case Lwc1:
                            impl << indent << "f" << i.ft() << " = "
                                 << (ft == StructFieldType::f32 ? std::format("std::bit_cast<std::uint32_t>({})", rval) : rval) << ";\n";
                            break;
                        default: break;
                        }
                    } else {
                        std::string lhs_prefix = ps->nullable ? std::format("if (arg_s{}) ", unsigned(pacc.param_reg)) : "";
                        switch (i.op) {
                        case Sb: impl << indent << lhs_prefix << field_acc << " = static_cast<std::uint8_t>(" << u32_expr(rt) << ");\n"; break;
                        case Sh: impl << indent << lhs_prefix << field_acc << " = static_cast<std::uint16_t>(" << u32_expr(rt) << ");\n"; break;
                        case Sw: impl << indent << lhs_prefix << field_acc << " = " << u32_expr(rt) << ";\n"; break;
                        case Sd: impl << indent << lhs_prefix << field_acc << " = " << reg_var(rt) << ";\n"; break;
                        case Swc1:
                            impl << indent << lhs_prefix << field_acc << " = "
                                 << (ft == StructFieldType::f32 ? std::format("std::bit_cast<float>(f{})", i.ft()) : std::format("f{}", i.ft())) << ";\n";
                            break;
                        default: break;
                        }
                    }
                    return;
                }
            }
            if (p == Prov::gp_reg) {
                const auto* fld = prov.gp_insn_field.at(i.pc);
                if (is_mem_load(i.op)) {
                    impl << indent << "{ const auto gp_val = session." << fld->read_method << "(failure);\n"
                         << indent << "  if (!gp_val) return " << fail_ret() << ";\n";
                    if (rt) impl << indent << "  r" << rt << " = sext32(static_cast<std::uint32_t>(*gp_val));\n";
                    impl << indent << "}\n";
                } else {
                    impl << indent << "if (!session." << fld->write_method << "(static_cast<std::int32_t>(static_cast<std::uint32_t>("
                         << u32_expr(rt) << ")), failure)) return " << fail_ret() << ";\n";
                }
                return;
            }
            if (p == Prov::stack_ptr && !prov.uses_byte_frame) {
                const auto& sinfo = prov.stack_insn_info.at(i.pc);
                if (sinfo.is_u64) {
                    const std::string slot = std::format("stk_d_{}", sinfo.offset);
                    switch (i.op) {
                    case Ld: wr64(rt, slot); break;
                    case Lq: if (rt) impl << indent << "r" << rt << " = " << slot << ";\n"; break;
                    case Sd: case Sq: impl << indent << slot << " = " << reg_var(rt) << ";\n"; break;
                    default: break;
                    }
                } else if (sinfo.is_u32) {
                    const std::string slot = std::format("stk_w_{}", sinfo.offset);
                    switch (i.op) {
                    case Lw: wr32(rt, slot); break;
                    case Lwu: wr64(rt, std::format("static_cast<std::uint64_t>({})", slot)); break;
                    case Lwc1: impl << indent << "f" << i.ft() << " = " << slot << ";\n"; break;
                    case Sw: impl << indent << slot << " = " << u32_expr(rt) << ";\n"; break;
                    case Swc1: impl << indent << slot << " = f" << i.ft() << ";\n"; break;
                    default: break;
                    }
                } else {
                    const std::uint32_t w_off = sinfo.offset & ~3u;
                    const std::uint32_t sh = (sinfo.offset & 3u) * 8u;
                    const std::string slot = std::format("stk_w_{}", w_off);
                    const std::string shifted = sh ? std::format("({} >> {}u)", slot, sh) : slot;
                    switch (i.op) {
                    case Lb: wr64(rt, std::format("static_cast<std::uint64_t>(static_cast<std::int64_t>(static_cast<std::int8_t>(({}) & 0xFFu)))", shifted)); break;
                    case Lbu: wr64(rt, std::format("static_cast<std::uint64_t>(({}) & 0xFFu)", shifted)); break;
                    case Lh: wr64(rt, std::format("static_cast<std::uint64_t>(static_cast<std::int64_t>(static_cast<std::int16_t>(({}) & 0xFFFFu)))", shifted)); break;
                    case Lhu: wr64(rt, std::format("static_cast<std::uint64_t>(({}) & 0xFFFFu)", shifted)); break;
                    case Sb: {
                        const std::uint32_t clr = ~(0xFFu << sh);
                        const std::string ins = sh ? std::format("(({} & 0xFFu) << {}u)", u32_expr(rt), sh) : std::format("({} & 0xFFu)", u32_expr(rt));
                        impl << indent << slot << " = (" << slot << " & " << std::format("0x{:08X}u", clr) << ") | " << ins << ";\n";
                        break;
                    }
                    case Sh: {
                        const std::uint32_t clr = ~(0xFFFFu << sh);
                        const std::string ins = sh ? std::format("(({} & 0xFFFFu) << {}u)", u32_expr(rt), sh) : std::format("({} & 0xFFFFu)", u32_expr(rt));
                        impl << indent << slot << " = (" << slot << " & " << std::format("0x{:08X}u", clr) << ") | " << ins << ";\n";
                        break;
                    }
                    default: break;
                    }
                }
                return;
            }
            if (p == Prov::rodata_ptr) {
                const std::int32_t ri = prov.mem_insn_ro_region.at(i.pc);
                const auto& regions = get_const_regions(spec);
                const std::string ro_arr = spec.shared_const_regions
                    ? std::format("kSharedRodata_{}", ri)
                    : std::format("rodata_{}", ri);
                const std::string ptr_base = ro_arr + ".data()";
                const std::string ptr_size = std::format("static_cast<std::uint32_t>({}.size())", ro_arr);
                const std::string off_expr = std::format("({} - 0x{:08X}u)", addr_u32, regions[ri].start_va);
                switch (i.op) {
                case Lb:  wr64(rt, std::format("static_cast<std::uint64_t>(static_cast<std::int64_t>(rodata_ld<std::int8_t>({}, {}, {})))", ptr_base, ptr_size, off_expr)); break;
                case Lbu: wr64(rt, std::format("static_cast<std::uint64_t>(rodata_ld<std::uint8_t>({}, {}, {}))", ptr_base, ptr_size, off_expr)); break;
                case Lh:  wr64(rt, std::format("static_cast<std::uint64_t>(static_cast<std::int64_t>(rodata_ld<std::int16_t>({}, {}, {})))", ptr_base, ptr_size, off_expr)); break;
                case Lhu: wr64(rt, std::format("static_cast<std::uint64_t>(rodata_ld<std::uint16_t>({}, {}, {}))", ptr_base, ptr_size, off_expr)); break;
                case Lw:  wr32(rt, std::format("rodata_ld<std::uint32_t>({}, {}, {})", ptr_base, ptr_size, off_expr)); break;
                case Lwu: wr64(rt, std::format("static_cast<std::uint64_t>(rodata_ld<std::uint32_t>({}, {}, {}))", ptr_base, ptr_size, off_expr)); break;
                case Ld:  wr64(rt, std::format("rodata_ld<std::uint64_t>({}, {}, {})", ptr_base, ptr_size, off_expr)); break;
                case Lwl: wr64(rt, std::format("rodata_lwl({}, {}, {}, {})", ptr_base, ptr_size, off_expr, u32_expr(rt))); break;
                case Lwr: wr64(rt, std::format("rodata_lwr({}, {}, {}, {})", ptr_base, ptr_size, off_expr, reg_var(rt))); break;
                case Ldl: wr64(rt, std::format("rodata_ldl({}, {}, {}, {})", ptr_base, ptr_size, off_expr, reg_var(rt))); break;
                case Ldr: wr64(rt, std::format("rodata_ldr({}, {}, {}, {})", ptr_base, ptr_size, off_expr, reg_var(rt))); break;
                case Lq:
                    if (rt) impl << indent << "r" << rt << " = rodata_ld<std::uint64_t>(" << ptr_base << ", " << ptr_size << ", (" << off_expr << ") & ~15u);\n";
                    break;
                case Lwc1:
                    impl << indent << "f" << i.ft() << " = rodata_ld<std::uint32_t>(" << ptr_base << ", " << ptr_size << ", " << off_expr << ");\n";
                    break;
                default: break;
                }
                return;
            }
            std::string ptr_base, ptr_size, off_expr;
            if (p == Prov::stack_ptr) {
                ptr_base = "frame.data()";
                ptr_size = std::format("{}u", prov.frame_size);
                off_expr = addr_u32;
            } else if (p == Prov::param_ptr) {
                const std::uint8_t preg = prov.mem_insn_param_reg.at(i.pc);
                ptr_base = std::format("arg_m{}.data", unsigned(preg));
                ptr_size = std::format("arg_m{}.size", unsigned(preg));
                off_expr = std::format("({} - {})", addr_u32, span_tag_of(preg));
            }

            switch (i.op) {
            case Lb:  wr64(rt, std::format("static_cast<std::uint64_t>(static_cast<std::int64_t>(buf_ld<std::int8_t>({}, {}, {})))", ptr_base, ptr_size, off_expr)); break;
            case Lbu: wr64(rt, std::format("static_cast<std::uint64_t>(buf_ld<std::uint8_t>({}, {}, {}))", ptr_base, ptr_size, off_expr)); break;
            case Lh:  wr64(rt, std::format("static_cast<std::uint64_t>(static_cast<std::int64_t>(buf_ld<std::int16_t>({}, {}, {})))", ptr_base, ptr_size, off_expr)); break;
            case Lhu: wr64(rt, std::format("static_cast<std::uint64_t>(buf_ld<std::uint16_t>({}, {}, {}))", ptr_base, ptr_size, off_expr)); break;
            case Lw:  wr32(rt, std::format("buf_ld<std::uint32_t>({}, {}, {})", ptr_base, ptr_size, off_expr)); break;
            case Lwu: wr64(rt, std::format("static_cast<std::uint64_t>(buf_ld<std::uint32_t>({}, {}, {}))", ptr_base, ptr_size, off_expr)); break;
            case Ld:  wr64(rt, std::format("buf_ld<std::uint64_t>({}, {}, {})", ptr_base, ptr_size, off_expr)); break;
            case Lwl: wr64(rt, std::format("buf_lwl({}, {}, {}, {})", ptr_base, ptr_size, off_expr, u32_expr(rt))); break;
            case Lwr: wr64(rt, std::format("buf_lwr({}, {}, {}, {})", ptr_base, ptr_size, off_expr, reg_var(rt))); break;
            case Ldl: wr64(rt, std::format("buf_ldl({}, {}, {}, {})", ptr_base, ptr_size, off_expr, reg_var(rt))); break;
            case Ldr: wr64(rt, std::format("buf_ldr({}, {}, {}, {})", ptr_base, ptr_size, off_expr, reg_var(rt))); break;
            case Lq:
                if (rt) impl << indent << "r" << rt << " = buf_ld<std::uint64_t>(" << ptr_base << ", " << ptr_size << ", (" << off_expr << ") & ~15u);\n";
                break;
            case Lwc1:
                impl << indent << "f" << i.ft() << " = buf_ld<std::uint32_t>(" << ptr_base << ", " << ptr_size << ", " << off_expr << ");\n";
                break;
            case Sb: impl << indent << "buf_st<std::uint8_t>(" << ptr_base << ", " << ptr_size << ", " << off_expr << ", static_cast<std::uint8_t>(" << u32_expr(rt) << "));\n"; break;
            case Sh: impl << indent << "buf_st<std::uint16_t>(" << ptr_base << ", " << ptr_size << ", " << off_expr << ", static_cast<std::uint16_t>(" << u32_expr(rt) << "));\n"; break;
            case Sw: impl << indent << "buf_st<std::uint32_t>(" << ptr_base << ", " << ptr_size << ", " << off_expr << ", " << u32_expr(rt) << ");\n"; break;
            case Sd: impl << indent << "buf_st<std::uint64_t>(" << ptr_base << ", " << ptr_size << ", " << off_expr << ", " << reg_var(rt) << ");\n"; break;
            case Swl: impl << indent << "buf_swl(" << ptr_base << ", " << ptr_size << ", " << off_expr << ", " << u32_expr(rt) << ");\n"; break;
            case Swr: impl << indent << "buf_swr(" << ptr_base << ", " << ptr_size << ", " << off_expr << ", " << u32_expr(rt) << ");\n"; break;
            case Sdl: impl << indent << "buf_sdl(" << ptr_base << ", " << ptr_size << ", " << off_expr << ", " << reg_var(rt) << ");\n"; break;
            case Sdr: impl << indent << "buf_sdr(" << ptr_base << ", " << ptr_size << ", " << off_expr << ", " << reg_var(rt) << ");\n"; break;
            case Sq: impl << indent << "buf_st<std::uint64_t>(" << ptr_base << ", " << ptr_size << ", (" << off_expr << ") & ~15u, " << reg_var(rt) << ");\n"; break;
            case Swc1: impl << indent << "buf_st<std::uint32_t>(" << ptr_base << ", " << ptr_size << ", " << off_expr << ", f" << i.ft() << ");\n"; break;
            default: break;
            }
            return;
        }

        switch (i.op) {
        case Sll: if (i.word) wr32(rd, std::format("{} << {}u", u32_expr(rt), sa)); break;
        case Srl: wr32(rd, std::format("{} >> {}u", u32_expr(rt), sa)); break;
        case Sra: wr32(rd, std::format("static_cast<std::uint32_t>({} >> {}u)", s32_expr(rt), sa)); break;
        case Sllv: wr32(rd, std::format("{} << ({} & 31u)", u32_expr(rt), u32_expr(rs))); break;
        case Srlv: wr32(rd, std::format("{} >> ({} & 31u)", u32_expr(rt), u32_expr(rs))); break;
        case Srav: wr32(rd, std::format("static_cast<std::uint32_t>({} >> ({} & 31u))", s32_expr(rt), u32_expr(rs))); break;
        case Dsll: wr64(rd, std::format("{} << {}u", reg_var(rt), sa)); break;
        case Dsrl: wr64(rd, std::format("{} >> {}u", reg_var(rt), sa)); break;
        case Dsra: wr64(rd, std::format("static_cast<std::uint64_t>({} >> {}u)", s64_expr(rt), sa)); break;
        case Dsll32: wr64(rd, std::format("{} << {}u", reg_var(rt), sa + 32)); break;
        case Dsrl32: wr64(rd, std::format("{} >> {}u", reg_var(rt), sa + 32)); break;
        case Dsra32: wr64(rd, std::format("static_cast<std::uint64_t>({} >> {}u)", s64_expr(rt), sa + 32)); break;
        case Dsllv: wr64(rd, std::format("{} << ({} & 63u)", reg_var(rt), u32_expr(rs))); break;
        case Dsrlv: wr64(rd, std::format("{} >> ({} & 63u)", reg_var(rt), u32_expr(rs))); break;
        case Dsrav: wr64(rd, std::format("static_cast<std::uint64_t>({} >> ({} & 63u))", s64_expr(rt), u32_expr(rs))); break;
        case Movz: if (rd) impl << indent << "if (" << reg_var(rt) << " == 0ull) r" << rd << " = " << reg_var(rs) << ";\n"; break;
        case Movn: if (rd) impl << indent << "if (" << reg_var(rt) << " != 0ull) r" << rd << " = " << reg_var(rs) << ";\n"; break;
        case Mfhi: wr64(rd, "hi"); break;
        case Mflo: wr64(rd, "lo"); break;
        case Mthi: impl << indent << "hi = " << reg_var(rs) << ";\n"; break;
        case Mtlo: impl << indent << "lo = " << reg_var(rs) << ";\n"; break;
        case Mfhi1: wr64(rd, "hi1"); break;
        case Mflo1: wr64(rd, "lo1"); break;
        case Mthi1: impl << indent << "hi1 = " << reg_var(rs) << ";\n"; break;
        case Mtlo1: impl << indent << "lo1 = " << reg_var(rs) << ";\n"; break;
        case Plzcw: wr32(rd, std::format("plzcw32({})", u32_expr(rs))); break;
        case Mult: case Mult1: {
            const char* p = (i.op == Mult1) ? "1" : "";
            impl << indent << "{ const std::int64_t prod = static_cast<std::int64_t>(" << s32_expr(rs) << ") * " << s32_expr(rt) << ";\n"
                 << indent << "  lo" << p << " = sext32(static_cast<std::uint32_t>(static_cast<std::uint64_t>(prod)));\n"
                 << indent << "  hi" << p << " = sext32(static_cast<std::uint32_t>(static_cast<std::uint64_t>(prod) >> 32));\n";
            if (rd) impl << indent << "  r" << rd << " = lo" << p << ";\n";
            impl << indent << "}\n";
            break;
        }
        case Multu: case Multu1: {
            const char* p = (i.op == Multu1) ? "1" : "";
            impl << indent << "{ const std::uint64_t prod = static_cast<std::uint64_t>(" << u32_expr(rs) << ") * " << u32_expr(rt) << ";\n"
                 << indent << "  lo" << p << " = sext32(static_cast<std::uint32_t>(prod));\n"
                 << indent << "  hi" << p << " = sext32(static_cast<std::uint32_t>(prod >> 32));\n";
            if (rd) impl << indent << "  r" << rd << " = lo" << p << ";\n";
            impl << indent << "}\n";
            break;
        }
        case Madd: case Madd1: {
            const char* p = (i.op == Madd1) ? "1" : "";
            impl << indent << "{ const std::int64_t acc = (static_cast<std::int64_t>(static_cast<std::int32_t>(static_cast<std::uint32_t>(hi" << p << "))) << 32) | static_cast<std::uint32_t>(lo" << p << ");\n"
                 << indent << "  const std::int64_t prod = acc + static_cast<std::int64_t>(" << s32_expr(rs) << ") * " << s32_expr(rt) << ";\n"
                 << indent << "  lo" << p << " = sext32(static_cast<std::uint32_t>(static_cast<std::uint64_t>(prod)));\n"
                 << indent << "  hi" << p << " = sext32(static_cast<std::uint32_t>(static_cast<std::uint64_t>(prod) >> 32));\n";
            if (rd) impl << indent << "  r" << rd << " = lo" << p << ";\n";
            impl << indent << "}\n";
            break;
        }
        case Maddu: case Maddu1: {
            const char* p = (i.op == Maddu1) ? "1" : "";
            impl << indent << "{ const std::uint64_t acc = (static_cast<std::uint64_t>(static_cast<std::uint32_t>(hi" << p << ")) << 32) | static_cast<std::uint32_t>(lo" << p << ");\n"
                 << indent << "  const std::uint64_t prod = acc + static_cast<std::uint64_t>(" << u32_expr(rs) << ") * " << u32_expr(rt) << ";\n"
                 << indent << "  lo" << p << " = sext32(static_cast<std::uint32_t>(prod));\n"
                 << indent << "  hi" << p << " = sext32(static_cast<std::uint32_t>(prod >> 32));\n";
            if (rd) impl << indent << "  r" << rd << " = lo" << p << ";\n";
            impl << indent << "}\n";
            break;
        }
        case Div: case Div1: {
            const char* p = (i.op == Div1) ? "1" : "";
            impl << indent << "{ const std::int32_t a = " << s32_expr(rs) << ", b = " << s32_expr(rt) << ";\n"
                 << indent << "  if (b == 0) { lo" << p << " = sext32(a < 0 ? 1u : 0xFFFFFFFFu); hi" << p << " = sext32(static_cast<std::uint32_t>(a)); }\n"
                 << indent << "  else if (a == std::numeric_limits<std::int32_t>::min() && b == -1) { lo" << p << " = sext32(static_cast<std::uint32_t>(a)); hi" << p << " = 0; }\n"
                 << indent << "  else { lo" << p << " = sext32(static_cast<std::uint32_t>(a / b)); hi" << p << " = sext32(static_cast<std::uint32_t>(a % b)); }\n"
                 << indent << "}\n";
            break;
        }
        case Divu: case Divu1: {
            const char* p = (i.op == Divu1) ? "1" : "";
            impl << indent << "{ const std::uint32_t a = " << u32_expr(rs) << ", b = " << u32_expr(rt) << ";\n"
                 << indent << "  if (b == 0) { lo" << p << " = sext32(0xFFFFFFFFu); hi" << p << " = sext32(a); }\n"
                 << indent << "  else { lo" << p << " = sext32(a / b); hi" << p << " = sext32(a % b); }\n"
                 << indent << "}\n";
            break;
        }
        case Add: case Addu: wr32(rd, std::format("{} + {}", u32_expr(rs), u32_expr(rt))); break;
        case Sub: case Subu: wr32(rd, std::format("{} - {}", u32_expr(rs), u32_expr(rt))); break;
        case Addi: case Addiu:
            wr32(rt, std::format("{} + static_cast<std::uint32_t>({})", u32_expr(rs), i.simm()));
            break;
        case Dadd: case Daddu: wr64(rd, std::format("{} + {}", reg_var(rs), reg_var(rt))); break;
        case Dsub: case Dsubu: wr64(rd, std::format("{} - {}", reg_var(rs), reg_var(rt))); break;
        case Daddi: case Daddiu:
            wr64(rt, std::format("{} + static_cast<std::uint64_t>({}ll)", reg_var(rs), static_cast<long long>(i.simm())));
            break;
        case And: wr64(rd, std::format("{} & {}", reg_var(rs), reg_var(rt))); break;
        case Or:  wr64(rd, std::format("{} | {}", reg_var(rs), reg_var(rt))); break;
        case Xor: wr64(rd, std::format("{} ^ {}", reg_var(rs), reg_var(rt))); break;
        case Nor: wr64(rd, std::format("~({} | {})", reg_var(rs), reg_var(rt))); break;
        case Andi: wr64(rt, std::format("{} & {}ull", reg_var(rs), i.uimm())); break;
        case Ori:  wr64(rt, std::format("{} | {}ull", reg_var(rs), i.uimm())); break;
        case Xori: wr64(rt, std::format("{} ^ {}ull", reg_var(rs), i.uimm())); break;
        case Lui:  wr64(rt, std::format("sext32(0x{:08X}u)", i.uimm() << 16)); break;
        case Slt:  wr64(rd, std::format("({} < {}) ? 1ull : 0ull", s64_expr(rs), s64_expr(rt))); break;
        case Sltu: wr64(rd, std::format("({} < {}) ? 1ull : 0ull", reg_var(rs), reg_var(rt))); break;
        case Slti: wr64(rt, std::format("({} < {}ll) ? 1ull : 0ull", s64_expr(rs), static_cast<long long>(i.simm()))); break;
        case Sltiu: wr64(rt, std::format("({} < static_cast<std::uint64_t>({}ll)) ? 1ull : 0ull", reg_var(rs), static_cast<long long>(i.simm()))); break;
        case Mfc1: wr32(rt, std::format("f{}", i.fs())); break;
        case Mtc1: impl << indent << "f" << i.fs() << " = " << u32_expr(rt) << ";\n"; break;
        case Cfc1: wr32(rt, i.fs() == 31 ? "((fcr31 & ~0x800000u) | (fp_cond ? 0x800000u : 0u))" : "0u"); break;
        case Ctc1: if (i.fs() == 31) impl << indent << "{ const std::uint32_t cv = " << u32_expr(rt) << "; fcr31 = cv; fp_cond = (cv & 0x800000u) != 0; }\n"; break;
        case AddS:  impl << indent << "f" << i.fd() << " = ps2::fp::ee::add(fcr31, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case SubS:  impl << indent << "f" << i.fd() << " = ps2::fp::ee::sub(fcr31, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case MulS:  impl << indent << "f" << i.fd() << " = ps2::fp::ee::mul(fcr31, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case DivS:  impl << indent << "f" << i.fd() << " = ps2::fp::ee::div(fcr31, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case SqrtS: impl << indent << "f" << i.fd() << " = ps2::fp::ee::sqrt(fcr31, f" << i.ft() << ");\n"; break;
        case AbsS:  impl << indent << "f" << i.fd() << " = f" << i.fs() << " & ps2::fp::kAbs;\n"; break;
        case MovS:  impl << indent << "f" << i.fd() << " = f" << i.fs() << ";\n"; break;
        case NegS:  impl << indent << "f" << i.fd() << " = f" << i.fs() << " ^ ps2::fp::kSign;\n"; break;
        case RsqrtS: impl << indent << "f" << i.fd() << " = ps2::fp::ee::rsqrt(fcr31, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case AddaS: impl << indent << "facc = ps2::fp::ee::add(fcr31, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case SubaS: impl << indent << "facc = ps2::fp::ee::sub(fcr31, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case MulaS: impl << indent << "facc = ps2::fp::ee::mul(fcr31, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case MaddS: impl << indent << "f" << i.fd() << " = ps2::fp::ee::madd(fcr31, facc, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case MsubS: impl << indent << "f" << i.fd() << " = ps2::fp::ee::msub(fcr31, facc, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case MaddaS: impl << indent << "facc = ps2::fp::ee::madd(fcr31, facc, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case MsubaS: impl << indent << "facc = ps2::fp::ee::msub(fcr31, facc, f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case CvtWS: impl << indent << "f" << i.fd() << " = ps2::fp::cvt_w_s(f" << i.fs() << ");\n"; break;
        case CvtSW: impl << indent << "f" << i.fd() << " = ps2::fp::cvt_s_w(f" << i.fs() << ");\n"; break;
        case MaxS:  impl << indent << "f" << i.fd() << " = ps2::fp::max(f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case MinS:  impl << indent << "f" << i.fd() << " = ps2::fp::min(f" << i.fs() << ", f" << i.ft() << ");\n"; break;
        case CF:    impl << indent << "fp_cond = false;\n"; break;
        case CEq:   impl << indent << "fp_cond = (ps2::fp::key(f" << i.fs() << ") == ps2::fp::key(f" << i.ft() << "));\n"; break;
        case CLt:   impl << indent << "fp_cond = (ps2::fp::key(f" << i.fs() << ") < ps2::fp::key(f" << i.ft() << "));\n"; break;
        case CLe:   impl << indent << "fp_cond = (ps2::fp::key(f" << i.fs() << ") <= ps2::fp::key(f" << i.ft() << "));\n"; break;
        case Sync: case Pref: case Cache: break;
        default: break;
        }
    };

    auto branch_cond = [&](const Insn& i) -> std::string {
        const std::uint32_t rs = i.rs(), rt = i.rt();
        switch (i.op) {
        case Beq: case Beql:   return std::format("({} == {})", reg_var(rs), reg_var(rt));
        case Bne: case Bnel:   return std::format("({} != {})", reg_var(rs), reg_var(rt));
        case Blez: case Blezl: return std::format("({} <= 0ll)", s64_expr(rs));
        case Bgtz: case Bgtzl: return std::format("({} > 0ll)", s64_expr(rs));
        case Bltz: case Bltzl: return std::format("({} < 0ll)", s64_expr(rs));
        case Bgez: case Bgezl: return std::format("({} >= 0ll)", s64_expr(rs));
        case Bc1f: case Bc1fl: return "(!fp_cond)";
        case Bc1t: case Bc1tl: return "(fp_cond)";
        default: return "false";
        }
    };

    auto emit_call = [&](std::uint32_t call_pc, std::uint32_t target, bool tail_ret) {
        const auto* callee = get_callee(target);
        std::ostringstream args;
        bool first = true;
        auto sep = [&]() { if (!first) args << ", "; first = false; };
        if (callee->needs_session) {
            sep();
            args << "session, failure";
        }
        struct StructCopyBack {
            std::string carg_name;
            std::uint8_t caller_reg{};
            std::int32_t base_off{};
            const ParamSpec* callee_p{};
        };
        std::vector<StructCopyBack> copy_backs;
        std::ostringstream pre_call;
        for (const auto& p : callee->params) {
            sep();
            switch (p.kind) {
            case ParamKind::gpr_u32: args << u32_expr(p.reg_index); break;
            case ParamKind::gpr_u64: args << reg_var(p.reg_index); break;
            case ParamKind::fpr_f32: args << "std::bit_cast<float>(f" << unsigned(p.reg_index) << ")"; break;
            case ParamKind::struct_mut:
            case ParamKind::struct_const: {
                const std::uint8_t src_reg = prov.call_arg_prov.at((call_pc << 5) | p.reg_index).second;
                const std::int32_t base_off = prov.param_call_offset.at((call_pc << 5) | p.reg_index);
                const ParamSpec* caller_p = find_param_spec(src_reg);
                const std::string cname = std::format("carg_{}", unsigned(p.reg_index));
                pre_call << "      " << struct_type_name(callee->native_name, p.reg_index) << ' ' << cname << "{};\n";
                for (const auto& cf : p.struct_fields) {
                    const std::uint32_t coff = static_cast<std::uint32_t>(base_off) + cf.offset;
                    const StructFieldType cft = find_struct_field(*caller_p, coff);
                    const std::string src_f = caller_p->nullable
                        ? std::format("(arg_s{} ? arg_s{}->f_{:04x} : {}{{}})", unsigned(src_reg), unsigned(src_reg), coff, struct_field_cpp_type(cft))
                        : std::format("arg_s{}.f_{:04x}", unsigned(src_reg), coff);
                    if (cft == cf.type) {
                        pre_call << "      " << cname << "." << std::format("f_{:04x}", cf.offset) << " = " << src_f << ";\n";
                    } else {
                        pre_call << "      " << cname << "." << std::format("f_{:04x}", cf.offset)
                                 << " = std::bit_cast<" << struct_field_cpp_type(cf.type) << ">(" << src_f << ");\n";
                    }
                }
                args << cname;
                if (p.kind == ParamKind::struct_mut) {
                    copy_backs.push_back(StructCopyBack{cname, src_reg, base_off, &p});
                }
                break;
            }
            case ParamKind::mem_mut:
            case ParamKind::mem_const: {
                const auto [cprov, src_reg] = prov.call_arg_prov.at((call_pc << 5) | p.reg_index);
                if (cprov == Prov::param_ptr) {
                    args << "arg_m" << unsigned(src_reg) << ".slice(" << u32_expr(p.reg_index)
                         << " - " << span_tag_of(src_reg) << ")";
                } else {
                    // stack_ptr
                    args << "MemSpan{frame.data() + " << u32_expr(p.reg_index) << ", ("
                         << u32_expr(p.reg_index) << " <= " << prov.frame_size << "u ? "
                         << prov.frame_size << "u - " << u32_expr(p.reg_index) << " : 0u)}";
                }
                break;
            }
            }
        }
        auto emit_copy_backs = [&](const char* ind) {
            for (const auto& cb : copy_backs) {
                const ParamSpec* caller_p = find_param_spec(cb.caller_reg);
                if (caller_p->nullable) impl << ind << "if (arg_s" << unsigned(cb.caller_reg) << ") {\n";
                for (const auto& cf : cb.callee_p->struct_fields) {
                    const std::uint32_t coff = static_cast<std::uint32_t>(cb.base_off) + cf.offset;
                    const StructFieldType cft = find_struct_field(*caller_p, coff);
                    const std::string dst_f = caller_p->nullable
                        ? std::format("arg_s{}->f_{:04x}", unsigned(cb.caller_reg), coff)
                        : std::format("arg_s{}.f_{:04x}", unsigned(cb.caller_reg), coff);
                    const std::string rhs = std::format("{}.f_{:04x}", cb.carg_name, cf.offset);
                    if (cft == cf.type) {
                        impl << ind << "  " << dst_f << " = " << rhs << ";\n";
                    } else {
                        impl << ind << "  " << dst_f << " = std::bit_cast<" << struct_field_cpp_type(cft) << ">(" << rhs << ");\n";
                    }
                }
                if (caller_p->nullable) impl << ind << "}\n";
            }
        };
        const bool need_scope = !pre_call.str().empty();
        if (need_scope) impl << "    {\n" << pre_call.str();
        const char* ind = need_scope ? "      " : "    ";
        if (callee->needs_session) {
            if (callee->ret == ReturnKind::none_void) {
                impl << ind << "if (!" << callee->native_name << "(" << args.str() << ")) return " << fail_ret() << ";\n";
                emit_copy_backs(ind);
            } else {
                impl << ind << "{ const auto cres = " << callee->native_name << "(" << args.str() << ");\n"
                     << ind << "  if (!cres) return " << fail_ret() << ";\n";
                emit_copy_backs(ind);
                if (callee->ret == ReturnKind::gpr_u32) impl << ind << "  r2 = sext32(*cres);\n";
                else if (callee->ret == ReturnKind::gpr_u64) impl << ind << "  r2 = *cres;\n";
                else if (callee->ret == ReturnKind::fpr_f32) impl << ind << "  f0 = std::bit_cast<std::uint32_t>(*cres);\n";
                else if (callee->ret == ReturnKind::mem_mut || callee->ret == ReturnKind::mem_const) {
                    const auto [cprov, src_reg] = prov.call_arg_prov.at((call_pc << 5) | 2u);
                    (void)cprov;
                    impl << ind << "  r2 = cres->empty() ? 0ull : (std::uint64_t(" << span_tag_of(src_reg)
                         << ") + static_cast<std::uint32_t>(cres->data - arg_m" << unsigned(src_reg) << ".data));\n";
                }
                impl << ind << "}\n";
            }
        } else {
            if (callee->ret == ReturnKind::none_void) {
                impl << ind << callee->native_name << "(" << args.str() << ");\n";
                emit_copy_backs(ind);
            } else if (callee->ret == ReturnKind::gpr_u32) {
                impl << ind << "r2 = sext32(" << callee->native_name << "(" << args.str() << "));\n";
                emit_copy_backs(ind);
            } else if (callee->ret == ReturnKind::gpr_u64) {
                impl << ind << "r2 = " << callee->native_name << "(" << args.str() << ");\n";
                emit_copy_backs(ind);
            } else if (callee->ret == ReturnKind::fpr_f32) {
                impl << ind << "f0 = std::bit_cast<std::uint32_t>(" << callee->native_name << "(" << args.str() << "));\n";
                emit_copy_backs(ind);
            } else if (callee->ret == ReturnKind::mem_mut || callee->ret == ReturnKind::mem_const) {
                const auto [cprov, src_reg] = prov.call_arg_prov.at((call_pc << 5) | 2u);
                (void)cprov;
                impl << ind << "{ const auto cres = " << callee->native_name << "(" << args.str() << ");\n"
                     << ind << "  r2 = cres.empty() ? 0ull : (std::uint64_t(" << span_tag_of(src_reg)
                     << ") + static_cast<std::uint32_t>(cres.data - arg_m" << unsigned(src_reg) << ".data));\n"
                     << ind << "}\n";
                emit_copy_backs(ind);
            }
        }
        if (need_scope) impl << "    }\n";
        if (tail_ret) emit_ret();
    };

    for (std::size_t bi = 0; bi < cfg.blocks.size(); ++bi) {
        const auto& bb = cfg.blocks[bi];
        if (label_targets.count(bb.start_pc)) {
            impl << std::format("L_{:08X}:\n", bb.start_pc);
        }
        for (const auto& i : bb.body) emit_simple(i, "    ");

        if (!bb.term) {
            if (bb.has_fall) impl << std::format("    goto L_{:08X};\n", bb.fall_pc);
            continue;
        }
        const Insn& t = *bb.term;
        const Flow tf = flow(t.op);
        if (tf == Flow::JumpRegister) {
            if (bb.is_switch) {
                impl << "    { const std::uint32_t sw_idx = static_cast<std::uint32_t>(r"
                     << unsigned(bb.switch_reg) << ");\n";
                if (bb.delay) emit_simple(*bb.delay, "      ");
                impl << "      switch (sw_idx) {\n";
                for (std::size_t ci = 0; ci < bb.switch_targets.size(); ++ci) {
                    impl << std::format("      case {}u: goto L_{:08X};\n", ci, bb.switch_targets[ci]);
                }
                impl << "      default: break;\n      }\n    }\n";
            } else {
                if (bb.delay) emit_simple(*bb.delay, "    ");
                emit_ret();
            }
        } else if (tf == Flow::Jump) {
            if (bb.delay) emit_simple(*bb.delay, "    ");
            if (bb.calls && bb.returns) emit_call(t.pc, bb.taken_pc, true);
            else impl << std::format("    goto L_{:08X};\n", bb.taken_pc);
        } else if (tf == Flow::Call) {
            if (bb.delay) emit_simple(*bb.delay, "    ");
            emit_call(t.pc, bb.taken_pc, false);
            impl << std::format("    goto L_{:08X};\n", bb.fall_pc);
        } else if (tf == Flow::BranchLikely) {
            impl << "    if " << branch_cond(t) << " {\n";
            if (bb.delay) emit_simple(*bb.delay, "        ");
            impl << std::format("        goto L_{:08X};\n    }} else {{\n        goto L_{:08X};\n    }}\n",
                                bb.taken_pc, bb.fall_pc);
        } else { // Flow::Branch
            impl << "    {\n        const bool take = " << branch_cond(t) << ";\n";
            if (bb.delay) emit_simple(*bb.delay, "        ");
            impl << std::format("        if (take) goto L_{:08X};\n        goto L_{:08X};\n    }}\n",
                                bb.taken_pc, bb.fall_pc);
        }
    }
    impl << "}\n\n";
}

struct PreparedFn {
    const FunctionSpec* spec{};
    Cfg cfg;
    ProvenanceResult prov;
    AnalyzedFunction meta;
};

std::optional<PreparedFn> prepare_function(const ElfImage& elf,
                                           std::span<const std::uint8_t> elf_bytes,
                                           const FunctionSpec& spec,
                                           FailureV2& failure) {
    if (spec.native_name.empty() || spec.source_entry == 0) {
        set_fail(failure, ErrorKind::malformed_contract, spec.source_entry, spec.source_entry,
                 "empty native name or zero entry");
        return {};
    }
    auto cfg = build_cfg(elf, elf_bytes, spec, failure);
    if (!cfg) return {};
    auto prov = analyze_cfg(*cfg, spec, failure);
    if (!prov) return {};

    AnalyzedFunction meta;
    meta.native_name = spec.native_name;
    meta.source_entry = spec.source_entry;
    meta.needs_session = prov->needs_session;
    meta.uses_fpu = prov->uses_fpu;
    meta.uses_mem_span = prov->uses_mem_span;
    meta.uses_byte_frame = prov->uses_byte_frame;
    meta.uses_rodata = prov->uses_rodata;
    meta.stack_frame_size = prov->frame_size;
    meta.block_count = cfg->blocks.size();
    meta.insn_count = cfg->insn_count;
    meta.referenced_callees = prov->callee_entries;
    meta.referenced_gp_offsets = prov->gp_offsets_list;

    if (spec.infer_signature) {
        meta.params = infer_params(*prov);
        meta.ret = infer_return(*prov);
        meta.ret_mem_param_reg = prov->ret_mem_param_reg;
    } else {
        meta.params = spec.params;
        meta.ret = spec.ret;
        meta.ret_mem_param_reg = spec.ret_mem_param_reg ? spec.ret_mem_param_reg : prov->ret_mem_param_reg;
        // Validate inferred needs do not exceed explicit signature
        const auto inferred_ret = infer_return(*prov);
        if (meta.ret == ReturnKind::none_void && inferred_ret != ReturnKind::none_void) {
            // Ok only if caller explicitly declares void
        }
        std::set<std::uint8_t> provided_gprs;
        for (const auto& p : meta.params) {
            if (p.kind != ParamKind::fpr_f32) provided_gprs.insert(p.reg_index);
        }
        for (const std::uint8_t needed : prov->read_gpr_params) {
            if (!provided_gprs.count(needed)) {
                set_fail(failure, ErrorKind::signature_mismatch, spec.source_entry, spec.source_entry,
                         std::format("missing required parameter register r{}", unsigned(needed)));
                return {};
            }
        }
    }
    if (spec.strict_stage_b) {
        if (meta.ret == ReturnKind::mem_mut || meta.ret == ReturnKind::mem_const) {
            set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, spec.source_entry,
                     "strict_stage_b disallows MemSpan return type");
            return {};
        }
        for (const auto& p : meta.params) {
            if (p.kind == ParamKind::mem_mut || p.kind == ParamKind::mem_const) {
                set_fail(failure, ErrorKind::unbound_memory_provenance, spec.source_entry, spec.source_entry,
                         "strict_stage_b disallows MemSpan parameter");
                return {};
            }
        }
    }
    return PreparedFn{&spec, std::move(*cfg), std::move(*prov), std::move(meta)};
}

} // namespace

std::optional<AnalyzedFunction> analyze_function_v2(
    std::span<const std::uint8_t> original_elf,
    const FunctionSpec& spec,
    FailureV2& failure) noexcept {
    failure = {};
    try {
        const auto elf = ElfImage::parse(original_elf);
        if (!elf) {
            set_fail(failure, ErrorKind::source_identity, spec.source_entry, 0, "invalid ELF32LE header");
            return {};
        }
        auto prep = prepare_function(*elf, original_elf, spec, failure);
        if (!prep) return {};
        return std::move(prep->meta);
    } catch (const std::bad_alloc&) {
        set_fail(failure, ErrorKind::allocation, spec.source_entry, 0, "allocation failure");
    } catch (...) {
        set_fail(failure, ErrorKind::native_exception, spec.source_entry, 0, "exception during v2 analysis");
    }
    return {};
}

std::optional<SourcesV2> emit_native_typed_v2(
    std::span<const std::uint8_t> original_elf,
    const ManifestV2& manifest,
    FailureV2& failure) noexcept {
    failure = {};
    try {
        if (manifest.functions.empty()) {
            set_fail(failure, ErrorKind::malformed_contract, 0, 0, "empty v2 function manifest");
            return {};
        }
        const auto elf = ElfImage::parse(original_elf);
        if (!elf) {
            set_fail(failure, ErrorKind::source_identity, 0, 0, "invalid ELF32LE image");
            return {};
        }
        if (sha256_hex(original_elf) != manifest.source_sha256) {
            set_fail(failure, ErrorKind::source_identity, 0, 0, "original ELF SHA-256 mismatch");
            return {};
        }

        std::unordered_set<std::string> seen_names;
        std::unordered_set<std::uint32_t> seen_entries;
        std::vector<PreparedFn> prepared;
        prepared.reserve(manifest.functions.size());

        bool any_fpu = false, any_mem = false, any_byte_frame = false, any_session = false, any_rodata = false;
        for (const auto& fn : manifest.functions) {
            if (!seen_names.insert(fn.native_name).second || !seen_entries.insert(fn.source_entry).second) {
                set_fail(failure, ErrorKind::malformed_contract, fn.source_entry, fn.source_entry,
                         "duplicate native_name or source_entry");
                return {};
            }
            FunctionSpec fn_copy = fn;
            if (manifest.strict_stage_b) fn_copy.strict_stage_b = true;
            if (!manifest.shared_const_regions.empty() && !fn_copy.shared_const_regions) {
                fn_copy.shared_const_regions = &manifest.shared_const_regions;
            }
            auto p = prepare_function(*elf, original_elf, fn_copy, failure);
            if (!p) return {};
            any_fpu = any_fpu || p->meta.uses_fpu;
            any_mem = any_mem || p->meta.uses_mem_span;
            any_byte_frame = any_byte_frame || p->meta.uses_byte_frame;
            any_session = any_session || p->meta.needs_session;
            any_rodata = any_rodata || p->meta.uses_rodata;
            prepared.push_back(std::move(*p));
            prepared.back().spec = &fn; // wait: keep manifest lifetime cleanly or fix below
        }

        std::ostringstream hdr, impl;
        emit_preamble(hdr, any_fpu, any_mem, any_session);
        impl << "#include \"native_typed_retail_v2.hpp\"\n";
        if (any_byte_frame || any_rodata) impl << "#include <array>\n";
        if (any_mem || any_byte_frame) impl << "#include <cstring>\n";
        impl << "#include <limits>\n\n"
             << "namespace mka::retail::generated_v2 {\n\n";
        static const std::vector<ConstDataRegion> kNoRegions;
        emit_impl_helpers(impl, any_mem || any_byte_frame, any_rodata,
                          any_rodata ? manifest.shared_const_regions : kNoRegions, *elf, original_elf);

        SourcesV2 out;
        out.analyzed.reserve(prepared.size());
        for (std::size_t i = 0; i < prepared.size(); ++i) {
            FunctionSpec fn_eff = manifest.functions[i];
            if (!manifest.shared_const_regions.empty() && !fn_eff.shared_const_regions) {
                fn_eff.shared_const_regions = &manifest.shared_const_regions;
            }
            const auto& p = prepared[i];
            emit_struct_defs(p.meta, hdr);
            hdr << return_type_cpp(p.meta.ret, p.meta.needs_session) << ' ' << p.meta.native_name
                << '(' << param_list_cpp(p.meta) << ");\n";
            emit_function_body(fn_eff, p.meta, p.cfg, p.prov, *elf, original_elf, impl);
            out.analyzed.push_back(p.meta);
        }

        hdr << "\n} // namespace mka::retail::generated_v2\n";
        impl << "} // namespace mka::retail::generated_v2\n";
        out.header = hdr.str();
        out.implementation = impl.str();
        return out;
    } catch (const std::bad_alloc&) {
        set_fail(failure, ErrorKind::allocation, 0, 0, "allocation failure");
    } catch (...) {
        set_fail(failure, ErrorKind::native_exception, 0, 0, "exception during v2 emission");
    }
    return {};
}

} // namespace recomp::typed_v2
