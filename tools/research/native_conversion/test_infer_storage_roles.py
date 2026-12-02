"""Independent tiny CFG expectations for automatic dependency propagation."""
import copy,io,json,unittest
from pathlib import Path
if __package__:
    from . import native_storage_contracts as n
else:
    import native_storage_contracts as n
if __package__:
    from .infer_storage_roles import analyze_cfg
else:
    from infer_storage_roles import analyze_cfg

HERE=Path(__file__).resolve().parent
FIELD=0x64e860
FN='00100000'
def ins(op,pc,rs=0,rt=0,rd=0,dst=0,imm=0,load=False,store=False,width=0,flow=0,sa=0):
 return dict(op=op,pc=f'{pc:08x}',rs=rs,rt=rt,rd=rd,dst=dst,simm=imm,uimm=imm&65535,
             load=load,store=store,width=width,flow=flow,sa=sa)
def gp_load(pc=0x100000,rt=2):return ins('Lw',pc,rs=28,rt=rt,dst=rt,imm=FIELD-0x6540f0,load=True,width=4)
def block(start,body=(),term=None,delay=None,taken='',fall='',returns=False,calls=False,callee=''):
 return dict(start=f'{start:08x}',body=list(body),term=term,delay=delay,taken=taken,fall=fall,returns=returns,calls=calls,callee=callee,is_switch=False,switch_targets=[])
def run(blocks,contracts=None):return analyze_cfg(dict(address=FN,blocks=blocks),{FIELD},contracts or {})
def source_sinks(result):return {(kind,pc,detail)for token,kind,pc,detail in result['sinks']if token=='source:0064e860'}

class RoleInference(unittest.TestCase):
 def test_copy_chain_to_pointer_base_is_detected(self):
  b=block(0x100000,[gp_load(),ins('Addu',0x100004,rs=2,rd=8,dst=8),ins('Lw',0x100008,rs=8,rt=3,dst=3,load=True,width=4)])
  self.assertIn(('address_dereference','00100008','Lw'),source_sinks(run([b])))

 def test_constant_arithmetic_to_pointer_base_preserves_dependency(self):
  b=block(0x100000,[gp_load(),ins('Addiu',0x100004,rs=2,rt=8,dst=8,imm=16),ins('Sw',0x100008,rs=8,rt=0,store=True,width=4)])
  self.assertIn(('address_dereference','00100008','Sw'),source_sinks(run([b])))

 def test_phi_join_does_not_drop_tainted_path(self):
  a=block(0x100000,[gp_load()],taken='00100010',fall='00100020')
  b=block(0x100010,[ins('Addu',0x100010,rs=2,rd=8,dst=8)],fall='00100030')
  c=block(0x100020,[ins('Addiu',0x100020,rt=8,dst=8,imm=1)],fall='00100030')
  d=block(0x100030,[ins('Lw',0x100030,rs=8,rt=3,dst=3,load=True,width=4)])
  self.assertIn(('address_dereference','00100030','Lw'),source_sinks(run([a,b,c,d])))

 def test_loop_reaches_fixed_point(self):
  a=block(0x100000,[gp_load()],fall='00100010')
  b=block(0x100010,[ins('Addiu',0x100010,rs=2,rt=2,dst=2,imm=1)],taken='00100010',fall='00100020')
  c=block(0x100020,[ins('Lw',0x100020,rs=2,rt=3,dst=3,load=True,width=4)])
  r=run([a,b,c]);self.assertIn(('address_dereference','00100020','Lw'),source_sinks(r));self.assertLess(r['iterations'],10)

 def test_stack_spill_reload_keeps_source_identity(self):
  b=block(0x100000,[gp_load(),ins('Sw',0x100004,rs=29,rt=2,imm=16,store=True,width=4),
                         ins('Addiu',0x100008,rt=2,dst=2),ins('Lw',0x10000c,rs=29,rt=8,dst=8,imm=16,load=True,width=4),
                         ins('Lw',0x100010,rs=8,rt=3,dst=3,load=True,width=4)])
  self.assertIn(('address_dereference','00100010','Lw'),source_sinks(run([b])))

 def test_call_argument_is_sampled_after_delay_slot_rewrite(self):
  b=block(0x100000,[gp_load()],term=ins('Jal',0x100004,flow=4),
          delay=ins('Addu',0x100008,rs=2,rd=4,dst=4),calls=True,callee='00200000')
  r=run([b],{'00200000':dict(params=[dict(register=4,kind=5)])})
  self.assertIn(('source:0064e860','00200000:parameter:4','typed_direct_call_argument'),r['graph'])
  self.assertIn(('typed_pointer_parameter','00100004','00200000:arg4'),source_sinks(r))

 def test_call_argument_overwritten_in_delay_slot_is_not_false_positive(self):
  b=block(0x100000,[gp_load(rt=4)],term=ins('Jal',0x100004,flow=4),
          delay=ins('Addiu',0x100008,rt=4,dst=4,imm=1),calls=True,callee='00200000')
  r=run([b],{'00200000':dict(params=[dict(register=4,kind=5)])})
  self.assertNotIn(('source:0064e860','00200000:parameter:4','typed_direct_call_argument'),r['graph'])

 def test_likely_delay_executes_only_on_taken_edge(self):
  a=block(0x100000,[gp_load()],term=ins('Bnel',0x100004,rs=4,flow=2),
          delay=ins('Addu',0x100008,rs=2,rd=8,dst=8),taken='00100010',fall='00100020')
  b=block(0x100010,[ins('Lw',0x100010,rs=8,rt=3,dst=3,load=True,width=4)])
  c=block(0x100020,[ins('Lw',0x100020,rs=8,rt=3,dst=3,load=True,width=4)])
  sinks=source_sinks(run([a,b,c]));self.assertIn(('address_dereference','00100010','Lw'),sinks)
  self.assertNotIn(('address_dereference','00100020','Lw'),sinks)

 def test_return_is_sampled_after_delay_slot(self):
  b=block(0x100000,[],term=ins('Jr',0x100000,rs=31,flow=5),delay=gp_load(pc=0x100004),returns=True)
  self.assertIn(('source:0064e860',FN+':return','function_return'),run([b],{FN:dict(return_kind=1)})['graph'])

 def test_fp_bits_round_trip_does_not_erase_pointer_dependency(self):
  b=block(0x100000,[gp_load(),ins('Mtc1',0x100004,rt=2,rd=1),ins('Mfc1',0x100008,rt=8,rd=1,dst=8),
                         ins('Lw',0x10000c,rs=8,rt=3,dst=3,load=True,width=4)])
  self.assertIn(('address_dereference','0010000c','Lw'),source_sinks(run([b])))

 def test_indirect_call_target_is_named_and_not_closed(self):
  b=block(0x100000,[gp_load()],term=ins('Jalr',0x100004,rs=2,flow=6),delay=ins('Sll',0x100008))
  r=run([b]);self.assertIn(('indirect_call','00100004','Jalr'),source_sinks(r))
  self.assertIn(('indirect_call_target_unclosed','00100004','Jalr'),r['unresolved'])

 def test_indirect_branch_target_is_sampled_before_delay_rewrite(self):
  b=block(0x100000,[gp_load()],term=ins('Jr',0x100004,rs=2,flow=5),
          delay=ins('Addiu',0x100008,rt=2,dst=2,imm=0))
  b['is_switch']=True
  self.assertIn(('indirect_branch','00100004','typed_v2 detected finite switch targets'),source_sinks(run([b])))

 def test_absolute_address_access_recovered_without_gp_pattern(self):
  b=block(0x100000,[ins('Lui',0x100000,rt=8,dst=8,imm=FIELD>>16),
                         ins('Ori',0x100004,rs=8,rt=8,dst=8,imm=FIELD&65535),
                         ins('Lw',0x100008,rs=8,rt=2,dst=2,load=True,width=4)])
  self.assertIn(('0064e860','00100008',4,'load','constant_or_derived'),run([b])['accesses'])

 def test_partial_width_alias_is_a_blocker(self):
  b=block(0x100000,[ins('Lh',0x100000,rs=28,rt=2,dst=2,imm=FIELD-0x6540f0+2,load=True,width=2)])
  self.assertIn(('source_access_width_overlap','00100000','0064e860'),run([b])['unresolved'])

 def test_unknown_direct_callee_preserves_explicit_abi_gap(self):
  b=block(0x100000,[gp_load(rt=4)],term=ins('Jal',0x100004,flow=4),calls=True,callee='00200000')
  self.assertIn(('callee_abi_unproved','00100004','00200000:arg4'),source_sinks(run([b])))

 def test_global_store_links_value_to_actual_other_source(self):
  other=0x64e864
  b=block(0x100000,[gp_load(),ins('Sw',0x100004,rs=28,rt=2,imm=other-0x6540f0,store=True,width=4)])
  r=analyze_cfg(dict(address=FN,blocks=[b]),{FIELD,other},{})
  self.assertIn(('source:0064e860','source:0064e864','stored_value_to_global'),r['graph'])

if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(RoleInference);output=io.StringIO();result=unittest.TextTestRunner(stream=output,verbosity=2).run(suite)
 report=dict(schema='mkar.native-storage-role-inference-tests/v1',tests_run=result.testsRun,passed=result.wasSuccessful(),failures=len(result.failures),errors=len(result.errors),test_script=n.pin(__file__),producer=n.pin(HERE/'infer_storage_roles.py'),cases=output.getvalue().splitlines())
 n.write_json(HERE/'automatic_role_tests.json',report);print(output.getvalue());raise SystemExit(0 if result.wasSuccessful()else 1)
