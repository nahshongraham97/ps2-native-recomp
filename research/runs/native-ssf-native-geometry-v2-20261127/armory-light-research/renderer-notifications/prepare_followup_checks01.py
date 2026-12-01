from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;Q=Path(r'D:\Codex\work\mkar-native-reset-resources-20261201');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for name in ('refresh_prototypes02.py','update_prototype_measurement02.py'):
 text=(Q/name).read_text().replace(str(Q),str(R)).replace('baseline-after03','baseline-after01')
 (R/name).write_text(text,encoding='utf-8',newline='\n')
text=(Q/'run_validation02.py').read_text().replace(str(Q),str(R))
old='de604430b8e8d1b5ad478ed238c7f2377edd15445f49c1863b52c92210fff0b4';new=sha(P/'research/runs/test_full_existence_validation.py')
assert text.count(old)==1;text=text.replace(old,new)
(R/'run_validation01.py').write_text(text,encoding='utf-8',newline='\n')
text=(Q/'relocate_preserved_evidence01.py').read_text().replace(str(Q),str(R)).replace('d77e5e741dec01f65fea2132b090d9b652a8a3f4','658e710acf4a75ed760232dfe14671f2e2365f7b')
(R/'relocate_preserved_evidence01.py').write_text(text,encoding='utf-8',newline='\n')
plan=json.loads((Q/'new-aux-falsification01/AUXILIARY_SOURCE_PLANT_PLAN_FINAL05.json').read_bytes())
changes=[]
for name,h in plan['frozen_source_pins'].items():
 current=sha(F/name)
 if current!=h:changes.append(dict(path=name,before=h,after=current));plan['frozen_source_pins'][name]=current
plan['repin_scope']='Only selected live source snapshot changed;20 plant sites/assertions unchanged. Actual compile/link/fixture pinning rerun; source identity does not assert whole-function equivalence.'
(R/'AUXILIARY_SOURCE_PLANT_PLAN01.json').write_text(json.dumps(plan,indent=2)+'\n',newline='\n')
text=(Q/'run_auxiliary_falsification04.py').read_text().replace(str(Q),str(R))
text=text.replace("R/'new-aux-falsification01/AUXILIARY_SOURCE_PLANT_PLAN_FINAL05.json'","R/'AUXILIARY_SOURCE_PLANT_PLAN01.json'")
text=text.replace("R/'aux-reference01/REFERENCE_AUX_ROWS.private.tsv'","Path("+repr(str(Q/'aux-reference01/REFERENCE_AUX_ROWS.private.tsv'))+")")
(R/'run_auxiliary_falsification01.py').write_text(text,encoding='utf-8',newline='\n')
text=(Q/'independent_falsification_recheck03.py').read_text().replace(str(Q),str(R))
(R/'independent_falsification_recheck01.py').write_text(text,encoding='utf-8',newline='\n')
(R/'FOLLOWUP_CHECK_PREPARATION01.json').write_text(json.dumps(dict(status='PREPARED_NOT_RUN',validation_checker_sha256=new,validation_change='Same negative dependency rejection now uses actual127260/required126420 placeholder identity. Assertion/refusal preserved.',auxiliary_snapshot_changes=changes,old_plan=str(Q/'new-aux-falsification01/AUXILIARY_SOURCE_PLANT_PLAN_FINAL05.json'),plant_semantics_changes=0),indent=2)+'\n',newline='\n')
print('PREPARED_NOT_RUN',len(changes),'selected source snapshots changed')
