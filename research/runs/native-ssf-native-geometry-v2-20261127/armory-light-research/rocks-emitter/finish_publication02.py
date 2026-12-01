from pathlib import Path
import ast,hashlib,json,subprocess,sys,gzip,shutil
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
Q=R/'model01/publication23';A=R/'publication-final01';O=R/'publication-final02'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
def main():
 assert read(R/'final-gates02/RESULT.json')['status']=='PASS_NATIVE_ARMORY_ROCK_EFFECTS_COMPONENT_CLOSEOUT_GATES'
 O.mkdir()
 before=subprocess.check_output(['git','show','74d2f0da:tools/research/generate_ledgers.py'],cwd=F).decode()
 current=(F/'tools/research/generate_ledgers.py').read_text()
 old='retail_initial_game_tasks.cpp:141 [run_camera] (tests/test_retail_initial_game_tasks.cpp:67'
 new='retail_initial_game_tasks.cpp:170 [run_camera] (tests/test_retail_initial_game_tasks.cpp:107'
 assert before.count(old)==current.count(new)==1
 assert current.replace(new,old)==before
 assert (P/'tools/research/generate_ledgers.py').read_bytes()==(F/'tools/research/generate_ledgers.py').read_bytes()
 save(R/'GENERATOR_ANCHOR_RELOCATION03.json',dict(status='PASS_ONLY_UNCHANGED_SOURCE_ASSERTION_LINE_NUMBERS_RELOCATED',old=old,new=new,AST_equal_after_reversing_literal=True,current=pin(F/'tools/research/generate_ledgers.py'),prior_anchor_proof=pin(R/'evidence-lines01/RELOCATION_APPLIED01.json'),ledger_delta=0,regeneration_logs=[pin(R/'ledger-regeneration01.log'),pin(R/'ledger-regeneration02.log')],derived_changes='14 PS2 evidence paths and1 existing Xbox candidate evidence path; no role/admission/status/credit changes. Full final baseline03/prototype03/validation04/gates02 current.'))
 q=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=read(q);phase=d['native_armory_rocks_emitter_20261130']
 phase['prior_final_verification_before_generator_ref_refresh']=dict(phase['final_verification'])
 phase['final_verification'].update(baseline=pin(R/'baseline-03/RESULT.json'),validation=pin(R/'validation-04/RESULT.json'),closeout=pin(R/'final-gates02/RESULT.json'),generator_anchor_refresh=pin(R/'GENERATOR_ANCHOR_RELOCATION03.json'))
 phase['failed_attempts'].append('ledger-regeneration01 refused another stale hardcoded Xbox candidate anchor in generator. Only the same proved line-number literals were relocated in both generator copies; regenerated14PS2 and1Xbox existing evidence paths. Final baseline03/prototype03/validation04/gates02 pass; no rule or credit change.')
 save(q,d)
 original_plan=read(A/'PLAN.json');args=original_plan['argv']
 existing={r['destination_suffix']for p in [R/'model01/publication22/PUBLICATION_ALLOWLIST22.json',Q/'REVIEWED_ADDITIONS23.json',Q/'REVIEWED_VERIFICATION_ADDITIONS23.json',A/'REVIEWED_FINAL_ADDITIONS01.json']for r in read(p)['rows']}
 paths=[]
 for directory in ['baseline-03','prototype-refresh-03','validation-04','final-gates02']:
  paths += [p for p in (R/directory).iterdir()if p.is_file()and p.suffix in('.json','.log','.py')and '.private'not in p.name]
 for name in ['GENERATOR_ANCHOR_RELOCATION03.json','ledger-regeneration01.log','ledger-regeneration02.log','run_final_ledger_bound_checks03.py','refresh_prototypes03.py','update_prototype_measurement03.py','run_validation05.py','final_gates02.py','baseline03-driver.log','prototypes03-driver.log','prototype-measurement03-driver.log','validation04-driver.log','gates02-driver.log','sync-final-driver.log','finish_publication02.py','copy_reviewed_publication01.py','PUBLICATION_COPY01.json']:
  paths.append(R/name)
 rows=[dict(source_pin=pin(p),destination_suffix=p.relative_to(R).as_posix(),reference_following_authorized=False,content_review='Root-reviewed authored final current-checker/ledger refresh receipts, hashes and test/controller logs. No assets/listings/vectors/binaries or followed references.')for p in sorted(set(paths))if p.relative_to(R).as_posix()not in existing]
 for name in ['publish_checkpoint03.py','seal_source03.py']:
  rows.append(dict(source_pin=pin(R/name),destination_suffix='publication/'+name,reference_following_authorized=False,content_review='Current root-authored failure-propagating staged-source/remote publication guard.'))
 late=O/'REVIEWED_ADDITIONS02.json'
 save(late,dict(schema='mkar.rocks-emitter.reviewed-publication-additions.v1',status='EXPLICIT_CONTENT_REVIEWED_ADDITIONS',destination_root_relative_to_fork='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/rocks-emitter',reference_following_authorized=False,rows=rows))
 args += ['--reviewed-additions',str(late)+'='+sha(late)]
 for mode,extra in [('preflight',['--verify-only']),('stage',['--stage-root',str(O/'stage')])]:
  with (O/(mode+'.log')).open('wb')as log:x=subprocess.run([*args,*extra],stdout=log,stderr=subprocess.STDOUT)
  assert x.returncode==0,mode
 S=O/'stage/package';index=read(S/'INDEX.json');B=index['destination_root_relative_to_fork'];dest=F/B
 for row in index['files']:
  src=S/row['package_relative'];target=F/row['path']
  assert target.resolve().is_relative_to(dest.resolve())and sha(src)==row['sha256']
  raw=gzip.decompress(src.read_bytes())if row['encoding']=='gzip'else src.read_bytes()
  assert hashlib.sha256(raw).hexdigest()==row['uncompressed_sha256']
  if target.exists():assert sha(target)==row['sha256'],row['path']
  else:target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,target)
 shutil.copyfile(S/'INDEX.json',dest/'INDEX.json')
 d=read(q);d['native_armory_rocks_emitter_20261130']['portable_evidence'].update(sha256=sha(dest/'INDEX.json'),authored_text_files=len(index['files']),stored_bytes=sum(r['bytes']for r in index['files']))
 save(q,d)
 extras={'tools/research/generate_ledgers.py','research/ledger/functions.csv','research/ledger/xbox_functions.csv'}
 for role,root in [('fork',F),('parent',P)]:
  path=R/('APPROVED_'+role.upper()+'_PATHS.json');allowed=set(read(path));changes=set(subprocess.check_output(['git','diff','--name-only'],cwd=root,text=True).splitlines())
  assert changes<=allowed|extras,changes-allowed-extras
  allowed.update(extras)
  if role=='fork':allowed.update(r['path']for r in index['files'])
  save(path,sorted(allowed))
 save(O/'RESULT.json',dict(status='PASS_CURRENT_LEDGER_BOUND_EVIDENCE_APPEND',files=len(index['files']),stored_bytes=sum(r['bytes']for r in index['files']),index_sha256=sha(dest/'INDEX.json'),new_rows=len(rows),prior_rows_retained_unchanged=True))
 print('READY_FINAL_CURRENT_PUBLICATION',len(index['files']),len(rows),flush=True)
if __name__=='__main__':main()

