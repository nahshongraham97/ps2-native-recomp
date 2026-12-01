"""One bounded comparison of frozen source reference vs native proposal."""
from pathlib import Path
import hashlib,json,os,subprocess,ctypes,time,shutil
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 assert shutil.disk_usage(R).free>=12*(1<<30)
 assert not (R/'candidate.exe').exists(),'unique run required'
 freeze=json.loads((R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text());assert pin(freeze['reference']['path'])==freeze['reference']
 cpp=R/'candidate.private.cpp'
 cpp.write_text(r'''#include "mka/retail_armory_rocks_motion.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <fstream>
#include <cfenv>
#include <stdexcept>
#include <thread>
#include <windows.h>
using namespace mka::retail;
constexpr auto policy=RetailArmoryRocksMotionPolicy::retained_aot_finite;
float v(std::uint32_t w){return std::bit_cast<float>(w);}std::uint32_t w(float f){return std::bit_cast<std::uint32_t>(f);}
RetailArmoryRockParticle unpack(const std::uint32_t* a){return {static_cast<RetailArmoryRockMode>(a[0]),std::bit_cast<std::int32_t>(a[1]),{v(a[2]),v(a[3]),v(a[4])},{v(a[5]),v(a[6]),v(a[7])},{v(a[8]),v(a[9]),v(a[10])},{v(a[11]),v(a[12]),v(a[13])},{v(a[14]),v(a[15]),v(a[16])},static_cast<RetailArmoryRockPoseStage>(a[17])};}
std::array<std::uint32_t,22> pack(const RetailArmoryRockParticle& p){return {std::uint32_t(p.mode),std::bit_cast<std::uint32_t>(p.bounce_count),w(p.position.x),w(p.position.y),w(p.position.z),w(p.displacement_per_update.x),w(p.displacement_per_update.y),w(p.displacement_per_update.z),w(p.scale.x),w(p.scale.y),w(p.scale.z),w(p.spin_per_update.about_x),w(p.spin_per_update.about_z),w(p.spin_per_update.about_y),w(p.angle_parameters_degrees.about_x),w(p.angle_parameters_degrees.about_z),w(p.angle_parameters_degrees.about_y),std::uint32_t(p.pose_stage)};}
unsigned checks=0;
void require(bool b,const char* text){++checks;if(!b)throw std::runtime_error(text);}
void run(){
 std::ifstream file("reference-cases.private.bin",std::ios::binary);require(bool(file),"open frozen reference");
 std::array<std::uint32_t,42> row;unsigned n=0;
 while(file.read(reinterpret_cast<char*>(row.data()),sizeof(row))){
  NativeRetailRandom random;RetailRandomFailure rf;require(random.seed(1,rf),"seed");for(unsigned i=0;i<row[1];++i)require(bool(random.next(rf)),"skip");
  RetailArmoryRocksMotionFailure f;auto p=unpack(row.data()+2);std::array<std::uint32_t,22> actual{};
  switch(row[0]){
   case 0:{auto r=make_retail_armory_primary_rock(random,policy,f);require(bool(r),"primary");actual=pack(*r);break;}
   case 1:{auto r=make_retail_armory_rock_fragment(p.position,random,policy,f);require(bool(r),"fragment");actual=pack(*r);break;}
   case 2:{auto r=advance_retail_armory_rock_flight(p,random,policy,f);require(bool(r),"flight");actual=pack(r->particle);actual[18]=r->floor_hit;actual[19]=r->removal_threshold_crossed;
    require(w(r->pose.position.x)==actual[2]&&w(r->pose.position.y)==actual[3]&&w(r->pose.position.z)==actual[4],"pose position");break;}
   case 3:{auto r=advance_retail_armory_rock_falling(p,policy,f);require(bool(r),"falling");actual=pack(r->particle);actual[18]=r->floor_hit;actual[19]=r->removal_threshold_crossed;break;}
   case 4:{auto r=advance_retail_armory_rocks_emission_timer(p.position.x,p.position.y,policy,f);require(bool(r),"timer");actual=pack(p);actual[2]=w(r->remaining);actual[19]=r->elapsed;break;}
   case 5:{auto r=sample_retail_armory_rocks_impact_height(p.position.x,random,policy,f);require(bool(r),"impact");actual=pack(p);actual[2]=w(*r);break;}
   default:throw std::runtime_error("case kind");
  }
  actual[20]=row[40];auto next=random.next(rf);require(bool(next),"next");actual[21]=*next;
  for(unsigned i=0;i<22;++i){if(actual[i]!=row[20+i]){std::printf("MISMATCH case%u kind%u field%u got%08X expected%08X\n",n,row[0],i,actual[i],row[20+i]);throw std::runtime_error("frozen reference mismatch");}++checks;}
  ++n;
 }
 require(n==525,"case count");std::printf("PASS reference cases %u\n",n);
}
void refusals(){
 NativeRetailRandom r;RetailRandomFailure rf;RetailArmoryRocksMotionFailure f;require(r.seed(1,rf),"refusal seed");
 auto p=RetailArmoryRockParticle{};p.bounce_count=2;p.scale={1,1,1};
 auto wrong=static_cast<RetailArmoryRocksMotionPolicy>(7);
 require(!make_retail_armory_primary_rock(r,wrong,f)&&f.kind==RetailArmoryRocksMotionError::unbound_policy,"policy refusal");
 require(!make_retail_armory_rock_fragment({v(0x7FC00000),0,0},r,policy,f),"NaN impact refusal");
 require(!make_retail_armory_rock_fragment({v(1),0,0},r,policy,f),"subnormal impact refusal");
 p.mode=RetailArmoryRockMode::falling;require(!advance_retail_armory_rock_flight(p,r,policy,f),"flight mode refusal");p.mode=RetailArmoryRockMode::flight;
 p.bounce_count=3;require(!advance_retail_armory_rock_flight(p,r,policy,f),"bounce domain refusal");p.bounce_count=2;
 p.position.x=v(0x7F7FFFFF);p.displacement_per_update.x=v(0x7F7FFFFF);require(!advance_retail_armory_rock_flight(p,r,policy,f)&&f.kind==RetailArmoryRocksMotionError::numeric_bounds,"finite sum bounds refusal");
 require(r.next(rf)==4194449u,"refusals before entropy");
 NativeRetailRandom foreign;bool rejected=false;std::thread t([&]{RetailArmoryRocksMotionFailure tf;auto result=make_retail_armory_primary_rock(foreign,policy,tf);rejected=!result&&tf.kind==RetailArmoryRocksMotionError::random&&tf.random.random.kind==RetailRandomError::wrong_thread;});t.join();require(rejected,"thread refusal");
}
int main(){if(!SetProcessAffinityMask(GetCurrentProcess(),0xF0))return 2;std::puts("NATIVE_ARMORY_ROCKS_MOTION_READY");try{
 for(int mode:{FE_TONEAREST,FE_DOWNWARD,FE_UPWARD}){require(std::fesetround(mode)==0,"rounding mode");run();}refusals();
 std::printf("PASS retained-AOT motion policy checks %u\n",checks);return 0;
 }catch(const std::exception&e){std::fprintf(stderr,"FAIL %s\n",e.what());return 1;}}
''')
 files=[R/'proposal/runtime/include/mka/retail_armory_rocks_motion.hpp',R/'proposal/runtime/src/native/retail_armory_rocks_motion.cpp',F/'runtime/src/native/retail_armory_rocks_random.cpp',F/'runtime/src/native/retail_random.cpp',F/'runtime/include/mka/retail_armory_rocks_random.hpp',F/'runtime/include/mka/retail_random.hpp',cpp,CC,R/'reference-cases.private.bin']
 pins=[pin(x)for x in files]
 env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','')
 commands=[]
 args=[CC,'-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(R/'proposal/runtime/include'),'-I'+str(F/'runtime/include'),cpp,files[1],files[2],files[3],'-o',R/'candidate.exe']
 for name,argv in [('candidate-compile',args),('candidate-run',[R/'candidate.exe'])]:
  t=time.perf_counter();p=subprocess.Popen(list(map(str,argv)),cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0xF0);a,b=p.communicate(timeout=120)
  (R/(name+'.stdout.log')).write_bytes(a);(R/(name+'.stderr.log')).write_bytes(b);commands.append(dict(argv=list(map(str,argv)),exit=p.returncode,seconds=time.perf_counter()-t,stdout=pin(R/(name+'.stdout.log')),stderr=pin(R/(name+'.stderr.log'))))
  if p.returncode:break
 assert all(pin(x['path'])==x for x in pins)
 result=dict(status='PASS'if commands[-1]['exit']==0 and len(commands)==2 else'FAILED',scope='525 frozen retained-AOT numeric projections in three host rounding modes. Next-word stream position proves declared draw consumption against pinned independent seed1 stream, not an instrumented native counter. Full basis, effects and physical EE equivalence OPEN.',source_pins=pins,reference_freeze=pin(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),commands=commands,controller=pin(__file__),binary=pin(R/'candidate.exe')if(R/'candidate.exe').exists()else None,canonical_edits=0)
 (R/'MOTION_COMPARISON_RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
