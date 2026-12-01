"""Relocate only unchanged order-preserved published anchors; no credit change.

Default is D-only plan. --apply is root-authorized reference maintenance only.
"""
from pathlib import Path
import ast,difflib,hashlib,json,re,subprocess,sys
E=Path(r'D:\Codex\work\mkar-native-game-plugins-20261201');O=E/'evidence-lines02';O.mkdir(exist_ok=True)
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
BASE='d6416852e108d78f0257a15604771e79b74f5ddf'
NAME='research/ledger/ported_function_evidence.json';CHECKER='research/runs/test_full_existence_validation.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
def git(*a):return subprocess.check_output(['git','-c','core.autocrlf=false',*a],cwd=F)
assert git('rev-parse','HEAD').decode().strip()==BASE
assert git('branch','--show-current').decode().strip()=='main'
assert subprocess.check_output(['git','branch','--show-current'],cwd=P).decode().strip()=='main'
changed=set(git('diff','--name-only').decode().splitlines())
maps={};rows=[];refusals=[];joins=[]
pattern=re.compile(r'([\w/.-]+\.(?:cpp|hpp)):(\d+)')
oldbytes=(P/NAME).read_bytes();assert oldbytes==(F/NAME).read_bytes()
published_ledger=json.loads(git('show',BASE+':'+NAME));ledger=json.loads(oldbytes)
before={str(root/n):pin(root/n)for root in(P,F)for n in(NAME,CHECKER)}
for root,tag in [(P,'parent'),(F,'fork')]:
 for n,label in [(NAME,'ledger'),(CHECKER,'validator')]:
  dest=O/(tag+'-'+label+'-before.json'if label=='ledger'else tag+'-'+label+'-before.py')
  if dest.exists():assert dest.read_bytes()==(root/n).read_bytes(),'Refuse overwriting prior before snapshot'
  else:dest.write_bytes((root/n).read_bytes())
def mapping(file):
 if file not in maps:
  old_raw=git('show',BASE+':'+file);new_raw=(F/file).read_bytes()
  old=old_raw.decode('utf-8').splitlines();new=new_raw.decode('utf-8').splitlines()
  matches=difflib.SequenceMatcher(a=[s.strip()for s in old],b=[s.strip()for s in new],autojunk=False).get_matching_blocks()
  lookup={a+i:(b+i,a,b,n)for a,b,n in matches for i in range(n)}
  maps[file]=(old,new,lookup,dict(path=file,published_commit=BASE,published_sha256=sha(old_raw),current_sha256=sha(new_raw)))
 return maps[file]
def relocate(value,address,group):
 def one(match):
  file,line=match.group(1),int(match.group(2))
  if file not in changed:return match[0]
  old,new,lookup,sourcepin=mapping(file);index=line-1
  approved={
   ('001a3190','runtime/src/native/retail_renderer_core.cpp',85):(' if(busy_){fail(f,RetailRendererCoreError::reentrant,"1A3190 callback registration");return {};}',' if(busy_||diagnostic_factory_active_){fail(f,RetailRendererCoreError::reentrant,"1A3190 callback registration");return {};}'),
   ('001a3480','runtime/src/native/retail_renderer_core.cpp',215):(' if(busy_||!constructed_.empty())return fail(f,RetailRendererCoreError::reentrant,"1A3480 native construction active");',' if(busy_||diagnostic_factory_active_||!constructed_.empty())return fail(f,RetailRendererCoreError::reentrant,"1A3480 native construction active");')}
  key=(address,file,line)
  if key in approved:
   before,after=approved[key];assert old[index]==before and new.count(after)==1
   new_index=new.index(after);join=dict(group=group,address=address,path=file,old_line=line,new_line=new_index+1,old_line_text=before,new_line_text=after,review='Explicit guard strengthening only: diagnostic service lease blocks reentrant mutation before allocation. Method identity and tested legacy assertions retained; no new source ownership/equivalence credit. Separate profile357checks and reserve/nested plants exercise the new safety boundary.')
   joins.append(join);rows.append(join);return file+':'+str(new_index+1)
  if not 0<=index<len(old)or index not in lookup:
   refusals.append(dict(group=group,address=address,path=file,old_line=line,reason='CHANGED_OR_DELETED_PUBLISHED_ANCHOR',old_line_text=old[index]if 0<=index<len(old)else None));return match[0]
  new_index,a,b,n=lookup[index]
  assert old[index].strip()==new[new_index].strip()
  join=dict(group=group,address=address,path=file,old_line=line,new_line=new_index+1,
   normalized_line=old[index].strip(),normalized_sha256=sha(old[index].strip().encode()),
   matching_block=dict(old_begin=a+1,new_begin=b+1,lines=n))
  joins.append(join)
  if new_index!=index:rows.append(join)
  return file+':'+str(new_index+1)
 result=pattern.sub(one,value)
 assert pattern.sub(lambda m:m[1]+':LINE',result)==pattern.sub(lambda m:m[1]+':LINE',value)
 return result
updated=dict(ledger)
for address,value in ledger.items():
 if re.fullmatch('[0-9a-f]{8}',address):
  assert value==published_ledger[address],('Working evidence no longer based on requested published source',address)
  updated[address]=relocate(value,address,'PS2_ledger')
def xbox_node(raw):
 tree=ast.parse(raw.decode())
 fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='test_production_existence')
 node=next(n for n in ast.walk(fn)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='xbox_ev'for t in n.targets))
 return node.value,ast.literal_eval(node.value)
published_node,published_xbox=xbox_node(git('show',BASE+':'+CHECKER))
checker_updates={}
for root,group in [(P,'parent_validator'),(F,'fork_validator')]:
 raw=(root/CHECKER).read_bytes();node,current=xbox_node(raw);assert current==published_xbox
 text=raw.decode();modifications=[]
 for key,valnode in zip(node.keys,node.values):
  address=ast.literal_eval(key);oldvalue=ast.literal_eval(valnode)[0]
  newvalue=relocate(oldvalue,address,group)
  if newvalue!=oldvalue:
   constant=valnode.elts[0];oldliteral=ast.get_source_segment(text,constant)
   assert ast.literal_eval(oldliteral)==oldvalue
   newliteral=json.dumps(newvalue)
   assert text.count(oldliteral)==1
   modifications.append((oldliteral,newliteral,address))
 for oldliteral,newliteral,address in modifications:text=text.replace(oldliteral,newliteral,1)
 newraw=text.encode();newnode,newdict=xbox_node(newraw)
 assert set(current)==set(newdict)
 for k in current:
  assert current[k][1:]==newdict[k][1:]
  assert pattern.sub(lambda m:m[1]+':LINE',current[k][0])==pattern.sub(lambda m:m[1]+':LINE',newdict[k][0])
 checker_updates[root]=newraw
# Minimal JSON string token replacement preserves original newline/format and
# every non-reference byte. Metadata/components/placeholders are unchanged.
newledger=oldbytes
for address,value in updated.items():
 if value==ledger[address]:continue
 oldtoken=json.dumps(ledger[address]).encode();newtoken=json.dumps(value).encode()
 regex=re.compile(rb'(^  "'+address.encode()+rb'"\s*:\s*)'+re.escape(oldtoken),re.M)
 newledger,count=regex.subn(lambda m:m[1]+newtoken,newledger);assert count==1,address
assert json.loads(newledger)==updated
for key in ['_meta','components','placeholders']:assert updated[key]==ledger[key]
plan=dict(schema='mkar.preserved-evidence-line-relocation.v1',status='REFUSED_CHANGED_ANCHORS'if refusals else'PUBLISHED_LINE_JOINS_WITH_TWO_EXPLICIT_GUARD_REVIEWS',
 published_fork=BASE,controller=pin(Path(__file__)),before=before,source_files=[x[3]for x in maps.values()],
 all_changed_file_anchor_joins=joins,relocations=rows,refusals=refusals,changed_ledger_entries=sum(updated[k]!=ledger[k]for k in ledger),
 reference_only=True,assertion_or_logic_changes=0,ledger_delta=0,current_ledger=dict(verified_owners=20,transformed=2,native=236),
 newline_policy='Minimal existing JSON string-reference token replacements; source/test assertion text/method and validator logic unchanged.',
 limits='Relocation preserves legacy references only; it adds no semantic/equivalence/admission evidence.',applied=False)
(O/'RELOCATION_PLAN01.json').write_text(json.dumps(plan,indent=2)+'\n')
if refusals:
 print(json.dumps(refusals,indent=2));raise SystemExit('Refused changed/deleted anchor(s); no canonical writes')
if '--apply'in sys.argv:
 assert not(O/'RELOCATION_APPLIED01.json').exists(),'Refuse second application'
 assert before=={str(root/n):pin(root/n)for root in(P,F)for n in(NAME,CHECKER)}
 for root in(P,F):
  (root/NAME).write_bytes(newledger);(root/CHECKER).write_bytes(checker_updates[root])
 assert (P/NAME).read_bytes()==(F/NAME).read_bytes()
 assert [x[3]['current_sha256']for x in maps.values()]==[sha((F/x[3]['path']).read_bytes())for x in maps.values()]
 plan.update(applied=True,status='PUBLISHED_ANCHORS_RELOCATED_TWO_REVIEWED_GUARDS_ZERO_CREDIT',after={str(root/n):pin(root/n)for root in(P,F)for n in(NAME,CHECKER)})
 (O/'RELOCATION_APPLIED01.json').write_text(json.dumps(plan,indent=2)+'\n')
 print(json.dumps(dict(status=plan['status'],relocations=len(rows),ledger_entries=plan['changed_ledger_entries'],receipt=pin(O/'RELOCATION_APPLIED01.json')),indent=2))
else:print(json.dumps(dict(status=plan['status'],relocations=len(rows),ledger_entries=plan['changed_ledger_entries'],plan=pin(O/'RELOCATION_PLAN01.json')),indent=2))

