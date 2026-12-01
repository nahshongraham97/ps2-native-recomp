"""One bounded native smoke comparison, max one CPU, no original runtime."""
from pathlib import Path
import hashlib,json,os,subprocess,ctypes,time,shutil
R=Path(__file__).resolve().parent;E=R.parent;MODEL=E/'model01'
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):
 p=Path(p);h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(1<<20):h.update(b)
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())
def main():
 assert shutil.disk_usage(R).free>=12*(1<<30)
 assert not(R/'candidate.exe').exists(),'preserve prior run'
 fr=json.loads((MODEL/'reference05/REFERENCE_RESULT.json').read_text());assert pin(fr['all_outputs']['path'])==fr['all_outputs'];small=json.loads((R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text());assert pin(small['raw']['path'])==small['raw']
 cpp=R/'candidate.private.cpp';cpp.write_text(r'''#include "mka/retail_armory_smoke_program.hpp"
#include <array>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <cfenv>
#include <stdexcept>
#include <thread>
#include <windows.h>
using namespace mka::retail;
constexpr auto policy=RetailArmorySmokeNumericPolicy::retained_aot_finite;
float v(std::uint32_t x){return std::bit_cast<float>(x);}std::uint32_t w(float x){return std::bit_cast<std::uint32_t>(x);}
std::uint64_t checks=0;
void require(bool b,const char* message){++checks;if(!b)throw std::runtime_error(message);}
RetailArmorySmokeParticle unpack(const std::uint32_t*a){return {{v(a[0]),v(a[1]),v(a[2])},{v(a[3]),v(a[4]),v(a[5])},v(a[6]),v(a[7]),v(a[8]),{a[9],a[10],a[11],a[12]},a[13]};}
std::array<std::uint32_t,15> pack(const RetailArmorySmokeParticle&p){return {w(p.position.x),w(p.position.y),w(p.position.z),w(p.velocity.x),w(p.velocity.y),w(p.velocity.z),w(p.size),w(p.rotation),w(p.age),p.rgba[0],p.rgba[1],p.rgba[2],p.rgba[3],p.uv_frame,0};}
std::array<std::uint32_t,15> pack(const RetailArmorySmokeEmitterProgress&p){return {w(p.emitted_time),w(p.elapsed),w(p.emission_carry),w(p.chosen_duration),p.emitted_particles,p.completed_repeats,p.inactive,p.emission_started,0,0,0,0,0,0,0};}
void ranges(){
 std::ifstream input("../model01/reference05/all-u23-range-outputs.private.bin",std::ios::binary);require(bool(input),"range reference file");std::array<std::uint32_t,16384> block{};std::uint64_t total=0;
 for(unsigned pair=0;pair<7;++pair){for(unsigned base=0;base<0x800000u;base+=block.size()){
  require(bool(input.read(reinterpret_cast<char*>(block.data()),sizeof(block))),"range block");
  for(unsigned i=0;i<block.size();++i){RetailArmorySmokeProgramFailure failure;auto result=map_retail_armory_smoke_range(static_cast<RetailArmorySmokeRange>(pair),base+i,policy,failure);
   if(!result||w(*result)!=block[i]){std::printf("RANGE_MISMATCH pair%u unit%u native%08X ref%08X\n",pair,base+i,result?w(*result):0,block[i]);throw std::runtime_error("source range mismatch");}++total;++checks;
  }
 }std::printf("PASS exhaustive smoke pair %u\n",pair);}
 require(total==58720256ull,"range count");
}
void small_cases(){std::ifstream input("small-reference.private.bin",std::ios::binary);require(bool(input),"small reference file");std::array<std::uint32_t,35> row;unsigned count=0;
 while(input.read(reinterpret_cast<char*>(row.data()),sizeof(row))){NativeRetailFxRandom random;RetailFxRandomFailure rf;for(unsigned i=0;i<row[1];++i)require(bool(random.next_unit_mantissa(rf)),"stream skip");RetailArmorySmokeProgramFailure failure;std::array<std::uint32_t,15> actual{};
  if(row[0]==0){auto result=make_retail_armory_smoke_particle({v(row[2]),v(row[3]),v(row[4])},random,policy,failure);require(bool(result),"particle creation");actual=pack(*result);}
  else if(row[0]==1){auto result=advance_retail_armory_smoke_particle(unpack(row.data()+2),v(row[16]),policy,failure);require(bool(result),"old particle update");actual=pack(result->particle);actual[14]=result->kill;}
  else if(row[0]==2){RetailArmorySmokeEmitterProgress p{v(row[2]),v(row[3]),v(row[4]),v(row[5]),row[6],row[7],row[8]!=0,row[9]!=0};auto result=advance_retail_armory_smoke_emission(p,v(row[16]),12u-(row[10]%13u),policy,failure);require(bool(result),"emission progress");actual=pack(result->emitter);actual[8]=result->requested_particles;require(result->emission_finished==(result->emitter.elapsed>=2),"finished semantic");}
  else if(row[0]==3){auto result=reset_retail_armory_smoke_emitter({},random,policy,failure);require(bool(result),"reset");actual=pack(*result);}
  else throw std::runtime_error("small kind");
  for(unsigned i=0;i<15;++i){if(actual[i]!=row[17+i]){std::printf("SMALL_MISMATCH case%u kind%u field%u native%08X ref%08X\n",count,row[0],i,actual[i],row[17+i]);throw std::runtime_error("source small mismatch");}++checks;}
  auto next=random.next_unit_mantissa(rf);require(next&&*next==row[34],"shared draw stream position");++count;
 }require(count==728,"small case count");std::printf("PASS small smoke cases %u\n",count);}
void controls(){RetailArmorySmokeProgramFailure failure;
 NativeRetailFxRandom random;require(!sample_retail_armory_smoke_range(static_cast<RetailArmorySmokeRange>(7),random,policy,failure),"unknown range refusal");require(!make_retail_armory_smoke_particle({v(1),0,0},random,policy,failure),"subnormal origin refusal");require(!make_retail_armory_smoke_particle({v(0x7FC00000),0,0},random,policy,failure),"NaN origin refusal");
 std::ifstream raw("../model01/reference05/raw-stream.private.bin",std::ios::binary);std::array<std::uint32_t,3> first;require(bool(raw.read(reinterpret_cast<char*>(first.data()),sizeof(first))),"raw first");RetailFxRandomFailure rf;require(random.next_unit_mantissa(rf)==first[1],"input refusals before entropy");
 NativeRetailFxRandom thread_owner;bool wrong=false;std::thread t([&]{RetailArmorySmokeProgramFailure f;wrong=!make_retail_armory_smoke_particle({},thread_owner,policy,f)&&f.kind==RetailArmorySmokeProgramError::random&&f.random.kind==RetailFxRandomError::wrong_thread;});t.join();require(wrong,"wrong thread refusal");
 for(unsigned pair=0;pair<7;++pair)for(unsigned unit:{0u,1u,2u,0x3fffffu,0x400000u,0x7ffffeu,0x7fffffu}){require(std::fesetround(FE_TONEAREST)==0,"nearest control");auto expected=map_retail_armory_smoke_range(static_cast<RetailArmorySmokeRange>(pair),unit,policy,failure);for(int mode:{FE_DOWNWARD,FE_UPWARD}){require(std::fesetround(mode)==0,"rounding control");auto got=map_retail_armory_smoke_range(static_cast<RetailArmorySmokeRange>(pair),unit,policy,failure);require(got&&expected&&w(*got)==w(*expected),"integer map rounding independence");}}
}
int main(){if(!SetProcessAffinityMask(GetCurrentProcess(),0x10))return 2;std::puts("NATIVE_ARMORY_SMOKE_PROGRAM_READY");try{ranges();for(int mode:{FE_TONEAREST,FE_DOWNWARD,FE_UPWARD}){require(std::fesetround(mode)==0,"rounding mode");small_cases();}controls();std::printf("PASS retained-AOT smoke program checks %llu\n",static_cast<unsigned long long>(checks));return 0;}catch(const std::exception&e){std::fprintf(stderr,"FAIL %s\n",e.what());return 1;}}
''')
 sources=[R/'proposal/runtime/src/native/retail_armory_smoke_program.cpp',F/'runtime/src/native/retail_fx_random.cpp'];pins=[pin(x)for x in sources+[R/'proposal/runtime/include/mka/retail_armory_smoke_program.hpp',F/'runtime/include/mka/retail_fx_random.hpp',CC,cpp,Path(fr['all_outputs']['path']),Path(small['raw']['path'])]]
 env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','');commands=[]
 for name,args in [('candidate-compile',[CC,'-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(R/'proposal/runtime/include'),'-I'+str(F/'runtime/include'),cpp,*sources,'-o',R/'candidate.exe']),('candidate-run',[R/'candidate.exe'])]:
  t=time.perf_counter();p=subprocess.Popen(list(map(str,args)),cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0x10);a,b=p.communicate(timeout=180);(R/(name+'.stdout.log')).write_bytes(a);(R/(name+'.stderr.log')).write_bytes(b);commands.append(dict(argv=list(map(str,args)),exit=p.returncode,seconds=time.perf_counter()-t,affinity='0x10',stdout=pin(R/(name+'.stdout.log')),stderr=pin(R/(name+'.stderr.log'))));
  if p.returncode:break
 assert all(pin(x['path'])==x for x in pins)
 result=dict(status='PASS'if len(commands)==2 and commands[-1]['exit']==0 else'FAILED_RETAINED_ATTEMPT',inputs=pins,original_range_reference=pin(MODEL/'reference05/REFERENCE_RESULT.json'),original_small_reference=pin(R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),commands=commands,controller=pin(__file__),binary=pin(R/'candidate.exe')if(R/'candidate.exe').exists()else None,scope='Fixed7rangesall58720256mantissas;728literal/original numericprojections×3hostroundmodes; no physicalEE/wholeFX claim.',canonical_edits=0)
 (R/'SMOKE_COMPARISON_RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],receipt=pin(R/'SMOKE_COMPARISON_RESULT.json'))))
if __name__=='__main__':main()
