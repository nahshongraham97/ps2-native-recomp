"""Full connected157F40 retained-AOT reference, original function bodies unchanged.

The earlier motion reference is used only to produce continuous particle pose
inputs. Full transform comparison itself has no matrix projection hooks.
"""
from pathlib import Path
import hashlib,json,struct,re,os,subprocess,ctypes,shutil,time
R=Path(__file__).resolve().parent;M=R.parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
B=P/'external/forks/ps2-native-recomp-backup-20261110'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def main():
 assert shutil.disk_usage(R).free>=12*(1<<30)
 assert not(R/'reference.exe').exists(),'preserve old run'
 elf=P/'research/inputs/SLUS_214.10';raw=elf.read_bytes();assert pin(elf)['sha256']=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
 header=struct.unpack_from('<16sHHIIIIIHHHHHH',raw);segments=[]
 for i in range(header[10]):
  p=struct.unpack_from('<8I',raw,header[5]+i*header[9]);
  if p[0]==1:segments.append(dict(file_offset=p[1],vaddr=p[2],filesz=p[4],memsz=p[5]))
 def original(a,n):
  seg=next(s for s in segments if s['vaddr']<=a and a+n<=s['vaddr']+s['filesz']);o=seg['file_offset']+a-seg['vaddr'];return raw[o:o+n]
 listing=load(R/'ins_00121e08.json');meta=load(R/'meta_00121e08.json');assert not listing['has_more']
 assert all(bytes.fromhex(w['bytes'])==original(int(w['address'],16),4)for w in listing['items'])
 extra=dict(entry='00121E08',bytes=24,words=6,original_sha256=hashlib.sha256(original(0x121e08,24)).hexdigest(),listing=pin(R/'ins_00121e08.json'),metadata=pin(R/'meta_00121e08.json'),meaning='f12 input bitclear sign; f0 result inJRdelay121E1C')
 constants=[]
 for a,n,name in[(0x5F4A4C,0x4EC,'libm-constants.private.bin'),(0x5F9240,0x30,'axis-constants.private.bin')]:
  data=original(a,n);(R/name).write_bytes(data);constants.append(dict(vaddr=f'{a:08X}',file=pin(R/name)))
 addresses=['00157f40','00158050','001a06b0','001a0900','001a0b30','00122188','00121d58','001a04d0','0011f220','00120c10','001202a0','001a0440','00121e08']
 units={};bodies=[];sourcepins={}
 for a in addresses:
  metadata=load((R if a=='00121e08'else M)/('meta_'+a+'.json'));end=int(metadata['body_end'],16)
  found=[]
  for p in (B/'generated/mkarmageddon').glob('unit_*.cpp'):
   s=p.read_text();label='L_'+a.upper()+':'
   if label in s:
    matches=re.findall(r'case (\d+)u: goto '+label[:-1]+';',s);assert len(matches)==1,(a,p,matches)
    start=s.index(label);after=[x.start()for x in re.finditer(r'\nL_([0-9A-F]{8}):',s[start:])if int(x.group(1),16)>end]
    finish=start+after[0]if after else s.index('\n}\n',start)
    body=s[start:finish];found.append((p,int(matches[0]),body))
  assert len(found)==1
  p,entry,body=found[0];name=p.stem;units.setdefault(name,[]).append((a,entry,body));sourcepins[str(p)]=pin(p)
  out=R/(a+'.aot.private.inc');out.write_text(body);bodies.append(dict(entry=a,unit=name,selector=entry,body=pin(out),metadata=pin((R if a=='00121e08'else M)/('meta_'+a+'.json'))))
 pre=r'''#define main prior_motion_reference_main
#include "../reference.private.cpp"
#undef main
#include "ps2/vu.hpp"
#include <vector>
namespace basis_reference {
using namespace ps2;
std::array<std::uint8_t,0x700000> memory;
void* at(std::uint32_t a,std::size_t n){if(std::uint64_t(a)+n>memory.size())throw std::runtime_error("basis address");return memory.data()+a;}
std::uint32_t ld32(std::uint32_t a){std::uint32_t x;std::memcpy(&x,at(a,4),4);return x;}
std::uint64_t ld64(std::uint32_t a){std::uint64_t x;std::memcpy(&x,at(a,8),8);return x;}
void ld128(std::uint32_t a,Reg128& x){std::memcpy(&x,at(a,16),16);}
void st32(std::uint32_t a,std::uint32_t x){std::memcpy(at(a,4),&x,4);}
void st64(std::uint32_t a,std::uint64_t x){std::memcpy(at(a,8),&x,8);}
void st128(std::uint32_t a,const Reg128& x){std::memcpy(at(a,16),&x,16);}
void set32(Reg128& r,std::uint32_t x){r.sd[0]=static_cast<std::int32_t>(x);}
void fpu_compare(Cpu&c,bool b){c.fcr31=(c.fcr31&~kFpuCondition)|(b?kFpuCondition:0);}
bool preempt(Cpu&){throw std::runtime_error("basis preemption");}
constexpr unsigned kMaxDepth=192;
'''
 allcalls=set(re.findall(r'\b(unit_[0-9A-F]{4})\(c,', '\n'.join(x[2]for rows in units.values()for x in rows)))
 for u in sorted(set(units)|allcalls):pre+=f'void {u}(Cpu&,unsigned,unsigned);\n'
 for u in sorted(allcalls-set(units)):pre+=f'void {u}(Cpu&,unsigned,unsigned){{throw std::runtime_error("unadmitted callee {u}");}}\n'
 for u,rows in units.items():
  pre+=f'void {u}(Cpu&c,unsigned entry,unsigned depth){{\n'
  for a,e,body in rows:pre+=f'if(entry=={e})goto L_{a.upper()};\n'
  pre+='throw std::runtime_error("unadmitted '+u+' entry");\n'
  for a,e,body in rows:pre+=f'#include "{a}.aot.private.inc"\n'
  pre+='}\n'
 e157=next(x['selector']for x in bodies if x['entry']=='00157f40');e158=next(x['selector']for x in bodies if x['entry']=='00158050')
 pre+=r'''
std::array<std::uint32_t,13> evaluate(const std::array<std::uint32_t,10>& in){
 std::memset(at(0x1000,0x10000),0xCD,0x10000);Cpu c{};c.vu0.vf[0].w[3]=0x3F800000;set32(c.r[29],0x10000);set32(c.r[31],0x12345678);c.budget=1000000;
 set32(c.r[4],0x2000);set32(c.r[5],in[0]?0x2100:0x2200);set32(c.r[6],in[0]?0x2200:0);
 for(unsigned i=0;i<3;++i){st32(0x2200+4*i,in[1+i]);st32(0x2100+4*i,in[4+i]);c.f[12+i]=in[7+i];}
 st32(0x200C,0); // only native math-property bits are compared, no prior caches
'''+f' if(in[0])unit_0015(c,{e157},0);else unit_0016(c,{e158},0);\n'+r'''
 if(c.pc!=0x12345678||c.r[29].w[0]!=0x10000)throw std::runtime_error("full transform ABI");
 std::array<std::uint32_t,13> out{};for(unsigned i=0;i<4;++i)for(unsigned j=0;j<3;++j)out[i*3+j]=ld32(0x2000+i*16+j*4);out[12]=ld32(0x200C)&3;return out;
}
}
int main(){if(!SetProcessAffinityMask(GetCurrentProcess(),0xF0))return 2;std::puts("FULL_BASIS_REFERENCE_READY");
 for(auto file:{std::pair{0x5F4A4Cu,"libm-constants.private.bin"},std::pair{0x5F9240u,"axis-constants.private.bin"}}){std::ifstream f(file.second,std::ios::binary);std::vector<char>b((std::istreambuf_iterator<char>(f)),{});if(b.empty())throw std::runtime_error("constants");std::memcpy(basis_reference::at(file.first,b.size()),b.data(),b.size());}
 std::vector<std::array<std::uint32_t,10>> inputs;
 std::ifstream motion("../reference-cases.private.bin",std::ios::binary);std::array<std::uint32_t,42> row;
 while(motion.read(reinterpret_cast<char*>(row.data()),sizeof(row))){if(row[0]>3)continue;std::array<std::uint32_t,10> in{row[37]};for(unsigned i=0;i<3;++i){in[1+i]=row[22+i];in[4+i]=row[28+i];in[7+i]=row[34+i];}inputs.push_back(in);}
 // Actual source-amplitude continuous trajectories, including post-bounce spin.
 std::uint32_t max_abs_angle=0,max_abs_radian=0;unsigned trajectory_steps=0;
 for(unsigned skip=0;skip<40;++skip){
  std::array<std::uint32_t,20> request{};request[0]=skip<20?0:1;request[1]=skip;request[4]=0;request[5]=0xBF19999A;request[6]=0xC1640000;
  auto p=reference::eval(request);unsigned cursor=skip+p[20];
  for(unsigned step=0;step<1024;++step){
   request[0]=p[0]?3:2;request[1]=cursor;for(unsigned i=0;i<18;++i)request[2+i]=p[i];
   auto next=reference::eval(request);cursor+=next[20];p=next;++trajectory_steps;
   std::array<std::uint32_t,10> in{1};for(unsigned i=0;i<3;++i){in[1+i]=p[2+i];in[4+i]=p[8+i];in[7+i]=p[14+i];max_abs_angle=std::max(max_abs_angle,p[14+i]&0x7fffffffu);std::uint32_t flags=0;auto rad=ps2::fp::ee::mul(flags,0x3C8EFA35,p[14+i]);max_abs_radian=std::max(max_abs_radian,rad&0x7fffffffu);}
   inputs.push_back(in);if(next[19])break;if(step==1023)throw std::runtime_error("trajectory bound");
  }
 }
 // Exact range/quadrant/cancellation boundaries and long accumulated angles.
 for(std::uint32_t angle:{0u,0x80000000u,0x3F800000u,0x42340000u,0x42B40000u,0x43070000u,0x43340000u,0x43B40000u,0x44340000u,0x447A0000u,0x451C4000u,0xC51C4000u}){
  for(unsigned axis=0;axis<3;++axis){std::array<std::uint32_t,10> in{1,0x80000000u,0,0x80000000u,0x3F800000,0x40000000,0x40400000};in[7+axis]=angle;inputs.push_back(in);}
 }
 std::ofstream out("full-basis-reference.private.bin",std::ios::binary);for(const auto& in:inputs){auto result=basis_reference::evaluate(in);out.write(reinterpret_cast<const char*>(in.data()),sizeof(in));out.write(reinterpret_cast<const char*>(result.data()),sizeof(result));}
 std::printf("PASS full basis cases %zu trajectory_steps %u max_abs_angle %08X max_abs_radian %08X\n",inputs.size(),trajectory_steps,max_abs_angle,max_abs_radian);return 0;
}
'''
 cpp=R/'reference.private.cpp';cpp.write_text(pre)
 (R/'temp').mkdir(exist_ok=True);env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','')
 pins=list(sourcepins.values())+[pin(B/'runtime/include/ps2/cpu.hpp'),pin(B/'runtime/include/ps2/fpu.hpp'),pin(B/'runtime/include/ps2/vu.hpp'),pin(CC),pin(M/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json')]
 commands=[]
 for name,args in [('compile',[CC,'-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(B/'runtime/include'),'-I'+str(M),cpp,'-o',R/'reference.exe']),('run',[R/'reference.exe'])]:
  t=time.perf_counter();p=subprocess.Popen(list(map(str,args)),cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0xF0);a,b=p.communicate(timeout=120);(R/(name+'.stdout.log')).write_bytes(a);(R/(name+'.stderr.log')).write_bytes(b);commands.append(dict(argv=list(map(str,args)),exit=p.returncode,seconds=time.perf_counter()-t,stdout=pin(R/(name+'.stdout.log')),stderr=pin(R/(name+'.stderr.log'))))
  if p.returncode:break
 assert all(pin(x['path'])==x for x in pins)
 result=dict(status='FROZEN_FULL_BASIS_REFERENCE_BEFORE_CANDIDATE'if len(commands)==2 and commands[-1]['exit']==0 else'FAILED_RETAINED_ATTEMPT',program_info=pin(M/'PROGRAM_INFO.json'),original_elf=pin(elf),pt_load_segments=segments,original_source_join=pin(M/'WORD_JOIN_RECEIPT.json'),extra_function=extra,aot_bodies=bodies,source_pins=pins,constants=constants,source=pin(cpp),binary=pin(R/'reference.exe')if(R/'reference.exe').exists()else None,commands=commands,raw_reference=pin(R/'full-basis-reference.private.bin')if(R/'full-basis-reference.private.bin').exists()else None,scope='Complete unchanged157F40 and connected13AOT bodies; no matrix projection hook. Semantic12XYZ+2nativepropertybits only; sourcepadding/otherflags excluded. Earlier motion position projection generates continuous inputposes only. Large range1203F0 and assertion/error calls throw named unadmittedcallee. RetainedAOT policy, physicalEE OPEN.',canonical_edits=0)
 (R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
