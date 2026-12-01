"""Portable all-phase hash test without a giant canonical input fixture."""
from pathlib import Path
import hashlib,json,struct,ctypes
from fractions import Fraction as Q
R=Path(__file__).resolve().parent
def pin(p):
 p=Path(p);h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(1<<20):h.update(b)
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())
def main():
 kernel=ctypes.windll.kernel32
 kernel.GetCurrentProcess.restype=ctypes.c_void_p
 kernel.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
 assert kernel.SetProcessAffinityMask(kernel.GetCurrentProcess(),0x10)
 freeze=json.loads((R/'ROTATION_REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text());assert pin(freeze['phase_reference']['path'])==freeze['phase_reference'];assert pin(freeze['samples']['path'])==freeze['samples']
 phase_raw=Path(freeze['phase_reference']['path']).read_bytes();phase_rows=list(struct.iter_unpack('<4I',phase_raw));assert len(phase_rows)==1048576
 c=struct.unpack('<f',struct.pack('<I',0x4822F983))[0];centers=0
 for phase,(lower,upper,_,__)in enumerate(phase_rows):
  bits=struct.unpack('<I',struct.pack('<f',(phase+.5)/c))[0];assert lower<=bits<=upper;centers+=1
 phase_hash=hashlib.sha256(b''.join(struct.pack('<2I',*x[2:])for x in phase_rows)).hexdigest()
 sampled=list(struct.iter_unpack('<3I',Path(freeze['samples']['path']).read_bytes()));assert len(sampled)==4107
 sample_hash=hashlib.sha256(b''.join(struct.pack('<2I',*x[1:])for x in sampled)).hexdigest()
 keyphases=[0,1,2,0x3ffff,0x40000,0x7ffff,0x80000,0xbffff,0xc0000,0xfffff];goldens=[]
 for q in keyphases:
  a,b,s,co=phase_rows[q];goldens.extend([[a,s,co],[b,s,co]])
 # c*floatULP +2sourceproductULPs +conservative doubledivision error.
 exact_c=Q(int(c*256),256);error=exact_c*Q(2)**-21+Q(2)*Q(2)**-4+Q(1,100000000)
 assert error<Q(1,2)
 text='''#include "native_test_sha256.hpp"
#include "mka/retail_armory_smoke_rotation.hpp"
#include <array>
#include <bit>
#include <cfenv>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#pragma STDC FENV_ACCESS ON
// Original full26DD20 retained-AOT policy; physicalEE equivalence isOPEN.
// Full interval rawSHA256 (frozen before candidate):
// '''+freeze['phase_reference']['sha256']+'''
// All1,048,576 reachablephase outputs are hashed below, with20literal original
// intervalboundary goldens and4107source-mappedangles. No private/AOT includes.
// Double arithmetic ONLY chooses an interior test angle (phase+.5)/sourceScale.
// It does not generate expected sine/cosine. Every nearest center was checked
// against frozen original intervals; a <.21phase totalerror bound also covers
// directed double/float conversion, safely inside each half-phase margin.
namespace {
using namespace mka::retail;
constexpr auto policy=RetailArmorySmokeNumericPolicy::retained_aot_finite;
std::size_t checks=0;
void require(bool condition,const char* message){++checks;if(!condition)throw std::runtime_error(message);}
float value(std::uint32_t x){return std::bit_cast<float>(x);}std::uint32_t word(float x){return std::bit_cast<std::uint32_t>(x);}
std::array<std::uint32_t,2> evaluate(float angle){RetailArmorySmokeProgramFailure failure;const auto r=evaluate_retail_armory_smoke_rotation(angle,policy,failure);require(r&&failure.kind==RetailArmorySmokeProgramError::none,"admitted source rotation");return {word(r->sine),word(r->cosine)};}
void digest_word(NativeTestSha256& digest,std::uint32_t x){const std::array<unsigned char,4>b{static_cast<unsigned char>(x),static_cast<unsigned char>(x>>8),static_cast<unsigned char>(x>>16),static_cast<unsigned char>(x>>24)};digest.add(b.data(),b.size());}
void check_all_phases(){NativeTestSha256 digest;std::array<unsigned char,65536> block{};std::size_t used=0;const double scale=static_cast<double>(value(0x4822F983u));
 for(std::uint32_t phase=0;phase<0x100000u;++phase){volatile double numerator=static_cast<double>(phase)+.5;volatile double center=numerator/scale;volatile float angle=static_cast<float>(center);for(const auto bits:evaluate(angle)){for(unsigned i=0;i<4;++i)block[used++]=static_cast<unsigned char>(bits>>(8*i));if(used==block.size()){digest.add(block.data(),used);used=0;}}}
 if(used)digest.add(block.data(),used);require(digest.finish()=="'''+phase_hash+'''","independent allphase original sine/cosine hash");}
constexpr std::array<std::uint32_t,4107> sampled_angles{{
'''+''.join(' 0x%08Xu,\n'%x[0]for x in sampled)+'''}};
void check_source_angles(){NativeTestSha256 digest;for(auto angle:sampled_angles)for(auto bits:evaluate(value(angle)))digest_word(digest,bits);require(digest.finish()=="'''+sample_hash+'''","independent source-mapped angle hash");}
struct Golden{std::uint32_t angle,sine,cosine;};
constexpr std::array<Golden,20> boundary_goldens{{
'''+''.join(' {0x%08Xu,0x%08Xu,0x%08Xu},\n'%tuple(x)for x in goldens)+'''}};
void check_boundaries_and_refusals(){for(const auto& golden:boundary_goldens){auto actual=evaluate(value(golden.angle));require(actual[0]==golden.sine&&actual[1]==golden.cosine,"literal original intervalboundary");}
 RetailArmorySmokeProgramFailure failure;for(auto angle:{0xBF800000u,0x40C90FDAu,0x7FC00000u,0x7F800000u,1u})require(!evaluate_retail_armory_smoke_rotation(value(angle),policy,failure),"unadmitted sourceangle refusal");require(!evaluate_retail_armory_smoke_rotation(0,static_cast<RetailArmorySmokeNumericPolicy>(7),failure),"unbound numeric policy");const auto zero=evaluate(value(0x80000000u));require(zero[0]==0&&zero[1]==0x3F800000u,"negativezero sourcephase0");}
}
int main(){std::cout<<"NATIVE_ARMORY_SMOKE_ROTATION_READY\\n"<<std::flush;try{const auto saved=std::fegetround();for(int mode:{FE_TONEAREST,FE_DOWNWARD,FE_UPWARD}){require(std::fesetround(mode)==0,"rotation roundmode");check_all_phases();check_source_angles();check_boundaries_and_refusals();}require(std::fesetround(saved)==0,"restore roundmode");std::cout<<"PASS retained-AOT smoke rotation "<<checks<<" checks\\n";return 0;}catch(const std::exception&e){std::cerr<<"FAIL "<<e.what()<<'\\n';return 1;}}
'''
 path=R/'proposal/tests/test_retail_armory_smoke_rotation.cpp';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
 result=dict(status='PORTABLE_SMOKE_ROTATION_PROPOSAL_FROZEN_NOT_BUILT',original_reference=pin(R/'ROTATION_REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),phase_raw=pin(freeze['phase_reference']['path']),phase_sine_cosine_sha256=phase_hash,source_samples_raw=pin(freeze['samples']['path']),source_sine_cosine_sha256=sample_hash,measured=pin(R/'ROTATION_COMPARISON_RESULT.json'),header=pin(R/'proposal/runtime/include/mka/retail_armory_smoke_rotation.hpp'),source=pin(R/'proposal/runtime/src/native/retail_armory_smoke_rotation.cpp'),test=pin(path),center_input_orientation=dict(nearest_all_original_intervals_validated=centers,exact_error_bound_phase_units=str(error),bound_less_than_half_phase=True,scope='Ordinary double only selects input interiorpoints, never expectedoutput. Source prefix productULP max1/16; conservativelyallowtwoULPs plusinputfloatconversion*c plus1e-8for doubledivision. Allnormal/domainanglesinrange.'),controller=pin(__file__),limits=['RetainedAOT policy,physicalEE equivalenceOPEN.','No guestcache/sentinel or syntheticidentity.','Parentowns adoption/build/render/lifecycle/gates.'])
 (R/'PORTABLE_ROTATION_PROPOSAL.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
