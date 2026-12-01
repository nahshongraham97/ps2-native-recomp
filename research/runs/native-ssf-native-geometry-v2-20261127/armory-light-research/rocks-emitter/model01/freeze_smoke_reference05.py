from pathlib import Path
import hashlib,json,os,subprocess,time
R=Path(__file__).resolve().parent/'reference05';R.mkdir(exist_ok=False)
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
B=P/'external/forks/ps2-native-recomp-backup-20261110'
F=P/'external/forks/ps2-native-recomp'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size)
def extract(name,start,end):
 p=B/'generated/mkarmageddon'/name;s=p.read_bytes();t=s.decode();a=t.index('\n'+start+':')+1;z=t.index('\n'+end+':',a)+1
 b=t[a:z];(R/(start+'.unchanged.txt')).write_text(b);return b,pin(p),dict(start_byte=a,end_byte_exclusive=z,body_sha256=hashlib.sha256(b.encode()).hexdigest())
lcg,lp,lr=extract('unit_0078.cpp','L_002E3AA0','L_002E3AF0')
cart,cp,cr=extract('unit_007F.cpp','L_002FCA50','L_002FCAC0')
scalar,sp,sr=extract('unit_007F.cpp','L_002FCF20','L_002FCF80')
raw_owner=[pin(F/p) for p in ['runtime/include/mka/retail_fx_random.hpp','runtime/src/native/retail_fx_random.cpp']]
before=dict(status='FROZEN_BEFORE_SMOKE_NUMERIC_MAPPING_CANDIDATE_AFTER_RAW_INTEGER_OWNER',time_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),source_pins=[lp,cp,pin(B/'runtime/include/ps2/cpu.hpp'),pin(B/'runtime/include/ps2/fpu.hpp'),pin(B/'runtime/include/ps2/mmi.hpp'),pin(CC)],exact_slices=[lr,cr,sr],already_authored_raw_integer_owner=raw_owner,provenance='Root explicitly reported raw integer owner already authored; this freeze does not predate it. No smoke floating mapping candidate exists yet. Reference bodies are unchanged protected generated source, isolated from accepted native runtime.',original_instruction_join=pin(R.parent/'ALL_CAPTURED_ORIGINAL_WORD_JOIN03.json'))
(R/'BEFORE_NUMERIC_CANDIDATE.json').write_text(json.dumps(before,indent=2)+'\n')
pre=r'''// PRIVATE original-generated reference; no runtime candidate source included.
#include <array>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cfenv>
#include <fstream>
#include <stdexcept>
#include <windows.h>
#include "ps2/cpu.hpp"
#include "ps2/fpu.hpp"
#include "ps2/mmi.hpp"
namespace ref {
using namespace ps2;
std::uint32_t state{}, reads{}, writes{},capture_kind{};
std::array<std::uint8_t,32> stack{};
std::array<std::uint32_t,6> captured{};
std::uint32_t ld32(std::uint32_t a){if(a==0x64C808){++reads;return state;}if(a==0x7952B0)return 1;if(a==0x7952C0)return 0x2000;throw std::runtime_error("unknown private read");}
void st32(std::uint32_t a,std::uint32_t v){if(a!=0x64C808)throw std::runtime_error("unknown private write");++writes;state=v;}
std::uint64_t ld64(std::uint32_t a){if(a!=0xFF0)throw std::runtime_error("stack read");std::uint64_t v;std::memcpy(&v,stack.data(),8);return v;}
void st64(std::uint32_t a,std::uint64_t v){if(a!=0xFF0)throw std::runtime_error("stack write");std::memcpy(stack.data(),&v,8);}
inline void set32(Reg128&r,std::uint32_t v){r.sd[0]=static_cast<std::int32_t>(v);}
constexpr std::uint32_t kMaxDepth=192;
void unit_0079(Cpu&c,std::uint32_t entry,std::uint32_t){
 if((capture_kind==3&&entry!=122)||(capture_kind==2&&entry!=109))throw std::runtime_error("unexpected terminal emitter store helper");
 captured={c.f[12],c.f[13],c.f[14],c.f[15],c.f[16],c.f[17]};c.pc=c.r[31].w[0];}
void original_lcg(Cpu&c){
'''
mid='\n}\nvoid original_cart(Cpu&c){const std::uint32_t depth=0;\n'
mid2='\n}\nvoid original_scalar(Cpu&c){const std::uint32_t depth=0;\n'
post=r'''
}
std::uint32_t sample(Cpu&c,std::uint32_t seed,std::uint32_t lo,std::uint32_t hi){state=seed;reads=writes=0;c.f[12]=lo;c.f[13]=hi;original_lcg(c);if(reads!=1||writes!=1||c.pc!=0x12345678)throw std::runtime_error("LCG ABI/draw mismatch");return c.f[0];}
std::uint32_t inverse(std::uint32_t a){std::uint32_t x=a;for(int i=0;i<5;++i)x*=2u-a*x;return x;}
std::uint64_t fnv(std::uint64_t h,std::uint32_t x){for(unsigned i=0;i<4;++i){h^=(x>>(8*i))&255;h*=1099511628211ull;}return h;}
}
int main(){
 if(!SetProcessAffinityMask(GetCurrentProcess(),0xF0))return 3;
 if(std::fesetround(FE_TONEAREST)!=0)return 4;
 using namespace ref;Cpu c{};set32(c.r[28],0x6540F0);set32(c.r[31],0x12345678);set32(c.r[29],0x1000);c.budget=0x7FFFFFFF;
 std::array<std::array<std::uint32_t,2>,7> ranges{};ranges[0]={0x40000000,0x40000000};
 const std::array<std::array<std::uint32_t,6>,2> vec={{{0,0,0,0x3D99999A,0x3D99999A,0x3D99999A},{0,0x3D19999A,0x3D99999A,0x3D19999A,0x3C99999B,0x3D19999A}}};
 for(unsigned k=0;k<2;++k){for(unsigned i=0;i<6;++i)c.f[12+i]=vec[k][i];capture_kind=3;original_cart(c);if(c.pc!=0x12345678)throw std::runtime_error("cart ABI");
  for(unsigned i=0;i<3;++i){const auto lo=captured[i],span=captured[i+3],hi=ps2::fp::ee::add(c.fcr31,lo,span);std::printf("CART %u %u %08X %08X %08X\n",k,i,lo,span,hi);if(k==0)ranges[1]={lo,hi};else ranges[2+i]={lo,hi};}}
 const std::array<std::array<std::uint32_t,2>,2> scalars={{{0x3F800000,0x3FA00000},{0x40490FD9,0x40C90FDA}}};
 for(unsigned k=0;k<2;++k){c.f[12]=scalars[k][0];c.f[13]=scalars[k][1];capture_kind=2;original_scalar(c);if(c.pc!=0x12345678)throw std::runtime_error("scalar ABI");ranges[5+k]={captured[0],captured[1]};std::printf("SCALAR %u %08X %08X\n",k,captured[0],captured[1]);}
 std::ofstream stream("raw-stream.private.bin",std::ios::binary);std::uint32_t seed=0xABABABAB;
 for(unsigned i=0;i<4096;++i){const auto out=sample(c,seed,0,0x3F800000);const auto m=(state>>6)&0x7FFFFF;const std::array<std::uint32_t,3> words={state,m,out};stream.write(reinterpret_cast<const char*>(words.data()),12);seed=state;}
 stream.close();
 std::ofstream raw("all-u23-range-outputs.private.bin",std::ios::binary);if(!raw)return 5;
 std::array<std::uint32_t,8192> buf{};const auto inv=inverse(0x41C64E6D);if(inv*0x41C64E6D!=1)throw std::runtime_error("inverse");
 for(unsigned k=0;k<ranges.size();++k){std::uint64_t h=14695981039346656037ull;c.budget=0x7FFFFFFF;std::printf("PAIR_BEGIN %u %08X %08X\n",k,ranges[k][0],ranges[k][1]);std::fflush(stdout);
  for(std::uint32_t u=0;u<0x800000;++u){const auto poststate=u<<6;const auto old=(poststate-12345u)*inv;const auto out=sample(c,old,ranges[k][0],ranges[k][1]);if(state!=poststate)throw std::runtime_error("poststate");h=fnv(h,out);buf[u%buf.size()]=out;if(u%buf.size()==buf.size()-1)raw.write(reinterpret_cast<const char*>(buf.data()),buf.size()*4);}
  std::printf("PAIR %u %08X %08X 8388608 %016llX\n",k,ranges[k][0],ranges[k][1],static_cast<unsigned long long>(h));std::fflush(stdout);
 }
 raw.close();
 for(unsigned k=0;k<ranges.size();++k)for(std::uint32_t u:{0u,1u,0x3FFFFFu,0x400000u,0x7FFFFEu,0x7FFFFFu}){
  const auto lo=ranges[k][0],hi=ranges[k][1];const auto expected=sample(c,((u<<6)-12345u)*inv,lo,hi);
  for(std::uint32_t ignored:{0u,0x3Fu,0xE0000000u,0xE000003Fu}){const auto poststate=(u<<6)|ignored;const auto got=sample(c,(poststate-12345u)*inv,lo,hi);if(got!=expected)throw std::runtime_error("ignored state bits changed range result");}
 }
 std::puts("PASS 7_PAIRS_ALL_8388608_MANTISSAS RAW_STREAM4096 IGNORED_BITS168");return 0;
}
'''
# The scalar helper calls unit_0079 entry109; assert against exact source before compile.
assert 'unit_0079(c, 109u, depth + 1u)' in scalar
cpp=R/'reference.private.cpp';cpp.write_text(pre+lcg+mid+cart+mid2+scalar+post)
(R/'temp').mkdir();env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'),CLANG_MODULE_CACHE_PATH=str(R/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','')
argv=[str(CC),'--target=x86_64-w64-windows-gnu','-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(B/'runtime/include'),str(cpp),'-o',str(R/'reference.exe')]
before['harness']=pin(cpp);before['compile_argv']=argv;(R/'BEFORE_NUMERIC_CANDIDATE.json').write_text(json.dumps(before,indent=2)+'\n')
with (R/'compile.stdout.log').open('wb') as so,(R/'compile.stderr.log').open('wb') as se:
 x=subprocess.run(argv,cwd=R,env=env,stdout=so,stderr=se,timeout=60)
assert x.returncode==0,(R/'compile.stderr.log').read_text()
with (R/'run.stdout.log').open('wb') as so,(R/'run.stderr.log').open('wb') as se:
 x=subprocess.run([str(R/'reference.exe')],cwd=R,env=env,stdout=so,stderr=se,timeout=240)
assert x.returncode==0,(x.returncode,(R/'run.stderr.log').read_text())
out=(R/'run.stdout.log').read_text();assert 'PASS 7_PAIRS_ALL_8388608_MANTISSAS' in out
pairs=[]
for line in out.splitlines():
 if line.startswith('PAIR '):
  _,k,lo,hi,n,h=line.split();pairs.append(dict(index=int(k),lower_bits=lo,upper_bits=hi,mantissas=int(n),fnv1a64=h))
assert len(pairs)==7
result=dict(status='FROZEN_PRIVATE_PINNED_RETAINED_AOT_REFERENCE_NOT_NATIVE_CANDIDATE',before=pin(R/'BEFORE_NUMERIC_CANDIDATE.json'),pairs=pairs,samples=7*8388608,stream_steps=4096,ignored_bits_controls=168,all_outputs=pin(R/'all-u23-range-outputs.private.bin'),raw_stream=pin(R/'raw-stream.private.bin'),binary=pin(R/'reference.exe'),stdout=pin(R/'run.stdout.log'),stderr=pin(R/'run.stderr.log'),harness=pin(cpp),source_pins=before['source_pins'],original_generated_bodies_unchanged=True,compilation='One private standalone original generated body harness; no canonical build',accepted_runtime_dependencies_added=0,physical_EE_equivalence='OPEN',provenance=before['provenance'])
(R/'REFERENCE_RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],result=pin(R/'REFERENCE_RESULT.json'),pairs=pairs),indent=2))
