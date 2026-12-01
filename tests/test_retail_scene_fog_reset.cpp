#include "mka/retail_game_records.hpp"
#include "mka/retail_auxiliary_texture.hpp"
#include <string_view>
#include "mka/retail_main.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "native_retail_startup.hpp"
#include "../runtime/src/native/retail_main_control.hpp"
#include <array>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <memory>
#include <new>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

extern "C" int SDL_InitSubSystem(unsigned){std::abort();}
namespace {
thread_local bool reject_allocation{};
thread_local std::size_t allocation_attempts{};
void* allocate(std::size_t size){
 ++allocation_attempts;
 if(reject_allocation)throw std::bad_alloc();
 if(auto* p=std::malloc(size?size:1))return p;
 throw std::bad_alloc();
}
}
void* operator new(std::size_t size){return allocate(size);}
void* operator new[](std::size_t size){return allocate(size);}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
void operator delete[](void* p)noexcept{std::free(p);}
void operator delete[](void* p,std::size_t)noexcept{std::free(p);}

using namespace mka::retail;
namespace {
std::size_t checks{},first_calls{};
bool required_queue_stop(bool result,const StartupFailure& f)noexcept{
 return !result&&f.kind==StartupError::memory_owners&&f.operation&&
  std::string_view(f.operation)=="1861B0: native renderer queue completion 126F90 is unbound";
}

void check(bool okay,const char* why){++checks;if(!okay)throw std::runtime_error(why);}
using FogWords=std::array<std::uint32_t,5>;
constexpr FogWords birth{0x3f800000u,0x3f800000u,0x3f800000u,0x3f800000u,0};
constexpr FogWords cleared{};
FogWords read_fog(const RetailSceneFogState& state)noexcept{
 return {std::bit_cast<std::uint32_t>(state.red),std::bit_cast<std::uint32_t>(state.green),
  std::bit_cast<std::uint32_t>(state.blue),state.auxiliary_word,state.enabled_word};
}
void seed_fog(RetailSceneFogState& state,const FogWords& words)noexcept{
 state.red=std::bit_cast<float>(words[0]);state.green=std::bit_cast<float>(words[1]);
 state.blue=std::bit_cast<float>(words[2]);state.auxiliary_word=words[3];state.enabled_word=words[4];
}
constexpr std::array guard_members{
 &RetailGameRecordsValues::word_660098,&RetailGameRecordsValues::word_6602e4,&RetailGameRecordsValues::word_6602e8,
 &RetailGameRecordsValues::word_6600a4,&RetailGameRecordsValues::word_64eac0,&RetailGameRecordsValues::word_64eac4,
 &RetailGameRecordsValues::word_6602ac,&RetailGameRecordsValues::word_6602c4,&RetailGameRecordsValues::word_6602b0,
 &RetailGameRecordsValues::word_6602b4,&RetailGameRecordsValues::word_6602b8,&RetailGameRecordsValues::word_6602bc,
 &RetailGameRecordsValues::word_6602c0,&RetailGameRecordsValues::word_64e1f0,&RetailGameRecordsValues::word_64debc,
 &RetailGameRecordsValues::word_64e2a0,&RetailGameRecordsValues::word_64e01c,&RetailGameRecordsValues::word_64e000,
 &RetailGameRecordsValues::word_64dff4,&RetailGameRecordsValues::word_64dff0,&RetailGameRecordsValues::word_64dffc,
 &RetailGameRecordsValues::word_64dff8,&RetailGameRecordsValues::word_64e018,&RetailGameRecordsValues::word_64e014,
 &RetailGameRecordsValues::word_64e010,&RetailGameRecordsValues::word_64e00c,&RetailGameRecordsValues::word_64e008,
 &RetailGameRecordsValues::word_64e004,&RetailGameRecordsValues::word_64dfec,&RetailGameRecordsValues::word_64dfe8,
 &RetailGameRecordsValues::word_64e180,&RetailGameRecordsValues::word_64e290};
struct Guards {
 std::array<std::uint32_t,guard_members.size()> words;
 std::uint64_t aggregate{};
 RetailProfilePreferenceImage preferences;
 bool operator==(const Guards&)const=default;
};
Guards guards(const RetailGameRecordsValues& values)noexcept{
 Guards result{};for(std::size_t i=0;i<guard_members.size();++i)result.words[i]=values.*guard_members[i];
 result.aggregate=values.word_64e318;result.preferences=encode_retail_profile_preferences(values.profile_preferences);return result;
}
void restore_guards(RetailGameRecordsValues& values,const Guards& saved)noexcept{
 for(std::size_t i=0;i<guard_members.size();++i)values.*guard_members[i]=saved.words[i];
 values.word_64e318=saved.aggregate;values.profile_preferences=decode_retail_profile_preferences(saved.preferences);
}
void seed_guards(RetailGameRecordsValues& values)noexcept{
 for(std::size_t i=0;i<guard_members.size();++i)values.*guard_members[i]=0xa5a50000u+static_cast<std::uint32_t>(i);
 values.word_64e318=0xfedcba9876543210ull;
 RetailProfilePreferenceImage image{};for(std::size_t i=0;i<image.size();++i)image[i]=static_cast<std::uint8_t>(i*37u+11u);
 values.profile_preferences=decode_retail_profile_preferences(image);
}
struct Vector {std::string id;FogWords before,after;};
std::uint32_t hex_word(const std::string& token){
 const std::size_t start=token.size()==10&&token[0]=='0'&&(token[1]=='x'||token[1]=='X')?2:0;
 check(token.size()-start==8,"fog AOT vector requires exact32-bit hex words");
 std::uint32_t result{};
 for(std::size_t i=start;i<token.size();++i){const char c=token[i];unsigned digit;
  if(c>='0'&&c<='9')digit=unsigned(c-'0');else if(c>='a'&&c<='f')digit=unsigned(c-'a'+10);
  else if(c>='A'&&c<='F')digit=unsigned(c-'A'+10);else throw std::runtime_error("fog AOT vector invalid hex digit");
  result=(result<<4)|digit;
 }
 return result;
}
std::vector<Vector> load_vectors(const std::filesystem::path& path){
 std::ifstream file(path,std::ios::binary);check(bool(file),"required independent fog AOT vector TSV opens");
 std::string line;check(bool(std::getline(file,line)),"fog AOT vector header present");if(!line.empty()&&line.back()=='\r')line.pop_back();
 check(line=="MKA_SCENE_FOG_AOT_V1","fog AOT vector schema matches");
 std::vector<Vector> result;std::set<std::string> ids;
 while(std::getline(file,line)){
  if(line.find_first_not_of(" \t\r")==std::string::npos)continue;
  std::istringstream row(line);Vector vector{};check(bool(row>>vector.id),"fog AOT vector id present");
  check(ids.insert(vector.id).second,"fog AOT vector identities are distinct");
  for(auto* words:{&vector.before,&vector.after})for(auto& word:*words){std::string token;
   check(bool(row>>token),"fog AOT vector cannot be truncated");word=hex_word(token);}
  std::string extra;check(!(row>>extra),"fog AOT vector has exactly five before and five after words");result.push_back(std::move(vector));
 }
 check(!file.bad(),"fog AOT vector read completes without IO failure");
 check(result.size()>=100,"fog reset requires at least100 independent original AOT rows");return result;
}
// Explicit test-only world identity producer, not an implementation of1CD6E0.
struct WorldFixture final:NativeRetailRenderWorld {
 explicit WorldFixture(const std::shared_ptr<NativeRetailGameSession>& session):NativeRetailRenderWorld(session){}
};
}
namespace mka::retail::scene_bootstrap_required {
// Only the first-scene remainder is a fixture provider. Reset uses the actual
//linked181A30/125D60/resource continuation and must stop at required126F90.
RetailStartupGate continue_first_scene_at_220900(NativeRetailMainState& main,StartupFailure& failure){
 ++first_calls;failure={};RetailGameSessionFailure sf;RetailCameraWorldFailure cf;
 const auto observed=main.startup.game_session->render_cameras(sf)->observe(cf);
 check(observed&&observed->count==1&&observed->count_producer_admitted,"fog fixture actual127260 count precedes test-only220900");
 return RetailStartupGate::ready;
}
}

namespace {
void verify_scalar_owner(NativeRetailGameSession& session,RetailGameRecordsValues& values,
 const std::vector<Vector>& vectors){
 const auto original_guards=guards(values);seed_guards(values);const auto saved=guards(values);
 constexpr std::array<FogWords,8> constructed{{
  {0,0,0,0,0},{0xffffffffu,0xffffffffu,0xffffffffu,0xffffffffu,0xffffffffu},
  {0x80000000u,0x00000001u,0x007fffffu,0x12345678u,1},
  {0x7f800000u,0xff800000u,0x7fc12345u,0xdeadbeefu,0x80000000u},
  {0x7fa12345u,0xffa12345u,0x7fffffffu,0x3f800000u,2},
  {0x3f800000u,0xbf800000u,0x00800000u,0,0xffffffffu},
  {0x7f7fffffu,0xff7fffffu,0x3f000000u,0x80000000u,0x01020304u},
  {0x01234567u,0x89abcdefu,0xfedcba98u,0x76543210u,0xa5a55a5au}}};
 RetailGameRecordsFailure failure;
 for(const auto& before:constructed){seed_fog(values.scene_fog,before);
  check(read_fog(values.scene_fog)==before,"constructed IEEE fog patterns seeded without arithmetic");
  check(reset_retail_scene_fog_125d60(session,failure),"125D60 actual native scalar helper accepts every stored bit pattern");
  check(read_fog(values.scene_fog)==cleared,"125D60 clears RGB auxiliary and enabled to exact positivezero words");
  check(guards(values)==saved,"125D60 leaves all other native word and preference guards untouched");
 }
 for(const auto& vector:vectors){seed_fog(values.scene_fog,vector.before);
  check(read_fog(values.scene_fog)==vector.before,"fog AOT input words reach actual shared owner unchanged");
  check(reset_retail_scene_fog_125d60(session,failure),"125D60 actual native helper runs independent AOT vector");
  if(read_fog(values.scene_fog)!=vector.after)std::fprintf(stderr,"fog original AOT vector mismatch: %s\n",vector.id.c_str());
  check(read_fog(values.scene_fog)==vector.after,"125D60 retained AOT scalar output matches exact five words");
  check(guards(values)==saved,"125D60 AOT vector leaves native guards untouched");
 }
 seed_fog(values.scene_fog,constructed.back());const auto attempts=allocation_attempts;
 reject_allocation=true;const bool okay=reset_retail_scene_fog_125d60(session,failure);reject_allocation=false;
 check(okay&&read_fog(values.scene_fog)==cleared&&allocation_attempts==attempts,"125D60 scalar clear is allocation-free");
 check(guards(values)==saved,"allocation-free125D60 preserves nonfog native state");
 seed_fog(values.scene_fog,constructed[3]);const auto before_foreign=read_fog(values.scene_fog);
 bool foreign_okay=true;RetailGameRecordsFailure foreign_failure;
 std::thread worker([&]{foreign_okay=reset_retail_scene_fog_125d60(session,foreign_failure);});worker.join();
 check(!foreign_okay&&foreign_failure.kind==RetailGameRecordsError::session&&
  foreign_failure.session.kind==RetailGameSessionError::wrong_thread,"foreign-thread125D60 refuses through actual Session admission");
 check(read_fog(values.scene_fog)==before_foreign&&guards(values)==saved,"foreign-thread125D60 refuses before any shared value writes");
 restore_guards(values,original_guards);
}
std::shared_ptr<NativeRetailCameraWorldLink> verify_camera_order(NativeRetailStartupState& startup,NativeRetailMainState& main,RetailGameRecordsValues& values){
 auto session=startup.game_session;RetailGameSessionFailure sf;RetailCameraWorldFailure cf;StartupFailure failure;
 auto* cameras=session->render_cameras(sf);auto* auxiliary=session->auxiliary_texture(sf);RetailAuxiliaryTextureFailure af;
 check(cameras&&auxiliary,"fog ordering actual Session camera/auxiliary owners");
 constexpr FogWords pattern{0x80000000u,0x7fc12345u,0xff800000u,0xabcdef01u,7};
 auto seed_downstream=[&]{values.word_64e290=0x87654321u;check(auxiliary->store_gate_from_source(7,af),"seed actual resource-prefix gate");};
 auto downstream_untouched=[&]{const auto state=auxiliary->observe(af);return values.word_64e290==0x87654321u&&state&&state->gate_word==7;};
 auto real_stop=[&](const char* why){
  check(required_queue_stop(main_binding::initialize_retail_post_scene_timing(main,failure),failure),why);
  const auto state=auxiliary->observe(af);
  check(read_fog(values.scene_fog)==cleared&&values.word_64e2a0==1&&values.word_64e290==0&&state&&
   state->gate_word==0&&!state->has_texture&&!state->has_cached_raster&&!state->residency_retained&&!state->clearing,
   "actual source fog/resource effects survive real required126F90 refusal");
 };
 seed_fog(values.scene_fog,pattern);seed_downstream();
 check(!main_binding::initialize_retail_post_scene_timing(main,failure)&&!required_queue_stop(false,failure)&&
  read_fog(values.scene_fog)==pattern&&downstream_untouched(),"unadmitted actual camera count blocks125D60 before fog/resource clears");
 check(values.word_64e2a0==1,"camera refusal retains earlier source1861C0 phase store");
 check(main_binding::initialize_retail_first_scene(main,failure)==RetailStartupGate::ready&&first_calls==1,
  "test-only first-scene remainder follows actual camera count birth");
 auto link=NativeRetailCameraWorldLink::create_initial(session,cf);auto world=std::make_shared<WorldFixture>(session);
 check(link&&link->attach_after_frame_update_from_1cf300(world,cf)&&
  cameras->publish_camera_link_after_180ed0(0,link,cf)&&cameras->publish_world_after_186404(world,cf),
  "fog fixture publishes actual same-Session camera/world associations");
 real_stop("real linked after125D60 continuation reaches exact required126F90 failure");
 auto detached=link->world_from_1cf380(cf);check(detached&&!*detached,"actual camera world detached before named126F90 frontier");
 check(cameras->observe(cf)->count==1&&cameras->observe(cf)->retained_records==1,
  "125D60 scalar path preserves actual camera records and count");
 check(link->attach_after_frame_update_from_1cf300(world,cf),"fog fixture actual camera reattachment boundary");
 seed_fog(values.scene_fog,pattern);seed_downstream();
 real_stop("repeated actual source entry preserves exact required126F90 refusal without fake queue success");
 detached=link->world_from_1cf380(cf);check(detached&&!*detached,"actual repeated source detach remains visible after refusal");
 auto abandoned=NativeRetailCameraWorldLink::create_initial(session,cf);
 check(abandoned&&cameras->publish_camera_link_after_180ed0(0,abandoned,cf),"fog fixture actual expiring camera publication");abandoned.reset();
 seed_fog(values.scene_fog,pattern);seed_downstream();
 check(!main_binding::initialize_retail_post_scene_timing(main,failure)&&!required_queue_stop(false,failure)&&
  read_fog(values.scene_fog)==pattern&&downstream_untouched(),"expired published camera refuses before125D60 and downstream resource writes");
 check(cameras->publish_camera_link_after_180ed0(0,link,cf),"fog fixture restores actual camera producer");
 auto temporary=std::make_shared<WorldFixture>(session);
 check(link->attach_after_frame_update_from_1cf300(temporary,cf),"fog fixture actual expiring world publication");temporary.reset();
 seed_fog(values.scene_fog,pattern);seed_downstream();
 check(!main_binding::initialize_retail_post_scene_timing(main,failure)&&!required_queue_stop(false,failure)&&
  read_fog(values.scene_fog)==pattern&&downstream_untouched(),"expired camera world refuses before125D60 and downstream resource writes");
 check(bool(link->remove_from_1cf350(world,cf)),"fog fixture clears stale association through actual source method");
 check(link->attach_after_frame_update_from_1cf300(world,cf),"fog fixture restores actual source association");
 real_stop("recovered actual camera producer reaches real126F90 frontier");
 seed_fog(values.scene_fog,pattern);values.word_64e2a0=0x11223344u;seed_downstream();const auto before_thread=guards(values);
 bool foreign_okay=true;StartupFailure foreign_failure;
 std::thread worker([&]{foreign_okay=main_binding::initialize_retail_post_scene_timing(main,foreign_failure);});worker.join();
 check(!foreign_okay&&foreign_failure.kind==StartupError::game_session&&read_fog(values.scene_fog)==pattern&&guards(values)==before_thread&&downstream_untouched(),
  "foreign-thread Main continuation refuses before phase fog detach or resource writes");
 startup.game_session.reset();
 check(!main_binding::initialize_retail_post_scene_timing(main,failure)&&read_fog(values.scene_fog)==pattern&&guards(values)==before_thread&&downstream_untouched(),
  "missing actual Session refuses before phase fog or resource writes");startup.game_session=session;
 main.lifetime->retire();
 check(!main_binding::initialize_retail_post_scene_timing(main,failure)&&read_fog(values.scene_fog)==pattern&&guards(values)==before_thread&&downstream_untouched(),
  "retired Main refuses before phase fog or resource writes");
 return link; // Actual source camera producer remains owned across Main recreation.
}

}
int main(int argc,char** argv){try{
 check(argc==3,"expected actual content root and required independent AOT vector TSV");
 const auto vectors=load_vectors(std::filesystem::path(argv[2]));
 mka::content::ContentVolumeFailure vf;auto content=mka::content::NativeContentVolume::open(std::filesystem::path(argv[1]),vf);
 check(bool(content),"fog reset actual native content volume");NativeRetailStartupState startup(std::move(*content),{});StartupFailure failure;
 check(initialize_native_retail_game_session(startup,failure),"fog reset actual Session birth");auto session=startup.game_session;
 RetailGameSessionFailure sf;auto* values=session->game_records_values(sf);check(bool(values),"fog reset actual shared native values");
 std::puts("READY_SCENE_FOG_RESET");std::fflush(stdout);
 check(read_fog(values->scene_fog)==birth,"actual Session fog birth is RGBones auxiliary3F800000 and BSSenabledzero");
 auto independent=NativeRetailGameSession::create(sf);auto* independent_values=independent?independent->game_records_values(sf):nullptr;
 check(independent_values&&independent_values!=values&&read_fog(independent_values->scene_fog)==birth,
  "independent actual Session owns its own original fog birth values");const auto independent_guards=guards(*independent_values);
 mka::input::ControllerInput input;NativeRetailMainState main(startup,input);
 constexpr FogWords shared_pattern{0x01234567u,0x89abcdefu,0xfedcba98u,0x87654321u,0xffffffffu};seed_fog(values->scene_fog,shared_pattern);
 {NativeRetailMainState another(startup,input);auto* same=another.startup.game_session->game_records_values(sf);
  check(same==values&&read_fog(same->scene_fog)==shared_pattern,"multiple actual Main owners share one persistent Session fog value");}
 verify_scalar_owner(*session,*values,vectors);
 check(read_fog(independent_values->scene_fog)==birth&&guards(*independent_values)==independent_guards,
  "125D60 never modifies an independent Session");
 const auto retained_link=verify_camera_order(startup,main,*values);
 NativeRetailMainState next(startup,input);check(next.startup.game_session->game_records_values(sf)==values,
  "retired Main does not replace or retire shared Session fog values");
 check(required_queue_stop(main_binding::initialize_retail_post_scene_timing(next,failure),failure)&&read_fog(values->scene_fog)==cleared&&values->word_64e290==0,
  "new actual Main reuses actual scalar/resource prefix then required126F90 refusal");
 RetailCameraWorldFailure cf;const auto detached=retained_link->world_from_1cf380(cf);
 check(detached&&!*detached,"new Main actual camera link remains owned and source-detached");
 std::printf("PASS scene fog reset %zu checks %zu retained-AOT rows; actual required126F90 frontier; no remaining1861B0/gameplay admission\n",checks,vectors.size());return 0;
}catch(const std::exception& e){reject_allocation=false;std::fprintf(stderr,"FAIL %s\n",e.what());return 1;}}
