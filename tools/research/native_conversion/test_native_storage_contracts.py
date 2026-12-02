"""Planted falsifications against real recovered bindings; artifacts stay on D:."""
from __future__ import annotations
import copy
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

if __package__:
    from . import native_storage_contracts as n
else:
    import native_storage_contracts as n

HERE=Path(__file__).resolve().parent
PARENT=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
FORK=PARENT/'external/forks/ps2-native-recomp'


class StorageContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raise RuntimeError('Use storage.py --self-test with its freshly generated source-bound registry')

    def fresh(self):
        return copy.deepcopy(self.registry)

    def codes(self,result):
        return {x['code'] for x in result['issues']}

    def binding(self,registry,address='0064e860'):
        return next(b for b in registry['bindings'] if b['source']['address']==address)

    def owner(self,registry,address='0064e860'):
        return next(o for o in registry['owners'] if o['source']['address']==address)

    def candidate(self,registry,address='0064e860'):
        b=self.binding(registry,address)
        return dict(schema=n.CANDIDATE_SCHEMA,source_image_sha256=b['source']['image_sha256'],
                    accesses=[dict(binding_id=b['id'],source=copy.deepcopy(b['source']),operation='read')])

    def test_actual_corpus_and_existing_gate_alias(self):
        r=self.registry
        self.assertTrue(n.validate_registry(r)['valid'])
        self.assertEqual(len(r['owners']),85)
        self.assertEqual(len(r['bindings']),85)
        self.assertEqual(len(r['aliases']),1)
        self.assertEqual(self.owner(r)['native']['member_path'],'auxiliary_texture_.gate_word_')
        self.assertEqual(self.owner(r)['native']['cpp_type'],'std::uint32_t')
        self.assertEqual(sum(o['native']['member_path'].startswith('scalar_values_.') for o in r['owners']),71)
        self.assertEqual(sum(len(o['bounded_access_evidence']['sites']) for o in r['owners']),2097)
        for b in r['bindings']:
            result=n.validate_candidate(r,self.candidate(r,b['source']['address']),check_pins=False)
            self.assertFalse(result['allowed'])
            self.assertIn('source_wide_role_proof_missing',self.codes(result))
            self.assertEqual(result['runtime_api_projection'],[])

    def test_published_duplicate_generic_scalar_owner(self):
        r=self.fresh()
        duplicate=copy.deepcopy(self.owner(r))
        duplicate['id']='planted-published-generic-slot-64e860'
        duplicate['native']['owner_type']='mka::retail::RetailScalarValues'
        duplicate['native']['member_path']='scalar_values_.word_64e860'
        duplicate['native']['cpp_type']='std::int32_t'
        r['owners'].append(duplicate)
        self.assertIn('duplicate_source_owner',self.codes(n.validate_registry(r)))

    def test_partial_overlap_from_wider_access(self):
        r=self.fresh();duplicate=copy.deepcopy(self.owner(r))
        duplicate['id']='planted-adjacent-doubleword';duplicate['source']['address']='0064e85e'
        duplicate['source']['width_bytes']=8;duplicate['native']['member_path']='wide_'
        duplicate['native']['cpp_type']='std::uint64_t';duplicate['native']['width_bytes']=8
        r['owners'].append(duplicate)
        self.assertIn('overlapping_source_widths',self.codes(n.validate_registry(r)))

    def test_bounded_width_conflict_is_fatal(self):
        r=self.fresh();self.owner(r)['width_conflicts']=[dict(width_bytes=8)]
        self.assertIn('observed_source_access_width_conflict',self.codes(n.validate_registry(r)))

    def test_pointer_is_never_admitted_as_scalar(self):
        r=self.fresh();self.owner(r)['role']['classification']='pointer'
        self.assertIn('pointer_as_scalar',self.codes(n.validate_candidate(r,self.candidate(r))))

    def test_absent_birth_evidence(self):
        r=self.fresh();self.owner(r)['birth']={}
        self.assertIn('missing_birth_evidence',self.codes(n.validate_registry(r)))

    def test_unsupported_alias_proof(self):
        r=self.fresh();r['aliases'][0]['basis']='same-address-looking-comment'
        self.assertIn('unsupported_alias',self.codes(n.validate_registry(r)))

    def test_alias_does_not_get_different_range(self):
        r=self.fresh();r['aliases'][0]['source']=copy.deepcopy(r['aliases'][0]['source'])
        r['aliases'][0]['source']['width_bytes']=8
        self.assertIn('alias_source_range_mismatch',self.codes(n.validate_registry(r)))

    def test_mapping_claim_cannot_retarget_actual_accessor(self):
        r=self.fresh();self.owner(r)['native']['member_path']='scalar_values_.word_64e860'
        result=n.validate_registry(r)
        self.assertIn('native_mapping_concrete_accessor_disagrees',self.codes(result))

    def test_evidence_reference_is_not_an_unchecked_label(self):
        r=self.fresh();self.owner(r)['mapping']['evidence_refs'][0]['span_sha256']='0'*64
        self.assertIn('evidence_span_identity_mismatch',self.codes(n.validate_registry(r)))

    def test_unpinned_proof_artifact(self):
        r=self.fresh();self.owner(r)['role']['evidence_refs']=[dict(path=str(HERE/'invented.json'),sha256='0'*64)]
        self.assertIn('unpinned_evidence_reference',self.codes(n.validate_registry(r)))

    def test_flags_do_not_supply_missing_closure_or_admission(self):
        r=self.fresh();owner=self.owner(r)
        owner['role'].update(classification='scalar',source_wide_proved=True)
        owner['access_closure']['proved']=True
        result=n.validate_candidate(r,self.candidate(r))
        self.assertFalse(result['allowed'])
        self.assertIn('source_wide_role_proof_missing',self.codes(result))
        self.assertIn('source_access_alias_closure_missing',self.codes(result))
        self.assertIn('admission_gate_missing',self.codes(result))

    def test_candidate_identity_must_match_binding(self):
        r=self.fresh();c=self.candidate(r);c['accesses'][0]['source']['image_sha256']='0'*64
        self.assertIn('candidate_source_range_mismatch',self.codes(n.validate_candidate(r,c)))
        self.assertIn('candidate_mixed_source_identity',self.codes(n.validate_candidate(r,c)))

    def test_unknown_binding_and_empty_access_refuse(self):
        c=self.candidate(self.registry);c['accesses'][0]['binding_id']='unbound'
        self.assertIn('unbound_source_storage',self.codes(n.validate_candidate(self.registry,c)))
        c['accesses']=[]
        self.assertIn('candidate_has_no_accesses',self.codes(n.validate_candidate(self.registry,c)))

    def test_native_storage_cannot_map_two_source_identities(self):
        r=self.fresh();duplicate=copy.deepcopy(self.owner(r));duplicate['id']='duplicate-native-field'
        duplicate['source']['address']='007f0000';r['owners'].append(duplicate)
        self.assertIn('native_storage_multiple_source_identities',self.codes(n.validate_registry(r)))

    def test_native_source_width_disagreement(self):
        r=self.fresh();self.owner(r)['native']['width_bytes']=8
        self.assertIn('native_source_width_mismatch',self.codes(n.validate_registry(r)))

    def test_struct_coordinates_overlap_only_inside_same_identity(self):
        r=self.fresh();base=copy.deepcopy(self.owner(r));other=copy.deepcopy(base)
        base['id']='struct-field';base['native']['member_path']='struct_a_.count'
        base['source']={k:v for k,v in base['source'].items() if k!='address'}
        base['source'].update(kind='struct',structure_identity='verified-owner-A',offset_bytes=8)
        other=copy.deepcopy(base);other['id']='struct-field-other';other['native']['member_path']='struct_b_.count'
        other['source']['structure_identity']='verified-owner-B'
        r['owners'] += [base,other]
        codes=self.codes(n.validate_registry(r))
        self.assertNotIn('duplicate_source_owner',codes)
        self.assertNotIn('overlapping_source_widths',codes)
        other['source']['structure_identity']='verified-owner-A';other['source']['offset_bytes']=10
        self.assertIn('overlapping_source_widths',self.codes(n.validate_registry(r)))

    def test_actual_accessor_read_write_alias_mismatch(self):
        read='if(!validate_current_thread(f))return {};return owner_.first;'
        write='if(!validate_current_thread(f))return false;owner_.second=value;return true;'
        with self.assertRaisesRegex(n.ContractError,'unresolved_native_accessor_storage_or_alias'):
            n.accessor_member(read,write)

    def test_bits_projection_keeps_actual_owner_identity(self):
        read='if(!validate_current_thread(f))return {};return std::bit_cast<std::int32_t>(owner_.word);'
        write='if(!validate_current_thread(f))return false;owner_.word=std::bit_cast<std::uint32_t>(value);return true;'
        self.assertEqual(n.accessor_member(read,write),'owner_.word')

    def test_pointer_native_declaration_is_unresolved(self):
        with tempfile.TemporaryDirectory(dir=HERE,prefix='pointer-declaration-') as temp:
            root=Path(temp);(root/'runtime/include/mka').mkdir(parents=True)
            (root/'runtime/include/mka/fixture.hpp').write_text('struct Fixture { std::uint32_t* pointer_; };')
            with self.assertRaisesRegex(n.ContractError,'unresolved_native_member_declaration'):
                n.resolve_declaration(n.records(root),'Fixture','pointer_')

    def test_new_unparsed_generator_binding_refuses(self):
        with tempfile.TemporaryDirectory(dir=HERE,prefix='generator-plant-') as temp:
            root=Path(temp);(root/'recomp').mkdir()
            text=(FORK/'recomp/native_typed_v2_main.cpp').read_text()
            text=text.replace('std::unordered_map<std::uint32_t, CalleeSpec> known_callees;',
                              'session_gp[unknown_address] = make_unproved_contract();\nstd::unordered_map<std::uint32_t, CalleeSpec> known_callees;')
            (root/'recomp/native_typed_v2_main.cpp').write_text(text)
            with self.assertRaisesRegex(n.ContractError,'unparsed_generator_contract_assignment'):
                n.extract_generator(root)

    def test_duplicate_generator_array_entry_refuses(self):
        with tempfile.TemporaryDirectory(dir=HERE,prefix='generator-duplicate-') as temp:
            root=Path(temp);(root/'recomp').mkdir()
            text=(FORK/'recomp/native_typed_v2_main.cpp').read_text()
            text=text.replace('0x0064deb0u, 0x0064deb4u,','0x0064deb0u, 0x0064deb0u, 0x0064deb4u,')
            (root/'recomp/native_typed_v2_main.cpp').write_text(text)
            with self.assertRaisesRegex(n.ContractError,'duplicate_generator_source_binding'):
                n.extract_generator(root)

    def test_pinned_evidence_mutation_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=HERE,prefix='pin-mutation-') as temp:
            path=Path(temp)/'evidence.txt';path.write_text('original')
            r=self.fresh();r['inputs'].append(n.pin(path));path.write_text('planted change')
            self.assertIn('stale_input_pin',self.codes(n.validate_registry(r)))

    def test_source_unknown_range_and_width_refuse(self):
        for mutation,code in [(dict(kind='byte-memory'),'unsupported_source_identity_kind'),
                              (dict(width_bytes=3),'unsupported_source_width'),
                              (dict(address='ffffffff',width_bytes=4),'source_range_overflow')]:
            r=self.fresh();self.owner(r)['source'].update(mutation)
            self.assertIn(code,self.codes(n.validate_registry(r)))


if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(StorageContracts)
    output=io.StringIO();result=unittest.TextTestRunner(stream=output,verbosity=2).run(suite)
    report=dict(schema='mkar.native-storage-planted-tests/v1',tests_run=result.testsRun,
                passed=result.wasSuccessful(),failures=len(result.failures),errors=len(result.errors),
                test_script=n.pin(__file__),registry=n.pin(HERE/'native_storage_registry.json'),
                cases=[x for x in output.getvalue().splitlines() if x.startswith('test_')],
                scope='Real recovered85-binding corpus + D-only planted source/registry failures; no semantic or native credit.')
    n.write_json(HERE/'native_storage_tests.json',report)
    (HERE/'native_storage_tests.txt').write_text(output.getvalue(),encoding='utf-8')
    print(output.getvalue());raise SystemExit(0 if result.wasSuccessful() else 1)
