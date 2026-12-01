"""One isolated authorized compile/run; test-only old AOT ABI never enters production."""
from pathlib import Path
import hashlib,json,os,subprocess,shutil,ctypes,time,re,sys
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
B=P/'external/forks/ps2-native-recomp-backup-20261110'
SRC=B/'generated/mkarmageddon/unit_0021.cpp'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
def save(n,v):(R/n).write_text(json.dumps(v,indent=2)+'\n')
def main():
 assert shutil.disk_usage(R).free>=12*(1<<30)
 resume='--resume-loader-failure'in sys.argv
 assert resume or not (R/'probe.exe').exists(),'Preserve prior runs; unique directory required.'
 source=SRC.read_bytes();assert sha(source)=='63e46b36f96375be48e39a5cfafb393fdd08379736a267997be749c6e1762d34'
 text=source.decode();start=text.index('\nL_00185B70:')+1;end=text.index('\nL_00185C30:')+1;body=text[start:end]
 assert 'case 167u: goto L_00185B70;'in text and 'case 169u: goto L_00185BE0;'in text
 assert body.count('unit_005B(c, 136u, depth + 1u)')==2
 original=R/'adapter_bodies.private.cpp.txt';original.write_bytes(source[start:end])
 pins=[pin(p)for p in [SRC,B/'runtime/include/ps2/cpu.hpp',B/'runtime/include/ps2/fpu.hpp',CC]]
 prelude=r'''// PRIVATE OFFLINE REFERENCE. Unchanged AOT bodies and original Cpu/FPU headers.
#include <array>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cfenv>
#include <stdexcept>
#include <fstream>
#include <windows.h>
#include "ps2/cpu.hpp"
#include "ps2/fpu.hpp"
#pragma STDC FENV_ACCESS ON
namespace reference {
using namespace ps2;
std::array<std::uint8_t,64> stack{};
std::uint32_t next_word{},calls{};
void* at(std::uint32_t a,std::size_t n){if(a<0xFE0||std::uint64_t(a)+n>0x1020)throw std::runtime_error("outside private stack");return stack.data()+a-0xFE0;}
std::uint32_t ld32(std::uint32_t a){std::uint32_t v;std::memcpy(&v,at(a,4),4);return v;}
std::uint64_t ld64(std::uint32_t a){std::uint64_t v;std::memcpy(&v,at(a,8),8);return v;}
void st32(std::uint32_t a,std::uint32_t v){std::memcpy(at(a,4),&v,4);}
void st64(std::uint32_t a,std::uint64_t v){std::memcpy(at(a,8),&v,8);}
inline void set32(Reg128&r,std::uint32_t v){r.sd[0]=static_cast<std::int32_t>(v);}
constexpr std::uint32_t kMaxDepth=192;
void unit_005B(Cpu&c,std::uint32_t entry,std::uint32_t){if(entry!=136)throw std::runtime_error("unexpected callee");++calls;set32(c.r[2],next_word);c.pc=c.r[31].w[0];}
void original(Cpu&c,bool offset){const std::uint32_t depth=0;if(offset)goto L_00185B70;else goto L_00185BE0;
'''
 post=r'''
}
std::uint32_t eval(bool offset,std::uint32_t amplitude,std::uint32_t word){
 Cpu c{};set32(c.r[29],0x1000);set32(c.r[31],0x12345678);c.pc=0;c.budget=1000;c.f[12]=amplitude;c.f[20]=0x3FAAAAAA;c.f[21]=0x3FBBBBBB;next_word=word;calls=0;
 original(c,offset);
 if(calls!=1||c.pc!=0x12345678||c.r[29].w[0]!=0x1000||c.f[20]!=0x3FAAAAAA||c.f[21]!=0x3FBBBBBB)throw std::runtime_error("reference draw/ABI invariant");
 return c.f[0];
}
}
__attribute__((noinline)) float mul32(float a,float b){volatile float r=a*b;return r;}
__attribute__((noinline)) float div32(float a,float b){volatile float r=a/b;return r;}
__attribute__((noinline)) float sub32(float a,float b){volatile float r=a-b;return r;}
std::uint32_t host(bool offset,std::uint32_t bits,std::uint32_t word){
 const float a=std::bit_cast<float>(bits);float range=offset?mul32(2.0f,a):a;
 range=std::bit_cast<float>(std::bit_cast<std::uint32_t>(range)&0x7FFFFFFFu);
 const float product=mul32(range,static_cast<float>(word&65535u));
 const float q=div32(product,65535.0f);return std::bit_cast<std::uint32_t>(offset?sub32(q,a):q);
}
std::uint64_t fnv(std::uint64_t h,std::uint32_t w){for(unsigned i=0;i<4;++i){h^=(w>>(8*i))&255u;h*=1099511628211ull;}return h;}
int main(){
 if(!SetProcessAffinityMask(GetCurrentProcess(),0xF0))return 3;
 if(std::fesetround(FE_TONEAREST)!=0||std::fegetround()!=FE_TONEAREST)return 4;
 std::puts("RANDOM_NUMERIC_REFERENCE_READY");std::fflush(stdout);
 struct Pair{bool offset;std::uint32_t a;};
 const Pair pairs[]={{true,0x3D4CCCCD},{true,0x3E4CCCCD},{true,0x3ECCCCCD},{true,0x3F000000},{true,0x3F19999A},{true,0x41200000},{true,0x41700000},{true,0x41A00000},{false,0x3DCCCCCD},{false,0x3E4CCCCD},{false,0x40400000},{false,0x40840000},{false,0x41200000}};
 std::ofstream raw("reference-outputs.private.bin",std::ios::binary);if(!raw)return 5;
 std::uint64_t total=0;
 for(const auto p:pairs){std::uint32_t mismatches=0;std::uint64_t rh=14695981039346656037ull,hh=rh;
  for(std::uint32_t u=0;u<65536;++u){auto r=reference::eval(p.offset,p.a,u),h=host(p.offset,p.a,u);rh=fnv(rh,r);hh=fnv(hh,h);raw.write(reinterpret_cast<const char*>(&r),4);
   if(r!=h){if(mismatches<6)std::printf("DIFF %u %08X %u %08X %08X\n",p.offset?1:0,p.a,u,r,h);++mismatches;}
  }
  total+=mismatches;std::printf("PAIR %u %08X %u %016llX %016llX\n",p.offset?1:0,p.a,mismatches,static_cast<unsigned long long>(rh),static_cast<unsigned long long>(hh));
 }
 for(const bool offset:{false,true})for(const std::uint32_t a:{0u,0x80000000u})for(const std::uint32_t w:{0u,65535u,0xA5A50000u,0xFFFFFFFFu}){
  const auto r=reference::eval(offset,a,w);const auto plain=reference::eval(offset,a,w&65535u);if(r!=plain)throw std::runtime_error("high bits leaked");
 }
 raw.close();std::printf("TOTAL 851968 %llu ZERO_DRAW_CONTROLS 16 HIGH16_CONTROLS 16\n",static_cast<unsigned long long>(total));return 0;
}
'''
 cpp=R/'probe.private.cpp';cpp.write_text(prelude+body+post)
 assert cpp.read_text().count(body)==1
 (R/'temp').mkdir(exist_ok=True);env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'),CLANG_MODULE_CACHE_PATH=str(R/'temp'))
 env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','')
 commands=[]
 def run(args,name):
  t=time.perf_counter();p=subprocess.Popen([str(x)for x in args],cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0xF0)
  out,err=p.communicate(timeout=120);(R/(name+'.stdout.log')).write_bytes(out);(R/(name+'.stderr.log')).write_bytes(err)
  commands.append(dict(argv=[str(x)for x in args],exit_code=p.returncode,seconds=time.perf_counter()-t,affinity_mask='0xF0',stdout=pin(R/(name+'.stdout.log')),stderr=pin(R/(name+'.stderr.log'))));return p.returncode,out
 argv=[CC,'--target=x86_64-w64-windows-gnu','-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(B/'runtime/include'),cpp,'-o',R/'probe.exe']
 if not resume:
  code,_=run(argv,'compile');assert code==0,commands[-1]
 code,out=run([R/'probe.exe'],'run02'if resume else'run');assert code==0,commands[-1]
 pairs=[];diffs=[]
 for line in out.decode().splitlines():
  if line.startswith('PAIR '):
   _,kind,a,n,rh,hh=line.split();pairs.append(dict(adapter='185B70'if kind=='1'else'185BE0',amplitude_bits=a,samples=65536,mismatches=int(n),reference_fnv1a64=rh,host_fnv1a64=hh))
  elif line.startswith('DIFF '):
   _,kind,a,u,ref,host=line.split();diffs.append(dict(adapter='185B70'if kind=='1'else'185BE0',amplitude_bits=a,u16=int(u),reference_bits=ref,host_bits=host))
 assert len(pairs)==13 and b'TOTAL 851968 'in out
 assert all(pin(x['path'])==x for x in pins),'protected source/compiler changed'
 save('REFERENCE_HOST_RESULT.json',dict(status='MEASURED_PINNED_AOT_POLICY_VS_EXPLICIT_HOST_BINARY32',scope='Unchanged two AOT source bodies with pinned protected FPU policy, isolated next-word injection and private CPU/stack ABI. Not a game/oracle run or hardware equivalence.',input_source_contract=pin(Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\wall-visibility01\next-random01\RANDOM_ADAPTER_SOURCE_CONTRACT.json')),source_pins=pins,exact_body_slice=dict(file=pin(original),start_byte=start,end_byte_exclusive=end,unmodified_in_probe=True),probe_source=pin(cpp),binary=pin(R/'probe.exe'),original_compile_argv=[str(x)for x in argv],compile_exit=0,compile_stdout=pin(R/'compile.stdout.log'),compile_stderr=pin(R/'compile.stderr.log'),commands=commands,retained_loader_failure=pin(R/'loader-failure01/RECEIPT.json')if resume else None,process_PATH_prefix=str(CC.parent),pairs=pairs,examples=diffs,total_samples=851968,total_mismatches=sum(x['mismatches']for x in pairs),zero_amplitude_count1_and_high16_controls=16,private_reference_vector=pin(R/'reference-outputs.private.bin'),physical_EE_equivalence='OPEN',native_candidate_implementation=False,canonical_edits=0,game_runs=0,original_executable_runs=0))
 print(json.dumps(dict(status='DONE',mismatches=sum(x['mismatches']for x in pairs),pairs=pairs,result=pin(R/'REFERENCE_HOST_RESULT.json')),indent=2))
if __name__=='__main__':main()
