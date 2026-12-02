"""Import genuine historical strict receipts without upgrading their scope."""
import argparse,json,re,struct
from pathlib import Path
if __package__:
    from . import native_storage_contracts as n
else:
    import native_storage_contracts as n

def import_evidence(parent,registry,census,proof,receipt):
 fork=Path(parent)/'external/forks/ps2-native-recomp'
 p=json.loads(Path(proof).read_text());r=json.loads(Path(receipt).read_text())
 n.require(p.get('status')=='PASS'and r.get('status')=='PASS','historical_proof_not_pass')
 n.require(p.get('elf_sha256')==r.get('elf_sha256')==n.ELF_SHA,'historical_proof_ELF_mismatch')
 n.require(r.get('proof_sha256')==n.pin(proof)['sha256'],'historical_receipt_proof_identity_mismatch')
 emitted={x['address']:x for line in Path(census).open()if(x:=json.loads(line)).get('status')=='emitted'}
 documented={x['address']for x in p['functions']};session_names=set(p['session_functions'])
 source_matches={}
 for relative,digest in r['source_sha256'].items():
  path=fork/relative
  source_matches[relative]=dict(recorded_sha256=digest,current_exists=path.exists(),
                                 current_sha256=n.pin(path)['sha256']if path.exists()else None,
                                 current_matches=path.exists()and n.pin(path)['sha256']==digest)
 source=Path(parent)/'research/inputs/SLUS_214.10';data=source.read_bytes();segments=n.elf_segments(data)
 manifest=fork/'recomp/native_typed_ir.cpp';text=manifest.read_text()
 manifest_pairs=re.findall(r'\{0x([0-9a-f]{8})u,0x([0-9a-f]{8})u\}',text)
 verified_words=[]
 for pc,word in manifest_pairs:
  address=int(pc,16);segs=[s for s in segments if s['vaddr']<=address and address+4<=s['vaddr']+s['file_size']]
  n.require(len(segs)==1,'original_manifest_word_mapping_ambiguous')
  offset=segs[0]['file_offset']+address-segs[0]['vaddr']
  n.require(struct.unpack_from('<I',data,offset)[0]==int(word,16),'original_manifest_word_mismatch')
  verified_words.append(dict(pc=pc,instruction_sha256=n.sha_bytes(data[offset:offset+4])))
 records=[]
 test=fork/'tests/test_native_typed_v2_retail.cpp';test_text=test.read_text()
 for b in registry['bindings']:
  if not any(ref.get('kind')=='NativeFieldContract literal'for ref in b['evidence_refs']):continue
  address=int(b['source']['address'],16)
  matched=[]
  for fn,e in emitted.items():
   if address in {0x6540f0+off for off in e.get('referenced_gp_offsets',[])}:
    matched.append(dict(function=fn,historically_documented=fn in documented,
                        historically_session_bound=('fn_'+fn)in session_names,
                        test_source_mentions_exact_function=bool(re.search(r'\bfn_'+fn+r'\s*\(',test_text)),
                        current_inferred_signature=dict(params=e['params'],return_kind=e['return_kind'])))
  records.append(dict(binding_id=b['id'],source=b['source'],kind='existing_explicit_native_binding',
                      verified_original_birth=True,verified_concrete_current_owner=True,
                      existing_strict_function_evidence=matched,
                      exact_original_word_manifest=verified_words if b['source']['address']=='0064dea4'else [],
                      evidence_refs=[n.pin(proof),n.pin(receipt),n.pin(test),n.pin(manifest)],
                      scope='Authentic historical strict transformation/ABI and current binding/declaration/source-word identity, not source-wide role/alias or new native admission.'))
 n.require(len(records)==13,'existing_explicit_binding_count_changed')
 return dict(schema='mkar.native-storage-established-evidence/v1',inputs=[n.pin(__file__),n.pin(proof),n.pin(receipt),n.pin(census),n.pin(test),n.pin(manifest)],
             counts=dict(existing_explicit_bindings=len(records),bindings_with_historical_documented_functions=sum(any(f['historically_documented']for f in x['existing_strict_function_evidence'])for x in records),
                         exact_original_instruction_words_verified=len(verified_words),
                         receipt_source_files_currently_matching=sum(x['current_matches']for x in source_matches.values()),receipt_source_files_total=len(source_matches)),
             records=records,receipt_source_identity_status=source_matches,native_credit_added=0)

def main():
 p=argparse.ArgumentParser();p.add_argument('--parent',type=Path,required=True);p.add_argument('--registry',type=Path,required=True);p.add_argument('--census',type=Path,required=True);p.add_argument('--proof',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 result=import_evidence(a.parent,json.loads(a.registry.read_text()),a.census,a.proof,a.receipt);n.write_json(a.out,result);print(json.dumps(result['counts']))
if __name__=='__main__':main()
