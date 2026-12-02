import io,unittest
from pathlib import Path
if __package__:
    from . import native_storage_contracts as n
else:
    import native_storage_contracts as n
if __package__:
    from .audit_native_readonly import audit_text
else:
    from audit_native_readonly import audit_text

HERE=Path(__file__).resolve().parent
DATA=bytes([12,34,56,78])
SEG=[dict(vaddr=0x100000,file_offset=0,file_size=4,memory_size=4,flags=7)]
REG=[dict(start=0x100000,end=0x100004,symbol='arbitrary')]
READER='template<class T> T decode(const std::uint8_t* p,unsigned size,unsigned off) { unsigned raw=0; for(unsigned k=0;k<sizeof(T);++k){raw |= p[off+k] << (k*8); } return static_cast<T>(raw); }\n'

def run(text):return audit_text(text,DATA,SEG,REG)

class ReadonlyTests(unittest.TestCase):
    def test_renamed_source_window_is_rejected(self):
        text=READER+'const std::array<std::uint8_t,4> palette={12,34,56,78}; unsigned use(unsigned source){return decode<unsigned>(palette.data(),4,source-0x100000u);}'
        result=run(text);self.assertFalse(result['passed']);self.assertEqual(result['affected_functions'],['use'])
    def test_ordinary_typed_table_with_suspicious_names_is_allowed(self):
        text='constexpr std::array<std::uint32_t,4> kSharedRodata_0={1,2,3,4}; unsigned rodata_ld(unsigned index){return kSharedRodata_0[index];}'
        result=run(text);self.assertTrue(result['passed']);self.assertEqual(result['ordinary_table_uses'][0]['classification'],'ordinary_typed_table_index')
    def test_logical_byte_payload_decode_is_allowed(self):
        text=READER+'const std::array<std::uint8_t,4> data={1,2,3,4}; unsigned use(unsigned index){return decode<unsigned>(data.data(),4,index);}'
        self.assertTrue(run(text)['passed'])
    def test_typed_array_does_not_hide_original_address_index(self):
        text='const std::array<std::uint32_t,2> data={1,2}; unsigned use(unsigned address){return data[(address-0x100000u)/4];}'
        self.assertFalse(run(text)['passed'])
    def test_dead_source_window_has_no_claimed_runtime_use(self):
        result=run('const std::array<std::uint8_t,4> image={12,34,56,78}; unsigned ordinary(){return 3;}')
        self.assertTrue(result['passed']);self.assertEqual(len(result['arrays'][0]['image_window_matches']),1)
    def test_reaching_caller_is_in_complete_affected_list(self):
        text=READER+'const std::array<std::uint8_t,4> blob={12,34,56,78}; unsigned use(unsigned x){return decode<unsigned>(blob.data(),4,x-0x100000u);} unsigned outer(unsigned x){return use(x);}'
        self.assertEqual(run(text)['affected_functions'],['outer','use'])
    def test_type_alias_and_local_pointer_alias_preserve_detection(self):
        text=READER+'using Octet=std::uint8_t; const std::array<Octet,4> payload={12,34,56,78}; unsigned use(unsigned x){auto* q=payload.data(); return decode<unsigned>(q,4,x-0x100000u);}'
        self.assertFalse(run(text)['passed'])
    def test_unknown_storage_style_is_named_unresolved(self):
        text=READER+'const std::uint8_t payload[4]={12,34,56,78}; unsigned use(unsigned x){return decode<unsigned>(payload,4,x-0x100000u);}'
        self.assertTrue(any(i['code']=='unresolved_readonly_original_address_observable'for i in run(text)['issues']))
    def test_integer_data_matching_source_address_values_is_not_blacklisted(self):
        text='constexpr std::array<std::uint32_t,2> ids={0x100000u,0x10008000u}; unsigned use(unsigned index){return ids[index];}'
        self.assertTrue(run(text)['passed'])

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ReadonlyTests);out=io.StringIO();result=unittest.TextTestRunner(stream=out,verbosity=2).run(suite)
    n.write_json(HERE/'readonly_tests.json',dict(schema='mkar.native-readonly-tests/v1',tests_run=result.testsRun,passed=result.wasSuccessful(),failures=len(result.failures),errors=len(result.errors),tests=n.pin(__file__),auditor=n.pin(HERE/'audit_native_readonly.py'),cases=out.getvalue().splitlines()))
    print(out.getvalue());raise SystemExit(0 if result.wasSuccessful()else 1)
