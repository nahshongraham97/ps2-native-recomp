"""Bounded max-one-CPU comparison against frozen full original26DD20."""
from pathlib import Path
import hashlib,json,os,subprocess,ctypes,time,shutil
R=Path(__file__).resolve().parent;E=R.parent.parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):
 p=Path(p);h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(1<<20):h.update(b)
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())
def main():
 assert shutil.disk_usage(R).free>=12*(1<<30)
 assert not(R/'candidate.exe').exists(),'preserve priorrun'
 freeze=json.loads((R/'ROTATION_REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text());assert pin(freeze['phase_reference']['path'])==freeze['phase_reference'];assert pin(freeze['samples']['path'])==freeze['samples']
 cpp=R/'candidate.private.cpp';cpp.write_text(r'''#include "mka/retail_armory_smoke_rotation.hpp"
#include <array>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <cfenv>
#include <stdexcept>
#include <windows.h>
using namespace mka::retail;
constexpr auto policy=RetailArmorySmokeNumericPolicy::retained_aot_finite;
std::uint64_t checks=0;
void require(bool b,const char* msg){++checks;if(!b)throw std::runtime_error(msg);}
void compare(std::uint32_t angle,std::uint32_t sine,std::uint32_t cosine){RetailArmorySmokeProgramFailure f;auto r=evaluate_retail_armory_smoke_rotation(std::bit_cast<float>(angle),policy,f);if(!r||std::bit_cast<std::uint32_t>(r->sine)!=sine||std::bit_cast<std::uint32_t>(r->cosine)!=cosine){std::printf("MISMATCH angle%08X sine%08X/%08X cos%08X/%08X error%d %s\n",angle,r?std::bit_cast<std::uint32_t>(r->sine):0,sine,r?std::bit_cast<std::uint32_t>(r->cosine):0,cosine,int(f.kind),f.operation);throw std::runtime_error("original26DD20 mismatch");}checks+=2;}
void run(){std::ifstream file("all-phases-reference.private.bin",std::ios::binary);require(bool(file),"phasefile");std::array<std::uint32_t,4> row;unsigned n=0;while(file.read(reinterpret_cast<char*>(row.data()),sizeof(row))){compare(row[0],row[2],row[3]);compare(row[1],row[2],row[3]);++n;}require(n==1048576,"allphasecount");
 std::ifstream samples("sampled-angles-reference.private.bin",std::ios::binary);require(bool(samples),"samplefile");std::array<std::uint32_t,3> item;n=0;while(samples.read(reinterpret_cast<char*>(item.data()),sizeof(item))){compare(item[0],item[1],item[2]);++n;}require(n==4107,"samplecount");std::printf("PASS all1048576phaseintervals bothends plus4107angles\n");}
int main(){if(!SetProcessAffinityMask(GetCurrentProcess(),0x10))return 2;std::puts("NATIVE_ARMORY_SMOKE_ROTATION_READY");try{for(int mode:{FE_TONEAREST,FE_DOWNWARD,FE_UPWARD}){require(std::fesetround(mode)==0,"roundmode");run();}
 RetailArmorySmokeProgramFailure f;for(auto angle:{0xBF800000u,0x40C90FDAu,0x7FC00000u,0x7F800000u,1u})require(!evaluate_retail_armory_smoke_rotation(std::bit_cast<float>(angle),policy,f),"outsideangle refuses");require(!evaluate_retail_armory_smoke_rotation(0,static_cast<RetailArmorySmokeNumericPolicy>(7),f),"unboundpolicy refuses");std::printf("PASS retained-AOT smoke rotation checks %llu\n",static_cast<unsigned long long>(checks));return 0;}catch(const std::exception&e){std::fprintf(stderr,"FAIL %s\n",e.what());return 1;}}
''')
 src=R/'proposal/runtime/src/native/retail_armory_smoke_rotation.cpp';head=R/'proposal/runtime/include/mka/retail_armory_smoke_rotation.hpp';pins=[pin(x)for x in [src,head,R.parent/'proposal/runtime/include/mka/retail_armory_smoke_program.hpp',CC,cpp,Path(freeze['phase_reference']['path']),Path(freeze['samples']['path'])]]
 env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','');commands=[]
 for name,args in [('candidate-compile',[CC,'-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(R/'proposal/runtime/include'),'-I'+str(R.parent/'proposal/runtime/include'),'-I'+str(F/'runtime/include'),cpp,src,'-o',R/'candidate.exe']),('candidate-run',[R/'candidate.exe'])]:
  t=time.perf_counter();p=subprocess.Popen(list(map(str,args)),cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0x10);a,b=p.communicate(timeout=180);(R/(name+'.stdout.log')).write_bytes(a);(R/(name+'.stderr.log')).write_bytes(b);commands.append(dict(argv=list(map(str,args)),exit=p.returncode,seconds=time.perf_counter()-t,affinity='0x10',stdout=pin(R/(name+'.stdout.log')),stderr=pin(R/(name+'.stderr.log'))));
  if p.returncode:break
 assert all(pin(x['path'])==x for x in pins)
 result=dict(status='PASS'if len(commands)==2 and commands[-1]['exit']==0 else'FAILED_RETAINED_ATTEMPT',inputs=pins,original_reference=pin(R/'ROTATION_REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),commands=commands,binary=pin(R/'candidate.exe')if(R/'candidate.exe').exists()else None,controller=pin(__file__),scope='Fullunchanged26DD20,1048576phases bothboundaryangles+4107sourceangles,threehostroundmodes. RetainedAOTpolicy only,physicalEE OPEN.',canonical_edits=0)
 (R/'ROTATION_COMPARISON_RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],receipt=pin(R/'ROTATION_COMPARISON_RESULT.json'))))
if __name__=='__main__':main()
