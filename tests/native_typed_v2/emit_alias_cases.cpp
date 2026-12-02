#include "native_typed_v2.hpp"
#include <filesystem>
#include <fstream>
#include <iterator>
#include <cstdio>
#include <stdexcept>
#include <unordered_set>
using namespace recomp::typed_v2;
template<class T> void advertise_views(T& c) {
    if constexpr (requires { c.native_field_views; }) c.native_field_views = true;
}
template<class C> void reject_unborrowed(const std::vector<std::uint8_t>& elf, const FunctionSpec& spec,
    const AnalyzedFunction& analyzed, const std::unordered_map<std::uint32_t,C>& callees) {
    if constexpr (requires(C c) { c.native_field_views; }) {
        auto incompatible = callees; bool checked=false;
        for(const auto target : analyzed.referenced_callees) {
            auto& c=incompatible.at(target);
            for(const auto& p : c.params) if(p.kind==ParamKind::struct_mut || p.kind==ParamKind::struct_const) {
                c.native_field_views=false;checked=true;
            }
        }
        if(checked) {
            auto s=spec;s.shared_callees=&incompatible;FailureV2 f;
            if(analyze_function_v2(elf,s,f) || f.kind!=ErrorKind::signature_mismatch)
                throw std::runtime_error("unborrowed aggregate ABI must be refused");
            std::printf("ABI_REFUSED %s %s\n",spec.native_name.c_str(),f.detail.c_str());
        }
    }
}
template<class C> void reject_manifest_abi(const std::vector<std::uint8_t>& elf, const ManifestV2& manifest) {
    if constexpr (requires(C c) { c.native_field_views; }) {
        auto missing=manifest;missing.functions.erase(missing.functions.begin());FailureV2 f;
        if(emit_native_typed_v2(elf,missing,f) || f.kind!=ErrorKind::signature_mismatch ||
           f.detail!="native field view ABI requires an emitted typed callee")
            throw std::runtime_error("missing generated view callee was not refused");
        auto renamed=manifest;renamed.functions.front().native_name+="_renamed";f={};
        if(emit_native_typed_v2(elf,renamed,f) || f.kind!=ErrorKind::signature_mismatch ||
           f.detail!="native field view ABI disagrees with generated callee")
            throw std::runtime_error("mismatched generated view ABI was not refused");
        std::puts("ABI_MANIFEST_REFUSED missing_target mismatched_native_name");
    }
}
int main(int argc, char** argv) {
    try {
        if (argc != 5) return 2;
        std::ifstream in(argv[1], std::ios::binary);
        std::vector<std::uint8_t> elf((std::istreambuf_iterator<char>(in)), {});
        std::ifstream hash_file(argv[2]); std::string hash; hash_file >> hash;
        ManifestV2 m; m.source_sha256=hash; m.strict_stage_b=true;
        std::unordered_set<std::uint32_t> entries;
        std::unordered_map<std::uint32_t,CalleeSpec> callees;
        struct Input {std::uint32_t entry; std::string name;};
        std::vector<Input> inputs;
        std::ifstream cfg(argv[3]); std::string address,name;
        while(cfg >> address >> name) {
            const auto entry=static_cast<std::uint32_t>(std::stoul(address,nullptr,16));
            inputs.push_back({entry,name}); entries.insert(entry);
        }
        std::size_t positive=0, negative=0;
        for(const auto& input : inputs) {
            if(input.name.starts_with("hazard_") || input.name.ends_with("_control") ||
               input.name=="reject_readonly_window") continue;
            FunctionSpec s; s.source_entry=input.entry; s.native_name=input.name;
            s.strict_stage_b=true; s.allow_gp_fields=false; s.all_function_entries=&entries;
            s.shared_callees=&callees;
            FailureV2 f;
            auto a=analyze_function_v2(elf,s,f);
            if(input.name.starts_with("reject_")) {
                if(a) throw std::runtime_error("unsupported alias was admitted: "+input.name);
                std::printf("REFUSED %s %s %s\n", input.name.c_str(),error_kind_name(f.kind),f.detail.c_str());
                ++negative; continue;
            }
            if(!a) throw std::runtime_error("analysis "+input.name+": "+f.detail);
            reject_unborrowed(elf,s,*a,callees);
            CalleeSpec c{a->source_entry,a->native_name,a->params,a->ret,a->ret_mem_param_reg,a->needs_session};
            advertise_views(c); callees[a->source_entry]=c;
            s.infer_signature=false; s.params=a->params; s.ret=a->ret;
            m.functions.push_back(s); ++positive;
        }
        if(positive!=21 || negative!=2) throw std::runtime_error("alias fixture inventory incomplete");
        reject_manifest_abi<CalleeSpec>(elf,m);
        FailureV2 f; const auto generated=emit_native_typed_v2(elf,m,f);
        if(!generated) throw std::runtime_error("emission: "+f.detail);
        const std::filesystem::path out=argv[4]; std::filesystem::create_directories(out);
        std::ofstream(out/"native_typed_retail_v2.hpp") << generated->header;
        std::ofstream(out/"native_typed_retail_v2.cpp") << generated->implementation;
        std::printf("EMITTED positives=%zu named_refusals=%zu\n",positive,negative);
        return 0;
    } catch(const std::exception& e) {std::fprintf(stderr,"FAIL %s\n",e.what());return 1;}
}
