"""Compute a D-only inventory candidate from current hash-bound proof receipts.

Never builds, executes audits, generates source, edits a canonical ledger, or
imports a ledger generator. Run only after refresh_verification.py completes.
The root agent owns review and the separately authorized canonical write.
"""
from pathlib import Path
import argparse,copy,hashlib,json,re
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
B=Path(r'D:\Codex\work\mkar-pivot-20261201\build')
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201')
NAME='research/ledger/aot_coverage_inventory.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=digest(p))
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def bound_path(key):
 if key.startswith('b/'):
  tail=Path(key[2:]);assert not tail.is_absolute() and '..' not in tail.parts
  return B/tail
 q=Path(key);assert not q.is_absolute() and '..' not in q.parts
 return F/q
def source_check(receipt):
 checked=[]
 for key,expected in receipt['source_sha256'].items():
  path=bound_path(key);actual=digest(path)
  assert actual==expected,('STALE_SOURCE_INPUT',key,expected,actual)
  checked.append(dict(key=key,**pin(path)))
 return checked
def unique(rows):
 keys=[(r['module'],r['address'].lower()) for r in rows]
 assert len(keys)==len(set(keys)),'Duplicate module/address in proof function rows'
 for row in rows:assert set(row)=={'module','address','native_name'} and re.fullmatch('[0-9a-f]{8}',row['address'])
 return keys
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=R/'inventory-preview01');args=ap.parse_args()
 output=args.output.resolve();assert str(output).lower().startswith('d:\\codex\\') and not output.exists()
 before=(P/NAME).read_bytes();assert before==(F/NAME).read_bytes(),'P/F inventory divergence'
 inv=json.loads(before);old=copy.deepcopy(inv['memory_abi_transform']);assert old['in_scope_total']==inv['entry_measurement']['in_scope_total'] if 'in_scope_total' in inv.get('entry_measurement',{}) else True
 measurement=copy.deepcopy(old['measurement'])
 legacy_receipt=R/'verification01/VERIFICATION.json'
 assert legacy_receipt.exists(),'WAIT_FOR_AUTHORIZED_FRESH_LEGACY_RECEIPT'
 assert Path(measurement['receipt_path'])==legacy_receipt,'Inventory must already contain refresh measurement; do not overwrite it'
 assert measurement['receipt_sha256']==digest(legacy_receipt)
 legacy=load(legacy_receipt);assert legacy['status']=='PASS'
 legacy_proof=Path(measurement['proof_path']);lp=load(legacy_proof)
 assert lp['native_audit']['status']==lp['self_tests']['status']=='PASS'
 assert digest(legacy_proof)==measurement['proof_sha256']==legacy['proof_sha256']
 legacy_rows=[dict(module=r['module'],address=r['source_entry'].lower(),native_name=r['native_name']) for r in lp['functions']]
 unique(legacy_rows);assert legacy_rows==legacy['functions']
 assert all(x['status']=='PASS' for x in legacy['checks'])
 legacy_sources=source_check(legacy)
 for filename,h in lp['outputs'].items():assert digest(B/'native-overlay-initializers'/filename)==h
 vr=R/'strict-proof01/V2_STAGE_B_RECEIPT.json'
 vp=vr.with_name('V2_STAGE_B_PROOF.json');receipt=load(vr);proof=load(vp)
 assert receipt['status']==proof['status']=='PASS' and receipt['proof_sha256']==digest(vp)
 assert proof['schema']=='native_typed_v2_stage_b_proof_v1' and receipt['schema']=='native_typed_v2_stage_b_receipt_v1'
 assert receipt['elf_sha256']==proof['elf_sha256']==digest(P/'research/inputs/SLUS_214.10')
 assert receipt['input_manifest_sha256']==digest(P/'launchers/oracle_original_manifest.json')
 v2rows=proof['functions'];unique(v2rows);assert v2rows==receipt['functions']
 names=[r['native_name'] for r in v2rows]
 assert len(names)==len(set(names))
 assert sorted(proof['e2_functions']+proof['session_functions'])==sorted(names)
 assert not set(proof['e2_functions'])&set(proof['session_functions'])
 checks={x['name']:x for x in receipt['checks']}
 assert set(checks)=={'v2-unit','v2-e2','v2-retail','native-object'}
 assert all(x['status']=='PASS' for x in checks.values())
 assert checks['v2-e2']['total']==checks['v2-e2']['passed']==len(proof['e2_functions'])
 assert checks['v2-e2']['mismatches']==checks['v2-e2']['timeouts']==0 and checks['v2-e2']['planted_defects']=='REJECTED'
 assert checks['native-object']['defined_function_count']==len(v2rows) and checks['native-object']['disallowed_undefined_symbols']==[]
 for name,target in [('v2-unit','test_native_typed_v2.exe'),('v2-e2','test_native_typed_v2_e2.exe'),('v2-retail','test_native_typed_v2_retail.exe')]:
  assert checks[name]['binary_sha256']==digest(B/target) and checks[name]['exit_code']==0
 assert checks['native-object']['archive_sha256']==digest(B/'libmka_native_typed_v2_retail.a')
 v2_sources=source_check(receipt)
 out_dir=bound_path(proof['v2_output_dir'])
 for filename,h in proof['outputs'].items():assert digest(out_dir/filename)==h
 fixture=(F/'tests/test_native_typed_v2_retail.cpp').read_text()
 assert all(re.search(r'\b'+re.escape(fn)+r'\s*\(',fixture) for fn in proof['session_functions']),'Session function missing explicit live fixture call'
 focus=load(R/'focused02/RESULT.json');assert focus['status']=='PASS'
 assert focus['generated_strict_functions']==len(v2rows) and focus['session_functions']==len(proof['session_functions'])
 assert focus['e2']['passed']==len(proof['e2_functions'])
 combined=legacy_rows+v2rows;unique(combined)
 additional=copy.deepcopy(old.get('additional_measurements',[]))
 slots=[i for i,x in enumerate(additional) if x.get('schema')=='native_typed_v2_stage_b_v1'];assert len(slots)<=1
 record=copy.deepcopy(additional[slots[0]]) if slots else {'schema':'native_typed_v2_stage_b_v1'}
 record.update(functions=v2rows,proof_path=str(vp),proof_sha256=digest(vp),receipt_path=str(vr),receipt_sha256=digest(vr))
 if slots:additional[slots[0]]=record
 else:additional.append(record)
 # Existing unknown additional families would require explicit reviewed merge
 # semantics; never erase their functions or silently invent a count.
 assert all(x.get('schema')=='native_typed_v2_stage_b_v1' for x in additional)
 candidate=copy.deepcopy(inv);current=candidate['memory_abi_transform']
 current.update(functions=combined,transformed_count=len(combined),additional_measurements=additional)
 assert current['measurement']==measurement
 for key in old:
  if key not in {'functions','transformed_count','additional_measurements'}:assert current[key]==old[key]
 restored=copy.deepcopy(candidate);restored['memory_abi_transform']=old;assert restored==inv
 # Refuse source/metadata drift during this read-only preview itself.
 assert before==(P/NAME).read_bytes()==(F/NAME).read_bytes()
 assert legacy['source_sha256']=={k:digest(bound_path(k)) for k in legacy['source_sha256']}
 assert receipt['source_sha256']=={k:digest(bound_path(k)) for k in receipt['source_sha256']}
 output.mkdir(parents=True)
 (output/'inventory.before.json').write_bytes(before)
 dest=output/'inventory.candidate.json';dest.write_text(json.dumps(candidate,indent=2)+'\n',encoding='utf-8',newline='\n')
 preview=dict(schema='mkar.computed-transform-inventory-preview.v1',status='D_ONLY_READY_ROOT_REVIEW_REQUIRED',
  before=[pin(P/NAME),pin(F/NAME)],candidate=pin(dest),controller=pin(Path(__file__)),
  computed=dict(legacy_functions=len(legacy_rows),v2_functions=len(v2rows),v2_e2=len(proof['e2_functions']),v2_session=len(proof['session_functions']),combined=len(combined),old_count=old['transformed_count'],added_rows=[r for r in combined if (r['module'],r['address']) not in set(unique(old['functions']))]),
  allowed_changed_json_paths=['memory_abi_transform.functions','memory_abi_transform.transformed_count','memory_abi_transform.additional_measurements'],
  preserved_measurement=measurement,legacy_receipt=pin(legacy_receipt),legacy_proof=pin(legacy_proof),v2_receipt=pin(vr),v2_proof=pin(vp),focused_receipt=pin(R/'focused02/RESULT.json'),
  verified_source_manifest_counts=dict(legacy=len(legacy_sources),v2=len(v2_sources)),
  scope='Computed bookkeeping from existing successful proof/receipt identities. Does not add ownership/native credit, whole-game equivalence or untested production reachability.',
  canonical_writes=0,builds=0,tests_run=0,audits_run=0,generators=0)
 (output/'PREVIEW01.json').write_text(json.dumps(preview,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(status=preview['status'],computed=preview['computed'],preview=pin(output/'PREVIEW01.json')),indent=2))
if __name__=='__main__':main()
