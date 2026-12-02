#include "native_typed_v2.hpp"
#include <fstream>
#include <filesystem>
#include <iterator>
#include <cstdio>
#include <stdexcept>
#include <unordered_set>
using namespace recomp::typed_v2;
int main(int argc,char**argv){try{
 if(argc!=4&&argc!=5)return 2;std::ifstream input(argv[1],std::ios::binary);std::vector<std::uint8_t> bytes((std::istreambuf_iterator<char>(input)),{});std::ifstream hash_file(argv[2]);std::string hash;hash_file>>hash;
 struct Case{std::uint32_t address;std::string name,expect;};std::vector<Case> cases;std::unordered_set<std::uint32_t> entries;std::ifstream names(argv[3]);std::string address,name,expect;
 while(names>>address>>name>>expect){auto at=std::uint32_t(std::stoul(address,nullptr,16));entries.insert(at);cases.push_back({at,name,expect});}
 ManifestV2 manifest;manifest.source_sha256=hash;manifest.strict_stage_b=true;unsigned passed=0,refused=0;
 for(const auto& value:cases){FunctionSpec spec;spec.source_entry=value.address;spec.native_name=value.name;spec.strict_stage_b=true;spec.allow_gp_fields=false;spec.all_function_entries=&entries;FailureV2 failure;const auto result=analyze_function_v2(bytes,spec,failure);
  const bool reject=value.expect.starts_with("must_refuse")||value.expect=="conservative_refusal";
  if(bool(result)==reject)throw std::runtime_error(value.name+": unexpected decision "+error_kind_name(failure.kind)+":"+failure.detail);
  if(!result){if(failure.kind!=ErrorKind::unbound_memory_provenance)throw std::runtime_error(value.name+": wrong refusal kind");++refused;}
  else{if(value.expect=="safe_lower_frame"&&result->stack_frame_size!=16)throw std::runtime_error("frame not recovered from actual entry");auto has=[&](unsigned reg){for(const auto& p:result->params)if(p.reg_index==reg)return true;return false;};
   if(value.expect=="must_require_incoming_arg5"&&!has(5))throw std::runtime_error("incoming arg5 lost across join");
   if(value.expect=="must_require_incoming_arg4"&&!has(4))throw std::runtime_error("incoming arg4 lost across join");
   if(value.expect=="safe_no_incoming_arg5"&&has(5))throw std::runtime_error("single definition invented arg5");
   spec.infer_signature=false;spec.params=result->params;spec.ret=result->ret;manifest.functions.push_back(spec);}
  std::printf("PASS %s %s\n",value.name.c_str(),result?"accepted":"named_refusal");++passed;
 }
 FailureV2 failure;auto generated=emit_native_typed_v2(bytes,manifest,failure);if(!generated)throw std::runtime_error("normal positive emission: "+failure.detail);
 if(generated->header.find("MemSpan")!=std::string::npos||generated->implementation.find("g_ram")!=std::string::npos)throw std::runtime_error("production emission memory shim");
 if(cases.size()!=30)throw std::runtime_error("definite-assignment inventory incomplete");
 if(argc==5){std::filesystem::path out(argv[4]);std::filesystem::create_directories(out);std::ofstream(out/"native_typed_retail_v2.hpp")<<generated->header;std::ofstream(out/"native_typed_retail_v2.cpp")<<generated->implementation;}
 std::printf("PASS definite assignment cases=%u named_refusals=%u native_credit=0\n",passed,refused);return 0;
}catch(const std::exception& e){std::fprintf(stderr,"FAIL definite assignment %s\n",e.what());return 1;}}
