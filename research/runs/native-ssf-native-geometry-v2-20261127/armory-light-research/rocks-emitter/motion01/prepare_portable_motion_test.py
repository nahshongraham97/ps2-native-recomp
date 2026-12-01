"""Expected digest source is only pre-candidate reference; never native output."""
from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 frozen=json.loads((R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text());assert pin(frozen['reference']['path'])==frozen['reference']
 raw=(R/'reference-cases.private.bin').read_bytes();rows=list(struct.iter_unpack('<42I',raw));assert len(rows)==525
 groups=[]
 for kind in range(6):
  selected=[x for x in rows if x[0]==kind];blob=b''.join(struct.pack('<21I',*(x[20:40]+x[41:42]))for x in selected)
  groups.append(dict(kind=kind,cases=len(selected),sha256=hashlib.sha256(blob).hexdigest(),schema='LE32:18 particle fields, floor_hit, removal_or_timer_elapsed, next_shared_random_word; no native instrumentation-count field'))
 driver=(R/'candidate.private.cpp').read_text();support=driver[driver.index('using namespace mka::retail;'):driver.index('void run(){')]
 support=support.replace('unsigned checks=0;','std::size_t checks=0;')
 test='''#include "native_test_sha256.hpp"
#include "mka/retail_armory_rocks_motion.hpp"
#include <array>
#include <bit>
#include <cfenv>
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <thread>
#pragma STDC FENV_ACCESS ON
// Component under retained AOT arithmetic policy, not physical EE equivalence.
// Frozen reference raw-vector SHA256 (before candidate authoring):
// 9e344677b474d7cf4211aa3f404a96d98a427d0fba38b2535dbbb349bd563bfb
// Reference basis was deliberately unasserted: only the source-proved position
// projection was supplied to original particle bodies. No whole-function claim.
// Inputs below are authored typed-field test data, not original payload bytes.
namespace {
'''+support+'''
struct Input { std::uint32_t kind,skip;std::array<std::uint32_t,18> particle; };
constexpr std::array<Input,525> inputs{{
'''
 for x in rows:test+='    {'+str(x[0])+'u,'+str(x[1])+'u,{{'+','.join('0x%08Xu'%z for z in x[2:20])+'}}},\n'
 test+='''}};
struct Group {std::uint32_t kind,count;const char* expected;};
constexpr std::array<Group,6> groups{{
'''
 for g in groups:test+='    {%du,%du,"%s"},\n'%(g['kind'],g['cases'],g['sha256'])
 test+='''}};
void digest_word(NativeTestSha256& digest,std::uint32_t x){
 const std::array<unsigned char,4> le{static_cast<unsigned char>(x),static_cast<unsigned char>(x>>8),static_cast<unsigned char>(x>>16),static_cast<unsigned char>(x>>24)};digest.add(le.data(),le.size());
}
void check_reference_digests(){
 for(const auto& group:groups){NativeTestSha256 digest;unsigned count=0;
  for(const auto& input:inputs){if(input.kind!=group.kind)continue;
   NativeRetailRandom random;RetailRandomFailure rf;require(random.seed(1,rf),"seed");for(unsigned i=0;i<input.skip;++i)require(bool(random.next(rf)),"stream skip");
   RetailArmoryRocksMotionFailure f;auto p=unpack(input.particle.data());std::array<std::uint32_t,22> actual{};
   switch(input.kind){
    case 0:{auto r=make_retail_armory_primary_rock(random,policy,f);require(bool(r),"primary");actual=pack(*r);break;}
    case 1:{auto r=make_retail_armory_rock_fragment(p.position,random,policy,f);require(bool(r),"fragment");actual=pack(*r);break;}
    case 2:{auto r=advance_retail_armory_rock_flight(p,random,policy,f);require(bool(r),"flight");actual=pack(r->particle);actual[18]=r->floor_hit;actual[19]=r->removal_threshold_crossed;
     require(w(r->pose.position.x)==actual[2]&&w(r->pose.position.y)==actual[3]&&w(r->pose.position.z)==actual[4],"pose position");
     require(r->pose.stage==RetailArmoryRockPoseStage::scaled_euler,"update pose stage");break;}
    case 3:{auto r=advance_retail_armory_rock_falling(p,policy,f);require(bool(r),"falling");actual=pack(r->particle);actual[18]=r->floor_hit;actual[19]=r->removal_threshold_crossed;break;}
    case 4:{auto r=advance_retail_armory_rocks_emission_timer(p.position.x,p.position.y,policy,f);require(bool(r),"timer");actual=pack(p);actual[2]=w(r->remaining);actual[19]=r->elapsed;break;}
    case 5:{auto r=sample_retail_armory_rocks_impact_height(p.position.x,random,policy,f);require(bool(r),"impact");actual=pack(p);actual[2]=w(*r);break;}
    default:throw std::runtime_error("case kind");
   }
   require(f.kind==RetailArmoryRocksMotionError::none,"successful failure state");
   // Next stream word independently detects extra/missing draws. There is no
   // fabricated native draw counter and no reference code on this test path.
   const auto next=random.next(rf);require(bool(next),"next stream word");
   for(unsigned i=0;i<20;++i)digest_word(digest,actual[i]);digest_word(digest,*next);++count;
  }
  require(count==group.count,"group count");require(digest.finish()==group.expected,"independent frozen motion digest");
 }
}
'''
 test+=driver[driver.index('void refusals(){'):driver.index('int main(){')]
 test+='''void check_explicit_source_rules(){
 NativeRetailRandom random;RetailRandomFailure rf;RetailArmoryRocksMotionFailure f;require(random.seed(1,rf),"explicit seed");
 RetailArmoryRockParticle p{};p.bounce_count=2;p.scale={1,1,1};p.position={v(0x80000000u),v(0x80000000u),v(0x80000000u)};
 p.displacement_per_update=p.position;p.angle_parameters_degrees={720,720,720};p.spin_per_update={1,360,361};
 auto r=advance_retail_armory_rock_flight(p,random,policy,f);require(bool(r),"asymmetric rule input");
 require(r->particle.angle_parameters_degrees.about_x==361,"first angle subtracts once");
 require(r->particle.angle_parameters_degrees.about_z==720,"second uses spin condition");
 require(r->particle.angle_parameters_degrees.about_y==1081,"third angle remains unwrapped");
 require(r->particle.spin_per_update.about_y==1,"third SPIN subtracts once");
 require(w(r->particle.position.x)==0&&w(r->particle.position.y)==0&&w(r->particle.position.z)==0,"update normalizes signed zero position");
 p.mode=RetailArmoryRockMode::falling;p.bounce_count=0;p.position={0,0,-21};p.displacement_per_update={};
 auto tie=advance_retail_armory_rock_falling(p,policy,f);require(tie&&!tie->removal_threshold_crossed,"strict removal tie");
 auto zero=advance_retail_armory_rocks_emission_timer(1,1,policy,f);require(zero&&zero->elapsed&&w(zero->remaining)==0,"timer equality expires");
}
} // namespace
int main(){
 std::cout<<"NATIVE_ARMORY_ROCKS_MOTION_READY\\n"<<std::flush;
 try{const auto saved=std::fegetround();
  for(const int mode:{FE_TONEAREST,FE_DOWNWARD,FE_UPWARD}){require(std::fesetround(mode)==0,"rounding mode");check_reference_digests();}
  require(std::fesetround(saved)==0,"restore rounding");refusals();check_explicit_source_rules();
  std::cout<<"PASS retained-AOT motion policy "<<checks<<" checks\\n";return 0;
 }catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\\n';return 1;}
}
'''
 path=R/'proposal/tests/test_retail_armory_rocks_motion.cpp';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(test)
 receipt=dict(status='FROZEN_PORTABLE_PROPOSAL_NOT_BUILT',reference_freeze=pin(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),reference_raw=pin(R/'reference-cases.private.bin'),candidate_result=pin(R/'MOTION_COMPARISON_RESULT.json'),groups=groups,header=pin(R/'proposal/runtime/include/mka/retail_armory_rocks_motion.hpp'),source=pin(R/'proposal/runtime/src/native/retail_armory_rocks_motion.cpp'),test=pin(path),controller=pin(__file__),limits=['Full transform basis not compared.','Falling original a2=0 excludes effects; impact scalar tested separately.','Primary/timer/impact reference literal source projection, not whole-body execution.','Retained AOT arithmetic convention only; physical EE equivalence OPEN.'])
 (R/'PORTABLE_MOTION_PROPOSAL.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
