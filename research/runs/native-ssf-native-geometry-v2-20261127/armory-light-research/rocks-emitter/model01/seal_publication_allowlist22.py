from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,re,ast
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');B=R/'model01/publication21';O=R/'model01/publication22';O.mkdir(exist_ok=False)
def pin(p):raw=p.read_bytes();return {'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def save(n,x):(O/n).write_bytes((json.dumps(x,indent=2)+'\n').encode())
j=json.loads((B/'PUBLICATION_ALLOWLIST21.json').read_bytes());sources=['model01/FX_TASK_AND_SMOKE_SETUP06.json','model01/LCG_DIRECT_WORD_REFERENCES01.json','model01/LCG_WRITER_CLOSURE03.json','render-owner01/PIPELINE_SLOT_STORES.json','render-owner01/BACKGROUND_SELECTOR_NOTATION_CORRECTION.json'];rows=[];excluded=[]
for row in j['rows']:
 if Path(row['source_pin']['path']).relative_to(R).as_posix()in sources:excluded.append(row)
 else:rows.append(row)
def projection(x,path,removed):
 if isinstance(x,dict):
  out={}
  for k,v in x.items():
   if (k=='instructions'and isinstance(v,list))or(k in {'word','instruction','assembly','asm'}and isinstance(v,str)):
    raw=json.dumps(v,sort_keys=True,separators=(',',':')).encode();removed.append({'field':path+'/'+k,'private_value_sha256':hashlib.sha256(raw).hexdigest(),'private_items':len(v) if isinstance(v,list) else 1});out[k+'_private_sha256']=hashlib.sha256(raw).hexdigest()
    if isinstance(v,list):out[k+'_private_count']=len(v)
   else:out[k]=projection(v,path+'/'+k,removed)
  return out
 if isinstance(x,list):return [projection(v,path+'/'+str(i),removed)for i,v in enumerate(x)]
 return x
for rel in sources:
 p=R/rel;removed=[];projected=projection(json.loads(p.read_bytes()),'',removed);assert removed
 q=O/'public-joins'/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes((json.dumps({'schema':'mkar.public-range-hash-join-projection.v1','status':'PUBLIC_RANGE_HASH_COUNT_ABI_PROSE_ORIGINAL_INSTRUCTION_WORDS_OMITTED','private_original_receipt':pin(p),'removed_inline_fields':removed,'receipt':projected,'reference_following_authorized':False,'note':'Private original instruction arrays/words/assembly are not publication-authorized. Source PCs/ranges/counts/hashes and authored semantic correction prose remain.'},indent=2)+'\n').encode())
 rows.append({'source_pin':pin(q),'destination_suffix':'public-joins/'+rel,'reference_following_authorized':False,'origin':['Final original-instruction-word content audit'],'content_review':{'kind':'json','inline_original_words_and_assembly_omitted':True},'decision':'allow','reasons':[],'review_reason':'Explicit source ranges/counts/hashes/ABI prose projection; no embedded original machine-word/assembly arrays.'})
def audit(x,path='',hits=None):
 if hits is None:hits=[]
 if isinstance(x,dict):
  for k,v in x.items():
   if k in{'word','asm','assembly','instruction','raw_hex','payload_first32_hex','bytes_hex','birth_fields','table_raw_words','raster_fields','texture_definition_words','affine_bits','position_bits','ordered_origins'}and v:hits.append(path+'/'+k)
   if k in{'words','micro_words','instructions'}and isinstance(v,list)and v:hits.append(path+'/'+k)
   if k=='code'and 'function'in x and isinstance(v,str):hits.append(path+'/'+k)
   audit(v,path+'/'+k,hits)
 elif isinstance(x,list):
  for i,v in enumerate(x):audit(v,path+'/'+str(i),hits)
 return hits
for rel in ['model01/finalize_publication_allowlist21.py','model01/seal_publication_allowlist22.py','model01/seal_publication_allowlist22.PREP_SYNTAX_FAILURE01.py','model01/PUBLICATION_PREPARATION_FAILURE22.json']:
 p=R/rel
 rows.append({'source_pin':pin(p),'destination_suffix':rel,'reference_following_authorized':False,'origin':['Explicit publication-plan authoring/failure history'],'content_review':{'kind':'authored-publication-controller-or-failure','original_payload_or_listing_embedded':False},'decision':'allow','reasons':[],'review_reason':'D-only explicit content curation controller/history; no original input follows or canonical package writes.'})
count=0;total=0;dest=set()
for row in rows:
 p=Path(row['source_pin']['path']);assert pin(p)==row['source_pin'];assert p.suffix in{'.py','.json','.log'}and row['reference_following_authorized']is False
 assert row['destination_suffix']not in dest;dest.add(row['destination_suffix']);assert not Path(row['destination_suffix']).is_absolute()and '..'not in Path(row['destination_suffix']).parts
 text=p.read_text(encoding='utf-8-sig')
 if p.suffix=='.json':assert not audit(json.loads(text)),str(p)
 if p.suffix=='.log':
  assert not re.search(r'(?m)^\s*(?:0x)?[0-9a-fA-F]{6,8}:\s+[0-9a-fA-F]{8}\s+',text),str(p)
  assert not(('.aot.private.inc:'in text or 'reference.private.cpp:'in text)and re.search(r'(?m)^\s*\d+\s*\|',text)),str(p)
 if p.suffix=='.py':
  # Authored syntax-failure controllers stay as historical evidence, never run.
  try:ast.parse(text)
  except SyntaxError:pass
 count+=1;total+=p.stat().st_size
save('FINAL_CONTENT_AUDIT22.json',{'status':'PASS_EVERY_ALLOWLISTED_TEXT_HASH_AND_INLINE_ORIGINAL_WORD_AUDIT','rows_checked':count,'uncompressed_bytes':total,'nested_references_followed':0,'file_size_cap_used':False,'capitalization_based_approval':False,'last_mixed_receipts_excluded':[x['source_pin']for x in excluded],'public_alternatives':'public-joins source projections in this plan','raw_assets_captures_reference_vectors_binaries_compiler_objects_copied':0,'canonical_package_writes':0})
withheld=json.loads((B/'ROOT_REVIEW_AMBIGUITIES21.json').read_bytes());save('ROOT_REVIEW_AMBIGUITIES22.json',withheld)
j['status']='SEALED_D_ONLY_PUBLICATION_ALLOWLIST_NO_PACKAGE_WRITES';j['created_utc']=datetime.now(timezone.utc).isoformat();j['rows']=rows;j['counts']['allowed']=len(rows);j['counts']['source_bytes_uncompressed']=total
j['supersedes_drafts']=[pin(R/'model01/publication20/PUBLICATION_ALLOWLIST20.json'),pin(B/'PUBLICATION_ALLOWLIST21.json')]
j['review_records']+=[pin(O/'FINAL_CONTENT_AUDIT22.json'),pin(O/'ROOT_REVIEW_AMBIGUITIES22.json')]
j['supersession_notice']='FX_TASK_AND_SMOKE_SETUP06 retains historical incorrect R/U interpretation; SMOKE_RU_SCALE_CORRECTION07 is the explicit correction. Historical receipts are not silently repinned or promoted to whole-game/retail equivalence.'
save('PUBLICATION_ALLOWLIST22.json',j)
save('DELIVERY22.json',{'status':'SEALED_ALLOWLIST_FOR_ROOT_REVIEW_NO_STAGING_OR_PUBLICATION','allowlist':pin(O/'PUBLICATION_ALLOWLIST22.json'),'content_audit':pin(O/'FINAL_CONTENT_AUDIT22.json'),'root_review_ambiguous':pin(O/'ROOT_REVIEW_AMBIGUITIES22.json'),'counts':j['counts'],'authoring_count_chronology_corrections':pin(R/'model01/publication20/AUTHORING_CHRONOLOGY_AND_CORRECTIONS20.json'),'destination':j['destination_root_relative_to_fork'],'reference_following_authorized':False,'canonical_package_writes':0,'staged':False,'commits':0,'published':False})
print(json.dumps({'delivery':pin(O/'DELIVERY22.json'),'allowlist':pin(O/'PUBLICATION_ALLOWLIST22.json'),'counts':j['counts']},indent=2))
