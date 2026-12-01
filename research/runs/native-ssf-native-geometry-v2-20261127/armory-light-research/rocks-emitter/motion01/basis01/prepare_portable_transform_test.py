"""Portable full-transform test; digests only from pre-native reference bytes."""
from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 freeze=json.loads((R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text());assert pin(freeze['raw_reference']['path'])==freeze['raw_reference']
 allrows=list(struct.iter_unpack('<23I',(R/'full-basis-reference.private.bin').read_bytes()));assert len(allrows)==5547
 selected=allrows[:453]+allrows[-36:];continuous=allrows[453:-36];assert len(continuous)==5058
 groups=[]
 for stage in range(2):
  rows=[x for x in selected if x[0]==stage];b=b''.join(struct.pack('<13I',*x[10:])for x in rows);groups.append(dict(stage=stage,cases=len(rows),sha256=hashlib.sha256(b).hexdigest()))
 trajectory_hash=hashlib.sha256(b''.join(struct.pack('<23I',*x)for x in continuous)).hexdigest()
 text='''#include "native_test_sha256.hpp"
#include "mka/retail_armory_rocks_transform.hpp"
#include <array>
#include <bit>
#include <cfenv>
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#pragma STDC FENV_ACCESS ON
// Retained-AOT component policy, not physical EE or whole-game equivalence.
// Complete unchanged157F40/158050 connected reference had no matrix hooks.
// Frozen reference BEFORE native authoring, SHA256:
// 2c82812002d9e42ce10fb61e8fa02b39e8e89162c3e0b96a096fd650d23eebfc
// Compare12semanticXYZ fields and2native math-property bits. Source padding and
// unrelated cache flags are excluded. No private/AOT/ISA reference dependency.
namespace {
using namespace mka::retail;
constexpr auto policy=RetailArmoryRocksMotionPolicy::retained_aot_finite;
std::size_t checks=0;
void require(bool ok,const char* message){++checks;if(!ok)throw std::runtime_error(message);}
float value(std::uint32_t x){return std::bit_cast<float>(x);}std::uint32_t word(float x){return std::bit_cast<std::uint32_t>(x);}
void digest_word(NativeTestSha256& digest,std::uint32_t x){const std::array<unsigned char,4>b{static_cast<unsigned char>(x),static_cast<unsigned char>(x>>8),static_cast<unsigned char>(x>>16),static_cast<unsigned char>(x>>24)};digest.add(b.data(),b.size());}
RetailArmoryRockPoseIntent pose(const std::array<std::uint32_t,10>& x){return {static_cast<RetailArmoryRockPoseStage>(x[0]),{value(x[1]),value(x[2]),value(x[3])},{value(x[4]),value(x[5]),value(x[6])},{value(x[7]),value(x[8]),value(x[9])}};}
std::array<std::uint32_t,10> pose_words(const RetailArmoryRockPoseIntent& p){return {std::uint32_t(p.stage),word(p.position.x),word(p.position.y),word(p.position.z),word(p.scale.x),word(p.scale.y),word(p.scale.z),word(p.angle_parameters_degrees.about_x),word(p.angle_parameters_degrees.about_z),word(p.angle_parameters_degrees.about_y)};}
std::array<std::uint32_t,13> evaluate(const RetailArmoryRockPoseIntent& p){RetailArmoryRocksMotionFailure failure;auto r=evaluate_retail_armory_rock_pose(p,policy,failure);require(bool(r)&&failure.kind==RetailArmoryRocksMotionError::none,"valid source pose refused");const auto&a=r->affine;return {word(a.right.x),word(a.right.y),word(a.right.z),word(a.up.x),word(a.up.y),word(a.up.z),word(a.at.x),word(a.at.y),word(a.at.z),word(a.translation.x),word(a.translation.y),word(a.translation.z),r->properties};}
constexpr std::array<std::array<std::uint32_t,10>,489> inputs{{
'''
 for row in selected:text+='    {{'+','.join('0x%08Xu'%x for x in row[:10])+'}},\n'
 text+='''}};
void check_constructed_digests(){
 struct Group{unsigned stage,count;const char* hash;};
 constexpr std::array<Group,2> groups{{
'''
 for g in groups:text+='    {%du,%du,"%s"},\n'%(g['stage'],g['cases'],g['sha256'])
 text+=''' }};
 for(const auto& group:groups){NativeTestSha256 digest;unsigned count=0;
  for(const auto& input:inputs){if(input[0]!=group.stage)continue;for(auto w:evaluate(pose(input)))digest_word(digest,w);++count;}
  require(count==group.count,"pose stage count");require(digest.finish()==group.hash,"frozen full-transform digest");
 }
}
void check_continuous_trajectories(){NativeTestSha256 digest;unsigned steps=0;
 for(unsigned skip=0;skip<40;++skip){NativeRetailRandom random;RetailRandomFailure rf;RetailArmoryRocksMotionFailure failure;
  require(random.seed(1,rf),"trajectory seed");for(unsigned i=0;i<skip;++i)require(bool(random.next(rf)),"trajectory stream skip");
  auto particle=skip<20?make_retail_armory_primary_rock(random,policy,failure):make_retail_armory_rock_fragment({0,value(0xBF19999Au),value(0xC1640000u)},random,policy,failure);
  require(bool(particle),"trajectory creation");bool removed=false;
  for(unsigned step=0;step<1024;++step){auto update=particle->mode==RetailArmoryRockMode::flight?advance_retail_armory_rock_flight(*particle,random,policy,failure):advance_retail_armory_rock_falling(*particle,policy,failure);
   require(bool(update),"trajectory update");particle=update->particle;
   for(auto w:pose_words(update->pose))digest_word(digest,w);
   for(auto w:evaluate(update->pose))digest_word(digest,w);++steps;
   if(update->removal_threshold_crossed){removed=true;break;}
  }require(removed,"source particle removal bound");
 }
 require(steps==5058,"continuous source step count");
 require(digest.finish()=="'''+trajectory_hash+'''","frozen continuous pose+full-basis digest");
}
void check_named_refusals_and_zero(){
 RetailArmoryRocksMotionFailure failure;RetailArmoryRockPoseIntent p{RetailArmoryRockPoseStage::scaled_euler,{value(0x80000000u),0,value(0x80000000u)},{1,1,1},{20000,0,0}};
 require(!evaluate_retail_armory_rock_pose(p,policy,failure)&&failure.kind==RetailArmoryRocksMotionError::unadmitted_domain,"large reduction named refusal");
 p.angle_parameters_degrees={value(1),0,0};require(!evaluate_retail_armory_rock_pose(p,policy,failure)&&failure.kind==RetailArmoryRocksMotionError::invalid_value,"subnormal angle refused");
 p.angle_parameters_degrees={};p.position.x=value(0x7FC00000u);require(!evaluate_retail_armory_rock_pose(p,policy,failure),"NaN position refused");
 p.position.x=value(0x80000000u);p.scale.x=value(0x7F800000u);require(!evaluate_retail_armory_rock_pose(p,policy,failure),"infinite scale refused");p.scale.x=1;
 require(!evaluate_retail_armory_rock_pose(p,static_cast<RetailArmoryRocksMotionPolicy>(7),failure)&&failure.kind==RetailArmoryRocksMotionError::unbound_policy,"unknown numeric policy refused");
 p.stage=static_cast<RetailArmoryRockPoseStage>(7);require(!evaluate_retail_armory_rock_pose(p,policy,failure),"unknown pose stage refused");
 p.stage=RetailArmoryRockPoseStage::placement_reset;auto placed=evaluate(p);require(placed[9]==0x80000000u&&placed[11]==0x80000000u&&placed[12]==3,"source placement preserves signedzero and basis properties");
 p.stage=RetailArmoryRockPoseStage::scaled_euler;auto updated=evaluate(p);require(updated[9]==0&&updated[11]==0&&updated[12]==0,"source scaled update normalizes signedzero and clears properties");
}
} // namespace
int main(){std::cout<<"NATIVE_ARMORY_ROCKS_TRANSFORM_READY\\n"<<std::flush;
 try{const auto saved=std::fegetround();for(int mode:{FE_TONEAREST,FE_DOWNWARD,FE_UPWARD}){require(std::fesetround(mode)==0,"rounding mode");check_constructed_digests();check_continuous_trajectories();}
  require(std::fesetround(saved)==0,"restore rounding");check_named_refusals_and_zero();std::cout<<"PASS retained-AOT transform policy "<<checks<<" checks\\n";return 0;
 }catch(const std::exception&e){std::cerr<<"FAIL "<<e.what()<<'\\n';return 1;}}
'''
 path=R/'proposal/tests/test_retail_armory_rocks_transform.cpp';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
 receipt=dict(status='PORTABLE_FULL_TRANSFORM_PROPOSAL_FROZEN_NOT_BUILT',reference=pin(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),raw=pin(R/'full-basis-reference.private.bin'),measured=pin(R/'TRANSFORM_COMPARISON_RESULT.json'),constructed_groups=groups,continuous=dict(cases=5058,sha256=trajectory_hash,schema='23LE32:poseStage,positionXYZ,scaleXYZ,angleXZY,then12matrixXYZ+nativeproperties'),header=pin(R/'proposal/runtime/include/mka/retail_armory_rocks_transform.hpp'),source=pin(R/'proposal/runtime/src/native/retail_armory_rocks_transform.cpp'),test=pin(path),controller=pin(__file__),limits=['Retained-AOT policy, physicalEE equivalence OPEN.','Large-angle reduction named refusal; actual producer lifetime bounds documented separately.','12semanticXYZ lanes+native2mathproperties; no padding/sourcecaches claim.'])
 (R/'PORTABLE_TRANSFORM_PROPOSAL.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
