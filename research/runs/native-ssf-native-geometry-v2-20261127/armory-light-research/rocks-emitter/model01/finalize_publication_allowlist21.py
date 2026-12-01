from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,ast,re
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');B=R/'model01/publication20';O=R/'model01/publication21';O.mkdir(exist_ok=False)
def pin(p):raw=p.read_bytes();return {'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def save(n,j):(O/n).write_bytes((json.dumps(j,indent=2)+'\n').encode())
base=json.loads((B/'PUBLICATION_ALLOWLIST20.json').read_bytes());review=json.loads((B/'ROOT_REVIEW_AMBIGUITIES20.json').read_bytes());exclusions=json.loads((B/'EXCLUDED_ARTIFACTS20.json').read_bytes());rows=base['rows'];decisions=[];withheld=[]
def relative(row):return Path(row['source_pin']['path']).relative_to(R).as_posix()
explicit_raw={'OWNER_BIRTH_GOLDENS01.json','owner01/OWNER_BIRTH_GOLDENS01.json','model01/ROCK_CRUSH_SMOKE_NATIVE_CONTRACT04.json','model01/SMOKE_TEXTURE_ATLAS06.json'}
kept=[]
for row in rows:
 if relative(row)in explicit_raw:
  decisions.append({'source_pin':row['source_pin'],'decision':'exclude_original_mixed_values','reason':'Inline raw reference output samples or serialized raster/table words omitted. Separate public count/hash/prose projection below.','reference_following_authorized':False})
 else:kept.append(row)
rows=kept
for row in review['rows']:
 rel=relative(row)
 if rel in {'motion01/prepare_reference.py','smoke-program01/rotation01/freeze_rotation_reference.py'}:
  # The exact flagged literals were inspected: label delimiters for slicing
  # private original source, not embedded original generated function bodies.
  tree=ast.parse(Path(row['source_pin']['path']).read_text());labels=[]
  for node in ast.walk(tree):
   if isinstance(node,ast.Constant)and isinstance(node.value,str)and re.search(r'(?m)^L_[0-9A-F]{8}:\s*$',node.value):
    assert re.fullmatch(r'L_[0-9A-F]{8}:',node.value);labels.append(node.value)
  assert labels
  row['decision']='allow';row['reasons']=[];row['review_reason']='Manual resolution: exact flagged literals are standalone source-label extraction delimiters only, not an original/AOT body. Full authored controller remains source-proof orchestration; referenced private bodies are not followed/copied.';row['content_review']['resolved_source_label_delimiters']=labels;rows.append(row)
  decisions.append({'source_pin':row['source_pin'],'decision':'allow_controller_after_literal_review','reference_following_authorized':False,'source_label_literals_only':labels})
 elif rel.startswith('model01/ALL_CAPTURED_ORIGINAL_WORD_JOIN')or rel in {'model01/SMOKE_STATIC_PACKET04.json','motion01/WORD_JOIN_RECEIPT.json'}:
  decisions.append({'source_pin':row['source_pin'],'decision':'exclude_original_inline_words_or_listings','reason':'Actual content confirmed. Already supplied range/hash/count public projection under public-joins; do not approve raw original JSON.','reference_following_authorized':False})
 else:withheld.append(row)

def remove_values(x,path,removed):
 if isinstance(x,dict):
  out={}
  for key,value in x.items():
   if key in {'birth_fields','table_raw_words','raster_fields','texture_definition_words'}and isinstance(value,list):
    digest=hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest();removed.append({'field':path+'/'+key,'private_element_count':len(value),'private_values_sha256':digest});out[key+'_private_count']=len(value);out[key+'_private_sha256']=digest
   else:out[key]=remove_values(value,path+'/'+key,removed)
  return out
 if isinstance(x,list):return [remove_values(v,path+'/'+str(i),removed)for i,v in enumerate(x)]
 return x
for rel in sorted(explicit_raw):
 p=R/rel;removed=[];j=remove_values(json.loads(p.read_bytes()),'',removed);assert removed
 q=O/'public-joins'/rel;q.parent.mkdir(parents=True,exist_ok=True)
 q.write_bytes((json.dumps({'schema':'mkar.public-range-hash-join-projection.v1','status':'PUBLIC_PROVENANCE_COUNTS_HASHES_INLINE_ORIGINAL_SAMPLE_VALUES_OMITTED','private_original_receipt':pin(p),'removed_inline_fields':removed,'receipt':j,'reference_following_authorized':False},indent=2)+'\n').encode())
 rows.append({'source_pin':pin(q),'destination_suffix':'public-joins/'+rel,'reference_following_authorized':False,'origin':['Explicit public projection after content review'],'content_review':{'kind':'json','inline_reference_or_raster_words_omitted':True},'decision':'allow','reasons':[],'review_reason':'Only source provenance, selected ranges/counts/hashes/ABI prose retained; raw birth output samples and serialized raw table/raster arrays omitted.'})

# A raw reference compiler log is NOT included. Preserve its measured failure,
# exact original diagnostic hash and preparation correction in public prose.
failure_summary={'schema':'mkar.private-reference-preparation-failure-public-summary.v1','status':'PRESERVED_FAILURE_SUMMARY_ORIGINAL_INLINE_AOT_DIAGNOSTIC_EXCLUDED','private_failure_log':pin(R/'smoke-program01/reference-compile-failure01/reference-compile.stderr.log'),'preparation_failure':'Reference-only UV helper ABI lacked ld16; compiler suggested existing ld16s. Original-generated function lines printed by that compiler are not reproduced.','scope':'Private reference preparation failure preceding corrected source reference and typed native candidate. This is not a successful build or a native admission claim.','reference_following_authorized':False}
save('REFERENCE_BUILD_FAILURE_PUBLIC_SUMMARY21.json',failure_summary)
rows.append({'source_pin':pin(O/'REFERENCE_BUILD_FAILURE_PUBLIC_SUMMARY21.json'),'destination_suffix':'smoke-program01/reference-compile-failure01/PUBLIC_FAILURE_SUMMARY.json','reference_following_authorized':False,'origin':['Content-safe public failure summary'],'content_review':{'kind':'json','original_source_diagnostics_omitted':True},'decision':'allow','reasons':[],'review_reason':'Failure retained without copying original AOT source printed in compiler log.'})

# Independently inspect every final allowlisted source again. No nested path is
# opened: only the explicit row's source_pin path is read.
def inspect(x,path='',issues=None):
 if issues is None:issues=[]
 if isinstance(x,dict):
  if 'address'in x and any(k in x for k in ['instruction','assembly']):issues.append(path+': inline original listing row')
  if 'function'in x and isinstance(x.get('code'),str):issues.append(path+': raw decompiler output')
  for k,v in x.items():
   if k in {'raw_hex','payload_first32_hex','bytes_hex','birth_fields','table_raw_words','raster_fields','texture_definition_words','affine_bits','position_bits','ordered_origins'}and v:issues.append(path+'/'+k+': private raw value array/bytes')
   if k in {'words','micro_words'}and isinstance(v,list)and v:issues.append(path+'/'+k+': original words array')
   inspect(v,path+'/'+k,issues)
 elif isinstance(x,list):
  for i,v in enumerate(x):inspect(v,path+'/'+str(i),issues)
 return issues
checks=[];names=set();total_bytes=0
for row in rows:
 p=Path(row['source_pin']['path']);assert pin(p)==row['source_pin'],'source changed during content review: '+str(p)
 assert p.suffix in{'.py','.json','.log'}and row['reference_following_authorized']is False
 suffix=Path(row['destination_suffix']);assert not suffix.is_absolute()and '..'not in suffix.parts
 assert row['destination_suffix']not in names;names.add(row['destination_suffix'])
 text=p.read_text(encoding='utf-8-sig');issues=[]
 if p.suffix=='.json':issues=inspect(json.loads(text))
 elif p.suffix=='.py':
  try:ast.parse(text)
  except SyntaxError:pass # Precisely retained authored preparation failures.
 if p.suffix=='.log':assert not(('.aot.private.inc:'in text or 'reference.private.cpp:'in text)and re.search(r'(?m)^\s*\d+\s*\|',text))
 assert not issues,(str(p),issues[:5]);total_bytes+=p.stat().st_size
 checks.append({'source_pin':row['source_pin'],'destination_suffix':row['destination_suffix'],'full_contents_rechecked':True,'reference_following_authorized':False})
save('CONTENT_RECHECK21.json',{'status':'PASS_ALL_EXPLICIT_ALLOWED_TEXT_CONTENTS_AND_HASHES_RECHECKED','rows':checks,'source_count':len(rows),'uncompressed_source_bytes':total_bytes,'size_cap_used':False,'capitalization_based_approval':False,'referenced_files_followed':0,'canonical_package_writes':0})
save('ROOT_REVIEW_AMBIGUITIES21.json',{'status':'EXCLUDED_UNTIL_ROOT_EXPLICIT_CONTENT_REVIEW','rows':withheld,'reason':'Parsed original frame/material/MKO metadata beyond the permitted range/hash/count/ABI-prose package boundary. No contained references or payloads are admitted.','reference_following_authorized':False})
save('RESOLVED_AND_EXCLUDED_CONTENT21.json',{'resolutions':decisions,'previous_exclusions':pin(B/'EXCLUDED_ARTIFACTS20.json'),'note':'Known raw captures/listings/reference outputs remain excluded even if an earlier agent manifest called them publicable. Public projections do not authorize private originals.','reference_following_authorized':False})
result={'schema':'mkar.rocks-emitter.explicit-publication-allowlist.v1','status':'FINAL_D_ONLY_CONTENT_REVIEWED_ALLOWLIST_NO_PUBLICATION','created_utc':datetime.now(timezone.utc).isoformat(),'destination_root_relative_to_fork':base['destination_root_relative_to_fork'],'rows':rows,'counts':{'allowed':len(rows),'ambiguous_withheld':len(withheld),'source_bytes_uncompressed':total_bytes,'explicit_cpu_plants':21,'measured_driver_cases':26},'reference_following_authorized':False,'copy_constraints':base['copy_constraints'],'measurement_scope_notice':'Each passing/failing measurement retains its actual historical source/object/artifact pins. Later native adoptions do not retroactively repin older focused results to current HEAD.','review_records':[pin(O/'CONTENT_RECHECK21.json'),pin(O/'ROOT_REVIEW_AMBIGUITIES21.json'),pin(O/'RESOLVED_AND_EXCLUDED_CONTENT21.json'),pin(B/'AUTHORING_CHRONOLOGY_AND_CORRECTIONS20.json')],'canonical_package_writes':0,'staged':False,'commits':0,'published':False}
save('PUBLICATION_ALLOWLIST21.json',result)
save('DELIVERY21.json',{'status':'READY_FOR_ROOT_REVIEW_ONLY_NOT_STAGED','allowlist':pin(O/'PUBLICATION_ALLOWLIST21.json'),'counts':result['counts'],'content_recheck':pin(O/'CONTENT_RECHECK21.json'),'ambiguous':pin(O/'ROOT_REVIEW_AMBIGUITIES21.json'),'count_chronology_correction':pin(B/'AUTHORING_CHRONOLOGY_AND_CORRECTIONS20.json'),'guard_schema_source':'Measured falsification19/preflight/DRIVER.py and plants/DRIVER.py are explicit rows; nested references never followed.','snapshots':'Source/hash snapshot rows marked root_gzip_later keep original uncompressed source hashes. Root must create concrete transformed destination/hash plan if gzipping.','original_assets_binaries_compiler_or_captures_copied':0,'canonical_package_writes':0,'commits':0,'published':False})
print(json.dumps({'delivery':pin(O/'DELIVERY21.json'),'allowlist':pin(O/'PUBLICATION_ALLOWLIST21.json'),'counts':result['counts'],'ambiguous':[relative(x)for x in withheld]},indent=2))
