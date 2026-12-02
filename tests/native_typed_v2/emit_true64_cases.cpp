#include "native_typed_v2.hpp"
#include <array>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <format>
#include <sstream>
#include <stdexcept>
#include <unordered_set>
using namespace recomp::typed_v2;namespace fs=std::filesystem;
std::vector<std::uint8_t> read(fs::path p){std::ifstream f(p,std::ios::binary);return{std::istreambuf_iterator<char>(f),{}};}
void write(fs::path p,const std::string&s){std::ofstream f(p,std::ios::binary);f<<s;if(!f)throw std::runtime_error("write failed");}
int main(int argc,char**argv){if(argc!=4)return 2;auto b=read(argv[1]);ManifestV2 m;m.source_sha256=argv[2];m.strict_stage_b=true;std::unordered_set<std::uint32_t> entries{0x100000,0x100020,0x100040,0x100060,0x100080};
 for(auto address:std::array{0x100000u,0x100020u,0x100040u,0x100060u,0x100080u}){FunctionSpec s;s.source_entry=address;s.native_name=std::format("fn_{:08x}",address);s.strict_stage_b=true;s.allow_gp_fields=false;s.all_function_entries=&entries;
  if(address==0x100080){s.infer_signature=false;s.params={{4,ParamKind::gpr_u32,false,{}}};s.ret=ReturnKind::gpr_u64;}
  m.functions.push_back(s);}
 FailureV2 f;auto out=emit_native_typed_v2(b,m,f);if(!out)throw std::runtime_error(std::string(error_kind_name(f.kind))+":"+f.detail);
 fs::create_directories(argv[3]);write(fs::path(argv[3])/"native_typed_retail_v2.hpp",out->header);write(fs::path(argv[3])/"native_typed_retail_v2.cpp",out->implementation);std::ostringstream rows;
 for(const auto&a:out->analyzed){if((a.source_entry==0x100000||a.source_entry==0x100020)&& (a.params.empty()||a.params[0].kind!=ParamKind::gpr_u64||a.ret!=ReturnKind::gpr_u64))throw std::runtime_error("actual inferred true64 contract absent");if(a.source_entry==0x100080&&a.params[0].kind!=ParamKind::gpr_u32)throw std::runtime_error("explicit u32 contract not retained");
 rows<<"{\"native_name\":\""<<a.native_name<<"\",\"address\":\""<<std::format("{:08x}",a.source_entry)<<"\",\"return_kind\":"<<int(a.ret)<<",\"stack_frame_size\":"<<a.stack_frame_size<<",\"params\":[";for(std::size_t i=0;i<a.params.size();++i){if(i)rows<<',';auto&p=a.params[i];rows<<"{\"register\":"<<unsigned(p.reg_index)<<",\"kind\":"<<int(p.kind)<<",\"struct_fields\":[";for(std::size_t j=0;j<p.struct_fields.size();++j){if(j)rows<<',';auto&v=p.struct_fields[j];rows<<"{\"offset\":"<<v.offset<<",\"type\":"<<unsigned(v.type)<<"}";}rows<<"]}";}rows<<"]}\n";}
 write(fs::path(argv[3])/"rows.jsonl",rows.str());}
