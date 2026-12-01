"""Private isolated numeric projection: unchanged rock AOT, sealed before native draft.

No game executable is run. Matrix hooks implement only the separately word-proved
position projection; basis bytes remain poison and are never asserted.
"""
from pathlib import Path
import hashlib,json,struct,os,subprocess,ctypes,shutil,time
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
B=P/'external/forks/ps2-native-recomp-backup-20261110'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def bits(f):return struct.unpack('<I',struct.pack('<f',f))[0]
def save(n,v):(R/n).write_text(json.dumps(v,indent=2)+'\n')
def main():
 assert shutil.disk_usage(R).free>=12*(1<<30)
 assert not (R/'reference.exe').exists(),'preserve prior run'
 unit=B/'generated/mkarmageddon/unit_0064.cpp';raw=unit.read_bytes();s=raw.decode()
 body=s[s.index('L_002923E0:'):s.index('L_00292AB0:')]
 adapters=Path(r'D:\Codex\work\mkar-armory-rocks-native-20261130\random-numeric01\adapter_bodies.private.cpp.txt').read_text()
 (R/'particle_bodies.private.inc').write_text(body);(R/'adapter_bodies.private.inc').write_text(adapters)
 stream=P/'research/runs/native-retail-startup-20261120/connected-retail-entry-01/native-retail-random-12/reference-01/reference-vectors.tsv'
 words=[int(x.split('\t')[3])for x in stream.read_text().splitlines()if x.startswith('1\tNEXT\t')]
 assert len(words)>=1250 and words[:3]==[4194449,1728641009,1405994548]
 (R/'stream.private.inc').write_text(','.join(str(x)+'u'for x in words[:1250]))
 # kind, skip, 18 source-semantic fields. Authored independently of candidate.
 cases=[]
 def add(kind,skip,p):assert len(p)==18;cases.append([kind,skip]+p)
 def particle(pos=(0.,1.,-14.),d=(0.,-.003,0.),angles=(0.,0.,0.),spin=(1.,2.,3.),b=2,mode=0):
  return [mode,b&0xffffffff]+[bits(x)for group in(pos,d,(2.,2.,2.),spin,angles)for x in group]+[0]
 for i in range(64):add(0,i,[0]*18)
 for i in range(64):
  p=particle(pos=((i-32)/8.,-.6,-14.25));add(1,i,p)
 for pos in [(0.,0.,0.),(-0.,-0.,-0.),(1.,-.6,-21.),(-1.,-.59,-20.9),(1.,-.61,-21.1)]:
  for d in [(0.,0.,0.),(-0.,-0.,-0.),(.125,-.25,-.125)]:
   for b in [0,1,2]:add(2,len(cases)%900,particle(pos,d,b=b))
 for angles,spin in [((359.,359.,359.),(2.,3.,4.)),((720.,720.,720.),(1.,360.,361.)),((-720.,-720.,-720.),(-1.,-361.,-360.)),((0.,0.,0.),(-0.,-0.,-0.))]:
  add(2,23,particle(angles=angles,spin=spin))
 for i in range(256):
  add(2,i,particle(pos=((i-128)/16.,(i%9-4)/8.,-14.),d=(.01,-.02,.03),angles=(i*3.1,-i*2.3,i*.7),spin=(-3.,4.,-5.),b=i%3))
 for z in [-21.25,-21.,-20.875,-0.,0.]:
  for dz in [-.125,-0.,0.,.125]:add(3,0,particle(pos=(-0.,-0.,z),d=(-0.,-0.,dz),mode=1,b=-1))
 for a,b in [(0.,0.),(-0.,0.),(-0.,-0.),(10.,.016),(1.,1.),(.01,.02),(-.1,.02),(123.25,.125)]:
  p=[0]*18;p[2:4]=[bits(a),bits(b)];add(4,0,p)
 for i in range(64):p=[0]*18;p[2]=bits((i-32)/8.);add(5,i,p)
 (R/'cases-input.private.bin').write_bytes(b''.join(struct.pack('<20I',*x)for x in cases))
 pre=r'''// PRIVATE TEST-ONLY ABI harness. No production include may depend on this.
#include <array>
#include <bit>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <fstream>
#include <stdexcept>
#include <windows.h>
#include "ps2/cpu.hpp"
#include "ps2/fpu.hpp"
namespace reference {
using namespace ps2;
std::array<std::uint8_t,0x700000> memory;
const std::uint32_t words[]={
#include "stream.private.inc"
};
unsigned cursor,calls;
void* at(std::uint32_t a,std::size_t n){if(std::uint64_t(a)+n>memory.size())throw std::runtime_error("reference address");return memory.data()+a;}
std::uint8_t ld8(std::uint32_t a){return *static_cast<std::uint8_t*>(at(a,1));}
std::uint32_t ld32(std::uint32_t a){std::uint32_t v;std::memcpy(&v,at(a,4),4);return v;}
std::uint64_t ld64(std::uint32_t a){std::uint64_t v;std::memcpy(&v,at(a,8),8);return v;}
void ld128(std::uint32_t a,Reg128&r){std::memcpy(&r,at(a,16),16);}
void st8(std::uint32_t a,std::uint8_t v){std::memcpy(at(a,1),&v,1);}
void st32(std::uint32_t a,std::uint32_t v){std::memcpy(at(a,4),&v,4);}
void st64(std::uint32_t a,std::uint64_t v){std::memcpy(at(a,8),&v,8);}
void st128(std::uint32_t a,const Reg128&r){std::memcpy(at(a,16),&r,16);}
void set32(Reg128&r,std::uint32_t v){r.sd[0]=static_cast<std::int32_t>(v);}
void fpu_compare(Cpu&c,bool b){c.fcr31=(c.fcr31&~kFpuCondition)|(b?kFpuCondition:0);}
bool preempt(Cpu&){throw std::runtime_error("unexpected preemption");}
constexpr unsigned kMaxDepth=192,kUnwind=0x80000000;
void unit_005B(Cpu&c,unsigned e,unsigned){if(e!=136||cursor>=1250)throw std::runtime_error("next hook");set32(c.r[2],words[cursor++]);++calls;c.pc=c.r[31].w[0];}
void unit_0021(Cpu&c,unsigned e,unsigned depth){if(e==167)goto L_00185B70;if(e==169)goto L_00185BE0;throw std::runtime_error("adapter entry");
#include "adapter_bodies.private.inc"
}
void unit_0015(Cpu&c,unsigned e,unsigned){
 if(e==425){for(unsigned i=0;i<3;++i)st32(c.r[4].w[0]+48+4*i,fp::ee::add(c.fcr31,0,ld32(c.r[6].w[0]+4*i)));}
 else if(e==366)std::memcpy(at(c.r[4].w[0],64),at(c.r[5].w[0],64),64);
 else throw std::runtime_error("matrix hook");c.pc=c.r[31].w[0];
}
void unit_0016(Cpu&c,unsigned e,unsigned){if(e!=2)throw std::runtime_error("placement hook");for(unsigned i=0;i<3;++i)st32(c.r[4].w[0]+48+4*i,ld32(c.r[5].w[0]+4*i));c.pc=c.r[31].w[0];}
void unit_007E(Cpu&,unsigned,unsigned){throw std::runtime_error("unbound FX path");}
void unit_007F(Cpu&,unsigned,unsigned){throw std::runtime_error("unbound FX path");}
void unit_0064(Cpu&c,unsigned e,unsigned depth){if(e==226)goto L_002923E0;if(e==227)goto L_00292620;if(e==228)goto L_002927D0;throw std::runtime_error("particle entry");
#include "particle_bodies.private.inc"
}
std::uint32_t sample(Cpu&c,bool off,std::uint32_t a){c.f[12]=a;unit_0021(c,off?167:169,0);return c.f[0];}
std::array<std::uint32_t,22> eval(const std::array<std::uint32_t,20>& in){
 memory.fill(0xCD);Cpu c{};set32(c.r[29],0x10000);set32(c.r[31],0x12345678);set32(c.r[28],0x6540F0);c.budget=1000000;cursor=in[1];calls=0;
 st32(0x6540F0-24996,0x3000);st32(0x3000+32,0x1000);st32(0x1000+8,0x2000);st32(0x1000+28,0x2200);st32(0x1000+12,1);st32(0x1000+16,2);
 for(unsigned i=0;i<2;++i)st32(0x2200+4*i,in[2+i]);
 for(unsigned i=0;i<3;++i)st32(0x2000+48+4*i,in[4+i]);
 for(unsigned i=0;i<12;++i)st32(0x2200+8+4*i,in[7+i]);
 bool floor=false,remove=false;unsigned stage=1;
 if(in[0]==0){ // Literal numeric projection of 292090 creation block only.
  st32(0x2200,0);st32(0x2204,2);st32(0x2000+48,sample(c,true,0x3F19999A));st32(0x2000+52,0x40E40000);
  auto z=sample(c,true,0x3F19999A);st32(0x2000+56,fp::ee::add(c.fcr31,0xC1640000,z));
  st32(0x2208,0);st32(0x220C,0xBB449BA6);st32(0x2210,0);
  for(unsigned i=0;i<3;++i)st32(0x2220+4*i,sample(c,true,0x41200000));
  for(unsigned i=0;i<3;++i)st32(0x222C+4*i,0);
  auto size=sample(c,false,0x40840000);size=fp::ee::add(c.fcr31,0x3FF00000,size);
  for(unsigned i=0;i<3;++i)st32(0x2214+4*i,size);stage=0;
 }else if(in[0]==1){
  for(unsigned i=0;i<3;++i)st32(0x2400+4*i,in[4+i]);st32(0x100C,0);st32(0x1010,1);set32(c.r[4],1);set32(c.r[5],0x2400);unit_0064(c,227,0);stage=0;
 }else if(in[0]==2){
  auto y=fp::ee::add(c.fcr31,in[5],in[8]);y=fp::ee::add(c.fcr31,0,y);floor=fp::key(y)<fp::key(0xBF19999Au);
  set32(c.r[4],0x1000);set32(c.r[5],0);unit_0064(c,228,0);
 }else if(in[0]==3){
  set32(c.r[4],0x1000);set32(c.r[5],0);set32(c.r[6],0);unit_0064(c,226,0);remove=ld32(0x100C)==0;
 }else if(in[0]==4){
  auto remaining=fp::ee::sub(c.fcr31,in[4],in[5]);st32(0x2000+48,remaining);remove=fp::key(remaining)<=fp::key(0);stage=in[19];
 }else if(in[0]==5){
  auto offset=sample(c,false,0x3E4CCCCD);st32(0x2000+48,fp::ee::add(c.fcr31,in[4],offset));stage=in[19];
 }else throw std::runtime_error("case kind");
 std::array<std::uint32_t,22> out{};
 out[0]=ld32(0x2200);out[1]=ld32(0x2204);
 for(unsigned i=0;i<3;++i)out[2+i]=ld32(0x2000+48+4*i);
 for(unsigned i=0;i<12;++i)out[5+i]=ld32(0x2200+8+4*i);
 out[17]=stage;out[18]=floor;out[19]=remove;out[20]=calls;out[21]=words[cursor];return out;
}
}
int main(){if(!SetProcessAffinityMask(GetCurrentProcess(),0xF0))return 2;
 std::puts("MOTION_REFERENCE_READY");std::ifstream in("cases-input.private.bin",std::ios::binary);std::ofstream out("reference-cases.private.bin",std::ios::binary);
 unsigned n=0;std::array<std::uint32_t,20> c;while(in.read(reinterpret_cast<char*>(c.data()),sizeof(c))){auto r=reference::eval(c);out.write(reinterpret_cast<char*>(c.data()),sizeof(c));out.write(reinterpret_cast<char*>(r.data()),sizeof(r));++n;}
 std::printf("PASS numeric projection cases %u\n",n);return 0;}
'''
 cpp=R/'reference.private.cpp';cpp.write_text(pre)
 pins=[pin(p)for p in [unit,B/'runtime/include/ps2/cpu.hpp',B/'runtime/include/ps2/fpu.hpp',CC,stream,R/'WORD_JOIN_RECEIPT.json']]
 (R/'temp').mkdir(exist_ok=True);env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','')
 commands=[]
 for name,args in [('reference-compile',[CC,'-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(B/'runtime/include'),cpp,'-o',R/'reference.exe']),('reference-run',[R/'reference.exe'])]:
  t=time.perf_counter();p=subprocess.Popen(list(map(str,args)),cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0xF0);a,b=p.communicate(timeout=120)
  (R/(name+'.stdout.log')).write_bytes(a);(R/(name+'.stderr.log')).write_bytes(b);commands.append(dict(argv=list(map(str,args)),exit=p.returncode,seconds=time.perf_counter()-t,stdout=pin(R/(name+'.stdout.log')),stderr=pin(R/(name+'.stderr.log'))));assert p.returncode==0,commands[-1]
 assert all(pin(p['path'])==p for p in pins)
 save('REFERENCE_FREEZE_BEFORE_CANDIDATE.json',dict(status='FROZEN_PRIVATE_RETAINED_AOT_NUMERIC_PROJECTION',cases=len(cases),record_words=42,inputs=pin(R/'cases-input.private.bin'),reference=pin(R/'reference-cases.private.bin'),source_pins=pins,source=pin(cpp),particle_body=pin(R/'particle_bodies.private.inc'),adapter_body=pin(R/'adapter_bodies.private.inc'),binary=pin(R/'reference.exe'),commands=commands,scope='Three unchanged rock AOT bodies. 157F40 hook is word-proved position-only projection; 158050 is placement-only. Primary six-draw creation, timer and impact are literal source numeric projections, not unchanged whole-body execution. Falling reference uses a2=0 to exclude unbound impact effects. Basis and whole-function equivalence OPEN. No hardware/oracle run.',canonical_edits=0))
 print(json.dumps(pin(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json')))
if __name__=='__main__':main()
