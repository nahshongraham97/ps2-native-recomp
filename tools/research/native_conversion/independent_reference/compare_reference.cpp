#include "units.hpp"
#define main retained_e2_original_main
#include "CURRENT_E2_TEST_SOURCE"
#undef main
#include <stdexcept>
#include "selected_units.inc"

void log_original_control_flow(const E2Entry& entry,const std::vector<std::uint8_t>& elf,const std::vector<ElfSeg>& segs) {
    // Decoder-only graph walk: save original words on both branch edges. This
    // executes no instruction and adds no second instruction interpreter.
    std::vector<std::uint32_t> pending{entry.entry};std::unordered_map<std::uint32_t,std::uint32_t> words;
    while(!pending.empty()) {
        const auto pc=pending.back();pending.pop_back();if(words.count(pc))continue;
        if(words.size()>=1024)throw std::runtime_error("refused_original_CFG_extent");
        const auto original=elf_word(elf,segs,pc);const auto instruction=recomp::decode(original,pc);
        if(instruction.op==recomp::Op::Invalid)throw std::runtime_error("refused_original_CFG_decode");
        words[pc]=original;const auto flow=recomp::flow(instruction.op);
        if(recomp::has_delay_slot(instruction.op))words[pc+4]=elf_word(elf,segs,pc+4);
        if(flow==recomp::Flow::None)pending.push_back(pc+4);
        else if(flow==recomp::Flow::Branch||flow==recomp::Flow::BranchLikely){pending.push_back(instruction.branch_target_of());pending.push_back(pc+8);}
        else if(flow==recomp::Flow::Jump)pending.push_back(instruction.branch_target_of());
        else if(flow!=recomp::Flow::JumpRegister||instruction.rs()!=31)throw std::runtime_error("refused_original_CFG_unbound_transfer");
    }
    std::vector<std::uint32_t> ordered;for(const auto& word:words)ordered.push_back(word.first);std::sort(ordered.begin(),ordered.end());
    for(const auto pc:ordered)std::printf("SOURCE %08x %08x %08x %s\n",entry.entry,pc,words.at(pc),recomp::name(recomp::decode(words.at(pc),pc).op));
}

int refusal_controls() {
    ps2::Cpu cpu{};std::size_t caught=0;
    const auto check=[&](auto action,std::string_view expected) {
        try{action();}
        catch(const std::runtime_error& e){if(e.what()==expected){++caught;std::printf("NEGATIVE %s\n",e.what());return;}}
        throw std::runtime_error("reference dependency did not refuse by name");
    };
    check([&]{ps2::dispatch(cpu,0,0);},"unbound_actual_reference_dependency:dispatch");
    check([&]{(void)ps2::slow_ld32(0x10000000);},"unbound_actual_reference_dependency:slow_ld32");
    check([&]{(void)ps2::preempt(cpu);},"unbound_actual_reference_dependency:preempt");
    check([&]{ps2::call(cpu,0x12340000,0);},"unbound_actual_reference_dependency:call");
    check([&]{run_original_unit(cpu,0x12340000);},"unbound_actual_reference_unit");
    cpu.r[31].d[0]=kRetSentinel|1;cpu.budget=50000;
    check([&]{run_original_unit(cpu,0x00369390);},"unbound_actual_reference_dependency:stop");
    std::printf("PASS reference refusal controls=%zu\n",caught);return caught==6?0:1;
}

int main(int argc,char** argv) {
    if(argc==2&&std::string_view(argv[1])=="--refusal-controls")return refusal_controls();
    if(argc!=2)return 2;
    const auto elf=read_file(argv[1]);const auto segs=parse_elf(elf);
    const std::array<std::uint32_t,16> values{0,1,0xffffffffu,0x7fffffffu,0x80000000u,0x12345678u,
        0x70000001u,0x3f800000u,0x8001u,0x80u,0x7fc01234u,0x00800000u,
        0xbf800000u,0xffc05678u,0x7f800000u,0xff800000u};
    std::size_t functions=0,cases=0,aot_mismatch=0,native_mismatch=0,refusals=0;
    for(const auto& entry:kE2Entries) {
        log_original_control_flow(entry,elf,segs);
        std::size_t aot_bad=0,native_bad=0,refused=0;
        for(std::size_t tc=0;tc<values.size();++tc) {
            try {
                RefVm vm;vm.elf=elf;vm.segs=segs;vm.stack.assign(kStackSize,0);
                // Existing RefVm::ptr_at already maps spans[6] to 0x70000000.
                // The real memory.hpp fast path maps the same addresses to SPR.
                // Pack disjoint per-argument extents and retain all other bytes.
                vm.spans[6].assign(ps2::kScratchpadSize,0);
                std::uint64_t gpr[16]{};float fpr[32]{};
                std::array<std::vector<std::uint8_t>,8> native_buffers;
                std::array<std::uint32_t,8> offsets{};
                E2SpanArg native_spans[8]{};
                std::uint32_t cursor=0;
                for(unsigned k=0;k<8;++k)if(entry.mem_mask&(1u<<k)) {
                    offsets[k]=cursor;cursor=(cursor+std::max(512u,entry.span_bytes[k])+15u)&~15u;
                }
                if(cursor>ps2::kScratchpadSize)throw std::runtime_error("refused_actual_reference_SPR_capacity");
                for(unsigned reg=4;reg<=11;++reg) {
                    const auto k=reg-4;
                    if(entry.mem_mask&(1u<<k)) {
                        native_buffers[k].resize(std::max(512u,entry.span_bytes[k]));
                        for(unsigned byte=0;byte<native_buffers[k].size();++byte) {
                            const auto v=tc==0?0u:((values[tc]+byte*37u+(byte/4u)*13u)>>(8u*(byte%4u)))&255u;
                            native_buffers[k][byte]=static_cast<std::uint8_t>(v);
                            vm.spans[6][offsets[k]+byte]=static_cast<std::uint8_t>(v);
                        }
                        native_spans[k]={native_buffers[k].data(),static_cast<std::uint32_t>(native_buffers[k].size())};
                        vm.r[reg]=ps2::kScratchpadBase+offsets[k];
                    } else {
                        // Preserve this independent comparison's 32-bit-pattern
                        // domain while matching the uint64_t adapter interface.
                        // Wide E2 validation is a separate measured corpus.
                        const auto bits=reg==4?values[tc]:values[(tc+reg-4)%values.size()];
                        gpr[reg]=std::uint64_t(std::int64_t(std::bit_cast<std::int32_t>(bits)));
                        vm.wr64(reg,gpr[reg]);
                    }
                }
                for(unsigned reg=12;reg<=19;++reg) {
                    // Finite, zeros, subnormals, infinities and NaN bit patterns
                    // are identical inputs, not host float arithmetic fixtures.
                    const auto bits=values[(tc+reg-12)%values.size()];
                    vm.f[reg]=bits;fpr[reg]=std::bit_cast<float>(bits);
                }
                ps2::Cpu cpu{};
                for(unsigned reg=0;reg<32;++reg){cpu.r[reg].d[0]=vm.r[reg];cpu.f[reg]=vm.f[reg];}
                cpu.r[29].d[0]=kStackBase+0x4000;cpu.r[31].d[0]=kRetSentinel;
                cpu.budget=50000;cpu.pc=entry.entry;
                std::memcpy(ps2::g_spr,vm.spans[6].data(),ps2::kScratchpadSize);
                vm.run(entry.entry);
                if(vm.bad_op)throw std::runtime_error("refused_RefVm_bad_opcode");
                if(vm.timed_out)throw std::runtime_error("refused_RefVm_50000_instruction_bound");
                run_original_unit(cpu,entry.entry);
                bool same=cpu.pc==kRetSentinel;
                for(unsigned reg=0;reg<32;++reg)same=same&&cpu.r[reg].d[0]==vm.r[reg]&&cpu.f[reg]==vm.f[reg];
                same=same&&cpu.hi.d[0]==vm.hi&&cpu.lo.d[0]==vm.lo&&cpu.hi.d[1]==vm.hi1&&cpu.lo.d[1]==vm.lo1;
                same=same&&bool(cpu.fcr31&ps2::kFpuCondition)==vm.fp_cond;
                same=same&&std::memcmp(ps2::g_spr,vm.spans[6].data(),ps2::kScratchpadSize)==0;
                if(!same) {
                    ++aot_bad;
                    std::printf("AOT_VM_MISMATCH %08x case=%zu pc=%08x ret=%016llx vm=%016llx\n",entry.entry,tc,cpu.pc,
                        static_cast<unsigned long long>(cpu.r[2].d[0]),static_cast<unsigned long long>(vm.r[2]));
                    for(unsigned reg=0;reg<32;++reg)if(cpu.r[reg].d[0]!=vm.r[reg]||cpu.f[reg]!=vm.f[reg])
                        std::printf("STATE reg=%u aot=%016llx vm=%016llx f=%08x/%08x\n",reg,
                            static_cast<unsigned long long>(cpu.r[reg].d[0]),static_cast<unsigned long long>(vm.r[reg]),cpu.f[reg],vm.f[reg]);
                }
                const auto native=entry.invoke(gpr,fpr,native_spans);
                bool nmatch=true;
                if(entry.ret_kind==1) {
                    const auto word=std::uint32_t(native.ret_u64);
                    const auto canonical=std::uint64_t(std::int64_t(std::bit_cast<std::int32_t>(word)));
                    nmatch=native.ret_u64==word&&vm.r[2]==canonical;
                }
                if(entry.ret_kind==2)nmatch=native.ret_u64==vm.r[2];
                if(entry.ret_kind==3)nmatch=native.ret_f32==vm.f[0];
                if(entry.ret_kind>=4)throw std::runtime_error("refused_pointer_return_contract");
                for(unsigned k=0;k<8;++k)if(entry.mem_mask&(1u<<k))
                    nmatch=nmatch&&std::memcmp(native_buffers[k].data(),vm.spans[6].data()+offsets[k],native_buffers[k].size())==0;
                if(!nmatch){++native_bad;std::printf("NATIVE_VM_MISMATCH %08x case=%zu\n",entry.entry,tc);}
                ++cases;
            } catch(const std::exception& error) {
                ++refused;std::printf("REFUSED %08x case=%zu %s\n",entry.entry,tc,error.what());
            }
        }
        ++functions;aot_mismatch+=aot_bad;native_mismatch+=native_bad;refusals+=refused;
        std::printf("FUNCTION %08x cases=%zu aot_vm_mismatches=%zu native_vm_mismatches=%zu refusals=%zu\n",
            entry.entry,values.size()-refused,aot_bad,native_bad,refused);
    }
    std::printf("SUMMARY functions=%zu cases=%zu aot_vm_mismatches=%zu native_vm_mismatches=%zu refusals=%zu\n",
        functions,cases,aot_mismatch,native_mismatch,refusals);
    return aot_mismatch||native_mismatch||refusals?1:0;
}
