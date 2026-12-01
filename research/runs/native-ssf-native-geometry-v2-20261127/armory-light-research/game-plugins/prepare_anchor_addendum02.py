from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
p=R/'relocate_preserved_evidence01.py';t=p.read_text();t=t.replace("O=E/'evidence-lines01'","O=E/'evidence-lines02'")
old="""  old,new,lookup,sourcepin=mapping(file);index=line-1
  if not 0<=index<len(old)or index not in lookup:"""
new="""  old,new,lookup,sourcepin=mapping(file);index=line-1
  approved={
   ('001a3190','runtime/src/native/retail_renderer_core.cpp',85):(' if(busy_){fail(f,RetailRendererCoreError::reentrant,\"1A3190 callback registration\");return {};}',' if(busy_||diagnostic_factory_active_){fail(f,RetailRendererCoreError::reentrant,\"1A3190 callback registration\");return {};}'),
   ('001a3480','runtime/src/native/retail_renderer_core.cpp',215):(' if(busy_||!constructed_.empty())return fail(f,RetailRendererCoreError::reentrant,\"1A3480 native construction active\");',' if(busy_||diagnostic_factory_active_||!constructed_.empty())return fail(f,RetailRendererCoreError::reentrant,\"1A3480 native construction active\");')}
  key=(address,file,line)
  if key in approved:
   before,after=approved[key];assert old[index]==before and new.count(after)==1
   new_index=new.index(after);join=dict(group=group,address=address,path=file,old_line=line,new_line=new_index+1,old_line_text=before,new_line_text=after,review='Explicit guard strengthening only: diagnostic service lease blocks reentrant mutation before allocation. Method identity and tested legacy assertions retained; no new source ownership/equivalence credit. Separate profile357checks and reserve/nested plants exercise the new safety boundary.')
   joins.append(join);rows.append(join);return file+':'+str(new_index+1)
  if not 0<=index<len(old)or index not in lookup:"""
assert t.count(old)==1;t=t.replace(old,new)
t=t.replace("status='REFUSED_CHANGED_ANCHORS'if refusals else'FULL_STRICT_PUBLISHED_LINE_JOINS_PROVED'","status='REFUSED_CHANGED_ANCHORS'if refusals else'PUBLISHED_LINE_JOINS_WITH_TWO_EXPLICIT_GUARD_REVIEWS'")
t=t.replace("status='UNCHANGED_PUBLISHED_ANCHORS_RELOCATED_ZERO_CREDIT'","status='PUBLISHED_ANCHORS_RELOCATED_TWO_REVIEWED_GUARDS_ZERO_CREDIT'")
dest=R/'relocate_preserved_evidence02.py';assert not dest.exists();dest.write_text(t,newline='\n')
out={'preserved_first_refusal':str(R/'evidence-lines01/RELOCATION_PLAN01.json'),'reviewed_functions':['001a3190','001a3480'],'current_core_sha256':hashlib.sha256((F/'runtime/src/native/retail_renderer_core.cpp').read_bytes()).hexdigest(),'scope':'Explicit new native lease rejection guards, not a blind assertion relocation. Existing component assertions unchanged. All other anchors must be strict unchanged-line joins.'}
(R/'ANCHOR_REVIEW02.json').write_text(json.dumps(out,indent=2)+'\n');print('EXPLICIT_TWO_GUARD_ANCHOR_REVIEW_PREPARED')
