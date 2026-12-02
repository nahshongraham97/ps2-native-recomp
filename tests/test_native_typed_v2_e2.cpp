#include "native_typed_retail_v2.hpp"
#include "r5900.hpp"
#include "ps2/fpu.hpp"

#include <array>
#include <algorithm>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <limits>
#include <optional>
#include <span>
#include <string_view>
#include <unordered_map>
#include <vector>

namespace {

using enum recomp::Op;

struct E2Result {
    int ret_kind{};
    std::uint64_t ret_u64{};
    std::uint32_t ret_f32{};
};

#ifdef E2_NO_MEMSPAN
struct E2SpanArg { std::uint8_t* data{}; std::uint32_t size{}; };
#else
using E2SpanArg = mka::retail::generated_v2::MemSpan;
#endif
using InvokeFn = E2Result(*)(std::uint64_t*, float*, E2SpanArg*);

struct E2Entry {
    std::uint32_t entry;
    const char* name;
    std::uint32_t frame_size;
    std::uint32_t mem_mask;
    int ret_kind;
    InvokeFn invoke;
    std::array<std::uint32_t, 8> span_bytes{};
    std::uint32_t gpr_u64_mask{}; // Emitted from actual ParamKind facts, never guessed by seeds.
};

#include "e2_dispatch.inc"

std::vector<std::uint8_t> read_file(const char* p) {
    std::ifstream in(p, std::ios::binary | std::ios::ate);
    if (!in) return {};
    const auto sz = in.tellg();
    in.seekg(0, std::ios::beg);
    std::vector<std::uint8_t> d(static_cast<std::size_t>(sz));
    if (sz > 0) in.read(reinterpret_cast<char*>(d.data()), sz);
    return d;
}

std::uint32_t le32(std::span<const std::uint8_t> b, std::size_t off) {
    return std::uint32_t(b[off]) | (std::uint32_t(b[off + 1]) << 8) |
           (std::uint32_t(b[off + 2]) << 16) | (std::uint32_t(b[off + 3]) << 24);
}

struct ElfSeg {
    std::uint32_t vaddr, filesz, fileoff;
};

std::vector<ElfSeg> parse_elf(std::span<const std::uint8_t> b) {
    std::vector<ElfSeg> segs;
    const std::uint32_t phoff = le32(b, 28);
    const std::uint32_t phent = le32(b, 40) >> 16;
    const std::uint32_t phnum = le32(b, 44) & 0xFFFFu;
    for (std::uint32_t i = 0; i < phnum; ++i) {
        const std::size_t p = static_cast<std::size_t>(phoff + i * phent);
        if (le32(b, p) != 1) continue;
        segs.push_back(ElfSeg{le32(b, p + 8), le32(b, p + 16), le32(b, p + 4)});
    }
    return segs;
}

std::uint32_t elf_word(std::span<const std::uint8_t> b, const std::vector<ElfSeg>& segs, std::uint32_t va) {
    for (const auto& s : segs) {
        if (va >= s.vaddr && std::uint64_t(va) - s.vaddr + 4 <= s.filesz) {
            return le32(b, s.fileoff + (va - s.vaddr));
        }
    }
    return 0;
}

constexpr std::uint32_t kStackBase = 0x7FFF0000u;
constexpr std::uint32_t kStackSize = 0x00010000u;
constexpr std::uint32_t kRetSentinel = 0xDEAD0000u;
constexpr std::uint32_t kSpanBufSize = 512u;

struct RefVm {
    std::span<const std::uint8_t> elf;
    std::vector<ElfSeg> segs;
    std::array<std::uint64_t, 32> r{};
    std::uint64_t hi{}, lo{}, hi1{}, lo1{};
    std::array<std::uint32_t, 32> f{};
    std::uint32_t fcr31{}, facc{};
    bool fp_cond{false};
    std::vector<std::uint8_t> stack;
    std::array<std::vector<std::uint8_t>, 8> spans;
    bool timed_out{false};
    bool bad_op{false};

    std::uint64_t sext32(std::uint32_t v) {
        return static_cast<std::uint64_t>(static_cast<std::int64_t>(static_cast<std::int32_t>(v)));
    }

    const std::uint8_t* ro_ptr_at(std::uint32_t va, std::uint32_t width) const {
        if (va >= 0x00530000u && std::uint64_t(va) + width <= 0x00598110u) {
            for (const auto& s : segs) {
                if (va >= s.vaddr && std::uint64_t(va) - s.vaddr + width <= s.filesz) {
                    return elf.data() + s.fileoff + (va - s.vaddr);
                }
            }
        }
        return nullptr;
    }

    std::uint8_t* ptr_at(std::uint32_t va, std::uint32_t width) {
        if (va >= kStackBase && std::uint64_t(va) - kStackBase + width <= stack.size()) {
            return stack.data() + (va - kStackBase);
        }
        for (int k = 0; k < 8; ++k) {
            const std::uint32_t tag = 0x10000000u * (k + 1u);
            if (va >= tag && std::uint64_t(va) - tag + width <= spans[k].size()) {
                return spans[k].data() + (va - tag);
            }
        }
        return nullptr;
    }

    template <typename T>
    T ld(std::uint32_t va) {
        const std::uint8_t* p = ptr_at(va, sizeof(T));
        if (!p) p = ro_ptr_at(va, sizeof(T));
        if (!p) return T{};
        T v{};
        std::memcpy(&v, p, sizeof(T));
        return v;
    }

    static std::uint64_t mask_below(std::uint32_t bits) {
        return bits >= 64u ? ~0ull : ((1ull << bits) - 1ull);
    }

    template <typename T>
    void st(std::uint32_t va, T v) {
        auto* p = ptr_at(va, sizeof(T));
        if (!p) return;
        std::memcpy(p, &v, sizeof(T));
    }

    void wr32(std::uint32_t reg, std::uint32_t v) { if (reg) r[reg] = sext32(v); }
    void wr64(std::uint32_t reg, std::uint64_t v) { if (reg) r[reg] = v; }
    std::uint32_t u32(std::uint32_t reg) const { return static_cast<std::uint32_t>(r[reg]); }
    std::int32_t s32(std::uint32_t reg) const { return static_cast<std::int32_t>(u32(reg)); }
    std::int64_t s64(std::uint32_t reg) const { return static_cast<std::int64_t>(r[reg]); }

    void exec_simple(const recomp::Insn& i) {
        const std::uint32_t rs = i.rs(), rt = i.rt(), rd = i.rd(), sa = i.sa();
        const std::uint32_t ea = u32(rs) + static_cast<std::uint32_t>(i.simm());
        switch (i.op) {
        case Sll: if (i.word) wr32(rd, u32(rt) << sa); break;
        case Srl: wr32(rd, u32(rt) >> sa); break;
        case Sra: wr32(rd, static_cast<std::uint32_t>(s32(rt) >> sa)); break;
        case Sllv: wr32(rd, u32(rt) << (u32(rs) & 31u)); break;
        case Srlv: wr32(rd, u32(rt) >> (u32(rs) & 31u)); break;
        case Srav: wr32(rd, static_cast<std::uint32_t>(s32(rt) >> (u32(rs) & 31u))); break;
        case Dsll: wr64(rd, r[rt] << sa); break;
        case Dsrl: wr64(rd, r[rt] >> sa); break;
        case Dsra: wr64(rd, static_cast<std::uint64_t>(s64(rt) >> sa)); break;
        case Dsll32: wr64(rd, r[rt] << (sa + 32)); break;
        case Dsrl32: wr64(rd, r[rt] >> (sa + 32)); break;
        case Dsra32: wr64(rd, static_cast<std::uint64_t>(s64(rt) >> (sa + 32))); break;
        case Dsllv: wr64(rd, r[rt] << (u32(rs) & 63u)); break;
        case Dsrlv: wr64(rd, r[rt] >> (u32(rs) & 63u)); break;
        case Dsrav: wr64(rd, static_cast<std::uint64_t>(s64(rt) >> (u32(rs) & 63u))); break;
        case Movz: if (rd && r[rt] == 0) r[rd] = r[rs]; break;
        case Movn: if (rd && r[rt] != 0) r[rd] = r[rs]; break;
        case Mfhi: wr64(rd, hi); break;
        case Mflo: wr64(rd, lo); break;
        case Mthi: hi = r[rs]; break;
        case Mtlo: lo = r[rs]; break;
        case Mfhi1: wr64(rd, hi1); break;
        case Mflo1: wr64(rd, lo1); break;
        case Mthi1: hi1 = r[rs]; break;
        case Mtlo1: lo1 = r[rs]; break;
        case Plzcw: {
            // Original runtime mmi.hpp writes both low 32-bit lane counts.
            const auto count = [](std::uint32_t x) {
                return std::uint32_t(std::countl_zero(std::bit_cast<std::int32_t>(x) < 0 ? ~x : x)) - 1u;
            };
            const auto low = count(std::uint32_t(r[rs]));
            const auto high = count(std::uint32_t(r[rs] >> 32));
            wr64(rd, std::uint64_t(low) | (std::uint64_t(high) << 32));
            break;
        }
        case Mult: case Mult1: {
            std::uint64_t& dlo = (i.op == Mult1) ? lo1 : lo;
            std::uint64_t& dhi = (i.op == Mult1) ? hi1 : hi;
            const std::int64_t p = static_cast<std::int64_t>(s32(rs)) * s32(rt);
            dlo = sext32(static_cast<std::uint32_t>(static_cast<std::uint64_t>(p)));
            dhi = sext32(static_cast<std::uint32_t>(static_cast<std::uint64_t>(p) >> 32));
            if (rd) r[rd] = dlo;
            break;
        }
        case Multu: case Multu1: {
            std::uint64_t& dlo = (i.op == Multu1) ? lo1 : lo;
            std::uint64_t& dhi = (i.op == Multu1) ? hi1 : hi;
            const std::uint64_t p = static_cast<std::uint64_t>(u32(rs)) * u32(rt);
            dlo = sext32(static_cast<std::uint32_t>(p));
            dhi = sext32(static_cast<std::uint32_t>(p >> 32));
            if (rd) r[rd] = dlo;
            break;
        }
        case Madd: case Madd1: {
            std::uint64_t& dlo = (i.op == Madd1) ? lo1 : lo;
            std::uint64_t& dhi = (i.op == Madd1) ? hi1 : hi;
            const std::int64_t acc = (static_cast<std::int64_t>(static_cast<std::int32_t>(static_cast<std::uint32_t>(dhi))) << 32) | static_cast<std::uint32_t>(dlo);
            const std::int64_t p = acc + static_cast<std::int64_t>(s32(rs)) * s32(rt);
            dlo = sext32(static_cast<std::uint32_t>(static_cast<std::uint64_t>(p)));
            dhi = sext32(static_cast<std::uint32_t>(static_cast<std::uint64_t>(p) >> 32));
            if (rd) r[rd] = dlo;
            break;
        }
        case Maddu: case Maddu1: {
            std::uint64_t& dlo = (i.op == Maddu1) ? lo1 : lo;
            std::uint64_t& dhi = (i.op == Maddu1) ? hi1 : hi;
            const std::uint64_t acc = (static_cast<std::uint64_t>(static_cast<std::uint32_t>(dhi)) << 32) | static_cast<std::uint32_t>(dlo);
            const std::uint64_t p = acc + static_cast<std::uint64_t>(u32(rs)) * u32(rt);
            dlo = sext32(static_cast<std::uint32_t>(p));
            dhi = sext32(static_cast<std::uint32_t>(p >> 32));
            if (rd) r[rd] = dlo;
            break;
        }
        case Div: case Div1: {
            std::uint64_t& dlo = (i.op == Div1) ? lo1 : lo;
            std::uint64_t& dhi = (i.op == Div1) ? hi1 : hi;
            const std::int32_t a = s32(rs), b = s32(rt);
            if (b == 0) { dlo = sext32(a < 0 ? 1u : 0xFFFFFFFFu); dhi = sext32(static_cast<std::uint32_t>(a)); }
            else if (a == std::numeric_limits<std::int32_t>::min() && b == -1) { dlo = sext32(static_cast<std::uint32_t>(a)); dhi = 0; }
            else { dlo = sext32(static_cast<std::uint32_t>(a / b)); dhi = sext32(static_cast<std::uint32_t>(a % b)); }
            break;
        }
        case Divu: case Divu1: {
            std::uint64_t& dlo = (i.op == Divu1) ? lo1 : lo;
            std::uint64_t& dhi = (i.op == Divu1) ? hi1 : hi;
            const std::uint32_t a = u32(rs), b = u32(rt);
            if (b == 0) { dlo = sext32(0xFFFFFFFFu); dhi = sext32(a); }
            else { dlo = sext32(a / b); dhi = sext32(a % b); }
            break;
        }
        case Add: case Addu: wr32(rd, u32(rs) + u32(rt)); break;
        case Sub: case Subu: wr32(rd, u32(rs) - u32(rt)); break;
        case Addi: case Addiu: wr32(rt, u32(rs) + static_cast<std::uint32_t>(i.simm())); break;
        case Dadd: case Daddu: wr64(rd, r[rs] + r[rt]); break;
        case Dsub: case Dsubu: wr64(rd, r[rs] - r[rt]); break;
        case Daddi: case Daddiu: wr64(rt, r[rs] + static_cast<std::uint64_t>(static_cast<std::int64_t>(i.simm()))); break;
        case And: wr64(rd, r[rs] & r[rt]); break;
        case Or: wr64(rd, r[rs] | r[rt]); break;
        case Xor: wr64(rd, r[rs] ^ r[rt]); break;
        case Nor: wr64(rd, ~(r[rs] | r[rt])); break;
        case Andi: wr64(rt, r[rs] & i.uimm()); break;
        case Ori: wr64(rt, r[rs] | i.uimm()); break;
        case Xori: wr64(rt, r[rs] ^ i.uimm()); break;
        case Lui: wr64(rt, sext32(i.uimm() << 16)); break;
        case Slt: wr64(rd, s64(rs) < s64(rt) ? 1ull : 0ull); break;
        case Sltu: wr64(rd, r[rs] < r[rt] ? 1ull : 0ull); break;
        case Slti: wr64(rt, s64(rs) < static_cast<std::int64_t>(i.simm()) ? 1ull : 0ull); break;
        case Sltiu: wr64(rt, r[rs] < static_cast<std::uint64_t>(static_cast<std::int64_t>(i.simm())) ? 1ull : 0ull); break;
        case Lb: wr64(rt, static_cast<std::uint64_t>(static_cast<std::int64_t>(ld<std::int8_t>(ea)))); break;
        case Lbu: wr64(rt, ld<std::uint8_t>(ea)); break;
        case Lh: wr64(rt, static_cast<std::uint64_t>(static_cast<std::int64_t>(ld<std::int16_t>(ea)))); break;
        case Lhu: wr64(rt, ld<std::uint16_t>(ea)); break;
        case Lw: wr32(rt, ld<std::uint32_t>(ea)); break;
        case Lwu: wr64(rt, ld<std::uint32_t>(ea)); break;
        case Ld: wr64(rt, ld<std::uint64_t>(ea)); break;
        case Lwl: {
            const std::uint32_t sh = (3u - (ea & 3u)) * 8u;
            const std::uint32_t mem = ld<std::uint32_t>(ea & ~3u);
            wr32(rt, (mem << sh) | (u32(rt) & static_cast<std::uint32_t>(mask_below(sh))));
            break;
        }
        case Lwr: {
            const std::uint32_t sh = (ea & 3u) * 8u;
            const std::uint32_t mem = ld<std::uint32_t>(ea & ~3u);
            const std::uint32_t v = (mem >> sh) | (u32(rt) & ~static_cast<std::uint32_t>(mask_below(32u - sh)));
            if (sh == 0u) wr32(rt, v);
            else if (rt) r[rt] = (r[rt] & ~0xFFFFFFFFull) | v;
            break;
        }
        case Ldl: {
            const std::uint32_t sh = (7u - (ea & 7u)) * 8u;
            const std::uint64_t mem = ld<std::uint64_t>(ea & ~7u);
            wr64(rt, (mem << sh) | (r[rt] & mask_below(sh)));
            break;
        }
        case Ldr: {
            const std::uint32_t sh = (ea & 7u) * 8u;
            const std::uint64_t mem = ld<std::uint64_t>(ea & ~7u);
            wr64(rt, (mem >> sh) | (r[rt] & ~mask_below(64u - sh)));
            break;
        }
        case Lq: wr64(rt, ld<std::uint64_t>(ea & ~15u)); break;
        case Sb: st<std::uint8_t>(ea, static_cast<std::uint8_t>(u32(rt))); break;
        case Sh: st<std::uint16_t>(ea, static_cast<std::uint16_t>(u32(rt))); break;
        case Sw: st<std::uint32_t>(ea, u32(rt)); break;
        case Sd: st<std::uint64_t>(ea, r[rt]); break;
        case Swl: {
            const std::uint32_t sh = (3u - (ea & 3u)) * 8u;
            const std::uint32_t mem = ld<std::uint32_t>(ea & ~3u);
            st<std::uint32_t>(ea & ~3u, (u32(rt) >> sh) | (mem & ~static_cast<std::uint32_t>(mask_below(32u - sh))));
            break;
        }
        case Swr: {
            const std::uint32_t sh = (ea & 3u) * 8u;
            const std::uint32_t mem = ld<std::uint32_t>(ea & ~3u);
            st<std::uint32_t>(ea & ~3u, (u32(rt) << sh) | (mem & static_cast<std::uint32_t>(mask_below(sh))));
            break;
        }
        case Sdl: {
            const std::uint32_t sh = (7u - (ea & 7u)) * 8u;
            const std::uint64_t mem = ld<std::uint64_t>(ea & ~7u);
            st<std::uint64_t>(ea & ~7u, (r[rt] >> sh) | (mem & ~mask_below(64u - sh)));
            break;
        }
        case Sdr: {
            const std::uint32_t sh = (ea & 7u) * 8u;
            const std::uint64_t mem = ld<std::uint64_t>(ea & ~7u);
            st<std::uint64_t>(ea & ~7u, (r[rt] << sh) | (mem & mask_below(sh)));
            break;
        }
        case Sq: st<std::uint64_t>(ea & ~15u, r[rt]); break;
        case Lwc1: f[i.ft()] = ld<std::uint32_t>(ea); break;
        case Swc1: st<std::uint32_t>(ea, f[i.ft()]); break;
        case Mfc1: wr32(rt, f[i.fs()]); break;
        case Mtc1: f[i.fs()] = u32(rt); break;
        case Cfc1: wr32(rt, i.fs() == 31 ? ((fcr31 & ~0x800000u) | (fp_cond ? 0x800000u : 0u)) : 0u); break;
        case Ctc1: if (i.fs() == 31) { fcr31 = u32(rt); fp_cond = (fcr31 & 0x800000u) != 0; } break;
        case AddS: f[i.fd()] = ps2::fp::ee::add(fcr31, f[i.fs()], f[i.ft()]); break;
        case SubS: f[i.fd()] = ps2::fp::ee::sub(fcr31, f[i.fs()], f[i.ft()]); break;
        case MulS: f[i.fd()] = ps2::fp::ee::mul(fcr31, f[i.fs()], f[i.ft()]); break;
        case DivS: f[i.fd()] = ps2::fp::ee::div(fcr31, f[i.fs()], f[i.ft()]); break;
        case SqrtS: f[i.fd()] = ps2::fp::ee::sqrt(fcr31, f[i.ft()]); break;
        case AbsS: f[i.fd()] = f[i.fs()] & ps2::fp::kAbs; break;
        case MovS: f[i.fd()] = f[i.fs()]; break;
        case NegS: f[i.fd()] = f[i.fs()] ^ ps2::fp::kSign; break;
        case RsqrtS: f[i.fd()] = ps2::fp::ee::rsqrt(fcr31, f[i.fs()], f[i.ft()]); break;
        case AddaS: facc = ps2::fp::ee::add(fcr31, f[i.fs()], f[i.ft()]); break;
        case SubaS: facc = ps2::fp::ee::sub(fcr31, f[i.fs()], f[i.ft()]); break;
        case MulaS: facc = ps2::fp::ee::mul(fcr31, f[i.fs()], f[i.ft()]); break;
        case MaddS: f[i.fd()] = ps2::fp::ee::madd(fcr31, facc, f[i.fs()], f[i.ft()]); break;
        case MsubS: f[i.fd()] = ps2::fp::ee::msub(fcr31, facc, f[i.fs()], f[i.ft()]); break;
        case MaddaS: facc = ps2::fp::ee::madd(fcr31, facc, f[i.fs()], f[i.ft()]); break;
        case MsubaS: facc = ps2::fp::ee::msub(fcr31, facc, f[i.fs()], f[i.ft()]); break;
        case CvtWS: f[i.fd()] = ps2::fp::cvt_w_s(f[i.fs()]); break;
        case CvtSW: f[i.fd()] = ps2::fp::cvt_s_w(f[i.fs()]); break;
        case MaxS: f[i.fd()] = ps2::fp::max(f[i.fs()], f[i.ft()]); break;
        case MinS: f[i.fd()] = ps2::fp::min(f[i.fs()], f[i.ft()]); break;
        case CF: fp_cond = false; break;
        case CEq: fp_cond = ps2::fp::key(f[i.fs()]) == ps2::fp::key(f[i.ft()]); break;
        case CLt: fp_cond = ps2::fp::key(f[i.fs()]) < ps2::fp::key(f[i.ft()]); break;
        case CLe: fp_cond = ps2::fp::key(f[i.fs()]) <= ps2::fp::key(f[i.ft()]); break;
        case Sync: case Pref: case Cache: break;
        default: bad_op = true; break;
        }
    }

    bool cond_of(const recomp::Insn& i) const {
        switch (i.op) {
        case Beq: case Beql: return r[i.rs()] == r[i.rt()];
        case Bne: case Bnel: return r[i.rs()] != r[i.rt()];
        case Blez: case Blezl: return s64(i.rs()) <= 0;
        case Bgtz: case Bgtzl: return s64(i.rs()) > 0;
        case Bltz: case Bltzl: return s64(i.rs()) < 0;
        case Bgez: case Bgezl: return s64(i.rs()) >= 0;
        case Bc1f: case Bc1fl: return !fp_cond;
        case Bc1t: case Bc1tl: return fp_cond;
        default: return false;
        }
    }

    void run(std::uint32_t entry) {
        std::uint32_t pc = entry;
        r[29] = kStackBase + 0x4000u;
        r[31] = kRetSentinel;
        for (int step = 0; step < 50000; ++step) {
            if (pc == kRetSentinel) return;
            const auto i = recomp::decode(elf_word(elf, segs, pc), pc);
            const auto fl = recomp::flow(i.op);
            if (fl == recomp::Flow::None) {
                exec_simple(i);
                pc += 4;
                continue;
            }
            const auto ds = recomp::decode(elf_word(elf, segs, pc + 4), pc + 4);
            if (fl == recomp::Flow::JumpRegister) {
                const std::uint32_t t = u32(i.rs());
                exec_simple(ds);
                pc = t;
            } else if (fl == recomp::Flow::Jump) {
                exec_simple(ds);
                pc = i.branch_target_of();
            } else if (fl == recomp::Flow::Call) {
                r[31] = sext32(pc + 8);
                exec_simple(ds);
                pc = i.branch_target_of();
            } else if (fl == recomp::Flow::BranchLikely) {
                if (cond_of(i)) {
                    exec_simple(ds);
                    pc = i.branch_target_of();
                } else {
                    pc += 8;
                }
            } else {
                const bool take = cond_of(i);
                exec_simple(ds);
                pc = take ? i.branch_target_of() : (pc + 8);
            }
            if (bad_op) return;
        }
        timed_out = true;
    }
};

} // namespace

// Both ordinary comparisons and planted failures use this same oracle gate.
bool matches_reference(const E2Entry& entry,const RefVm& vm,const E2Result& result,
                       const std::array<std::vector<std::uint8_t>,8>& buffers) {
    if(entry.ret_kind==1) {
        const auto word = std::uint32_t(result.ret_u64);
        const auto canonical = std::uint64_t(std::int64_t(std::bit_cast<std::int32_t>(word)));
        if (result.ret_u64 != word || vm.r[2] != canonical) return false;
    }
    if(entry.ret_kind==2 && result.ret_u64!=vm.r[2])return false;
    if(entry.ret_kind==3 && result.ret_f32!=vm.f[0])return false;
    if(entry.ret_kind==4 || entry.ret_kind==5) {
        const auto address=static_cast<std::uint32_t>(vm.r[2]);bool in_bounds=false;
        for(unsigned k=0;k<8;++k) {
            const auto tag=0x10000000u*(k+1u);
            if((entry.mem_mask&(1u<<k)) && address>=tag && address-tag<vm.spans[k].size())in_bounds=true;
        }
        if(result.ret_u64!=(in_bounds?std::uint64_t(address):0ull))return false;
    }
    for(unsigned k=0;k<8;++k)if((entry.mem_mask&(1u<<k)) && buffers[k]!=vm.spans[k])return false;
    return true;
}

int main(int argc, char** argv) {
    if (argc < 2) {
        std::fprintf(stderr, "usage: e2_differential ELF\n");
        return 1;
    }
    const auto elf = read_file(argv[1]);
    const auto segs = parse_elf(elf);
    const std::size_t n = sizeof(kE2Entries) / sizeof(kE2Entries[0]);

    const std::array<std::uint32_t, 5> small_seeds = {0u, 1u, 2u, 7u, 16u};
    const std::array<std::uint32_t, 6> scalar_seeds = {
        0u, 1u, 0xFFFFFFFFu, 0x7FFFFFFFu, 0x80000000u, 0x12345678u
    };

    const bool wide_heldout = argc > 2 && std::string_view(argv[2]) == "--heldout64";
    const std::array<std::uint64_t, 12> wide_baseline = {
        0ull, 1ull, 0x00000000ffffffffull, 0x0000000100000000ull,
        0x0000000100000001ull, 0x7fffffffffffffffull, 0x8000000000000000ull,
        0xffffffffffffffffull, 0xffffffff00000000ull, 0x123456789abcdef0ull,
        0x000000007fffffffull, 0x0000000080000000ull
    };
    const std::array<std::uint64_t, 8> wide_heldout_seeds = {
        0x0000000200000000ull, 0x0000000200000001ull, 0x55555555aaaaaaaaull,
        0xaaaaaaaa55555555ull, 0x7fffffff00000001ull, 0x80000000ffffffffull,
        0xffffffff00000001ull, 0xdeadbeef01234567ull
    };
    const auto wide_seeds = wide_heldout ? std::span<const std::uint64_t>(wide_heldout_seeds)
                                       : std::span<const std::uint64_t>(wide_baseline);
    std::size_t wide_cases_executed = 0;
    std::size_t tested = 0, skipped_timeout = 0, passed = 0, mismatches = 0;
    bool defect_ret_caught=false,defect_buf_caught=false;


    for (std::size_t ei = 0; ei < n; ++ei) {
        const auto& e = kE2Entries[ei];
        const bool has_mem = (e.mem_mask != 0);
        const auto& seeds = has_mem ? std::span<const std::uint32_t>(small_seeds)
                                    : std::span<const std::uint32_t>(scalar_seeds);

        bool fn_ok = true;
        bool fn_timeout = false;

        const std::size_t case_count = e.gpr_u64_mask ? std::max(seeds.size(), wide_seeds.size()) : seeds.size();
        for (std::size_t tc = 0; tc < case_count; ++tc) {
            std::uint32_t rng = 0x9E3779B9u ^ (e.entry * 2654435761u) ^ static_cast<std::uint32_t>(tc * 1013904223u);
            auto next_rng = [&]() {
                rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
                return rng;
            };

            RefVm vm;
            vm.elf = elf;
            vm.segs = segs;
            vm.stack.assign(kStackSize, 0u);

            std::uint64_t gpr[16]{};
            float fpr[32]{};
            std::array<std::vector<std::uint8_t>, 8> cpp_bufs;
            E2SpanArg cpp_spans[8]{};

            for (int reg = 4; reg <= 11; ++reg) {
                const int k = reg - 4;
                if (e.mem_mask & (1u << k)) {
                    const auto span_size = std::max(kSpanBufSize, e.span_bytes[k]);
                    cpp_bufs[k].resize(span_size);
                    vm.spans[k].resize(span_size);
                    for (std::uint32_t b = 0; b < span_size; ++b) {
                        std::uint8_t val = 0u;
                        if (tc == 1) val = static_cast<std::uint8_t>(next_rng() & 0x0Fu);
                        else if (tc >= 2) {
                            const std::uint32_t r = next_rng();
                            val = static_cast<std::uint8_t>((b & 3u) == 3u ? (r & 0x7Fu) : (r & 0xFFu));
                        }
                        cpp_bufs[k][b] = val;
                        vm.spans[k][b] = val;
                    }
                    cpp_spans[k] = E2SpanArg{cpp_bufs[k].data(), static_cast<std::uint32_t>(cpp_bufs[k].size())};
                    vm.r[reg] = 0x10000000u * (k + 1u);
                } else {
                    if (e.gpr_u64_mask & (1u << k)) {
                        const std::uint64_t val = wide_seeds[(tc + unsigned(k)) % wide_seeds.size()];
                        gpr[reg] = val; vm.wr64(reg, val);
                        ++wide_cases_executed;
                    } else {
                        const std::uint32_t seed = seeds[tc % seeds.size()];
                        const std::uint32_t val = (tc == 0) ? 0u : (has_mem ? (seed + (next_rng() % 32u)) : ((k == 0) ? seed : next_rng()));
                        // Explicit u32 source ABI is canonical signextension.
                        gpr[reg] = std::uint64_t(std::int64_t(std::bit_cast<std::int32_t>(val)));
                        vm.wr32(reg, val);
                    }
                }
            }
            for (int fr = 12; fr <= 19; ++fr) {
                const float fv = (tc == 0) ? 0.0f : (tc == 1 ? 1.0f : (tc == 2 ? -2.5f : static_cast<float>(static_cast<std::int32_t>(next_rng()) % 1000) / 16.0f));
                fpr[fr] = fv;
                vm.f[fr] = std::bit_cast<std::uint32_t>(fv);
            }

            vm.run(e.entry);
            if (vm.timed_out) {
                if (skipped_timeout < 15) {
                    std::printf("  [bounded-timeout] %s (0x%08x) tc=%zu mem_mask=0x%x\n",
                                e.name, e.entry, tc, e.mem_mask);
                }
                fn_timeout = true;
                break;
            }
            if (vm.bad_op) {
                std::fprintf(stderr, "VM bad_op on %s (0x%08x)\n", e.name, e.entry);
                fn_ok = false;
                break;
            }

            const E2Result cpp_res = e.invoke(gpr, fpr, cpp_spans);

            const bool match=matches_reference(e,vm,cpp_res,cpp_bufs);
            if(match && !defect_ret_caught && e.ret_kind==1 && e.mem_mask==0) {
                auto corrupted=cpp_res;corrupted.ret_u64^=1ull;
                defect_ret_caught=!matches_reference(e,vm,corrupted,cpp_bufs);
            }
            if(match && !defect_buf_caught && e.mem_mask!=0) {
                auto corrupted=cpp_bufs;
                for(unsigned k=0;k<8;++k)if((e.mem_mask&(1u<<k)) && !corrupted[k].empty()) {
                    corrupted[k][0]^=1u;
                    defect_buf_caught=!matches_reference(e,vm,cpp_res,corrupted);
                    break;
                }
            }

            if (!match) {
                if (mismatches < 15) {
                    std::fprintf(stderr, "MISMATCH %s (0x%08x) tc=%zu ret_kind=%d: cpp=(0x%llx,0x%08x) vs vm=(0x%llx,0x%08x)\n",
                                 e.name, e.entry, tc, e.ret_kind,
                                 static_cast<unsigned long long>(cpp_res.ret_u64), cpp_res.ret_f32,
                                 static_cast<unsigned long long>(vm.r[2]), vm.f[0]);
                }
                fn_ok = false;
                break;
            }
        }
        ++tested;
        if (fn_timeout) ++skipped_timeout;
        else if (fn_ok) ++passed;
        else ++mismatches;
    }

    std::printf("E2 Width Corpus: u64_argument_vectors=%zu heldout=%d\n", wide_cases_executed, wide_heldout ? 1 : 0);
    // Plants above corrupt actual matched results and enter the normal oracle gate.
    std::printf("E2 Differential Summary: total=%zu passed=%zu mismatches=%zu timeouts=%zu planted_defects=%s\n",
                tested, passed, mismatches, skipped_timeout,
                (defect_ret_caught && defect_buf_caught) ? "REJECTED" : "FAILED");
    return (mismatches == 0 && skipped_timeout == 0 && defect_ret_caught && defect_buf_caught) ? 0 : 1;
}
