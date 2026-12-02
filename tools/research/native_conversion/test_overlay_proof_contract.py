from pathlib import Path
import argparse,copy,importlib.util,json,sys,hashlib,struct

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--fork',required=True,type=Path);ap.add_argument('--proposal',required=True,type=Path);ap.add_argument('--prejoin-run',required=True,type=Path);ap.add_argument('--out',required=True,type=Path);x=ap.parse_args();out=x.out.resolve();assert out.drive.lower()=='d:';out.mkdir(exist_ok=False)
 sys.path[:0]=[str(x.fork/'tools/research'),str(x.fork/'tools/research/native_conversion')];spec=importlib.util.spec_from_file_location('overlay_proof_proposal',x.proposal);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 results=[]
 def assertion(name,ok):
  if not ok:raise AssertionError(name)
  results.append({'case':name,'status':'PASS_CONTROL_ONLY'})
 def reject(name,call,needle):
  try:call()
  except ValueError as error:assert needle in str(error),(name,error);results.append({'case':name,'status':'REJECTED','reason':str(error)})
  else:raise AssertionError(name+' accepted')
 inventory=m.load(x.fork/'research/ledger/aot_coverage_inventory.json');baseline=m.static_projection(inventory)
 changed=copy.deepcopy(inventory);changed['memory_abi_transform']={'transformed_count':999999,'functions':[]};assertion('only_transform_output_subtree_is_not_static_input',m.static_projection(changed)==baseline)
 for name,mutate in [('wrong_module_image',lambda d:d['modules']['MOVIER.ovl'].__setitem__('source_ovl_sha256','0'*64)),('static_AOT_count_changed',lambda d:d['modules']['MOVIER.ovl'].__setitem__('static_aot_count',-1)),('unknown_static_field_changed',lambda d:d.__setitem__('new_unproved_static_producer',True))]:
  changed=copy.deepcopy(inventory);mutate(changed);assertion(name,m.static_projection(changed)!=baseline)
 catalogue=m.read_catalogue(x.fork/'research/ledger/functions.csv');expected=m.catalogue_projection(catalogue)
 changed=copy.deepcopy(catalogue);changed[0]['transform_prototype_level']='controlled-output-change';changed[0]['ownership_status']='controlled-output-change';changed[0]['evidence_path']='controlled-output-change';assertion('prototype_owner_and_evidence_outputs_not_analysis_policy',m.catalogue_projection(changed)==expected)
 for name,key,value in [('module','module','wrong_module'),('entry','address','ffffffff'),('descriptor','catalogue_kind','not_the_original_kind'),('exclusion','status','out-of-scope-stubbed')]:
  changed=copy.deepcopy(catalogue);changed[0][key]=value;assertion('catalogue_'+name+'_change_rejected',m.catalogue_projection(changed)!=expected)
 assertion('catalogue_duplicate_rejected',m.catalogue_projection(catalogue+[catalogue[0]])!=expected)
 changed=copy.deepcopy(catalogue);changed[0],changed[1]=changed[1],changed[0];assertion('consumed_entry_order_change_rejected',m.catalogue_projection(changed)!=expected)
 rows=[json.loads(line)for line in(x.prejoin_run/'overlay/overlay_conversion_rows.jsonl').read_text().splitlines()if json.loads(line)['analysis_status']=='typed_analysis_pass']
 matrix=m.load(x.prejoin_run/'e2/FUNCTION_MATRIX.json');bad={r['native_name']for r in matrix if r['E2_membership']=='unverified'}
 # These are immutable pre-join-fix DATA fixtures only. No accepted Tier3 or
 # compiler correctness status is inferred from this now-invalid source run.
 eligible=m.candidate_functions(rows,matrix,bad);assertion('every_nonpass_whole_function_is_excluded',not({r['native_name']for r in eligible}&bad))
 reject('invented_nonalias_precondition_false_promotion',lambda:m.candidate_functions(rows,matrix,set()),'E2_nonpass_set_changed')
 mutated=copy.deepcopy(rows);caller=next(r for r in mutated if r['native_name']not in bad);blocked=next(r for r in rows if r['native_name']in bad);caller['referenced_callees']=[blocked['address']]
 reject('valid_caller_of_unverified_callee_not_admitted',lambda:m.candidate_functions(mutated,matrix,bad),'unverified_or_cross_module_callee_required')
 mutated=copy.deepcopy(rows);caller=next(r for r in mutated if r['native_name']not in bad);caller['referenced_callees']=['ffffffff'];reject('missing_callee_not_admitted',lambda:m.candidate_functions(mutated,matrix,bad),'unverified_or_cross_module_callee_required')
 receipt=m.load(x.prejoin_run/'e2/E2_RECEIPT.json');binary=x.prejoin_run/'e2/MOVIER/overlay_e2.exe';badmatrix=copy.deepcopy(matrix);next(r for r in badmatrix if r['E2_membership']=='unverified')['E2_membership']='constructed_component_all_measured_modes_pass_only'
 reject('forged_matrix_pass_contradicts_original_nonpass_logs',lambda:m.a.validate_e2_matrix(badmatrix,rows,receipt,x.prejoin_run/'overlay/RUN_RECEIPT.json',binary),'failure/refusal promoted')
 badmatrix=copy.deepcopy(matrix);badmatrix[0]['observed_modes']=[r for r in badmatrix[0]['observed_modes']if r['mode']!='heldout'];reject('heldout_mode_omission',lambda:m.a.validate_e2_matrix(badmatrix,rows,receipt,x.prejoin_run/'overlay/RUN_RECEIPT.json',binary),'observation omitted')
 badmatrix=copy.deepcopy(matrix);badmatrix[0]['image_sha256']='0'*64;reject('same_VMA_wrong_image',lambda:m.a.validate_e2_matrix(badmatrix,rows,receipt,x.prejoin_run/'overlay/RUN_RECEIPT.json',binary),'wrong module/image')
 altered=out/'altered_static_snapshot.json';altered.write_text(json.dumps(inventory));reject('snapshot_raw_hash_cannot_be_repinned',lambda:m.verify_static_snapshot(x.fork,altered,'0'*64),'immutable_static_input_snapshot_changed')
 # Same symbol table/ABI, changed native machine body/data/relocations.
 # These are byte-identity adversarial controls only: no compiler/client runs.
 original=(x.prejoin_run.parent/'canonical07_objects/subset.o').read_bytes()
 machine,count,stamp,symbols_at,symbol_count,optional,flags=struct.unpack_from('<HHIIIHH',original)
 assertion('real_AMD64_COFF_data_fixture',machine==0x8664 and optional==0)
 sections=[]
 for index in range(count):
  at=20+index*40;name=original[at:at+8].split(b'\0')[0].decode('ascii');_,_,size,data,relocs,_,reloc_count,_,traits=struct.unpack_from('<IIIIIIHHI',original,at+8)
  sections.append((name,size,data,relocs,reloc_count,traits))
 for label,section,offset in [('same_symbols_wrong_machine_body',next(v for v in sections if v[1]and v[5]&0x20000000),None),
                              ('same_symbols_wrong_immutable_data',next(v for v in sections if v[1]and not v[5]&0x20000000),None),
                              ('same_symbols_wrong_relocation',next(v for v in sections if v[4]),'reloc')]:
  changed=bytearray(original);index=section[3]+4 if offset=='reloc'else section[2];changed[index]^=1
  assertion(label+'_symbol_table_unchanged',bytes(changed[symbols_at:])==original[symbols_at:])
  path=out/(label+'.o');path.write_bytes(changed)
  reject(label,lambda:m.exact_object_identity(original,bytes(changed)),'code_data_symbols_or_relocations')
 timestamp=bytearray(original);timestamp[4:8]=b'\x01\x02\x03\x04';m.exact_object_identity(original,bytes(timestamp));assertion('only_COFF_timestamp_normalization_permitted',True)
 (out/'CONTROLS.json').write_text(json.dumps({'schema':'mkar.overlay-proof-proposal-controls/v1','status':'BOUNDED_NEGATIVE_AND_PROJECTION_CONTROLS_PASS','cases':results,'tests_passed':len(results),'source_variant_scope':'PRE_JOIN_FIX_DATA_ONLY; full new-module proof explicitly PENDING fresh corrected source/canonical common proof','measurements_run':0,'native_credit_added':0,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'proposal_sha256':hashlib.sha256(x.proposal.read_bytes()).hexdigest()},indent=2));print(json.dumps({'tests_passed':len(results),'new_measurements':0,'native_credit_added':0}))
if __name__=='__main__':main()
