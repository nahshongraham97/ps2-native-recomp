"""Portable independent expected hashes from frozen reference files only."""
from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent;E=R.parent;REF=E/'model01/reference05'
def pin(p):
 p=Path(p);h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(1<<20):h.update(b)
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())
def main():
 rf=json.loads((REF/'REFERENCE_RESULT.json').read_text());sf=json.loads((R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text());assert pin(rf['all_outputs']['path'])==rf['all_outputs'];assert pin(sf['raw']['path'])==sf['raw']
 ranges=[];sparse=[]
 with Path(rf['all_outputs']['path']).open('rb')as f:
  for pair in range(7):
   b=f.read(0x2000000);assert len(b)==0x2000000;ranges.append(hashlib.sha256(b).hexdigest())
   for unit in [0,1,2,0x3fffff,0x400000,0x7ffffe,0x7fffff]:sparse.append([pair,unit,struct.unpack_from('<I',b,unit*4)[0]])
 positive=json.loads((R/'positive-carry-reference02/POSITIVE_CARRY_REFERENCE.json').read_text());assert pin(positive['raw']['path'])==positive['raw']
 rows=list(struct.iter_unpack('<35I',Path(sf['raw']['path']).read_bytes()));assert len(rows)==728
 rows+=list(struct.iter_unpack('<35I',Path(positive['raw']['path']).read_bytes()));assert len(rows)==765;small=[]
 for kind in range(4):
  selected=[x for x in rows if x[0]==kind];b=b''.join(struct.pack('<16I',*(x[17:32]+x[34:35]))for x in selected);small.append(dict(kind=kind,count=len(selected),sha256=hashlib.sha256(b).hexdigest()))
 stream=list(struct.iter_unpack('<3I',Path(rf['raw_stream']['path']).read_bytes()));rawhash=hashlib.sha256(b''.join(struct.pack('<I',x[1])for x in stream)).hexdigest()
 private=(R/'candidate.private.cpp').read_text();support=private[private.index('using namespace mka::retail;'):private.index('void ranges(){')]
 text='''#include "native_test_sha256.hpp"
#include "mka/retail_armory_smoke_program.hpp"
#include <array>
#include <bit>
#include <cfenv>
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <thread>
#pragma STDC FENV_ACCESS ON
// Retained-AOT scalar/ACC policy, not physical EE or whole-FX equivalence.
// Expected seven pair-major8,388,608-word LE32 ranges were frozen before mapping:
// raw SHA256 0c869a06e5682d2636c05080f10104264b6045d87edd652d630e2d7e9b33023b.
// First728source numeric projections preceded the firstdraft.37positive-carry
// source controls followed domain-gap discovery and preceded the correction.
// No AOT/FPU/CPU/private/runtime reference includes.
namespace {
'''+support+'''
void digest_word(NativeTestSha256& digest,std::uint32_t x){const std::array<unsigned char,4>b{static_cast<unsigned char>(x),static_cast<unsigned char>(x>>8),static_cast<unsigned char>(x>>16),static_cast<unsigned char>(x>>24)};digest.add(b.data(),b.size());}
constexpr std::array<const char*,7> range_hashes{{
'''+''.join(' "'+h+'",\n'for h in ranges)+'''}};
void check_range_digests(){for(unsigned pair=0;pair<7;++pair){NativeTestSha256 digest;std::array<unsigned char,65536> block{};std::size_t used=0;
 for(std::uint32_t unit=0;unit<0x800000u;++unit){RetailArmorySmokeProgramFailure failure;const auto result=map_retail_armory_smoke_range(static_cast<RetailArmorySmokeRange>(pair),unit,policy,failure);require(result&&failure.kind==RetailArmorySmokeProgramError::none,"admitted source range");const auto bits=w(*result);for(unsigned i=0;i<4;++i)block[used++]=static_cast<unsigned char>(bits>>(8*i));if(used==block.size()){digest.add(block.data(),used);used=0;}}
 if(used)digest.add(block.data(),used);require(digest.finish()==range_hashes[pair],"independent exhaustive smoke range hash");}}
struct RangeGolden{unsigned pair,unit;std::uint32_t expected;};
constexpr std::array<RangeGolden,49> range_goldens{{
'''+''.join(' {%du,0x%08Xu,0x%08Xu},\n'%tuple(x)for x in sparse)+'''}};
void check_range_rounding(){for(int mode:{FE_DOWNWARD,FE_UPWARD}){require(std::fesetround(mode)==0,"range rounding mode");for(const auto& golden:range_goldens){RetailArmorySmokeProgramFailure failure;const auto result=map_retail_armory_smoke_range(static_cast<RetailArmorySmokeRange>(golden.pair),golden.unit,policy,failure);require(result&&w(*result)==golden.expected,"independent range rounding golden");}}}
constexpr std::array<std::array<std::uint32_t,17>,765> inputs{{
'''
 for row in rows:text+=' {{'+','.join('0x%08Xu'%x for x in row[:17])+'}},\n'
 text+='''}};
struct Group{unsigned kind,count;const char*hash;};
constexpr std::array<Group,4> groups{{
'''+''.join(' {%du,%du,"%s"},\n'%(g['kind'],g['count'],g['sha256'])for g in small)+'''}};
void check_small_digests(){for(const auto& group:groups){NativeTestSha256 digest;unsigned count=0;
 for(const auto& row:inputs){if(row[0]!=group.kind)continue;NativeRetailFxRandom random;RetailFxRandomFailure rf;for(unsigned i=0;i<row[1];++i)require(bool(random.next_unit_mantissa(rf)),"shared stream skip");RetailArmorySmokeProgramFailure failure;std::array<std::uint32_t,15> actual{};
  if(row[0]==0){auto result=make_retail_armory_smoke_particle({v(row[2]),v(row[3]),v(row[4])},random,policy,failure);require(bool(result),"particle creation");actual=pack(*result);}
  else if(row[0]==1){auto result=advance_retail_armory_smoke_particle(unpack(row.data()+2),v(row[16]),policy,failure);require(bool(result),"old particle update");actual=pack(result->particle);actual[14]=result->kill;}
  else if(row[0]==2){RetailArmorySmokeEmitterProgress p{v(row[2]),v(row[3]),v(row[4]),v(row[5]),row[6],row[7],row[8]!=0,row[9]!=0};auto result=advance_retail_armory_smoke_emission(p,v(row[16]),12u-(row[10]%13u),policy,failure);require(bool(result),"fixed emission progress");actual=pack(result->emitter);actual[8]=result->requested_particles;}
  else if(row[0]==3){auto result=reset_retail_armory_smoke_emitter({},random,policy,failure);require(bool(result),"fixed duration reset");actual=pack(*result);}
  else throw std::runtime_error("numeric case kind");
  require(failure.kind==RetailArmorySmokeProgramError::none,"successful failure state");for(auto bits:actual)digest_word(digest,bits);auto next=random.next_unit_mantissa(rf);require(bool(next),"next shared draw");digest_word(digest,*next);++count;
 }require(count==group.count,"numeric group count");require(digest.finish()==group.hash,"independent smoke program hash");}}
void check_stream_reset_and_refusals(){RetailArmorySmokeProgramFailure failure;RetailFxRandomFailure rf;
 NativeRetailFxRandom stream;NativeTestSha256 digest;for(unsigned i=0;i<4096;++i){const auto next=stream.next_unit_mantissa(rf);require(bool(next),"raw shared FX draw");digest_word(digest,*next);}require(digest.finish()=="'''+rawhash+'''","independent4096rawFXstream hash");
 NativeRetailFxRandom reset_random;RetailArmorySmokeEmitterProgress prior{17,1,v(0xBF000000u),2,2,0,false,true};const auto reset=reset_retail_armory_smoke_emitter(prior,reset_random,policy,failure);
 require(reset&&reset->emitted_time==17&&reset->elapsed==0&&reset->emission_carry==0&&reset->chosen_duration==2&&reset->emitted_particles==0&&reset->completed_repeats==0&&reset->inactive&&!reset->emission_started,"reset preserves cumulative time and clears only source reset fields");
 require(reset_random.next_unit_mantissa(rf)==0x'''+('%08X'%stream[1][1])+'''u,"duration2 reset still consumes one draw");
 NativeRetailFxRandom rejected;
 require(!sample_retail_armory_smoke_range(static_cast<RetailArmorySmokeRange>(7),rejected,policy,failure),"unknown range refuses");
 require(!map_retail_armory_smoke_range(RetailArmorySmokeRange::size,0x800000u,policy,failure),"oversized unit refuses");
 require(!make_retail_armory_smoke_particle({v(1),0,0},rejected,policy,failure),"subnormal origin refuses");
 require(!make_retail_armory_smoke_particle({v(0x7FC00000u),0,0},rejected,policy,failure),"NaN origin refuses");
 require(rejected.next_unit_mantissa(rf)==0x'''+('%08X'%stream[0][1])+'''u,"refusals before shared entropy");
 NativeRetailFxRandom foreign;bool wrong=false;std::thread t([&]{RetailArmorySmokeProgramFailure f;wrong=!make_retail_armory_smoke_particle({},foreign,policy,f)&&f.kind==RetailArmorySmokeProgramError::random&&f.random.kind==RetailFxRandomError::wrong_thread;});t.join();require(wrong,"wrong thread refuses before FX draw");
}
void check_independent_source_controls(){RetailArmorySmokeProgramFailure failure;
 RetailArmorySmokeParticle p{{},{},0,0,0,{110,76,61,255},0};
 // Constructed zero-size scalar block: source literal times1 plus0 is exactly
 // that literal under retained policy, independently of the candidate.
 auto literal=advance_retail_armory_smoke_particle(p,1,policy,failure);require(literal&&w(literal->particle.size)==0x3C75C290u,"exact authored size literal");
 p.size=1;p.age=18;auto fade=advance_retail_armory_smoke_particle(p,1,policy,failure);require(fade&&fade->particle.age==19&&fade->particle.rgba[3]==212&&fade->particle.uv_frame==5,"AGE FIRST drives same-update fade and holdUV");
 p.age=24;auto tie=advance_retail_armory_smoke_particle(p,0,policy,failure);require(tie&&!tie->kill&&tie->particle.rgba[3]==0,"strict kill retains age24");auto over=advance_retail_armory_smoke_particle(p,.125f,policy,failure);require(over&&over->kill,"strict kill removes above24");
 p.age=0;require(!advance_retail_armory_smoke_particle(p,-1,policy,failure),"negative Session step refuses");
 RetailArmorySmokeEmitterProgress emitter{0,0,0,2,0,0,false,false};auto full=advance_retail_armory_smoke_emission(emitter,.5f,0,policy,failure);
 require(full&&full->requested_particles==0&&full->emitter.elapsed==.5f&&full->emitter.emitted_time==.5f&&full->emitter.emission_carry==-.5f,"capacity clipping follows timer and carry effects");
 emitter.elapsed=2;emitter.emission_carry=-.5f;emitter.emitted_time=3;auto finished=advance_retail_armory_smoke_emission(emitter,1,12,policy,failure);require(finished&&finished->requested_particles==0&&finished->emission_finished&&finished->emitter.elapsed==2&&finished->emitter.emitted_time==3&&finished->emitter.emission_carry==-.5f,"completed source predicate returns without progress effects");
 emitter={0,0,v(0x34000000u),2,0,0,false,false};auto positive=advance_retail_armory_smoke_emission(emitter,0,12,policy,failure);require(positive&&w(positive->emitter.emission_carry)==0x34000000u&&positive->requested_particles==0,"source-produced small positive carry survives next update");
 emitter.emission_carry=v(0x3727C5ACu);require(bool(advance_retail_armory_smoke_emission(emitter,0,12,policy,failure)),"exact sourceepsilon is included");emitter.emission_carry=v(0x3727C5ADu);require(!advance_retail_armory_smoke_emission(emitter,0,12,policy,failure),"above sourceepsilon is refused");emitter.emission_carry=-1;require(!advance_retail_armory_smoke_emission(emitter,0,12,policy,failure),"minusone carry is excluded");
}
} // namespace
int main(){std::cout<<"NATIVE_ARMORY_SMOKE_PROGRAM_READY\\n"<<std::flush;try{const auto saved=std::fegetround();require(std::fesetround(FE_TONEAREST)==0,"nearest");check_range_digests();check_range_rounding();for(int mode:{FE_TONEAREST,FE_DOWNWARD,FE_UPWARD}){require(std::fesetround(mode)==0,"small rounding");check_small_digests();}require(std::fesetround(saved)==0,"restore rounding");check_stream_reset_and_refusals();check_independent_source_controls();std::cout<<"PASS retained-AOT smoke program "<<checks<<" checks\\n";return 0;}catch(const std::exception&e){std::cerr<<"FAIL "<<e.what()<<'\\n';return 1;}}
'''
 path=R/'proposal/tests/test_retail_armory_smoke_program.cpp';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
 result=dict(status='PORTABLE_SMOKE_PROPOSAL_REVISION02_FROZEN_NOT_BUILT',range_reference=pin(REF/'REFERENCE_RESULT.json'),range_raw=pin(rf['all_outputs']['path']),small_reference=pin(R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),small_raw=pin(sf['raw']['path']),positive_carry_reference=pin(R/'positive-carry-reference02/POSITIVE_CARRY_REFERENCE.json'),positive_carry_raw=pin(positive['raw']['path']),range_sha256=ranges,small_groups=small,raw_stream_mantissa_hash=rawhash,raw_stream_reference=pin(rf['raw_stream']['path']),header=pin(R/'proposal/runtime/include/mka/retail_armory_smoke_program.hpp'),source=pin(R/'proposal/runtime/src/native/retail_armory_smoke_program.cpp'),test=pin(path),first_measurement=pin(R/'candidate-domain-gap01/SMOKE_COMPARISON_RESULT.json'),corrected_measurement=pin(R/'corrected-comparison02/CORRECTED_CARRY_COMPARISON.json'),first_portable=pin(R/'candidate-domain-gap01/PORTABLE_SMOKE_PROPOSAL.json'),controller=pin(__file__),limits=['Retained-AOT scalar/ACC convention, physicalEE OPEN.','No wholeFX/resource/task/render claim; parent owns actual6slot12particle owner.','Frozen source-small reference declares numeric projections; no original executable/gameplay run.','First728casepass missed positive carry domain;37newindependent controls precede correctedcandidate and olddomain variant is rejected. Range/creation/behavior/resetbody prefix unchanged; exhaustive range not rerun privately.'])
 (R/'PORTABLE_SMOKE_PROPOSAL.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
