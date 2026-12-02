#include "native_typed_v2.hpp"
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <string_view>
#include <unordered_set>
using namespace recomp::typed_v2;
int main(int argc, char** argv) {
    try {
        if (argc != 5) return 2;
        std::ifstream input(argv[1], std::ios::binary);
        if (!input) throw std::runtime_error("fixture ELF unavailable");
        std::vector<std::uint8_t> elf((std::istreambuf_iterator<char>(input)), {});
        std::ifstream hash_file(argv[2]); std::string hash; hash_file >> hash;
        ManifestV2 manifest; manifest.source_sha256=hash; manifest.strict_stage_b=true;
        manifest.shared_const_regions.push_back({0x7000,0x7004,"constructed_source_bytes"});
        std::unordered_set<std::uint32_t> entries;
        struct Input {std::uint32_t entry; std::string name;};
        std::vector<Input> inputs;
        std::ifstream cfg(argv[3]); std::string address,name;
        while (cfg >> address >> name) {
            const auto entry=static_cast<std::uint32_t>(std::stoul(address,nullptr,16));
            inputs.push_back({entry,name}); entries.insert(entry);
        }
        std::size_t hazards=0, controls=0, readonly=0;
        for (const auto& entry : inputs) {
            const bool hazard=entry.name.starts_with("hazard_");
            const bool ro=entry.name=="reject_readonly_window";
            if (!hazard && !ro && !entry.name.ends_with("_control")) continue;
            FunctionSpec s; s.source_entry=entry.entry; s.native_name=entry.name;
            s.strict_stage_b=true; s.allow_gp_fields=false;
            s.all_function_entries=&entries; s.shared_const_regions=&manifest.shared_const_regions;
            FailureV2 f; const auto result=analyze_function_v2(elf,s,f);
            if (hazard || ro) {
                if (result || f.kind!=ErrorKind::unbound_memory_provenance ||
                    (hazard && f.detail!="strict_stage_b disallows MemSpan memory provenance") ||
                    (ro && f.detail!="strict_stage_b original-address readonly window requires native immutable-data contract"))
                    throw std::runtime_error("required named refusal absent: "+entry.name+": "+f.detail);
                std::printf("REFUSED %s %s\n",entry.name.c_str(),f.detail.c_str());
                if (hazard) ++hazards; else ++readonly;
            } else {
                if (!result || result->uses_mem_span || result->uses_byte_frame || result->uses_rodata)
                    throw std::runtime_error("safe branch control refused: "+entry.name+": "+f.detail);
                if (entry.name=="null_test_control" && (result->params.size()!=1 ||
                    !result->params[0].nullable || result->params[0].kind!=ParamKind::struct_const))
                    throw std::runtime_error("nullness must retain actual nullable native ABI");
                if (entry.name=="cop1_condition_control" && (result->params.size()!=1 ||
                    result->params[0].reg_index!=4 || result->params[0].kind!=ParamKind::gpr_u64))
                    throw std::runtime_error("COP1 condition introduced a phantom GPR8 argument");
                s.infer_signature=false; s.params=result->params; s.ret=result->ret;
                manifest.functions.push_back(s); ++controls;
            }
        }
        if (hazards!=8 || controls!=2 || readonly!=1) throw std::runtime_error("constructed branch inventory incomplete");
        FailureV2 f; const auto sources=emit_native_typed_v2(elf,manifest,f);
        if (!sources) throw std::runtime_error("branch emission: "+f.detail);
        const std::filesystem::path output=argv[4]; std::filesystem::create_directories(output);
        std::ofstream(output/"native_typed_retail_v2.hpp") << sources->header;
        std::ofstream(output/"native_typed_retail_v2.cpp") << sources->implementation;
        std::printf("PASS branch hazards=%zu readonly=%zu controls=%zu\n",hazards,readonly,controls);
        return 0;
    } catch (const std::exception& e) {std::fprintf(stderr,"FAIL %s\n",e.what()); return 1;}
}
