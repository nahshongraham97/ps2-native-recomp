"""Adversarial role/alias tests derived from explicit tiny CFG semantics."""
import io,json,unittest
from pathlib import Path
if __package__:
    from . import native_storage_contracts as n
else:
    import native_storage_contracts as n
if __package__:
    from . import affine_storage_roles as a
else:
    import affine_storage_roles as a
if __package__:
    from .test_infer_storage_roles import ins,gp_load,block,FIELD,FN
else:
    from test_infer_storage_roles import ins,gp_load,block,FIELD,FN

HERE=Path(__file__).resolve().parent
SEGMENTS=[dict(vaddr=0x100000,memory_size=0x700000,file_size=0x500000,file_offset=0x100,flags=7)]

def builder(rows,contracts=None):
    b=a.SummaryBuilder({FIELD},contracts or{})
    for fn,blocks in rows:b.build(dict(address=fn,blocks=blocks))
    return b,a.Resolver(b,SEGMENTS)
def classify(b,r,fn,pc,context=None):
    effect=next(e for e in b.summaries[fn]['effects']if e['pc']==pc)
    value=r.resolve(effect['address'],context)
    return [x for f in value.alternatives for x in r.classify(f,fn)]
def retblock(start,body,reg=2):return block(start,body,term=ins('Jr',start+len(body)*4,rs=31,flow=5),delay=ins('Sll',start+len(body)*4+4),returns=True)

class AffineRoleTests(unittest.TestCase):
    def test_scalar_index_at_authenticated_image_base_is_not_pointer_word(self):
        rows=[(FN,[block(0x100000,[gp_load(),ins('Sll',0x100004,rt=2,rd=8,dst=8,sa=2),
               ins('Lui',0x100008,rt=9,dst=9,imm=0x60),ins('Addu',0x10000c,rs=9,rt=8,rd=8,dst=8),
               ins('Lw',0x100010,rs=8,rt=3,dst=3,load=True,width=4)])])]
        b,r=builder(rows);roles=classify(b,r,FN,'00100010')
        self.assertEqual([x['role']for x in roles],['scalar_index_relative_to_image_base'])
        self.assertEqual(roles[0]['coefficient'],4)

    def test_scalar_offset_at_typed_pointer_parameter_is_not_pointer_word(self):
        contracts={FN:dict(params=[dict(register=4,kind=5)],return_kind=0)}
        b,r=builder([(FN,[block(0x100000,[gp_load(),ins('Addu',0x100004,rs=4,rt=2,rd=8,dst=8),
                 ins('Sw',0x100008,rs=8,rt=0,store=True,width=4)])])],contracts)
        self.assertEqual([x['role']for x in classify(b,r,FN,'00100008')],['scalar_index_relative_to_typed_parameter_base'])

    def test_raw_field_word_plus_small_offset_is_pointer_base_use(self):
        b,r=builder([(FN,[block(0x100000,[gp_load(),ins('Addiu',0x100004,rs=2,rt=8,dst=8,imm=16),
                   ins('Lw',0x100008,rs=8,rt=3,dst=3,load=True,width=4)])])])
        role=classify(b,r,FN,'00100008')[0]
        self.assertEqual(role['role'],'raw_loaded_word_pointer_base_use');self.assertEqual(role['offset_bytes'],16)

    def test_two_unknown_bases_do_not_get_guessed_roles(self):
        b,r=builder([(FN,[block(0x100000,[gp_load(),ins('Addu',0x100004,rs=4,rt=2,rd=8,dst=8),
                   ins('Lw',0x100008,rs=8,rt=3,dst=3,load=True,width=4)])])])
        self.assertEqual(classify(b,r,FN,'00100008')[0]['role'],'ambiguous_base_or_index')

    def test_pointer_returned_from_callee_keeps_exact_source_load(self):
        callee='00200000';contracts={callee:dict(params=[],return_kind=1)}
        c=retblock(0x200000,[gp_load(pc=0x200000)])
        caller=block(0x100000,[],term=ins('Jal',0x100000,flow=4),delay=ins('Sll',0x100004),calls=True,callee=callee,fall='00100008')
        continuation=block(0x100008,[ins('Lw',0x100008,rs=2,rt=3,dst=3,load=True,width=4)])
        b,r=builder([(callee,[c]),(FN,[caller,continuation])],contracts)
        self.assertEqual(classify(b,r,FN,'00100008')[0]['role'],'raw_loaded_word_pointer_base_use')

    def test_callee_return_contexts_do_not_cross_contaminate(self):
        callee='00200000';contracts={callee:dict(params=[dict(register=4,kind=0)],return_kind=1)}
        c=retblock(0x200000,[ins('Addu',0x200000,rs=4,rd=2,dst=2)])
        first=block(0x100000,[gp_load(rt=4)],term=ins('Jal',0x100004,flow=4),delay=ins('Sll',0x100008),calls=True,callee=callee,fall='0010000c')
        second=block(0x10000c,[ins('Addiu',0x10000c,rt=4,dst=4,imm=7)],term=ins('Jal',0x100010,flow=4),delay=ins('Sll',0x100014),calls=True,callee=callee,fall='00100018')
        end=block(0x100018,[ins('Lw',0x100018,rs=2,rt=3,dst=3,load=True,width=4)])
        b,r=builder([(callee,[c]),(FN,[first,second,end])],contracts)
        self.assertEqual(classify(b,r,FN,'00100018'),[])

    def test_lui_signed_addiu_reconstructs_exact_field_address(self):
        high=(FIELD+0x8000)>>16;low=(FIELD&65535)-65536
        b,r=builder([(FN,[block(0x100000,[ins('Lui',0x100000,rt=8,dst=8,imm=high),
              ins('Addiu',0x100004,rs=8,rt=8,dst=8,imm=low),ins('Lw',0x100008,rs=8,rt=2,dst=2,load=True,width=4)])])])
        effect=b.summaries[FN]['effects'][-1]
        self.assertEqual(a.singleton_constant(r.resolve(effect['address'])),FIELD)

    def test_exact_field_address_escapes_through_return(self):
        b,r=builder([(FN,[retblock(0x100000,[ins('Addiu',0x100000,rs=28,rt=2,dst=2,imm=FIELD-0x6540f0)])])],{FN:dict(params=[],return_kind=1)})
        self.assertEqual(a.singleton_constant(r.resolve(b.summaries[FN]['returns'])),FIELD)

    def test_alias_through_callee_load_resolves_to_same_gp_source_value(self):
        callee='00200000';contracts={callee:dict(params=[dict(register=4,kind=6)],return_kind=1)}
        c=retblock(0x200000,[ins('Lw',0x200000,rs=4,rt=2,dst=2,load=True,width=4)])
        caller=block(0x100000,[ins('Addiu',0x100000,rs=28,rt=4,dst=4,imm=FIELD-0x6540f0)],
                   term=ins('Jal',0x100004,flow=4),delay=ins('Sll',0x100008),calls=True,callee=callee,fall='0010000c')
        end=block(0x10000c,[ins('Lw',0x10000c,rs=2,rt=3,dst=3,load=True,width=4)])
        b,r=builder([(callee,[c]),(FN,[caller,end])],contracts)
        self.assertEqual(classify(b,r,FN,'0010000c')[0]['role'],'raw_loaded_word_pointer_base_use')
        self.assertGreater(r.counts['contextual_field_loads_resolved'],0)

    def test_partial_width_alias_through_callee_remains_a_blocker(self):
        callee='00200000';contracts={callee:dict(params=[dict(register=4,kind=6)],return_kind=1)}
        c=retblock(0x200000,[ins('Lh',0x200000,rs=4,rt=2,dst=2,imm=2,load=True,width=2)])
        b,r=builder([(callee,[c])],contracts)
        value=r.resolve(b.summaries[callee]['returns'],{f'P:{callee}:4':a.constant(FIELD)})
        self.assertTrue(any('partial_width_source_load'in f.flags for f in value.alternatives))

    def test_unknown_callee_return_does_not_become_a_pointer_proof(self):
        caller=block(0x100000,[gp_load(rt=4)],term=ins('Jal',0x100004,flow=4),delay=ins('Sll',0x100008),calls=True,callee='00200000',fall='0010000c')
        end=block(0x10000c,[ins('Lw',0x10000c,rs=2,rt=3,dst=3,load=True,width=4)])
        b,r=builder([(FN,[caller,end])])
        self.assertEqual(classify(b,r,FN,'0010000c')[0]['role'],'unresolved_affine_or_summary')

    def test_phi_of_pointer_and_index_is_preserved_as_two_alternatives(self):
        first=block(0x100000,[gp_load()],taken='00100010',fall='00100020')
        left=block(0x100010,[ins('Addu',0x100010,rs=2,rd=8,dst=8)],fall='00100030')
        right=block(0x100020,[ins('Lui',0x100020,rt=8,dst=8,imm=0x60),ins('Addu',0x100024,rs=8,rt=2,rd=8,dst=8)],fall='00100030')
        end=block(0x100030,[ins('Lw',0x100030,rs=8,rt=3,dst=3,load=True,width=4)])
        b,r=builder([(FN,[first,left,right,end])])
        self.assertEqual({v['role']for v in classify(b,r,FN,'00100030')},{'raw_loaded_word_pointer_base_use','scalar_index_relative_to_image_base'})

    def test_repeated_loads_at_distinct_pcs_are_not_one_invariant(self):
        body=[gp_load(rt=2),gp_load(pc=0x100004,rt=3),ins('Subu',0x100008,rs=2,rt=3,rd=8,dst=8),
              ins('Lui',0x10000c,rt=9,dst=9,imm=0x60),ins('Addu',0x100010,rs=8,rt=9,rd=8,dst=8),ins('Lw',0x100014,rs=8,rt=4,dst=4,load=True,width=4)]
        b,r=builder([(FN,[block(0x100000,body)])]);effect=b.summaries[FN]['effects'][-1]
        self.assertIsNone(a.singleton_constant(r.resolve(effect['address'])))

    def test_loop_widening_is_sticky_and_reaches_fixed_point(self):
        first=block(0x100000,[gp_load()],fall='00100010')
        loop=block(0x100010,[ins('Addiu',0x100010,rs=2,rt=2,dst=2,imm=1)],taken='00100010',fall='00100020')
        end=block(0x100020,[ins('Lw',0x100020,rs=2,rt=3,dst=3,load=True,width=4)])
        b,r=builder([(FN,[first,loop,end])]);self.assertLess(b.summaries[FN]['iterations'],30)
        self.assertEqual(classify(b,r,FN,'00100020')[0]['role'],'unresolved_affine_or_summary')

    def test_store_then_load_forwarding_uses_actual_producer(self):
        body=[ins('Addiu',0x100000,rt=8,dst=8,imm=7),ins('Sw',0x100004,rs=28,rt=8,imm=FIELD-0x6540f0,store=True,width=4),gp_load(pc=0x100008)]
        b,r=builder([(FN,[retblock(0x100000,body)])],{FN:dict(params=[],return_kind=1)})
        self.assertEqual(a.singleton_constant(r.resolve(b.summaries[FN]['returns'])),7)

    def test_partial_stack_write_invalidates_previous_word_definition(self):
        body=[ins('Addiu',0x100000,rt=8,dst=8,imm=7),ins('Sw',0x100004,rs=29,rt=8,imm=16,store=True,width=4),
              ins('Sb',0x100008,rs=29,rt=0,imm=17,store=True,width=1),ins('Lw',0x10000c,rs=29,rt=2,dst=2,imm=16,load=True,width=4)]
        b,r=builder([(FN,[retblock(0x100000,body)])],{FN:dict(params=[],return_kind=1)})
        self.assertIsNone(a.singleton_constant(r.resolve(b.summaries[FN]['returns'])))

    def test_r3_return_does_not_contaminate_r2_used_by_caller(self):
        callee='00200000';contracts={callee:dict(params=[],return_kind=0)}
        c=retblock(0x200000,[gp_load(pc=0x200000,rt=3),ins('Addiu',0x200004,rt=2,dst=2,imm=7)])
        caller=block(0x100000,[],term=ins('Jal',0x100000,flow=4),delay=ins('Sll',0x100004),calls=True,callee=callee,fall='00100008')
        end=block(0x100008,[ins('Lw',0x100008,rs=2,rt=4,dst=4,load=True,width=4)])
        b,r=builder([(callee,[c]),(FN,[caller,end])],contracts)
        self.assertEqual(classify(b,r,FN,'00100008'),[])
        self.assertEqual(a.singleton_constant(r.resolve(b.summaries[FN]['effects'][-1]['address'])),7)

    def test_void_callee_does_not_invent_zero_result(self):
        callee='00200000';contracts={callee:dict(params=[],return_kind=0)}
        c=retblock(0x200000,[])
        caller=block(0x100000,[],term=ins('Jal',0x100000,flow=4),delay=ins('Sll',0x100004),calls=True,callee=callee,fall='00100008')
        end=block(0x100008,[ins('Lw',0x100008,rs=2,rt=4,dst=4,load=True,width=4)])
        b,r=builder([(callee,[c]),(FN,[caller,end])],contracts)
        self.assertIsNone(a.singleton_constant(r.resolve(b.summaries[FN]['effects'][-1]['address'])))

    def test_recursive_load_address_summary_fails_named_instead_of_recursing(self):
        b,r=builder([(FN,[block(0x100000,[ins('Lw',0x100000,rs=4,rt=4,dst=4,load=True,width=4)],taken=FN)])])
        value=r.resolve(b.summaries[FN]['effects'][0]['address'])
        self.assertTrue(any('recursive_memory_value_unclosed'in f.flags for f in value.alternatives))

    def test_numeric_callee_transform_retains_the_actual_field_argument(self):
        callee='00200000';contracts={callee:dict(params=[dict(register=4,kind=0)],return_kind=1)}
        c=retblock(0x200000,[ins('Andi',0x200000,rs=4,rt=2,dst=2,imm=3)])
        caller=block(0x100000,[gp_load(rt=4)],term=ins('Jal',0x100004,flow=4),delay=ins('Sll',0x100008),calls=True,callee=callee,fall='0010000c')
        end=block(0x10000c,[ins('Lui',0x10000c,rt=8,dst=8,imm=0x60),ins('Addu',0x100010,rs=8,rt=2,rd=8,dst=8),ins('Lw',0x100014,rs=8,rt=3,dst=3,load=True,width=4)])
        b,r=builder([(callee,[c]),(FN,[caller,end])],contracts)
        self.assertTrue(any(x['field']=='0064e860'for x in classify(b,r,FN,'00100014')))

    def test_field_address_stored_by_callee_is_an_exact_escape_witness(self):
        callee='00200000';contracts={callee:dict(params=[dict(register=4,kind=0),dict(register=5,kind=5)],return_kind=0)}
        c=retblock(0x200000,[ins('Sw',0x200000,rs=5,rt=4,store=True,width=4)])
        b,r=builder([(callee,[c])],contracts)
        stored=b.summaries[callee]['effects'][0]['value']
        self.assertEqual(a.singleton_constant(r.resolve(stored,{f'P:{callee}:4':a.constant(FIELD)})),FIELD)

    def test_wide_shift_cannot_forge_low_word_field_alias(self):
        body=[ins('Addiu',0x100000,rt=8,dst=8,imm=1),ins('Dsll32',0x100004,rt=8,rd=8,dst=8),
              ins('Daddiu',0x100008,rs=8,rt=8,dst=8,imm=FIELD&65535),ins('Lw',0x10000c,rs=8,rt=2,dst=2,load=True,width=4)]
        b,r=builder([(FN,[block(0x100000,body)])]);value=r.resolve(b.summaries[FN]['effects'][-1]['address'])
        self.assertIsNone(a.singleton_constant(value))
        self.assertTrue(any('wide_address_arithmetic_unclosed'in f.flags for f in value.alternatives))

    def test_relevance_signatures_follow_numeric_callee_formals(self):
        callee='00200000';contracts={callee:dict(params=[dict(register=4,kind=0)],return_kind=1)}
        c=retblock(0x200000,[ins('Andi',0x200000,rs=4,rt=2,dst=2,imm=3)])
        caller=block(0x100000,[gp_load(rt=4)],term=ins('Jal',0x100004,flow=4),delay=ins('Sll',0x100008),calls=True,callee=callee)
        b,r=builder([(callee,[c]),(FN,[caller])],contracts)
        self.assertIn('P:'+callee+':4',r.return_dependencies[(callee,'r2')])
        self.assertTrue(r.relevant(a.atom('C:'+FN+':00100004:r2')))

    def test_unconditional_beq_has_no_invented_fallthrough_pointer_use(self):
        first=block(0x100000,[gp_load(rt=3)],term=ins('Beq',0x100004,rs=0,rt=0,flow=1),delay=ins('Sll',0x100008),taken='00100020',fall='0010000c')
        unreachable=block(0x10000c,[ins('Lw',0x10000c,rs=3,rt=2,dst=2,load=True,width=4)])
        end=retblock(0x100020,[])
        b,r=builder([(FN,[first,unreachable,end])])
        self.assertFalse(any(e['pc']=='0010000c'for e in b.summaries[FN]['effects']))
        self.assertEqual(b.summaries[FN]['blocks_analyzed'],2)

    def test_branch_comparison_is_sampled_before_delay_rewrites_operand(self):
        first=block(0x100000,[ins('Addiu',0x100000,rt=4,dst=4,imm=1)],term=ins('Bne',0x100004,rs=4,rt=0,flow=1),
                    delay=ins('Addiu',0x100008,rt=4,dst=4,imm=0),taken='00100020',fall='0010000c')
        fall=block(0x10000c,[gp_load(pc=0x10000c)])
        end=retblock(0x100020,[])
        b,r=builder([(FN,[first,fall,end])])
        self.assertFalse(any(e['pc']=='0010000c'for e in b.summaries[FN]['effects']))

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(AffineRoleTests);output=io.StringIO();result=unittest.TextTestRunner(stream=output,verbosity=2).run(suite)
    report=dict(schema='mkar.native-storage-affine-tests/v1',tests_run=result.testsRun,passed=result.wasSuccessful(),failures=len(result.failures),errors=len(result.errors),
                tests=n.pin(__file__),producer=n.pin(HERE/'affine_storage_roles.py'),cases=output.getvalue().splitlines())
    n.write_json(HERE/'affine_tests.json',report);print(output.getvalue());raise SystemExit(0 if result.wasSuccessful()else 1)
