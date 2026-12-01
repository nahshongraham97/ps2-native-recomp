"""Author-time expansion of one bounded scaled-Euler business program.

The generated native file contains named game math, no generic FP/ISA helpers.
"""
from pathlib import Path
import sys,struct,json
R=Path(__file__).resolve().parent;M=R.parent
sys.path.insert(0,str(M));from author_motion_proposal import plus
P=R/'proposal';H=P/'runtime/include/mka/retail_armory_rocks_transform.hpp';C=P/'runtime/src/native/retail_armory_rocks_transform.cpp'
def mul(dst,a,b,pc,booth=True):
 return '''
    { // %s ordered game product.
      const std::uint32_t left=%s,right=%s;
      const auto sign=(left^right)&0x80000000u;
      const auto le=(left>>23)&255u,re=(right>>23)&255u;
      if(!le||!re)%s=sign;
      else{std::uint64_t product=std::uint64_t((left&0x7fffffu)|0x800000u)*((right&0x7fffffu)|0x800000u)%s;
        int exponent=int(le)+int(re)-127;
        if(product>>47){product>>=24;++exponent;}else product>>=23;
        if(exponent>=255)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"%s finite product");
        %s=exponent<=0?sign:sign|(std::uint32_t(exponent)<<23)|(std::uint32_t(product)&0x7fffffu);
      }
    }
'''%(pc,a,b,dst,'-((((right&0x7fffffu)|0x800000u)>>1)&1u)'if booth else'',pc,dst)
def msub(dst,acc,a,b,pc):
 # The retained scalar policy keeps product exponent until the subtraction.
 s=plus(dst,acc,'0',pc)
 begin=s.index('      const std::uint32_t left=');end=s.index('      Term out=a;')
 s=s[:begin]+'''      const std::uint32_t left=%s, factor_a=%s,factor_b=%s;
      const auto le=(left>>23)&255u,ae=(factor_a>>23)&255u,be=(factor_b>>23)&255u;
      Term a{left&0x80000000u,int(le),le?((left&0x7fffffu)|0x800000u):0u};
      Term b{((factor_a^factor_b)&0x80000000u)^0x80000000u,0,0};
      if(ae&&be){
        std::uint64_t product=std::uint64_t((factor_a&0x7fffffu)|0x800000u)*((factor_b&0x7fffffu)|0x800000u)-((((factor_b&0x7fffffu)|0x800000u)>>1)&1u);
        b.exponent=int(ae)+int(be)-127;
        if(product>>47){product>>=24;++b.exponent;}else product>>=23;
        b.magnitude=std::uint32_t(product);
      }
'''%(acc,a,b)+s[end:]
 return s
def decl(*names):return '    std::uint32_t '+','.join(names)+';\n'
def u(w):return '0x%08Xu'%w
def main():
 assert json.loads((R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text())['status']=='FROZEN_FULL_BASIS_REFERENCE_BEFORE_CANDIDATE'
 H.parent.mkdir(parents=True,exist_ok=True);C.parent.mkdir(parents=True,exist_ok=True)
 H.write_text('''#pragma once
#include "mka/retail_armory_rocks_motion.hpp"
#include "mka/retail_renderer_matrix.hpp"
namespace mka::retail {
// Source158050 placement-reset or complete157F40 X-Z-Y/scale/translation math.
// retained_aot_finite: finite normal-or-zero inputs; small/medium source angle
// reduction only. Large-angle reduction refuses explicitly, never substitutes
// host trig or an identity matrix. No original padding/cache flags are retained.
std::optional<RetailRendererMatrixValue> evaluate_retail_armory_rock_pose(
    const RetailArmoryRockPoseIntent&,RetailArmoryRocksMotionPolicy,
    RetailArmoryRocksMotionFailure&) noexcept;
}
''')
 c='''#include "mka/retail_armory_rocks_transform.hpp"
#include <array>
#include <bit>
#include <limits>
namespace mka::retail {
static_assert(sizeof(float)==4&&std::numeric_limits<float>::is_iec559&&std::numeric_limits<float>::digits==24);
namespace {
float value(std::uint32_t x) noexcept{return std::bit_cast<float>(x);}
std::uint32_t word(float x) noexcept{return std::bit_cast<std::uint32_t>(x);}
bool finite_field(float x) noexcept {const auto a=word(x)&0x7fffffffu;return !a||((a>>23)!=0&&(a>>23)!=255);}
bool point_finite(RetailRendererPoint3 p) noexcept{return finite_field(p.x)&&finite_field(p.y)&&finite_field(p.z);}
std::nullopt_t refuse(RetailArmoryRocksMotionFailure& f,RetailArmoryRocksMotionError k,const char* op) noexcept{f.kind=k;f.operation=op;return std::nullopt;}
struct RockAngleComponents{std::uint32_t sine,cosine;};
// Fixed polynomial and compensation graph from the source reduced sine kernel.
std::optional<std::uint32_t> reduced_rock_sine(std::uint32_t x,std::uint32_t tail,bool compensated,RetailArmoryRocksMotionFailure& failure) noexcept {
 if((x&0x7fffffffu)<=0x31ffffffu)return x;
'''+decl('square','cube','polynomial','scalar_work_a','scalar_work_b','result')
 c+=mul('square','x','x','120C44')+mul('cube','square','x','120C60')
 coeff=[0x2F2EC9D2,0xB2D72F34,0x3638EF1A,0xB9500D01,0x3C088889]
 c+=mul('polynomial','square',u(coeff[0]),'120C58')
 for i,co in enumerate(coeff[1:]):
  c+=plus('polynomial','polynomial',u(co),'120C polynomial coefficient '+str(i))
  if i<3:c+=mul('polynomial','square','polynomial','120C polynomial stage '+str(i))
 c+='    if(!compensated){\n'
 c+=mul('scalar_work_a','square','polynomial','120CAC')+plus('scalar_work_a','scalar_work_a','0xBE2AAAAAu','120CBC')+mul('scalar_work_a','cube','scalar_work_a','120CC0')+plus('result','x','scalar_work_a','120CC8')
 c+='    }else{\n'
 c+=mul('scalar_work_a','tail','0x3F000000u','120CD8')+msub('scalar_work_a','scalar_work_a','cube','polynomial','120CE0')+mul('scalar_work_a','square','scalar_work_a','120CEC')+plus('scalar_work_a','scalar_work_a','tail','120CF0',True)+msub('scalar_work_a','scalar_work_a','cube','0xBE2AAAAAu','120CF4')+plus('result','x','scalar_work_a','120CF8',True)
 c+='    }return result;\n}\n'
 c+='''// Fixed polynomial and correction graph from the source reduced cosine.
std::optional<std::uint32_t> reduced_rock_cosine(std::uint32_t x,std::uint32_t tail,RetailArmoryRocksMotionFailure& failure) noexcept {
 const auto magnitude=x&0x7fffffffu;if(magnitude<=0x31ffffffu)return 0x3F800000u;
'''+decl('square','polynomial','scalar_work_a','scalar_work_b','correction','result')
 c+=mul('square','x','x','1202D8')+mul('polynomial','square','0xAD47D74Eu','1202F4')
 coeff=[0x310F74F5,0xB493F27B,0x37D00D00,0xBAB60B60,0x3D2AAAAA]
 for i,co in enumerate(coeff):c+=plus('polynomial','polynomial',u(co),'1202 cosine coefficient '+str(i))+mul('polynomial','square','polynomial','1202 cosine stage '+str(i))
 c+=mul('scalar_work_a','square','polynomial','120364/1203AC')+msub('correction','scalar_work_a','x','tail','12036C/1203D0')+mul('scalar_work_b','square','0x3F000000u','12037C/1203C0')
 c+='    if(magnitude<=0x3E999999u){\n'+plus('scalar_work_b','scalar_work_b','correction','120380',True)+plus('result','0x3F800000u','scalar_work_b','12038C',True)+'    }else{\n'
 c+='    const std::uint32_t quarter=magnitude<=0x3F480000u?magnitude-0x1000000u:0x3E900000u;\n'
 c+=plus('scalar_work_b','scalar_work_b','quarter','1203CC',True)+plus('scalar_work_b','scalar_work_b','correction','1203D8',True)+plus('scalar_work_a','0x3F800000u','quarter','1203DC',True)+plus('result','scalar_work_a','scalar_work_b','1203E0',True)
 c+='    }return result;\n}\n'
 c+='''// Degree production and source small/medium quadrant reduction, not host trig.
std::optional<RockAngleComponents> rock_angle_components(float degrees,RetailArmoryRocksMotionFailure& failure) noexcept {
'''+decl('radian','head','tail','scalar_work_a','scalar_work_b','r','w','multiple','estimate','refined')
 c+=mul('radian','0x3C8EFA35u','word(degrees)','1A06D8 degree second operand')
 c+='''    const auto magnitude=radian&0x7fffffffu;
    if(magnitude>=0x43490F81u)return refuse(failure,RetailArmoryRocksMotionError::unadmitted_domain,"rocks large-angle reduction unbound");
    int quadrant=0;bool compensated=false;
    if(magnitude<=0x3F490FD8u){head=radian;tail=0;}
    else if(magnitude<=0x4016CBE3u){
      compensated=true;const bool negative=(radian>>31)!=0;quadrant=negative?-1:1;
'''
 c+='    if(!negative){\n'+plus('r','radian','0x3FC90F80u','11F2B0',True)+'    }else{\n'+plus('r','radian','0x3FC90F80u','11F324')+'    }\n'
 c+='''    w=0x37354442u;
    if((magnitude&0xfffffff0u)==0x3FC90FD0u){
      if(!negative){
'''+plus('r','r','0x373543FFu','11F300',True)+'      }else{\n'+plus('r','r','0x373543FFu','11F370')+'''      }w=0x2E85A308u;
    }
    if(!negative){
'''+plus('head','r','w','11F2C8',True)+plus('scalar_work_a','r','head','11F2D4',True)+plus('tail','scalar_work_a','w','11F2DC',True)+'    }else{\n'+plus('head','r','w','11F33C')+plus('scalar_work_a','r','head','11F348',True)+plus('tail','scalar_work_a','w','11F354')+'    }\n'
 c+='    }else{compensated=true;\n'
 c+=mul('estimate','magnitude','0x3F22F984u','11F3B8')+plus('estimate','estimate','0x3F000000u','11F3C8')
 c+='''    // Positive estimate <129: exact source truncation, then exact small-int conversion.
    const auto estimate_exponent=(estimate>>23)&255u;
    if(estimate_exponent<127u||estimate_exponent>134u)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"rocks reduction quadrant bounds");
    const auto n=((estimate&0x7fffffu)|0x800000u)>>(150u-estimate_exponent);
    if(!n||n>128u)return refuse(failure,RetailArmoryRocksMotionError::numeric_bounds,"rocks reduction quadrant");
    multiple=word(static_cast<float>(n));quadrant=int(n);
'''
 c+=mul('scalar_work_a','multiple','0x3FC90F80u','11F3E8')+mul('w','multiple','0x37354442u','11F3EC')+plus('r','magnitude','scalar_work_a','11F3F4',True)+plus('head','r','w','11F418/448',True)
 raw=(R/'libm-constants.private.bin').read_bytes();table=struct.unpack_from('<32I',raw,4)
 c+='    constexpr std::array<std::uint32_t,32> multiples_head{{'+','.join(u(x)for x in table)+'}};\n'
 c+='''    if(n>=32u||(magnitude&0xffffff00u)==multiples_head[n-1]){
      const int original_exponent=int(magnitude>>23);
      if(original_exponent-int((head>>23)&255u)>8){
'''
 c+='    refined=r;\n'+mul('scalar_work_a','multiple','0x373543FFu','11F488')+mul('scalar_work_b','multiple','0x2E85A308u','11F48C')+plus('r','r','scalar_work_a','11F490',True)+plus('w','refined','r','11F494',True)+plus('w','w','scalar_work_a','11F498',True)+plus('w','scalar_work_b','w','11F49C',True)+plus('head','r','w','11F4A0',True)
 c+='    if(original_exponent-int((head>>23)&255u)>25){refined=r;\n'+mul('scalar_work_a','multiple','0x2E85A300u','11F4DC')+mul('scalar_work_b','multiple','0x248D3131u','11F4E0')+plus('r','r','scalar_work_a','11F4E4',True)+plus('w','refined','r','11F4E8',True)+plus('w','w','scalar_work_a','11F4EC',True)+plus('w','scalar_work_b','w','11F4F0',True)+plus('head','r','w','11F4F4',True)+'    }}}\n'
 c+=plus('scalar_work_a','r','head','11F424',True)+plus('tail','scalar_work_a','w','11F428',True)
 c+='''    if(radian>>31){head^=0x80000000u;tail^=0x80000000u;quadrant=-quadrant;}
    }
    auto sine=reduced_rock_sine(head,tail,compensated,failure);if(!sine)return std::nullopt;
    auto cosine=reduced_rock_cosine(head,tail,failure);if(!cosine)return std::nullopt;
    switch(unsigned(quadrant)&3u){
      case 0:return RockAngleComponents{*sine,*cosine};
      case 1:return RockAngleComponents{*cosine,*sine^0x80000000u};
      case 2:return RockAngleComponents{*sine^0x80000000u,*cosine^0x80000000u};
      default:return RockAngleComponents{*cosine^0x80000000u,*sine};
    }
}
struct RockBasisWords{std::uint32_t xx,xy,xz,yx,yy,yz,zx,zy,zz;};
'''
 fields=['xx','xy','xz','yx','yy','yz','zx','zy','zz']
 for axis,vec in [('x',[0x3F800000,0,0]),('z',[0,0,0x3F800000]),('y',[0,0x3F800000,0])]:
  c+=f'std::optional<RockBasisWords> rock_rotation_{axis}(RockAngleComponents angle,RetailArmoryRocksMotionFailure& failure) noexcept {{\n'
  c+='    RockBasisWords basis;\n'+decl('t','scalar_work_a','scalar_work_b','ab','bc','ca','sa','sb','sc')
  c+=plus('t','0x3F800000u','angle.cosine','1A0770 one-minus-cosine',True)
  for i,f in enumerate(['xx','yy','zz']):
   c+=msub('scalar_work_a','0x3F800000u',u(vec[i]),u(vec[i]),'1A0500/52C/540')+mul('scalar_work_a','scalar_work_a','t','1A0504/530/544')+plus('basis.'+f,'0x3F800000u','scalar_work_a','1A0508/534/548',True)
  for dst,i,j in [('bc',1,2),('ab',0,1),('ca',2,0)]:c+=mul('scalar_work_a',u(vec[i]),u(vec[j]),'1A0550/558/55C')+mul(dst,'scalar_work_a','t','1A0554/560/564')
  for dst,i in [('sa',0),('sb',1),('sc',2)]:c+=mul(dst,u(vec[i]),'angle.sine','1A0514/568/574')
  for dst,left,right,sub in [('xy','ab','sc',False),('yx','ab','sc',True),('xz','ca','sb',True),('zx','ca','sb',False),('yz','bc','sa',False),('zy','bc','sa',True)]:c+=plus('basis.'+dst,left,right,'1A056C..599 '+dst,sub)
  c+='    return basis;\n}\n'
 # Source mode1 composes new rotation as left with prior rotation as right.
 c+='''std::optional<RockBasisWords> compose_rock_rotation(const RockBasisWords& next,const RockBasisWords& prior,RetailArmoryRocksMotionFailure& failure) noexcept {
 RockBasisWords result;
'''+decl('scalar_work_a','scalar_work_b','stage')
 for row in 'xyz':
  for col in 'xyz':
   c+=mul('scalar_work_a','prior.x'+col,'next.'+row+'x','1A0440 first composition term',False)
   c+=mul('scalar_work_b','prior.y'+col,'next.'+row+'y','1A0440 second composition term',False)+plus('stage','scalar_work_a','scalar_work_b','1A0440 second composition sum')
   c+=mul('scalar_work_b','prior.z'+col,'next.'+row+'z','1A0440 third composition term',False)+plus('result.'+row+col,'stage','scalar_work_b','1A0440 third composition sum')
 c+='    return result;\n}\n} // namespace\n'
 c+='''std::optional<RetailRendererMatrixValue> evaluate_retail_armory_rock_pose(
 const RetailArmoryRockPoseIntent& pose,RetailArmoryRocksMotionPolicy policy,RetailArmoryRocksMotionFailure& failure) noexcept {
 failure={};
 if(policy!=RetailArmoryRocksMotionPolicy::retained_aot_finite)return refuse(failure,RetailArmoryRocksMotionError::unbound_policy,"rocks transform numeric policy");
 if(!point_finite(pose.position)||!point_finite(pose.scale)||!finite_field(pose.angle_parameters_degrees.about_x)||!finite_field(pose.angle_parameters_degrees.about_z)||!finite_field(pose.angle_parameters_degrees.about_y))return refuse(failure,RetailArmoryRocksMotionError::invalid_value,"rocks transform finite normal-or-zero fields");
 if(pose.stage==RetailArmoryRockPoseStage::placement_reset){
  // This identity BASIS is source158050/1A0B30 mode0, not a missing-math fallback.
  return RetailRendererMatrixValue{{{1,0,0},{0,1,0},{0,0,1},pose.position},3};
 }
 if(pose.stage!=RetailArmoryRockPoseStage::scaled_euler)return refuse(failure,RetailArmoryRocksMotionError::unadmitted_domain,"rocks transform pose stage");
 const auto x=rock_angle_components(pose.angle_parameters_degrees.about_x,failure);if(!x)return std::nullopt;
 const auto z=rock_angle_components(pose.angle_parameters_degrees.about_z,failure);if(!z)return std::nullopt;
 const auto y=rock_angle_components(pose.angle_parameters_degrees.about_y,failure);if(!y)return std::nullopt;
 const auto rx=rock_rotation_x(*x,failure);if(!rx)return std::nullopt;
 const auto rz=rock_rotation_z(*z,failure);if(!rz)return std::nullopt;
 const auto ry=rock_rotation_y(*y,failure);if(!ry)return std::nullopt;
 const auto zx=compose_rock_rotation(*rz,*rx,failure);if(!zx)return std::nullopt;
 auto result=compose_rock_rotation(*ry,*zx,failure);if(!result)return std::nullopt;
'''
 for row,scale in [('x','x'),('y','y'),('z','z')]:
  for col in 'xyz':c+=mul('result->'+row+col,'result->'+row+col,'word(pose.scale.'+scale+')','1A0900 row scale second operand')
 c+=''' const auto position=RetailRendererPoint3{
  value((word(pose.position.x)&0x7fffffffu)?word(pose.position.x):0u),
  value((word(pose.position.y)&0x7fffffffu)?word(pose.position.y):0u),
  value((word(pose.position.z)&0x7fffffffu)?word(pose.position.z):0u)};
 return RetailRendererMatrixValue{{
  {value(result->xx),value(result->xy),value(result->xz)},
  {value(result->yx),value(result->yy),value(result->yz)},
  {value(result->zx),value(result->zy),value(result->zz)},position},0};
}
} // namespace mka::retail
'''
 C.write_text(c);print('transform lines',len(c.splitlines()),'bytes',len(c))
if __name__=='__main__':main()
