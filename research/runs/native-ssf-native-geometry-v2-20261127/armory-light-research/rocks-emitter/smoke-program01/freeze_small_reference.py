"""One small independent retained-AOT/source-literal smoke reference before candidate.

Only numeric projections. Full resource/task/particle compaction belongs to the
native owner. No original executable or gameplay process is run.
"""
from pathlib import Path
import hashlib,json,struct,re,os,subprocess,ctypes,shutil,time
R=Path(__file__).resolve().parent;E=R.parent;MODEL=E/'model01'
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');B=P/'external/forks/ps2-native-recomp-backup-20261110'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def bits(f):return struct.unpack('<I',struct.pack('<f',f))[0]
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def main():
 assert shutil.disk_usage(R).free>=12*(1<<30)
 assert not(R/'reference.exe').exists(),'preserve prior run'
 reference=MODEL/'reference05/REFERENCE_RESULT.json';assert pin(reference)['sha256']=='8461f7c069bc611a7dddb3346494bfbc34aa7f60bbfba082a947ab758d6c8c14'
 addresses=['002e2740','002e2a90','002e29b0','002e3aa0','002e95a0'];units={};bodypins=[];unitpins={}
 for a in addresses:
  md=load(MODEL/('body_'+a+'.json'));end=int(md['metadata']['body_end'],16);found=[]
  for path in (B/'generated/mkarmageddon').glob('unit_*.cpp'):
   s=path.read_text();label='L_'+a.upper()+':'
   if label not in s:continue
   match=re.findall(r'case (\d+)u: goto '+label[:-1]+';',s);assert len(match)==1
   start=s.index(label);after=[m.start()for m in re.finditer(r'\nL_([0-9A-F]{8}):',s[start:])if int(m.group(1),16)>end]
   finish=start+after[0]if after else s.index('\n}\n',start);body=s[start:finish];found.append((path,int(match[0]),body))
  assert len(found)==1;path,selector,body=found[0];out=R/(a+'.aot.private.inc');out.write_text(body)
  units.setdefault(path.stem,[]).append((a,selector));unitpins[str(path)]=pin(path);bodypins.append(dict(entry=a,selector=selector,source=pin(out),original_words=pin(MODEL/('body_'+a+'.json'))))
 # Independent authored inputs. Each row:kind,streamSkip,14particle/semantic words,step.
 rows=[]
 def row(k,skip,fields,step=0):assert len(fields)==14;rows.append([k,skip]+fields+[step])
 def particle(age=0,px=-0.,py=-.6,pz=-21.):return [bits(px),bits(py),bits(pz),bits(-.01),bits(.04),bits(.075),bits(1.),bits(3.14159),age,110,76,61,255,0]
 for i in range(128):row(0,i,particle(px=(i-64)/4.,py=-.6,pz=-21.))
 ages=[0,0x80000000]+[w+d for w in [bits(3.),bits(6.),bits(9.),bits(12.),bits(15.),bits(18.),bits(24.)]for d in[-1,0,1]]
 for age in ages:
  for step in [0,0x80000000,bits(.125),bits(.5),bits(1.),bits(2.),bits(8.),bits(24.)]:row(1,0,particle(age),step)
 for i in range(256):
  fields=[bits((i%9)/4.),bits((i%5)/4.),[0,bits(-.5),bits(-.125),0x80000000][i%4],bits(2.),i%3,i%2,1 if i%7==0 else 0,1 if i%3==0 else 0]+[0]*6
  fields[8]=i%13
  row(2,0,fields,[0,0x80000000,bits(.125),bits(.5),bits(1.),bits(1.5),bits(2.),bits(3.)][(i//4)%8])
 for i in range(32):row(3,i,[0]*14)
 # Dense independently constructed source-age boundary probes and finite step extremes.
 for i in range(128):row(1,0,particle(bits(i/8.)),bits((i%7)/8.))
 data=b''.join(struct.pack('<17I',*x)for x in rows);(R/'small-inputs.private.bin').write_bytes(data)
 cpp=r'''// PRIVATE REFERENCE. Original functions plus selected literal numeric projection.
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
#include "ps2/mmi.hpp"
namespace reference {
using namespace ps2;
std::array<std::uint8_t,0x700000> memory{};unsigned calls=0;
void* at(std::uint32_t a,std::size_t n){if(std::uint64_t(a)+n>memory.size())throw std::runtime_error("reference address");return memory.data()+a;}
std::uint8_t ld8(std::uint32_t a){return *static_cast<std::uint8_t*>(at(a,1));}
std::uint16_t ld16(std::uint32_t a){std::uint16_t v;std::memcpy(&v,at(a,2),2);return v;}
std::uint32_t ld32(std::uint32_t a){std::uint32_t v;std::memcpy(&v,at(a,4),4);return v;}
std::uint64_t ld64(std::uint32_t a){std::uint64_t v;std::memcpy(&v,at(a,8),8);return v;}
void ld128(std::uint32_t a,Reg128&r){std::memcpy(&r,at(a,16),16);}
void st8(std::uint32_t a,std::uint8_t v){std::memcpy(at(a,1),&v,1);}
void st32(std::uint32_t a,std::uint32_t v){if(a==0x64C808)++calls;std::memcpy(at(a,4),&v,4);}
void st64(std::uint32_t a,std::uint64_t v){std::memcpy(at(a,8),&v,8);}
void st128(std::uint32_t a,const Reg128&r){std::memcpy(at(a,16),&r,16);}
void set32(Reg128&r,std::uint32_t v){r.sd[0]=static_cast<std::int32_t>(v);}
void fpu_compare(Cpu&c,bool b){c.fcr31=(c.fcr31&~kFpuCondition)|(b?kFpuCondition:0);}
bool preempt(Cpu&){throw std::runtime_error("reference preemption");}
constexpr unsigned kMaxDepth=192;
'''
 for u in units:cpp+=f'void {u}(Cpu&,unsigned,unsigned);\n'
 for u,functions in units.items():
  cpp+=f'void {u}(Cpu&c,unsigned entry,unsigned depth){{\n'
  for a,sel in functions:cpp+=f'if(entry=={sel})goto L_{a.upper()};\n'
  cpp+='throw std::runtime_error("unadmitted reference entry");\n'
  for a,sel in functions:cpp+=f'#include "{a}.aot.private.inc"\n'
  cpp+='}\n'
 def call(a):
  u,sel=next((u,sel)for u,entries in units.items()for addr,sel in entries if addr==a);return f'{u}(c,{sel},0)'
 cpp+='std::uint32_t sample(Cpu&c,unsigned pair){constexpr std::uint32_t bounds[7][2]={{0x40000000,0x40000000},{0xBD199999,0x3D19999B},{0xBC999999,0x3C99999B},{0x3CE66667,0x3D400001},{0x3D666668,0x3DC00001},{0x3EC00000,0x3FD00000},{0,0x40C90FD9}};c.f[12]=bounds[pair][0];c.f[13]=bounds[pair][1];'+call('002e3aa0')+';return c.f[0];}\n'
 cpp+=r'''
std::array<std::uint32_t,18> eval(const std::array<std::uint32_t,17>& in){
 memory.fill(0);Cpu c{};set32(c.r[29],0x10000);set32(c.r[31],0x12345678);set32(c.r[28],0x6540F0);c.budget=1000000;
 std::uint32_t state=0xABABABAB;for(unsigned i=0;i<in[1];++i)state=state*0x41C64E6Du+0x3039;st32(0x64C808,state);calls=0;
 std::array<std::uint32_t,18> out{};for(unsigned i=0;i<14;++i)out[i]=in[2+i];
 if(in[0]==0){
  // Exact numeric projection of fixed2E45E0 operators, including originADD.
  for(unsigned i=0;i<3;++i){auto local=sample(c,1);out[i]=fp::ee::add(c.fcr31,local,in[2+i]);}
  for(unsigned i=0;i<3;++i)out[3+i]=sample(c,2+i);
  out[6]=sample(c,5);out[7]=sample(c,6);out[8]=0;out[9]=110;out[10]=76;out[11]=61;out[12]=255;out[13]=0;
 }else if(in[0]==1){
  const auto step=in[16];out[8]=fp::ee::add(c.fcr31,out[8],step); //2E6B0C AGE FIRST
  for(unsigned i=0;i<3;++i){const auto acc=fp::ee::add(c.fcr31,0,out[i]);out[i]=fp::ee::madd(c.fcr31,acc,out[3+i],step);} //2E6534..6558
  const auto increment=fp::ee::mul(c.fcr31,0x3C75C290u,step);out[6]=fp::ee::add(c.fcr31,out[6],increment); //2E6BA0/BB4
  st32(0x3000,6);st32(0x3004,0x40400000);set32(c.r[4],0x3000);c.f[12]=out[8];
'''+call('002e95a0')+r''';out[13]=c.r[2].w[0];
  auto fade=fp::ee::sub(c.fcr31,out[8],0x41900000u);fade=fp::max(fade,0);fade=fp::min(fade,0x40C00000u);
  const auto slope=fp::ee::div(c.fcr31,0x437F0000u,0x40C00000u);const auto acc=fp::ee::add(c.fcr31,0,0x437F0000u);
  out[12]=fp::cvt_w_s(fp::ee::msub(c.fcr31,acc,fade,slope)); //2E6920/6940/6984/698C
  out[14]=fp::key(out[8])>fp::key(0x41C00000u); //strictgreater kill,2E3F40/44
 }else if(in[0]==2){
  // Original full2E2740, fixeddefinition rate1,duration2,jitter0,repeats1,
  // nooptionalcountlimit oralternatecountmode. API fields semanticbelow.
  st32(0x2000+0x20,0x3F800000u);st32(0x2000+0x24,in[4]);st32(0x2000+0x28,in[2]);st32(0x2000+0x2C,0);
  st32(0x2000+0x30,2u|(in[8]?1u:0u)|(in[9]?32u:0u));st32(0x2000+0x34,0x40000000u);st32(0x2000+0x38,0);st32(0x2000+0x3C,0);st32(0x2000+0x40,1);st32(0x2000+0x44,in[5]);st32(0x2000+0x48,in[3]);st32(0x2000+0x4C,in[6]);st32(0x2000+0x50,in[7]);
  st32(0x3000+0x54,12);st32(0x3000+0x58,in[10]%13);set32(c.r[4],0x2000);set32(c.r[5],0x3000);c.f[12]=in[16];
'''+call('002e2740')+r''';
  out[0]=ld32(0x2028);out[1]=ld32(0x2048);out[2]=ld32(0x2024);out[3]=ld32(0x2044);out[4]=ld32(0x204C);out[5]=ld32(0x2050);out[6]=ld8(0x2030)&1u;out[7]=(ld8(0x2030)>>5)&1u;out[8]=c.r[2].w[0];for(unsigned i=9;i<14;++i)out[i]=0;
 }else if(in[0]==3){
  st32(0x2030,34);st32(0x2034,0x40000000);st32(0x2038,0);set32(c.r[4],0x2000);
'''+call('002e29b0')+r''';
  out[0]=0;out[1]=ld32(0x2048);out[2]=ld32(0x2024);out[3]=ld32(0x2044);out[4]=ld32(0x204C);out[5]=ld32(0x2050);out[6]=ld8(0x2030)&1u;out[7]=(ld8(0x2030)>>5)&1u;for(unsigned i=8;i<14;++i)out[i]=0;
 }else throw std::runtime_error("reference kind");
 out[15]=calls;out[16]=ld32(0x64C808);out[17]=(out[16]*0x41C64E6Du+0x3039u)>>6&0x7fffffu;return out;
}
}
int main(){if(!SetProcessAffinityMask(GetCurrentProcess(),0x10))return 2;std::puts("SMOKE_SMALL_REFERENCE_READY");std::ifstream in("small-inputs.private.bin",std::ios::binary);std::ofstream out("small-reference.private.bin",std::ios::binary);std::array<std::uint32_t,17> row;unsigned count=0;while(in.read(reinterpret_cast<char*>(row.data()),sizeof(row))){auto r=reference::eval(row);out.write(reinterpret_cast<char*>(row.data()),sizeof(row));out.write(reinterpret_cast<char*>(r.data()),sizeof(r));++count;}std::printf("PASS smoke source numeric projections %u\n",count);return 0;}
'''
 (R/'reference.private.cpp').write_text(cpp);(R/'temp').mkdir(exist_ok=True)
 pins=list(unitpins.values())+[pin(B/'runtime/include/ps2/fpu.hpp'),pin(B/'runtime/include/ps2/cpu.hpp'),pin(B/'runtime/include/ps2/mmi.hpp'),pin(CC),pin(reference),pin(MODEL/'ROCK_CRUSH_SMOKE_NATIVE_CONTRACT04.json'),pin(MODEL/'ALL_CAPTURED_ORIGINAL_WORD_JOIN03.json')]
 env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','');commands=[]
 for name,args in [('reference-compile',[CC,'-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(B/'runtime/include'),R/'reference.private.cpp','-o',R/'reference.exe']),('reference-run',[R/'reference.exe'])]:
  t=time.perf_counter();p=subprocess.Popen(list(map(str,args)),cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0x10);a,b=p.communicate(timeout=120);(R/(name+'.stdout.log')).write_bytes(a);(R/(name+'.stderr.log')).write_bytes(b);commands.append(dict(argv=list(map(str,args)),exit=p.returncode,seconds=time.perf_counter()-t,stdout=pin(R/(name+'.stdout.log')),stderr=pin(R/(name+'.stderr.log'))));
  if p.returncode:break
 assert all(pin(x['path'])==x for x in pins)
 result=dict(status='FROZEN_SMALL_SOURCE_NUMERIC_REFERENCE_BEFORE_CANDIDATE'if len(commands)==2 and commands[-1]['exit']==0 else'FAILED_RETAINED_ATTEMPT',cases=len(rows),input_words=17,output_words=18,raw=pin(R/'small-reference.private.bin')if(R/'small-reference.private.bin').exists()else None,input=pin(R/'small-inputs.private.bin'),body_pins=bodypins,source_pins=pins,source=pin(R/'reference.private.cpp'),binary=pin(R/'reference.exe')if(R/'reference.exe').exists()else None,commands=commands,scope='Original full2E2740/2E2A90/2E29B0/2E3AA0/UV2E95A0; particlecreation andbehavior declared literal-PC numeric projections. Fixeddefinition optionalmatrix absence needs sourceconstructorjoin; no wholeFX/hardware claim.',canonical_edits=0,original_executable_runs=0,controller=pin(__file__))
 (R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],cases=len(rows),receipt=pin(R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json'))))
if __name__=='__main__':main()
