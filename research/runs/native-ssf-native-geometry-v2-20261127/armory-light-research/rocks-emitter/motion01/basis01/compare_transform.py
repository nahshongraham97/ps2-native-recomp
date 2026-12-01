"""Bounded full-basis proposal comparison, frozen independent inputs/outputs."""
from pathlib import Path
import hashlib,json,os,subprocess,ctypes,time,shutil
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 assert shutil.disk_usage(R).free>=12*(1<<30)
 assert not(R/'candidate.exe').exists(),'preserve history'
 freeze=json.loads((R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text());assert pin(freeze['raw_reference']['path'])==freeze['raw_reference']
 cpp=R/'candidate.private.cpp';cpp.write_text(r'''#include "mka/retail_armory_rocks_transform.hpp"
#include <array>
#include <bit>
#include <cstdio>
#include <fstream>
#include <cfenv>
#include <stdexcept>
#include <windows.h>
using namespace mka::retail;
float v(std::uint32_t x){return std::bit_cast<float>(x);}std::uint32_t w(float x){return std::bit_cast<std::uint32_t>(x);}
unsigned checks=0;
void require(bool b,const char* s){++checks;if(!b)throw std::runtime_error(s);}
void run(){
 std::ifstream file("full-basis-reference.private.bin",std::ios::binary);require(bool(file),"reference file");std::array<std::uint32_t,23> row;unsigned count=0;
 while(file.read(reinterpret_cast<char*>(row.data()),sizeof(row))){
  RetailArmoryRockPoseIntent pose{static_cast<RetailArmoryRockPoseStage>(row[0]),{v(row[1]),v(row[2]),v(row[3])},{v(row[4]),v(row[5]),v(row[6])},{v(row[7]),v(row[8]),v(row[9])}};
  RetailArmoryRocksMotionFailure f;auto result=evaluate_retail_armory_rock_pose(pose,RetailArmoryRocksMotionPolicy::retained_aot_finite,f);
  if(!result){std::printf("REFUSAL case%u %d %s\n",count,int(f.kind),f.operation);throw std::runtime_error("valid reference pose refused");}
  const auto&a=result->affine;const std::array<std::uint32_t,13> out{w(a.right.x),w(a.right.y),w(a.right.z),w(a.up.x),w(a.up.y),w(a.up.z),w(a.at.x),w(a.at.y),w(a.at.z),w(a.translation.x),w(a.translation.y),w(a.translation.z),result->properties};
  for(unsigned i=0;i<13;++i){if(out[i]!=row[10+i]){std::printf("MISMATCH case%u field%u got%08X ref%08X angles%08X %08X %08X\n",count,i,out[i],row[10+i],row[7],row[8],row[9]);throw std::runtime_error("frozen full basis mismatch");}++checks;}
  ++count;
 }
 require(count==5547,"reference case count");std::printf("PASS full basis cases %u\n",count);
}
int main(){if(!SetProcessAffinityMask(GetCurrentProcess(),0xF0))return 2;std::puts("NATIVE_ARMORY_ROCKS_TRANSFORM_READY");try{
 for(int mode:{FE_TONEAREST,FE_DOWNWARD,FE_UPWARD}){require(std::fesetround(mode)==0,"rounding mode");run();}
 RetailArmoryRockPoseIntent pose{RetailArmoryRockPoseStage::scaled_euler,{},{1,1,1},{20000,0,0}};RetailArmoryRocksMotionFailure f;
 require(!evaluate_retail_armory_rock_pose(pose,RetailArmoryRocksMotionPolicy::retained_aot_finite,f)&&f.kind==RetailArmoryRocksMotionError::unadmitted_domain,"large angle named refusal");
 pose.angle_parameters_degrees={v(1),0,0};require(!evaluate_retail_armory_rock_pose(pose,RetailArmoryRocksMotionPolicy::retained_aot_finite,f),"subnormal refusal");
 std::printf("PASS retained-AOT transform policy checks %u\n",checks);return 0;
 }catch(const std::exception&e){std::fprintf(stderr,"FAIL %s\n",e.what());return 1;}}
''')
 src=R/'proposal/runtime/src/native/retail_armory_rocks_transform.cpp';header=R/'proposal/runtime/include/mka/retail_armory_rocks_transform.hpp'
 pins=[pin(x)for x in [src,header,cpp,CC,R/'full-basis-reference.private.bin']]
 env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','')
 commands=[]
 argv=[CC,'-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(R/'proposal/runtime/include'),'-I'+str(R.parent/'proposal/runtime/include'),'-I'+str(F/'runtime/include'),cpp,src,'-o',R/'candidate.exe']
 for name,args in [('candidate-compile',argv),('candidate-run',[R/'candidate.exe'])]:
  t=time.perf_counter();p=subprocess.Popen(list(map(str,args)),cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0xF0);a,b=p.communicate(timeout=120);(R/(name+'.stdout.log')).write_bytes(a);(R/(name+'.stderr.log')).write_bytes(b);commands.append(dict(argv=list(map(str,args)),exit=p.returncode,seconds=time.perf_counter()-t,stdout=pin(R/(name+'.stdout.log')),stderr=pin(R/(name+'.stderr.log'))));
  if p.returncode:break
 assert all(pin(x['path'])==x for x in pins)
 result=dict(status='PASS'if len(commands)==2 and commands[-1]['exit']==0 else'FAILED_RETAINED_ATTEMPT',inputs=pins,source_reference=pin(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),commands=commands,controller=pin(__file__),binary=pin(R/'candidate.exe')if(R/'candidate.exe').exists()else None,scope='Full157F40/158050 semantic12XYZ+native2mathpropertybits, retainedAOTpolicy only; physicalEE and sourcecache/padding excluded.',canonical_edits=0)
 (R/'TRANSFORM_COMPARISON_RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],receipt=pin(R/'TRANSFORM_COMPARISON_RESULT.json')),indent=2))
if __name__=='__main__':main()
