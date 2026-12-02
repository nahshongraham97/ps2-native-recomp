#include "native_typed_v2.hpp"
#include <iostream>
#include <array>
#include <stdexcept>
#include <string>
#include <vector>
using namespace recomp::typed_v2;
using U=std::uint32_t;using B=std::vector<std::uint8_t>;
void put(B&b,unsigned at,U v){for(unsigned j=0;j<4;++j)b[at+j]=std::uint8_t(v>>(8*j));}
B image(bool overlay,std::initializer_list<U>w){B b(overlay?512:768);if(overlay){put(b,0,0x336f574d);put(b,4,3);put(b,8,0x800000);put(b,12,448);put(b,20,0x100000);}else{b[0]=0x7f;b[1]='E';b[2]='L';b[3]='F';b[4]=1;b[5]=1;put(b,28,52);put(b,40,32u<<16);put(b,44,1);put(b,52,1);put(b,56,256);put(b,60,0x100000);put(b,68,512);put(b,72,0x200000);put(b,76,7);}unsigned at=overlay?64:256;for(auto x:w){put(b,at,x);at+=4;}return b;}
int main(){B resident{127,69,76,70,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,52,0,0,0,0,0,0,0,0,0,0,0,0,0,32,0,1,0,0,0,0,0,0,0,1,0,0,0,0,1,0,0,0,0,16,0,0,0,0,0,12,0,0,0,0,0,144,0,7,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,2,36,8,0,224,3,0,0,0,0};FailureV2 cf;auto context=authenticate_native_typed_v2_source_context(resident,"fe277ecae65038df3a419dfdbca1766700d85943c9ca21ff4f595ae520f49b7d",cf);if(!context)throw std::runtime_error("context failed");unsigned pass=0;auto test=[&](const char*name,bool ov,std::initializer_list<U>w,bool allowed,const SourceImageContextV2* supplied=nullptr){auto b=image(ov,w);FunctionSpec s;s.native_name="test";s.source_entry=ov?0x800040:0x100000;s.source_gp=0;s.source_context=supplied?supplied:&*context;s.allow_gp_fields=false;s.infer_signature=true;s.strict_stage_b=true;FailureV2 f;auto a=analyze_function_v2(b,s,f);if(bool(a)!=allowed)throw std::runtime_error(std::string(name)+":"+error_kind_name(f.kind)+":"+f.detail);if(!allowed&&f.detail.find("original-image address role")==std::string::npos)throw std::runtime_error(std::string(name)+" wrong refusal:"+f.detail);std::cout<<"{\"case\":\""<<name<<"\",\"allowed\":"<<(bool(a)?"true":"false")<<",\"kind\":\""<<error_kind_name(f.kind)<<"\",\"detail\":\""<<f.detail<<"\"}\n";++pass;};
 test("ELF_code_below_5M",false,{0x3c020010,0x34420080,0x03e00008,0},false);
 test("ELF_BSS",false,{0x3c02002f,0x34420080,0x03e00008,0},false);
 test("MWo3_file_above_8M",true,{0x3c020080,0x34420080,0x03e00008,0},false);
 test("MWo3_zero_fill",true,{0x3c020090,0x03e00008,0},false);
 test("address_store",true,{0x3c020080,0x34420080,0xac820000,0x03e00008,0},false);
 test("address_compare",true,{0x3c030080,0x34630080,0x10600004,0,0x24020001,0x03e00008,0,0x24020002,0x03e00008,0},false);
 test("address_branch_likely",true,{0x3c030080,0x34630080,0x50600004,0,0x24020001,0x03e00008,0,0x24020002,0x03e00008,0},false);
 test("address_shift_laundering",true,{0x3c030080,0x34630080,0x00031040,0x03e00008,0},false);
 test("address_FPU_laundering",true,{0x3c030080,0x34630080,0x44830000,0x03e00008,0},false);
 test("address_stack_spill",true,{0x27bdfff0,0x3c100080,0x36100080,0xafb00000,0x8fa20000,0x03e00008,0x27bd0010},false);
 test("overlay_resident_main_data",true,{0x3c020065,0x2442e1f0,0x03e00008,0},false);
 test("overlay_resident_main_code",true,{0x3c02001a,0x24427510,0x03e00008,0},false);
 test("ORI_SLL_constructor",true,{0x34020064,0x00021400,0x03e00008,0},false);
 test("ADDIU_DSLL_constructor",true,{0x24020064,0x00021438,0x03e00008,0},false);
 test("DSLL32_DSRL_constructor",true,{0x34020064,0x0002103c,0x0002143a,0x03e00008,0},false);
 test("known_ADDU_constructor",true,{0x3c030008,0x3c040008,0x00641021,0x03e00008,0},false);
 test("known_SUBU_constructor",true,{0x3c0300a0,0x3c040001,0x00641023,0x03e00008,0},false);
 test("known_ADDI_constructor",true,{0x3c02000f,0x3442ffff,0x20420001,0x03e00008,0},false);
 test("cached_resident_address",true,{0x3c028065,0x2442e1f0,0x03e00008,0},false);
 test("uncached_resident_address",true,{0x3c02a01a,0x24427510,0x03e00008,0},false);
 test("arbitrary_scalar_12345678",true,{0x3c021234,0x34425678,0x03e00008,0},true);
 test("ordinary_scalar_outside_image",true,{0x3c020005,0x34420080,0x03e00008,0},true);
 test("boolean",true,{0x24020001,0x03e00008,0},true);
 test("null",true,{0x0000102d,0x03e00008,0},true);
 test("overwritten_source_constant",true,{0x3c020080,0x24020001,0x03e00008,0},true);
 auto narrow=resident;put(narrow,60,0x648000);put(narrow,72,0x4000);cf={};auto narrow_context=authenticate_native_typed_v2_source_context(narrow,"d89e9343ec294b931ccc7266965d70c567188a23a881ad3eb877221d8e351687",cf);if(!narrow_context)throw std::runtime_error("narrow context failed");
 test("known_OR_constructor",true,{0x3c030064,0x34048000,0x00641025,0x03e00008,0},false,&*narrow_context);
 auto malformed=image(false,{0x24020001,0x03e00008,0});put(malformed,72,511);FailureV2 f;FunctionSpec s;s.native_name="bad";s.source_entry=0x100000;if(analyze_function_v2(malformed,s,f)||f.kind!=ErrorKind::source_identity)throw std::runtime_error("filesz>memsz accepted");++pass;
 auto wrap=image(true,{0x24020001,0x03e00008,0});put(wrap,20,0xffffffff);f={};s.source_entry=0x800040;if(analyze_function_v2(wrap,s,f)||f.kind!=ErrorKind::source_identity)throw std::runtime_error("zero span wrap accepted");++pass;
 auto no_context=image(true,{0x24020001,0x03e00008,0});f={};s={};s.native_name="missing_context";s.source_entry=0x800040;s.strict_stage_b=true;if(analyze_function_v2(no_context,s,f)||f.kind!=ErrorKind::source_identity||f.detail.find("resident")==std::string::npos)throw std::runtime_error("missing context accepted");++pass;
 f={};if(authenticate_native_typed_v2_source_context(resident,"wronghash",f)||f.kind!=ErrorKind::source_identity)throw std::runtime_error("stale resident accepted");++pass;
 auto empty=resident;put(empty,68,0);put(empty,72,0);f={};if(authenticate_native_typed_v2_source_context(empty,"f7db5ed8ff892944e70fa4eb572b9a9712590c7a7f867ee500b3351d586dd120",f)||f.kind!=ErrorKind::source_identity||f.detail.find("no nonempty")==std::string::npos)throw std::runtime_error("empty context admitted");++pass;

 {std::array<SourceWordV2,1> body{{{0x100000,0x24020001}}},consumer{{{0x100004,0x03e00008}}},table{{{0x100008,0}}};
  SourceBoundaryContractV2 contract{0x100000,"fixture","fe277ecae65038df3a419dfdbca1766700d85943c9ca21ff4f595ae520f49b7d","constructed source consumer requirement","fixture.typed-transfer-ABI/v1",body,consumer,table};
  std::array<SourceBoundaryContractV2,1> contracts{contract};FailureV2 bf;
  auto boundary=authenticate_native_typed_v2_source_boundaries(resident,contract.image_sha256,contracts,bf);if(!boundary)throw std::runtime_error("boundary authentication failed");
  FunctionSpec bs;bs.native_name="boundary_fixture";bs.source_entry=0x100000;bs.source_boundaries=&*boundary;bs.strict_stage_b=true;
  if(analyze_function_v2(resident,bs,bf)||bf.detail.find("unbound native service ABI prerequisite")==std::string::npos)throw std::runtime_error("strict boundary prerequisite ignored");++pass;
  ManifestV2 bm;bm.source_sha256=contract.image_sha256;bm.strict_stage_b=true;bm.functions.push_back(bs);bf={};if(emit_native_typed_v2(resident,bm,bf))throw std::runtime_error("strict manifest admitted unbound service");++pass;
  bs.strict_stage_b=false;bf={};if(!analyze_function_v2(resident,bs,bf))throw std::runtime_error("diagnostic nonstrict service refused");++pass;
  for(unsigned group=0;group<3;++group){auto* fact=group==0?&body[0]:group==1?&consumer[0]:&table[0];fact->word^=1;bf={};if(authenticate_native_typed_v2_source_boundaries(resident,contract.image_sha256,contracts,bf)||bf.kind!=ErrorKind::source_identity)throw std::runtime_error("stale source boundary fact accepted");fact->word^=1;++pass;}
  contracts[0].image_sha256="wrong-image";bf={};if(authenticate_native_typed_v2_source_boundaries(resident,contract.image_sha256,contracts,bf))throw std::runtime_error("wrong boundary image accepted");++pass;
  std::array<SourceBoundaryContractV2,2> duplicates{contract,contract};bf={};if(authenticate_native_typed_v2_source_boundaries(resident,contract.image_sha256,duplicates,bf))throw std::runtime_error("duplicate source boundary accepted");++pass;
 }

 // Numeric stack spills cannot encode the identity of a typed field view.
 // Pointer/null joins must refuse before the input is replaced by present=1.
 auto I=[](unsigned op,unsigned rs,unsigned rt,int imm)->U{return op<<26|rs<<21|rt<<16|(unsigned(imm)&65535);};
 auto R=[](unsigned rs,unsigned rt,unsigned rd,unsigned fn=0x2d)->U{return rs<<21|rt<<16|rd<<11|fn;};
 auto spill=[&](const char* name,std::initializer_list<U> words,bool allowed,ReturnKind ret=ReturnKind::gpr_u32){
  auto bytes=image(false,words);FunctionSpec q;q.native_name=name;q.source_entry=0x100000;q.source_context=&*context;q.strict_stage_b=true;
  FailureV2 failure;auto result=analyze_function_v2(bytes,q,failure);
  if(bool(result)!=allowed || (result && (result->ret!=ret || result->uses_mem_span || result->uses_byte_frame)))throw std::runtime_error(std::string(name)+":"+failure.detail);
  if(!allowed && (failure.kind!=ErrorKind::unbound_memory_provenance || failure.detail!="strict_stage_b disallows MemSpan memory provenance"))throw std::runtime_error(std::string(name)+" wrong spill refusal:"+failure.detail);
  ++pass;
 };
 for(const auto& width:std::array<std::array<unsigned,2>,4>{{{{43,35}},{{63,55}},{{40,36}},{{41,37}}}}){
  spill("pointer_spill_null_join",{I(9,29,29,-16),I(width[0],29,4,0),I(width[1],29,8,0),I(35,8,3,0),I(4,3,0,4),0,I(9,8,2,4),I(4,0,0,2),0,R(0,0,2),R(31,0,0,8),I(9,29,29,16)},false);
 }
 spill("copied_pointer_spill",{I(9,29,29,-16),R(4,0,9),I(43,29,9,0),I(35,29,8,0),I(35,8,3,0),I(4,3,0,4),0,I(9,8,2,16),I(4,0,0,2),0,R(0,0,2),R(31,0,0,8),I(9,29,29,16)},false);
 spill("field_load_before_spill",{I(9,29,29,-16),I(35,4,3,0),I(43,29,4,0),I(35,29,2,0),R(31,0,0,8),I(9,29,29,16)},false);
 spill("ordinary_scalar_word_spill",{I(9,29,29,-16),I(43,29,4,0),I(35,29,2,0),R(31,0,0,8),I(9,29,29,16)},true);
 spill("ordinary_scalar_dword_spill",{I(9,29,29,-16),I(63,29,4,0),I(55,29,2,0),R(31,0,0,8),I(9,29,29,16)},true,ReturnKind::gpr_u64);
 spill("unspilled_typed_field_owner",{I(35,4,2,0),R(31,0,0,8),0},true);
 spill("scalar_spill_with_other_field_owner",{I(9,29,29,-16),I(43,29,5,0),I(35,29,8,0),I(35,4,2,0),R(2,8,2,0x26),R(31,0,0,8),I(9,29,29,16)},true);
 std::cout<<"{\"tests_passed\":"<<pass<<",\"native_credit_added\":0}\n";
}
