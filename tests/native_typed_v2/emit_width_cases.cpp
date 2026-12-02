#include "native_typed_v2.hpp"
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <string>
using namespace recomp::typed_v2;
int main(int argc,char** argv) {
    try {
        if(argc!=4&&argc!=5)return 2;
        std::ifstream in(argv[1],std::ios::binary);std::vector<std::uint8_t> elf((std::istreambuf_iterator<char>(in)),{});
        std::ifstream h(argv[2]);std::string hash;h>>hash;
        ManifestV2 m;m.source_sha256=hash;m.strict_stage_b=true;
        std::ifstream cfg(argv[3]);std::string at,name,width,special;std::size_t count=0;
        while(cfg>>at>>name>>width>>special) {
            FunctionSpec s;s.native_name=name;s.source_entry=std::stoul(at,nullptr,16);s.strict_stage_b=true;
            if(special=="explicit") {s.infer_signature=false;s.params={{4,ParamKind::gpr_u32,false,{}}};s.ret=ReturnKind::gpr_u32;}
            if(special=="bad_return") {s.infer_signature=false;s.params={{4,ParamKind::gpr_u64,false,{}}};s.ret=ReturnKind::gpr_u32;}
            if(special=="gp") {s.source_gp=0x7000;s.gp_fields.push_back({0x7000,"Session","read_word","write_word","Failure",recomp::NativeValueType::signed_word});}
            if(special=="tail_wide"||special=="tail_word") {
                CalleeSpec c;c.source_entry=special=="tail_wide"?0x3800:0x3900;
                c.native_name=special=="tail_wide"?"wide_callee":"word_callee";
                c.params={{4,ParamKind::gpr_u64,false,{}}};c.ret=special=="tail_wide"?ReturnKind::gpr_u64:ReturnKind::gpr_u32;s.callees.push_back(c);
            }
            FailureV2 f;const auto a=analyze_function_v2(elf,s,f);
            if(width=="refuse") {
                if(a||f.kind!=ErrorKind::signature_mismatch||f.detail!="explicit word return ABI lacks all-path sign-extended word proof")throw std::runtime_error("missing explicit return refusal: "+name+": "+f.detail);
            } else {
                if(!a)throw std::runtime_error("analysis refused "+name+": "+f.detail);
                if(a->ret!=(width=="u32"?ReturnKind::gpr_u32:ReturnKind::gpr_u64))throw std::runtime_error("incorrect return width: "+name);
                if(special!="explicit")for(const auto& p:a->params)if(p.kind==ParamKind::gpr_u32)throw std::runtime_error("unproved incoming word ABI: "+name);
                if(special!="gp") {s.infer_signature=false;s.params=a->params;s.ret=a->ret;m.functions.push_back(s);}
            }
            ++count;
        }
        FailureV2 f;const auto out=emit_native_typed_v2(elf,m,f);if(!out)throw std::runtime_error("emission "+f.detail);
        if(argc==5) {
            std::filesystem::create_directories(argv[4]);const std::filesystem::path dest=argv[4];
            std::ofstream(dest/"native_typed_retail_v2.hpp")<<out->header;std::ofstream(dest/"native_typed_retail_v2.cpp")<<out->implementation;
        }
        std::printf("PASS width analysis=%zu native_credit=0\n",count);return 0;
    }catch(const std::exception& e){std::fprintf(stderr,"FAIL %s\n",e.what());return 1;}
}
