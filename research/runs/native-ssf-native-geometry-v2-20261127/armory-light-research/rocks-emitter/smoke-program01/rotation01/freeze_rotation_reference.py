"""All reachable fixed smoke rotation phases, full unchanged26DD20 reference."""
from pathlib import Path
import hashlib,json,struct,re,os,subprocess,ctypes,time,shutil
R=Path(__file__).resolve().parent;E=R.parent.parent
OLD=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\frame-consumer03')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');B=P/'external/forks/ps2-native-recomp-backup-20261110'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):
 p=Path(p);h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(1<<20):h.update(b)
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())
def main():
 assert shutil.disk_usage(R).free>=12*(1<<30)
 assert not(R/'reference.exe').exists(),'preserve priorrun'
 elf=P/'research/inputs/SLUS_214.10';raw=elf.read_bytes();assert pin(elf)['sha256']=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
 eh=struct.unpack_from('<16sHHIIIIIHHHHHH',raw);segments=[]
 for i in range(eh[10]):
  h=struct.unpack_from('<8I',raw,eh[5]+i*eh[9]);
  if h[0]==1:segments.append(dict(offset=h[1],vaddr=h[2],filesz=h[4],memsz=h[5]))
 def original(a,n):
  s=next(s for s in segments if s['vaddr']<=a and a+n<=s['vaddr']+s['filesz']);o=s['offset']+a-s['vaddr'];return raw[o:o+n]
 ins=json.loads((OLD/'ins_0026dd20.json').read_text(encoding='utf-8-sig'));meta=json.loads((OLD/'meta_0026dd20.json').read_text(encoding='utf-8-sig'));assert not ins['has_more'];assert all(bytes.fromhex(w['bytes'])==original(int(w['address'],16),4)for w in ins['items'])
 start=int(meta['body_start'],16);end=int(meta['body_end'],16)+1;assert len(ins['items'])*4==end-start
 sources=[]
 for p in (B/'generated/mkarmageddon').glob('unit_*.cpp'):
  s=p.read_text();label='L_0026DD20:'
  if label in s:
   at=s.index(label);after=[m.start()for m in re.finditer(r'\nL_([0-9A-F]{8}):',s[at:])if int(m.group(1),16)>=end];assert after;body=s[at:at+after[0]];sources.append((p,body))
 assert len(sources)==1;p,body=sources[0];(R/'26dd20.aot.private.inc').write_text(body)
 cpp=r'''// PRIVATE retained-AOT reference, unchanged body; no native candidate.
#include <array>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <stdexcept>
#include <windows.h>
#include "ps2/cpu.hpp"
#include "ps2/fpu.hpp"
using namespace ps2;
std::array<std::uint32_t,2> result;
void set32(Reg128&r,std::uint32_t x){r.sd[0]=static_cast<std::int32_t>(x);}
void st32(std::uint32_t address,std::uint32_t value){if(address==0x2000)result[0]=value;else if(address==0x2004)result[1]=value;else throw std::runtime_error("rotation write");}
void original(Cpu&c){
#include "26dd20.aot.private.inc"
}
std::uint32_t phase(std::uint32_t angle){std::uint32_t flags=0;return fp::cvt_w_s(fp::ee::mul(flags,0x4822F983,angle));}
std::array<std::uint32_t,2> eval(std::uint32_t angle){Cpu c{};c.f[12]=angle;set32(c.r[4],0x2004);set32(c.r[5],0x2000);set32(c.r[31],0x12345678);c.budget=1000;result={0xFFFFFFFF,0xFFFFFFFF};original(c);if(c.pc!=0x12345678)throw std::runtime_error("rotation ABI");return result;}
std::uint32_t first_angle(std::uint32_t target){std::uint32_t lo=0,hi=0x40C90FD9;while(lo<hi){auto middle=lo+(hi-lo)/2;if(phase(middle)<target)lo=middle+1;else hi=middle;}if(phase(lo)!=target)throw std::runtime_error("missing quantized phase");return lo;}
int main(){if(!SetProcessAffinityMask(GetCurrentProcess(),0x10))return 2;std::puts("SMOKE_ROTATION_REFERENCE_READY");const auto maxphase=phase(0x40C90FD9);std::printf("MAX_PHASE %u %08X\n",maxphase,maxphase);if(maxphase!=0xFFFFF)throw std::runtime_error("phasebound");
 std::ofstream out("all-phases-reference.private.bin",std::ios::binary);unsigned rows=0;
 std::uint32_t lower=0;for(std::uint32_t q=0;q<=maxphase;++q){const auto next=q<maxphase?first_angle(q+1):0x40C90FDAu;const auto upper=next-1;const auto a=eval(lower),b=eval(upper);if(phase(lower)!=q||phase(upper)!=q||a!=b)throw std::runtime_error("phaseinterval");const std::array<std::uint32_t,4> row{lower,upper,a[0],a[1]};out.write(reinterpret_cast<const char*>(row.data()),sizeof(row));lower=next;++rows;}
 // Source-mapped angle samples, independent frozen range output, no new RNG.
 std::ifstream angles("../../model01/reference05/all-u23-range-outputs.private.bin",std::ios::binary);if(!angles)throw std::runtime_error("frozenangles");std::ofstream sampled("sampled-angles-reference.private.bin",std::ios::binary);unsigned samples=0;
 for(std::uint32_t unit=0;unit<0x800000u;unit+=2047u){std::uint32_t angle;angles.seekg((std::uint64_t(6)*0x800000u+unit)*4);angles.read(reinterpret_cast<char*>(&angle),4);const auto r=eval(angle);const std::array<std::uint32_t,3> row{angle,r[0],r[1]};sampled.write(reinterpret_cast<const char*>(row.data()),sizeof(row));++samples;}
 for(std::uint32_t angle:{0u,0x80000000u,0x3F800000u,0x3FC90FDAu,0x40490FD9u,0x4096CBE4u,0x40C90FD8u,0x40C90FD9u}){const auto r=eval(angle);const std::array<std::uint32_t,3> row{angle,r[0],r[1]};sampled.write(reinterpret_cast<const char*>(row.data()),sizeof(row));++samples;}
 std::printf("PASS allphase intervals %u sampledangles %u\n",rows,samples);return 0;}
'''
 (R/'reference.private.cpp').write_text(cpp);(R/'temp').mkdir(exist_ok=True)
 pins=[pin(x)for x in [p,B/'runtime/include/ps2/cpu.hpp',B/'runtime/include/ps2/fpu.hpp',CC,E/'model01/reference05/REFERENCE_RESULT.json',OLD/'ins_0026dd20.json',OLD/'meta_0026dd20.json',E/'model01/body_002ed020.json']]
 env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','');commands=[]
 for name,args in [('reference-compile',[CC,'-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(B/'runtime/include'),R/'reference.private.cpp','-o',R/'reference.exe']),('reference-run',[R/'reference.exe'])]:
  t=time.perf_counter();pr=subprocess.Popen(list(map(str,args)),cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(pr._handle),0x10);a,b=pr.communicate(timeout=180);(R/(name+'.stdout.log')).write_bytes(a);(R/(name+'.stderr.log')).write_bytes(b);commands.append(dict(argv=list(map(str,args)),exit=pr.returncode,seconds=time.perf_counter()-t,affinity='0x10',stdout=pin(R/(name+'.stdout.log')),stderr=pin(R/(name+'.stderr.log'))));
  if pr.returncode:break
 assert all(pin(x['path'])==x for x in pins)
 result=dict(status='FROZEN_FULL_UNCHANGED_SMOKE_ROTATION_REFERENCE_BEFORE_CANDIDATE'if len(commands)==2 and commands[-1]['exit']==0 else'FAILED_RETAINED_ATTEMPT',original_elf=pin(elf),pt_load_segments=segments,wordjoin=dict(start=f'{start:08X}',end_exclusive=f'{end:08X}',words=len(ins['items']),sha256=hashlib.sha256(original(start,end-start)).hexdigest()),source_pins=pins,body=pin(R/'26dd20.aot.private.inc'),source=pin(R/'reference.private.cpp'),binary=pin(R/'reference.exe')if(R/'reference.exe').exists()else None,commands=commands,phase_reference=pin(R/'all-phases-reference.private.bin')if(R/'all-phases-reference.private.bin').exists()else None,samples=pin(R/'sampled-angles-reference.private.bin')if(R/'sampled-angles-reference.private.bin').exists()else None,scope='Unchanged complete26DD20body. Every reachable nonnegativephase0..FFFFF validated at both exact binary32 intervalboundaries; source-mapped angle samples and signedzero boundary. RetainedAOT convention, physicalEE OPEN.',canonical_edits=0,controller=pin(__file__))
 (R/'ROTATION_REFERENCE_FREEZE_BEFORE_CANDIDATE.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],receipt=pin(R/'ROTATION_REFERENCE_FREEZE_BEFORE_CANDIDATE.json'))))
if __name__=='__main__':main()
