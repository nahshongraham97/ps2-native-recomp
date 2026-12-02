#include "ps2/generated.hpp"
#include <stdexcept>
#include <string>
namespace {
[[noreturn]] void missing(const char* service) {throw std::runtime_error(std::string("unbound_actual_reference_dependency:")+service);}
}
namespace ps2 {
// Backing storage for the real inline memory.hpp helpers, test-only and fresh.
alignas(64) std::uint8_t g_ram[kRamSize+64]{};
alignas(64) std::uint8_t g_spr[kScratchpadSize]{};
bool g_watch_on=false;std::uint32_t g_watch_base=0,g_watch_end=0;
void watch_hit(std::uint32_t,std::uint32_t,const char*){missing("watch_hit");}
std::uint8_t slow_ld8(std::uint32_t){missing("slow_ld8");}
std::uint16_t slow_ld16(std::uint32_t){missing("slow_ld16");}
std::uint32_t slow_ld32(std::uint32_t){missing("slow_ld32");}
std::uint64_t slow_ld64(std::uint32_t){missing("slow_ld64");}
void slow_ld128(std::uint32_t,Reg128&){missing("slow_ld128");}
void slow_st8(std::uint32_t,std::uint8_t){missing("slow_st8");}
void slow_st16(std::uint32_t,std::uint16_t){missing("slow_st16");}
void slow_st32(std::uint32_t,std::uint32_t){missing("slow_st32");}
void slow_st64(std::uint32_t,std::uint64_t){missing("slow_st64");}
void slow_st128(std::uint32_t,const Reg128&){missing("slow_st128");}
void call(Cpu&,std::uint32_t,std::uint32_t){missing("call");}
void dispatch(Cpu&,std::uint32_t,std::uint32_t){missing("dispatch");}
void bad_entry(Cpu&,std::uint32_t){missing("bad_entry");}
void stop(Cpu&,std::uint32_t,const char*){missing("stop");}
bool preempt(Cpu&){missing("preempt");}
bool cpcond0(Cpu&){missing("cpcond0");}
std::uint32_t mfc0(Cpu&,std::uint32_t,std::uint32_t){missing("mfc0");}
void mtc0(Cpu&,std::uint32_t,std::uint32_t){missing("mtc0");}
void set_interrupts(Cpu&,bool){missing("set_interrupts");}
void syscall(Cpu&,std::uint32_t){missing("syscall");}
void breakpoint(Cpu&,std::uint32_t){missing("breakpoint");}
void trap(Cpu&,std::uint32_t){missing("trap");}
void probe(Cpu&,std::uint32_t){missing("probe");}
std::uint32_t cfc1(Cpu&,std::uint32_t){missing("cfc1");}
void ctc1(Cpu&,std::uint32_t,std::uint32_t){missing("ctc1");}
std::uint32_t cfc2(Cpu&,std::uint32_t){missing("cfc2");}
void ctc2(Cpu&,std::uint32_t,std::uint32_t){missing("ctc2");}
void vcallms(Cpu&,std::uint32_t){missing("vcallms");}
bool vu0_busy(Cpu&){missing("vu0_busy");}
void vu0_wait(Cpu&){missing("vu0_wait");}
std::uint8_t* vu0_data(){missing("vu0_data");}
}
#include "unknown_units.inc"
