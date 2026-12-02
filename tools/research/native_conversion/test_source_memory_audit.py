"""Source-derived semantic gates, including renamed and typed-device plants."""
from __future__ import annotations
import copy,json,sys
from pathlib import Path
try:
    from . import evidence as e
    from .source_memory_audit import audit_generated_source,inspect_field_ref,NATIVE_FIELD_REF_ERROR_UNDEFS
except ImportError:
    import evidence as e
    from source_memory_audit import audit_generated_source,inspect_field_ref,NATIVE_FIELD_REF_ERROR_UNDEFS

def main(out):
    out=Path(out).resolve();e.require(out.drive.lower()=="d:","output_not_D");out.mkdir(parents=True,exist_ok=False)
    data=bytes(range(1,17));segments=[dict(vaddr=0x500000,file_offset=0,file_size=16,memory_size=16)]
    regions=[dict(start=0x500000,end=0x500010,symbol="game_data")]
    source='''template<class T>T read_value(const std::uint8_t* p,std::uint32_t n,std::uint32_t x){if(x>n||n-x<sizeof(T))return T{};T result{};for(unsigned k=0;k<sizeof(T);++k)result|=T(p[x+k])<<(k*8);return result;}
const std::array<std::uint8_t,16> source_blob={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16};
std::uint32_t fn_00001000(std::uint32_t source_address){return read_value<std::uint32_t>(source_blob.data(),source_blob.size(),source_address-0x00500000u);}
'''
    role={"values":[0x10008000,0x10009000],"scope":"constructed source-bound device-role control, not production evidence"}
    def audit(text):return audit_generated_source(text,"",image=data,segments=segments,regions=regions,device_role=role)
    tests=[]
    def reject(name,text,code):
        result=audit(text);e.require(not result["passed"]and any(row["code"]==code for row in result["issues"]),"plant_not_rejected:"+name)
        tests.append({"name":name,"status":"REJECTED","codes":sorted({r["code"]for r in result["issues"]})})
    reject("original_VA_byte_lookup",source,"readonly_original_address_window_lookup")
    reject("helper_and_array_renamed",source.replace("read_value","lookup_item").replace("source_blob","meaningful_owner"),"readonly_original_address_window_lookup")
    reject("borrowed_data_pointer_alias",source.replace("return read_value", "auto* borrowed=source_blob.data();return read_value").replace("read_value<std::uint32_t>(source_blob.data()","read_value<std::uint32_t>(borrowed"),"readonly_original_address_window_lookup")
    reject("reader_byte_type_alias",("using Pixel=std::uint8_t;\n"+source).replace("const std::uint8_t*","const Pixel*"),"materialized_ELF_address_window_requires_native_data_contract")
    reject("window_still_materialized_without_recognized_reader",source.replace("read_value<std::uint32_t>","externally_named_read<std::uint32_t>"),"materialized_ELF_address_window_requires_native_data_contract")
    reject("retyped_device_address_table",'const std::array<std::uint32_t,2> channels={0x10008000u,0x10009000u};std::uint32_t fn_00002000(unsigned i){return channels[i];}',"typed_device_address_table_requires_native_service_contract")
    reject("renamed_retyped_device_address_table",'const std::array<std::uint32_t,2> handles={0x10008000u,0x10009000u};std::uint32_t selected(unsigned i){return handles[i];}',"typed_device_address_table_requires_native_service_contract")
    reject("scalar_MMIO_return",'std::uint32_t fn_00002010(){return 0x10008000u;}',"scalar_device_address_result_requires_native_service_contract")
    reject("MMIO_return_through_typed_register",'std::uint32_t fn_00002010(){std::uint64_t r2=0;r2=0x10000000u;r2=sext32(static_cast<std::uint32_t>(r2)+0x8000u);return static_cast<std::uint32_t>(r2);}',"scalar_device_address_result_requires_native_service_contract")
    reject("synthetic_present_pointer_equality",'std::uint32_t fn_00003000(const data_view& arg_s4,const data_view& arg_s5){std::uint64_t r4=0,r5=0;r4=1ull;r5=1ull;if(r4==r5)return 1;return 0;}',"presence_value_used_as_pointer_identity_or_order")
    reject("synthetic_present_pointer_order",'std::uint32_t fn_00003010(const data_view& arg_s4){std::uint64_t r4=0;r4=1ull;if(r4>0)return 1;return 0;}',"presence_value_used_as_pointer_identity_or_order")
    reject("synthetic_present_pointer_return",'std::uint32_t fn_00003020(const data_view& arg_s4){std::uint64_t r2=0,r4=0;r4=1ull;r2=r4;return r2;}',"presence_value_returned_as_pointer_identity")
    for name,text in (("ordinary_typed_immutable_table",'const std::array<std::uint32_t,4> values={1,2,3,4};std::uint32_t f(unsigned i){return values[i];}'),("logical_serialized_byte_payload",'const std::array<std::uint8_t,3> payload={9,8,7};std::uint8_t f(unsigned i){return payload[i];}'),("ordinary_scalar_bits",'std::uint32_t f(){return 0x3f800000u;}')):
        result=audit(text);e.require(result["passed"],"ordinary_native_data_rejected:"+name);tests.append({"name":name,"status":"PASSED_NEGATIVE_FILTER_ONLY","native_admission":False})
    e.require(not inspect_field_ref('class NativeFieldRef{unsigned* value_{};unsigned get(){return 0;}void set(unsigned){}}')["error_support_allowed"],"fake_field_ref_error_support_allowed")
    e.require("std::logic_error::anything"not in NATIVE_FIELD_REF_ERROR_UNDEFS and "__cxa_fake"not in NATIVE_FIELD_REF_ERROR_UNDEFS and "std::logic_error::logic_error(void*)"not in NATIVE_FIELD_REF_ERROR_UNDEFS,"unobserved_native_CPP_undefined_was_allowed")
    result={"schema":"mkar.native-semantic-audit-tests/v1","status":"PASS","plants_rejected":12,"ordinary_data_controls":3,"field_error_policy_controls":2,"tests":tests,"producer":e.pin(__file__),"native_credit_delta":0}
    e.write_json(out/"SEMANTIC_TEST_RECEIPT.json",result);print(json.dumps({"status":"PASS","plants_rejected":12,"controls":5}));return 0

if __name__=="__main__":raise SystemExit(main(sys.argv[1]))
