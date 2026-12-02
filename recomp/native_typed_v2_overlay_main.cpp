#include "native_typed_v2.hpp"
#include "snr2.hpp"
#include <algorithm>
#include <charconv>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <format>
#include <iostream>
#include <map>
#include <sstream>
#include <unordered_set>
using namespace recomp::typed_v2;
namespace fs = std::filesystem;
static std::vector<std::uint8_t> read(const fs::path& p) {
    std::ifstream f(p,std::ios::binary); if(!f) throw std::runtime_error("missing input");
    return {std::istreambuf_iterator<char>(f),{}};
}
static void publish(const fs::path& p,const std::string& s) {std::ofstream f(p,std::ios::binary);f<<s;if(!f)throw std::runtime_error("output failure");}
static std::string quote(const std::string& s) {
    std::ostringstream o;o<<'"';for(unsigned char c:s){if(c=='"')o<<"\\\"";else if(c=='\\')o<<"\\\\";else if(c<32)o<<std::format("\\u{:04x}",unsigned(c));else o<<char(c);}o<<'"';return o.str();
}
static FunctionSpec make_spec(const std::string& name,std::uint32_t va,
    const std::unordered_set<std::uint32_t>& entries,const std::unordered_map<std::uint32_t,CalleeSpec>& callees,bool calls,
    const SourceImageContextV2* context) {
    FunctionSpec s;s.native_name=std::format("overlay_{}_fn_{:08x}",name,va);s.source_entry=va;
    s.source_gp=0;s.allow_gp_fields=false;s.infer_signature=true;s.strict_stage_b=true;
    s.source_context=context;
    s.all_function_entries=&entries;s.allow_direct_calls=calls;s.shared_callees=&callees;return s;
}
static std::vector<std::uint8_t> fixture(std::initializer_list<std::uint32_t> words) {
    std::vector<std::uint8_t>b(64+words.size()*4);auto put=[&](unsigned at,std::uint32_t x){for(unsigned j=0;j<4;++j)b[at+j]=std::uint8_t(x>>(j*8));};
    put(0,0x336f574d);put(8,0x7c4880);put(12,std::uint32_t(words.size()*4));unsigned at=64;for(auto w:words){put(at,w);at+=4;}return b;
}
static std::vector<std::uint8_t> resident_fixture() {
    std::vector<std::uint8_t> b(268);auto put=[&](unsigned at,std::uint32_t x){for(unsigned j=0;j<4;++j)b[at+j]=std::uint8_t(x>>(j*8));};
    b[0]=0x7f;b[1]='E';b[2]='L';b[3]='F';b[4]=1;b[5]=1;
    put(28,52);put(40,32u<<16);put(44,1);put(52,1);put(56,256);put(60,0x100000);put(68,12);put(72,0x900000);put(76,7);put(256,0x24020001);put(260,0x03e00008);return b;
}
static int controls() {
    std::unordered_set<std::uint32_t>entries{0x7c48c0};std::unordered_map<std::uint32_t,CalleeSpec>callees;
    auto resident=resident_fixture();FailureV2 identity;
    auto context=authenticate_native_typed_v2_source_context(resident,"fe277ecae65038df3a419dfdbca1766700d85943c9ca21ff4f595ae520f49b7d",identity);
    if(!context)throw std::runtime_error("constructed resident source authentication failed");
    auto s=make_spec("A",0x7c48c0,entries,callees,false,&*context);
    unsigned rejected=0;
    {auto b=fixture({0x24020001u,0x03e00008u,0u});FailureV2 f;if(verify_native_typed_v2_source(b,"bad-sha",f)||f.kind!=ErrorKind::source_identity)throw std::runtime_error("source SHA mismatch admitted");++rejected;}
    for(const auto& b:{fixture({0x0380102du,0x03e00008u,0u}), // DADDU v0,gp,zero
                       fixture({0x13800004u,0u,0x24020001u,0x03e00008u,0u,0x24020002u,0x03e00008u,0u}),
                       fixture({0x27820010u,0x03e00008u,0u})}) { // ADDIU v0,gp,16
        FailureV2 f;auto a=analyze_function_v2(b,s,f);
        if(a||f.kind!=ErrorKind::unbound_gp_field||f.detail.find("overlay GP identity") == std::string::npos)throw std::runtime_error(std::string("unknown GP observable control wrong gate:")+error_kind_name(f.kind)+":"+f.detail);++rejected;
    }
    {auto b=fixture({0x3c02007cu,0x24424900u,0x8c420000u,0x03e00008u,0u});FailureV2 f;
     if(analyze_function_v2(b,s,f))throw std::runtime_error("unbound overlay rodata accepted");++rejected;}
    {auto b=fixture({0x0c1f2000u,0u,0x03e00008u,0u});FailureV2 f;s.allow_direct_calls=true;
     if(analyze_function_v2(b,s,f)||f.kind!=ErrorKind::unbound_callee)throw std::runtime_error("cross-image callee accepted");++rejected;}
    auto a=fixture({0x24020001u,0x03e00008u,0u});auto b=fixture({0x24020002u,0x03e00008u,0u});
    s.allow_direct_calls=false;FailureV2 fa,fb;
    auto aa=analyze_function_v2(a,s,fa);s.native_name="overlay_B_fn_007c48c0";auto bb=analyze_function_v2(b,s,fb);
    if(!aa||!bb||aa->native_name==bb->native_name||a==b)throw std::runtime_error("same-VMA namespace disambiguation failed");
    auto bad=a;bad[8]=0xff;bad[9]=0xff;bad[10]=0xff;bad[11]=0xff;FailureV2 f;
    if(analyze_function_v2(bad,s,f)||f.kind!=ErrorKind::source_identity)throw std::runtime_error("overflowing overlay mapping accepted");++rejected;
    std::cout<<"{\"negative_controls_rejected\":"<<rejected<<",\"same_vma_positive_images\":2,\"credit_added\":0}\n";return 0;
}
int main(int argc,char**argv) {try {
    if(argc==2&&std::string(argv[1])=="--self-test")return controls();
    if(argc!=8)throw std::runtime_error("usage: native_typed_v2_overlay_recomp IMAGE MODULE ENTRIES OUT SHA256 RESIDENT_ELF RESIDENT_SHA256");
    const auto resident=read(argv[6]);FailureV2 resident_failure;
    const auto context=authenticate_native_typed_v2_source_context(resident,argv[7],resident_failure);
    if(!context)throw std::runtime_error(std::string("resident source-image role context refused:")+resident_failure.detail);
    const auto raw=read(argv[1]);const std::string module=argv[2];const fs::path out=argv[4];
    if(out.empty()||fs::exists(out))throw std::runtime_error("fresh output directory required; existing output preserved");
    if(module.empty() || !std::all_of(module.begin(),module.end(),[](unsigned char c){return (c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_';}))throw std::runtime_error("unbound module namespace identifier");
    FailureV2 identity_failure;
    if(!verify_native_typed_v2_source(raw,argv[5],identity_failure))throw std::runtime_error(std::string("source image authentication refused:")+identity_failure.detail);
    auto parsed=recomp::read_mwo3_module(raw,module);if(!parsed||!parsed->fixed||!parsed->links.empty())throw std::runtime_error("MWo3 parser prerequisite refused");
    std::ifstream entry_file(argv[3]);if(!entry_file)throw std::runtime_error("cannot open module entry list");
    std::vector<std::uint32_t> addrs;std::string line;
    while(std::getline(entry_file,line)) {
        if(line.size()!=8u)throw std::runtime_error("module entry must contain exactly eight hexadecimal digits");
        std::uint32_t value{};
        const auto [end,error]=std::from_chars(line.data(),line.data()+line.size(),value,16);
        if(error!=std::errc{}||end!=line.data()+line.size()||(value&3u))
            throw std::runtime_error("malformed, overflowing or unaligned module entry");
        addrs.push_back(value);
    }
    if(!entry_file.eof())throw std::runtime_error("module entry list read failed");
    if(addrs.empty())throw std::runtime_error("module entry list must not be empty");
    std::unordered_set<std::uint32_t>entries(addrs.begin(),addrs.end());if(entries.size()!=addrs.size())throw std::runtime_error("duplicate module entry");
    std::unordered_map<std::uint32_t,CalleeSpec>callees;std::map<std::uint32_t,AnalyzedFunction>passed;
    std::map<std::uint32_t,FailureV2>failures;std::map<std::uint32_t,int>accepted_wave;std::vector<FunctionSpec>specs;int last_wave=0;
    for(int wave=1;wave<=12;++wave){last_wave=wave;std::vector<AnalyzedFunction>fresh;
      for(auto va:addrs){if(passed.count(va))continue;auto s=make_spec(module,va,entries,callees,wave>1,&*context);FailureV2 f;
        auto a=analyze_function_v2(raw,s,f);if(a){fresh.push_back(*a);accepted_wave[va]=wave;}else failures[va]=f;}
      if(fresh.empty())break;
      for(const auto&a:fresh){passed[a.source_entry]=a;callees[a.source_entry]={a.source_entry,a.native_name,a.params,a.ret,a.ret_mem_param_reg,a.needs_session,true};
        auto s=make_spec(module,a.source_entry,entries,callees,true,&*context);s.infer_signature=false;s.params=a.params;s.ret=a.ret;s.ret_mem_param_reg=a.ret_mem_param_reg;specs.push_back(s);}}
    if(!fs::create_directories(out))throw std::runtime_error("output directory was created concurrently; prior output preserved");
    std::ostringstream census;
    for(auto va:addrs){census<<"{\"module\":"<<quote(module+".ovl")<<",\"image_sha256\":"<<quote(argv[5])<<",\"address\":\""<<std::format("{:08x}",va)<<"\",\"final_wave\":"<<last_wave;
      if(passed.count(va)){const auto&a=passed.at(va);census<<",\"analysis_status\":\"typed_analysis_pass\",\"accepted_wave\":"<<accepted_wave.at(va)<<",\"native_name\":"<<quote(a.native_name)<<",\"instruction_count\":"<<a.insn_count<<",\"block_count\":"<<a.block_count<<",\"return_kind\":"<<int(a.ret)<<",\"stack_frame_size\":"<<a.stack_frame_size<<",\"uses_rodata\":"<<(a.uses_rodata?"true":"false")<<",\"params\":[";
        for(std::size_t i=0;i<a.params.size();++i){if(i)census<<',';const auto&p=a.params[i];census<<"{\"register\":"<<unsigned(p.reg_index)<<",\"kind\":"<<int(p.kind)<<",\"struct_fields\":[";
          for(std::size_t j=0;j<p.struct_fields.size();++j){if(j)census<<',';census<<"{\"offset\":"<<p.struct_fields[j].offset<<",\"type\":"<<int(p.struct_fields[j].type)<<'}';}census<<"]}";}
        census<<"],\"referenced_callees\":[";for(std::size_t j=0;j<a.referenced_callees.size();++j){if(j)census<<',';census<<quote(std::format("{:08x}",a.referenced_callees[j]));}census<<']';
      }else{const auto&f=failures.at(va);census<<",\"analysis_status\":\"typed_analysis_refused\",\"error_kind\":"<<quote(error_kind_name(f.kind))<<",\"pc\":\""<<std::format("{:08x}",f.pc)<<"\",\"detail\":"<<quote(f.detail);}
      census<<",\"native_admission\":\"OPEN\",\"credit_added\":0}\n";}
    publish(out/"overlay_census.jsonl",census.str());
    if(!specs.empty()){ManifestV2 m;m.source_sha256=argv[5];m.strict_stage_b=true;m.functions=std::move(specs);FailureV2 f;auto emitted=emit_native_typed_v2(raw,m,f);
      if(!emitted)throw std::runtime_error(std::string("emission refused:")+error_kind_name(f.kind)+":"+f.detail);
      publish(out/"overlay_native.hpp",emitted->header);publish(out/"overlay_native.cpp",emitted->implementation);}
    std::cout<<"{\"module\":"<<quote(module)<<",\"entries\":"<<addrs.size()<<",\"analysis_passed\":"<<passed.size()<<",\"analysis_refused\":"<<addrs.size()-passed.size()<<"}\n";return 0;
  }catch(const std::exception&e){std::cerr<<"REFUSED: "<<e.what()<<'\n';return 2;}}
