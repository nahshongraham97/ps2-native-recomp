"""D-only explicit publication inventory; never copies a package or follows receipt references."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json,re
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
O=R/'model01/publication20';O.mkdir(exist_ok=False)
DEST='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/rocks-emitter'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(p):raw=p.read_bytes();return {'path':str(p),'bytes':len(raw),'sha256':sha(raw)}
def save(n,j):(O/n).write_bytes((json.dumps(j,indent=2)+'\n').encode())
candidates={};origins={};manifest_expected={};hard_exclusions=[]
def candidate(p,origin,expected=None):
 p=Path(p)
 if not p.is_relative_to(R):hard_exclusions.append({'path':str(p),'reason':'Outside this phase; no automatic reference following.'});return
 if p.suffix not in {'.py','.json','.log'}:hard_exclusions.append({'path':str(p),'reason':'Source extension outside explicit authored .py/.json/.log policy; native source adoption is separate.'});return
 if not p.is_file():hard_exclusions.append({'path':str(p),'reason':'Missing explicit artifact, not substituted.'});return
 candidates[p]=None;origins.setdefault(p,[]).append(origin)
 if expected:manifest_expected.setdefault(p,set()).add(expected.lower())
def directory(rel,origin):
 d=R/rel
 if d.is_dir():
  for p in sorted(d.iterdir()):
   if p.is_file()and p.suffix in {'.py','.json','.log'}:candidate(p,origin)
manifests=['motion01/DELIVERABLES.json','smoke-program01/SMOKE_PROGRAM_DELIVERABLES.json','owner01/DELIVERABLES.json','task-helpers01/DELIVERABLES.json','render-owner01/AUTHORED_EVIDENCE_MANIFEST.json','render-owner01/AUTHORED_EVIDENCE_MANIFEST_02.json']
for n in manifests:
 p=R/n;candidate(p,'Explicit parent-requested agent manifest');j=json.loads(p.read_bytes())
 for row in j.get('publicable_authored_files',j.get('files',[])):
  if isinstance(row,dict)and 'path'in row:candidate(Path(row['path']),'EXPLICIT manifest index '+n,row.get('sha256'))
# Explicit phase-root authored runners and adoption receipts, not arbitrary refs.
directory('.','Phase-root authored runner/adoption/history inventory')
dirs=['connected01','connected02','connected03','connected04','connected04-remainder','connected04-remainder02','archive-diagnostic05','fx-raw01','matching01','matching02','matching03','matching-controls01','motion-matching01','motion-matching02','motion-matching03','root-proposal-review01','root-proposal-review02','effects-connected01','effects-connected02','effects-gpu-pool-fix01','gpu-task-boundary-fix01','helpers-decoder-connected01','background-topology-connected01','billboard-negative-connected01','smoke-owner-connected01','emitter01','emitter01/static-compile01','emitter01/fixture-startup-fix01','emitter01/task-retirement-source01','emitter01/task-retirement-proposal01','emitter01/shared-loader01','emitter01/shared-loader01/failure04','emitter01/vif10301','render-owner01/build-failure01','render-owner01/test-failure02','optimized-reference01','model01/reference05','model01/definition08','model01/definition08/verification01','model01/identity-journal12','model01/verifier15','model01/verifier16','model01/verifier17','model01/world-batch18','model01/falsification19','model01/falsification19/preflight','model01/falsification19/plants']
for rel in dirs:directory(rel,'Explicit bounded receipt/run directory '+rel)
# The executed case inventory is explicit in the requested21-plant plan. Only
# immediate authored receipts/logs are considered, never linked source/objects.
plan=json.loads((R/'model01/verifier17/CPU_OWNER_PLANT_PLAN17.json').read_bytes())
case_names=['positive_'+name for name in plan['families']]+[x['name']for x in plan['plants']]
assert len(case_names)==26
for name in case_names:directory('model01/falsification19/plants/'+name,'Explicit measured26-case receipt/log directory')
for name in plan['families']:directory('model01/falsification19/plants/fixture_'+name,'Explicit immutable fixture build log directory')
model_names=['ADDITIONAL_THREE_WORD_JOIN02.json','ALL_CAPTURED_ORIGINAL_WORD_JOIN03.json','ALL_CAPTURED_ORIGINAL_WORD_JOIN06.json','ALL_CAPTURED_ORIGINAL_WORD_JOIN07.json','ALL_CAPTURED_ORIGINAL_WORD_JOIN09.json','ALL_CAPTURED_ORIGINAL_WORD_JOIN10.json','ORIGINAL_WORD_JOIN01.json','BILLBOARD_BATCH_REVIEW14.json','CONTIGUOUS_JOIN_REJECTED01.json','DECODER_MODEL_STATUS08.json','FIXED_FACTORY_LOOKUP_WORD_JOIN11.json','FX_GROUP_OWNERSHIP10.json','FX_TASK_AND_SMOKE_SETUP06.json','LCG_CALLERS02.json','LCG_DIRECT_WORD_REFERENCES01.json','LCG_WRITER_CLOSURE03.json','LCG_WRITER_FUNCTION_METADATA02.json','MISSING_GHIDRA_FX_WRAPPER_DISASSEMBLY02.json','OPTIMIZED_REFERENCE_PREPARATION_FAILURE01.json','ROCK_CRUSH_SMOKE_BOUNDARY_REVIEW01.json','ROCK_CRUSH_SMOKE_NATIVE_CONTRACT04.json','SERVER_STATUS01.json','SERVER_STATUS_AFTER_REFERENCE06.json','SERVER_STATUS_CAPTURE_CORRECTION07.json','SMOKE_ASSET_INGRESS06.json','SMOKE_FIXED_PROGRAM_TARGETS02.json','SMOKE_PARTICLE_ORDER_CAPACITY_ATTACHMENT10.json','SMOKE_PRODUCER_CHAIN09.json','SMOKE_RU_SCALE_CORRECTION07.json','SMOKE_SCALAR_PATH_LIMIT10.json','SMOKE_STATIC_PACKET04.json','SMOKE_TEXTURE_ATLAS06.json','SOURCE_MODEL_STATUS10.json','SOURCE_MODEL_STATUS14.json']
for name in model_names:candidate(R/'model01'/name,'Explicit coordinator authored receipt/proof inventory')
for p in (R/'model01').glob('*.py'):candidate(p,'Explicit coordinator authored controller inventory')

# New public join projections remove INLINE original listings/data words only.
# This is not reference traversal; original paths/hashes remain inert metadata.
projection_inputs=['model01/ALL_CAPTURED_ORIGINAL_WORD_JOIN03.json','model01/ALL_CAPTURED_ORIGINAL_WORD_JOIN06.json','model01/ALL_CAPTURED_ORIGINAL_WORD_JOIN07.json','model01/ALL_CAPTURED_ORIGINAL_WORD_JOIN09.json','model01/ALL_CAPTURED_ORIGINAL_WORD_JOIN10.json','model01/SMOKE_STATIC_PACKET04.json','motion01/WORD_JOIN_RECEIPT.json']
def project(value,path,removed):
 if isinstance(value,dict):
  out={}
  for k,v in value.items():
   if (k in {'words','micro_words','instructions','raw_hex','payload_first32_hex','raw_bytes'}and isinstance(v,(list,dict,str))):
    raw=json.dumps(v,sort_keys=True,separators=(',',':')).encode();removed.append({'field':path+'/'+k,'items':len(v),'private_value_sha256':sha(raw)});out[k+'_private_count']=len(v);out[k+'_private_value_sha256']=sha(raw)
   else:out[k]=project(v,path+'/'+k,removed)
  return out
 if isinstance(value,list):return [project(v,path+'/'+str(i),removed)for i,v in enumerate(value)]
 return value
projection_rows=[]
for rel in projection_inputs:
 p=R/rel;removed=[];out=project(json.loads(p.read_bytes()),'',removed)
 q=O/'public-joins'/rel;q.parent.mkdir(parents=True,exist_ok=True)
 report={'schema':'mkar.public-range-hash-join-projection.v1','status':'PUBLIC_RANGE_HASH_COUNT_PROJECTION_INLINE_ORIGINAL_WORDS_OMITTED','private_original_receipt':pin(p),'reference_following_authorized':False,'removed_inline_fields':removed,'receipt':out,'limits':['No original instruction/data words or listings are reproduced.','Private original receipt and any referenced assets/captures are not authorized for following or copying.']}
 q.write_bytes((json.dumps(report,indent=2)+'\n').encode());projection_rows.append({'source':pin(q),'destination_suffix':'public-joins/'+rel,'reference_following_authorized':False,'review_reason':'Explicit range/hash/count projection; original inline words/listings replaced by counts and value hashes.'})

# Explicit factual correction, derived from the already sealed focused receipt.
focused=R/'model01/falsification19/FOCUSED_BUILD_RECEIPT.json';fj=json.loads(focused.read_bytes())
sources={str((F/n).resolve()).casefold()for n in fj['source_pins']};artifacts={str(Path(n).resolve()).casefold()for n in fj['artifact_pins']}
assert len(sources)==1619 and len(artifacts)==3289 and len(sources|artifacts)==4907 and len(sources&artifacts)==1
correction={'schema':'mkar.rocks-emitter.publication-corrections.v1','status':'AUTHORING_AND_COUNT_CHRONOLOGY_CORRECTIONS_RETAINED','focused_receipt':pin(focused),'locked_count_correction':{'initial_statement':'4908 distinct locked inputs was reported from adding two manifest lengths.','source_pin_entries':1619,'artifact_pin_entries':3289,'sum_of_entries':4908,'distinct_locked_paths':4907,'overlap_paths':sorted(sources&artifacts),'corrected_statement':'4907 distinct inputs remained unchanged; the canonical guard driver is present in both mappings. Actual final RESULT and independent recheck record4907.'},'copy_vertex_reference_chronology':{'existing_counts_mapping':'Parent reports the sealed topology/count mapping predates candidate authoring.','full_attribute_extension':'The27B original source-identity attribute extension was authored after parent reported an existing UNBUILT candidate. Candidate algorithm and outputs remained unread.','source':pin(R/'optimized-reference01/PORTABLE_EXPECTED_ATTRIBUTES01.json')},'private_original_reference_build_failure':{'log':pin(R/'smoke-program01/reference-compile-failure01/reference-compile.stderr.log'),'reason_full_log_excluded':'Compiler diagnostic embeds original AOT lines from002e95a0.aot.private.inc.','failure_summary':'Reference ABI preparation lacked ld16 helper; failure preceded the corrected reference build. This was a private harness preparation error, not a passed runtime claim.'},'reference_following_authorized':False,'canonical_edits':0,'package_writes':0,'publication':False}
save('AUTHORING_CHRONOLOGY_AND_CORRECTIONS20.json',correction);candidate(O/'AUTHORING_CHRONOLOGY_AND_CORRECTIONS20.json','New explicit factual correction receipt')

raw_name=re.compile(r'^(?:ins|dec|meta|body|xref|refs|locator)_',re.I)
raw_instruction=re.compile(r'(?m)^\s*(?:0x)?[0-9a-fA-F]{8}\s+(?:[0-9a-fA-F]{8,16})\s+(?:addiu|lui|lw|sw|jal|jr|nop|bne|beq|move|mul|vadd|vmul)\b')
diagnostic_source=re.compile(r'(?m)^\s*\d+\s*\|')
private_metadata_exact={'emitter01/BACKGROUND_103_104_MATERIAL_METADATA.json','emitter01/BACKGROUND_SELECTOR10_FRAME_ALIAS.json','render-owner01/AUTHENTIC_ROCK_METADATA.json','model01/SMOKE_ASSET_INGRESS06.json','model01/SMOKE_FIXED_PROGRAM_TARGETS02.json'}
def inspect_json(j):
 findings=[]
 def visit(x,path=''):
  if isinstance(x,dict):
   if 'address'in x and any(k in x for k in ['instruction','assembly']):findings.append((path,'inline original instruction/listing row'))
   if 'function'in x and isinstance(x.get('code'),str):findings.append((path,'raw Ghidra decompiler C output'))
   for k,v in x.items():
    if k in {'raw_hex','payload_first32_hex','bytes_hex'}and isinstance(v,str)and v:findings.append((path+'/'+k,'inline original payload bytes'))
    if k in {'affine_bits','position_bits','ordered_origins'}and isinstance(v,list)and v:findings.append((path+'/'+k,'original asset/private projection metadata array'))
    if k in {'words','micro_words'}and isinstance(v,list)and v:findings.append((path+'/'+k,'inline original words/data vectors need range/hash projection'))
    visit(v,path+'/'+k)
  elif isinstance(x,list):
   for i,v in enumerate(x):visit(v,path+'/'+str(i))
  elif isinstance(x,str):
   if ('.aot.private.inc:'in x or 'reference.private.cpp:'in x)and diagnostic_source.search(x):findings.append((path,'embedded original/private reference compiler source diagnostic'))
   if raw_instruction.search(x):findings.append((path,'embedded raw instruction listing text'))
 visit(j);return findings
allow=[];ambiguous=[];excluded=[];catalog=[]
for p in sorted(candidates):
 rel=p.relative_to(R).as_posix();raw=p.read_bytes();actual=pin(p);reason=[];state='allow';detail={}
 if rel=='prepare_optimized_decoder01.py':state='exclude';reason=['Candidate authoring algorithm remains unread under independent-reference boundary; canonical adoption hash receipt is separately eligible.'];text=''
 else:
  try:text=raw.decode('utf-8-sig')
  except UnicodeDecodeError:state='exclude';reason=['Not authored UTF8 text; no binary capture admission.'];text=''
 if state=='allow'and(raw_name.match(p.name)or '.private.'in p.name):state='exclude';reason=['Explicit raw capture/private-metadata filename; no private capture or original reference contents admitted.']
 if state=='allow'and rel in private_metadata_exact:state='ambiguous';reason=['Original asset metadata contains serialized field/record data beyond public range/hash/count/ABI prose; explicit root review needed.']
 if state=='allow'and p.suffix=='.json':
  try:j=json.loads(text);detail={'kind':'json','top_keys':list(j)if isinstance(j,dict)else['array'],'typed_nodes_read':True};findings=inspect_json(j)
  except json.JSONDecodeError as e:state='ambiguous';reason=['JSON parse failure: '+str(e)];findings=[]
  if findings:state='ambiguous';reason=[f'{path}: {why}'for path,why in findings]
 elif state=='allow'and p.suffix=='.py':
  try:
   tree=ast.parse(text);strings=[v.value for v in ast.walk(tree)if isinstance(v,ast.Constant)and isinstance(v.value,str)];detail={'kind':'authored-python','ast_parse':'PASS','string_literals_inspected':len(strings)}
  except SyntaxError as e:
   # Failed authoring controllers are retained as failure evidence, never run.
   strings=[];detail={'kind':'authored-python-preparation-failure','ast_parse':'PRESERVED_SYNTAX_ERROR','error':str(e)}
  if raw_instruction.search(text)or any(re.search(r'(?m)^L_[0-9A-F]{8}:\s*$',v)for v in strings):state='ambiguous';reason=['Potential embedded original instruction/AOT body, requires explicit root review.']
 elif state=='allow'and p.suffix=='.log':
  detail={'kind':'measured-text-log','lines':len(text.splitlines()),'empty':not text}
  if ('.aot.private.inc:'in text or 'reference.private.cpp:'in text)and diagnostic_source.search(text):state='exclude';reason=['Compiler log embeds original/private AOT reference source lines. Failure status/hash retained by public correction/author receipts instead.']
  elif raw_instruction.search(text):state='exclude';reason=['Raw original instruction listing emitted in log.']
 if state=='allow'and p in manifest_expected and actual['sha256']not in manifest_expected[p]:state='ambiguous';reason=['Current bytes do not join any explicitly indexed manifest hash; preserve as changed authoring evidence for root review.']
 row={'source_pin':actual,'destination_suffix':rel,'reference_following_authorized':False,'origin':origins[p],'content_review':detail,'decision':state,'reasons':reason}
 # Readiness/status bookkeeping is evidence at this exact pin, not a moving status claim.
 if state=='allow':
  row['review_reason']='Actual full UTF8 contents inspected: authored controller, range/hash/count/ABI receipt or measured build/run text; no inline prohibited raw payload/listings detected.'
  if p.name.startswith('SOURCES_')or p.name in {'SOURCE_FILES.json','FOCUSED_BUILD_RECEIPT.json','COMPDB.json'}:row['root_gzip_later']=True;row['source_hash_is_uncompressed']=True
  allow.append(row)
 elif state=='ambiguous':ambiguous.append(row)
 else:excluded.append(row)
 catalog.append(row)
for row in projection_rows:allow.append({'source_pin':row['source'],'destination_suffix':row['destination_suffix'],'reference_following_authorized':False,'origin':['Explicit public join projection from private mixed receipt'],'content_review':{'kind':'json','inline_raw_fields_omitted':True},'decision':'allow','reasons':[],'review_reason':row['review_reason']})
# Pin-only inventories and original inputs are never traversed by this script.
destinations=[x['destination_suffix']for x in allow];assert len(set(destinations))==len(destinations)
for row in allow:assert pin(Path(row['source_pin']['path']))==row['source_pin']
save('CONTENT_REVIEW_CATALOG20.json',{'created_utc':datetime.now(timezone.utc).isoformat(),'candidates_reviewed':len(catalog),'rows':catalog,'reference_following_authorized':False})
save('ROOT_REVIEW_AMBIGUITIES20.json',{'status':'WITHHELD_PENDING_EXPLICIT_ROOT_CONTENT_REVIEW','rows':ambiguous,'reference_following_authorized':False})
save('EXCLUDED_ARTIFACTS20.json',{'rows':excluded,'extension_or_scope_exclusions':hard_exclusions,'unvisited_private_categories':['Original ELF/PAK/SSF/MKO/texture/state files.','Raw numeric/reference vector binaries, original-AOT C++/inc and raw Ghidra captures not explicitly indexed as authored receipts.','All .exe/.obj/.a/.o/.dll/.bin compiler/runtime artifacts and GPU image/capture directories.','All private path/hash references inside admitted receipts; no referenced file is implicitly admitted.'],'reference_following_authorized':False})
save('PUBLICATION_ALLOWLIST20.json',{'schema':'mkar.rocks-emitter.explicit-publication-allowlist.v1','status':'D_ONLY_REVIEWED_TEXT_ALLOWLIST_NO_CANONICAL_PACKAGE_WRITES','created_utc':datetime.now(timezone.utc).isoformat(),'destination_root_relative_to_fork':DEST,'destination_is_within_existing_work_record':True,'source_extension_policy':['.py','.json','.log'],'rows':allow,'counts':{'allowed':len(allow),'ambiguous_withheld':len(ambiguous),'excluded_content_or_scope':len(excluded)+len(hard_exclusions)},'reference_following_authorized':False,'copy_constraints':['Copy ONLY exact source_pin bytes after hash recheck to destination_root/destination_suffix.','Never follow any nested path, receipt reference, manifest reference, image path or artifact pin automatically.','root_gzip_later rows pin uncompressed source bytes. Root must create a revised concrete destination/hash plan if compressing before copy.','All ambiguous rows remain excluded until separately reviewed/authorized; no filename capitalization or file-size threshold authorized contents.','Do not publish original payloads, raw listings, original reference bodies/vectors, binaries, compiler/objects or GPU captures.','This operation wrote only D planning/review/public-join projection files; no staging, commits or publication.'],'supporting_reviews':[pin(O/'ROOT_REVIEW_AMBIGUITIES20.json'),pin(O/'CONTENT_REVIEW_CATALOG20.json'),pin(O/'EXCLUDED_ARTIFACTS20.json')],'canonical_package_writes':0,'staged':False,'commits':0,'published':False})
print(json.dumps({'allowlist':pin(O/'PUBLICATION_ALLOWLIST20.json'),'allowed':len(allow),'ambiguous':len(ambiguous),'excluded':len(excluded)+len(hard_exclusions),'ambiguous_paths':[Path(x['source_pin']['path']).relative_to(R).as_posix()for x in ambiguous]},indent=2))
