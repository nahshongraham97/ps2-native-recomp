"""One private compile/run of the closed rocks mapping against frozen outputs."""
from pathlib import Path
import hashlib,json,os,subprocess,shutil,ctypes,time
R=Path(__file__).resolve().parent;D=R/'candidate-run01'
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
BACK=P/'external/forks/ps2-native-recomp-backup-20261110';CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 assert not D.exists(),'Retain first attempt; no overwriting.'
 assert shutil.disk_usage(R).free>=12*(1<<30);D.mkdir();(D/'temp').mkdir()
 freeze=json.loads((R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_bytes());assert pin(freeze['vector']['path'])==freeze['vector']
 ref=(R/'probe.private.cpp').read_text();support=ref[:ref.index('__attribute__((noinline)) float mul32')]
 (D/'reference_support.private.inc').write_text(support)
 driver=r'''
#include "reference_support.private.inc"
#include "mka/retail_armory_rocks_random.hpp"
#include <thread>
using namespace mka::retail;
using Adapter=RetailArmoryRocksRandomAdapter;
using Error=RetailArmoryRocksRandomError;
constexpr auto policy=RetailArmoryRocksRandomPolicy::pinned_aot_finite;
unsigned checks=0;
void require(bool ok,const char* s){++checks;if(!ok)throw std::runtime_error(s);}
int work(int argc,char**argv){
 require(argc==2,"reference file argument");require(SetProcessAffinityMask(GetCurrentProcess(),0xF0)!=0,"affinity");
 require(std::fesetround(FE_TONEAREST)==0,"nearest rounding");std::puts("ROCKS_CLOSED_RANDOM_READY");std::fflush(stdout);
 struct Pair{Adapter adapter;std::uint32_t amplitude;};
 const Pair pairs[]={{Adapter::offset,0x3D4CCCCD},{Adapter::offset,0x3E4CCCCD},{Adapter::offset,0x3ECCCCCD},{Adapter::offset,0x3F000000},{Adapter::offset,0x3F19999A},{Adapter::offset,0x41200000},{Adapter::offset,0x41700000},{Adapter::offset,0x41A00000},{Adapter::nonnegative,0x3DCCCCCD},{Adapter::nonnegative,0x3E4CCCCD},{Adapter::nonnegative,0x40400000},{Adapter::nonnegative,0x40840000},{Adapter::nonnegative,0x41200000}};
 std::ifstream input(argv[1],std::ios::binary);require(bool(input),"frozen reference open");
 std::uint32_t expected_samples[13][4]{};unsigned pair_index=0;std::uint64_t total=0;
 for(const auto p:pairs){unsigned mismatches=0;
  for(std::uint32_t u=0;u<65536;++u){std::uint32_t expected{};input.read(reinterpret_cast<char*>(&expected),4);require(bool(input),"reference size");
   RetailArmoryRocksRandomFailure f;auto got=map_retail_armory_rocks_random_word(p.adapter,std::bit_cast<float>(p.amplitude),u,policy,f);
   require(bool(got)&&f.kind==Error::none,"admitted source pair");
   if(std::bit_cast<std::uint32_t>(*got)!=expected){if(mismatches<6)std::printf("DIFF %u %08X %u %08X %08X\n",p.adapter==Adapter::offset,p.amplitude,u,expected,std::bit_cast<std::uint32_t>(*got));++mismatches;}
   int sample_index=-1;if(u==0)sample_index=0;else if(u==1)sample_index=1;else if(u==32768)sample_index=2;else if(u==65535)sample_index=3;
   if(sample_index>=0){expected_samples[pair_index][sample_index]=expected;auto high=map_retail_armory_rocks_random_word(p.adapter,std::bit_cast<float>(p.amplitude),u|0xA5A50000u,policy,f);require(high&&std::bit_cast<std::uint32_t>(*high)==expected,"high16 ignored");}
  }
  total+=mismatches;std::printf("PAIR %u %08X %u\n",p.adapter==Adapter::offset,p.amplitude,mismatches);++pair_index;
 }
 require(input.peek()==std::char_traits<char>::eof(),"no trailing reference values");
 unsigned zero_controls=0;
 for(const bool offset:{false,true})for(const std::uint32_t a:{0u,0x80000000u})for(const std::uint32_t word:{0u,65535u,0xA5A50000u,0xFFFFFFFFu}){
  const auto expected=reference::eval(offset,a,word);RetailArmoryRocksRandomFailure f;
  auto got=map_retail_armory_rocks_random_word(offset?Adapter::offset:Adapter::nonnegative,std::bit_cast<float>(a),word,policy,f);
  require(got&&std::bit_cast<std::uint32_t>(*got)==expected,"signed zero reference bits");++zero_controls;
 }
 require(std::fesetround(FE_DOWNWARD)==0,"downward rounding");pair_index=0;
 for(const auto p:pairs){unsigned i=0;for(const auto u:{0u,1u,32768u,65535u}){RetailArmoryRocksRandomFailure f;auto got=map_retail_armory_rocks_random_word(p.adapter,std::bit_cast<float>(p.amplitude),u,policy,f);require(got&&std::bit_cast<std::uint32_t>(*got)==expected_samples[pair_index][i++],"host rounding independence");}++pair_index;}
 require(std::fesetround(FE_TONEAREST)==0,"restore rounding");
 NativeRetailRandom sampled,control;RetailRandomFailure rf;
 require(sampled.seed(0x12345678,rf)&&control.seed(0x12345678,rf),"shared random controls seed");
 unsigned sampling_controls=0;
 for(const auto adapter:{Adapter::offset,Adapter::nonnegative})for(const auto a:{0u,0x80000000u}){
  RetailArmoryRocksRandomFailure f;auto got=sample_retail_armory_rocks_random(sampled,adapter,std::bit_cast<float>(a),policy,f);require(got&&std::bit_cast<std::uint32_t>(*got)==0,"zero amplitude sample");
  require(bool(control.next(rf)),"manual one draw");auto after=sampled.next(rf),expected=control.next(rf);require(after&&expected&&*after==*expected,"zero consumes exactly one shared draw");++sampling_controls;
 }
 struct Refusal{Adapter adapter;std::uint32_t a;RetailArmoryRocksRandomPolicy p;Error error;};
 const Refusal refusals[]={{Adapter::offset,0x7F800000,policy,Error::invalid_value},{Adapter::offset,0xFF800000,policy,Error::invalid_value},{Adapter::offset,0x7FC00001,policy,Error::invalid_value},{Adapter::offset,1u,policy,Error::invalid_value},{Adapter::offset,0xBF800000,policy,Error::negative_amplitude},{Adapter::offset,0x3F800000,policy,Error::unadmitted_amplitude},{Adapter::nonnegative,0x41700000,policy,Error::unadmitted_amplitude},{static_cast<Adapter>(99),0u,policy,Error::invalid_adapter},{Adapter::offset,0u,static_cast<RetailArmoryRocksRandomPolicy>(99),Error::unbound_policy}};
 for(const auto r:refusals){RetailArmoryRocksRandomFailure f;auto got=sample_retail_armory_rocks_random(sampled,r.adapter,std::bit_cast<float>(r.a),r.p,f);require(!got&&f.kind==r.error,"named parameter refusal");auto a=sampled.next(rf),b=control.next(rf);require(a&&b&&*a==*b,"refusal consumes no draw");}
 RetailArmoryRocksRandomFailure thread_failure;std::optional<float> thread_result;
 std::thread t([&]{thread_result=sample_retail_armory_rocks_random(sampled,Adapter::offset,std::bit_cast<float>(0x3F000000u),policy,thread_failure);});t.join();
 require(!thread_result&&thread_failure.kind==Error::random&&thread_failure.random.kind==RetailRandomError::wrong_thread,"wrong thread random refusal");
 auto after=sampled.next(rf),expected=control.next(rf);require(after&&expected&&*after==*expected,"wrong thread consumes no draw");
 std::printf("TOTAL 851968 MISMATCHES %llu ZERO_REFERENCE %u ZERO_SAMPLING %u REFUSALS 9 ROUNDING_CONTROLS 52 CHECKS %u\n",static_cast<unsigned long long>(total),zero_controls,sampling_controls,checks);
 require(total==0,"independent frozen adapter outputs");return 0;
}
int main(int argc,char**argv){try{return work(argc,argv);}catch(const std::exception&e){std::fprintf(stderr,"CLOSED_RANDOM_ASSERTION: %s\n",e.what());return 1;}}
'''
 cpp=D/'candidate_driver.private.cpp';cpp.write_text(driver)
 proposal=R/'proposal/runtime';header=proposal/'include/mka/retail_armory_rocks_random.hpp';impl=proposal/'src/native/retail_armory_rocks_random.cpp';rng=F/'runtime/src/native/retail_random.cpp'
 source_pins=[pin(p)for p in [header,impl,rng,F/'runtime/include/mka/retail_random.hpp',BACK/'runtime/include/ps2/cpu.hpp',BACK/'runtime/include/ps2/fpu.hpp',CC,cpp,D/'reference_support.private.inc']]
 env=os.environ.copy();env.update(TEMP=str(D/'temp'),TMP=str(D/'temp'),TMPDIR=str(D/'temp'),CLANG_MODULE_CACHE_PATH=str(D/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','')
 commands=[]
 def run(args,name):
  t=time.perf_counter();p=subprocess.Popen([str(x)for x in args],cwd=D,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0xF0)
  out,err=p.communicate(timeout=120);(D/(name+'.stdout.log')).write_bytes(out);(D/(name+'.stderr.log')).write_bytes(err)
  commands.append(dict(argv=[str(x)for x in args],exit=p.returncode,seconds=time.perf_counter()-t,affinity='0xF0',stdout=pin(D/(name+'.stdout.log')),stderr=pin(D/(name+'.stderr.log'))));return p.returncode,out
 argv=[CC,'--target=x86_64-w64-windows-gnu','-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(proposal/'include'),'-I'+str(F/'runtime/include'),'-I'+str(BACK/'runtime/include'),cpp,impl,rng,'-o',D/'candidate.exe']
 code,out=run(argv,'compile')
 if code==0:code,out=run([D/'candidate.exe',freeze['vector']['path']],'run')
 assert all(pin(p['path'])==p for p in source_pins)
 assert pin(freeze['vector']['path'])==freeze['vector']
 result=dict(status='PASS_CLOSED_ADAPTER_POLICY'if code==0 else'FAILED_PRIVATE_CANDIDATE',reference_freeze=pin(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),source_pins=source_pins,commands=commands,binary=pin(D/'candidate.exe')if(D/'candidate.exe').exists()else None,result_stdout=out.decode(errors='replace'),canonical_edits=0,physical_EE_equivalence='OPEN',whole_function_admission='OPEN',source_program_execution=False,production_candidate_has_no_PS2_dependency=True)
 (D/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],receipt=pin(D/'RESULT.json'),output=out.decode(errors='replace')),indent=2))
if __name__=='__main__':main()
