"""Validate/preview inherited arguments only; never snapshot active R/build."""
from pathlib import Path
import ast,collections,ctypes,hashlib,importlib.util,json
R=Path(__file__).resolve().parent;O=R/'model-review/full-baseline-preparation01';O.mkdir(exist_ok=True)
runner=R/'run_full_baseline01.py'
k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert k.SetProcessAffinityMask(k.GetCurrentProcess(),15)
ast.parse(runner.read_text())
spec=importlib.util.spec_from_file_location('prepared_full_baseline',runner);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
rows,previous=m.authority();preview=m.mapped_plan();targets=sorted({Path(x['argv'][0]).name for x in rows})
assert len(targets)==59 and len(preview)==65 and not m.O.exists()
for old,new in zip(rows,preview):
 assert old['name']==new['name'] and old['expected_exit']==new['expected_exit'] and len(old['argv'])==len(new['argv'])
 assert Path(old['argv'][0]).name==Path(new['argv'][0]).name
 for original,mapped in zip(old['argv'][1:],new['argv'][1:]):
  if m.relative_output(original) is None:assert original==mapped
  else:assert Path(mapped).is_relative_to(m.O)
 if m.relative_output(old['cwd']) is None:assert old['cwd']==new['cwd'] and Path(new['cwd']).resolve()==m.F.resolve()
 else:assert Path(new['cwd']).is_relative_to(m.O)
m.dump(O/'MAPPED_ARGUMENTS_PREVIEW01.json',preview)
denominators=dict(schema='mkar.exact-inherited-baseline-denominators.v1',authority_plan=m.pin(m.OLD/'PLAN.json'),authority_result=m.pin(m.OLD/'RESULT.json'),targets=59,variants=65,target_names=targets,expected_exit_counts=dict(collections.Counter(str(x['expected_exit']) for x in rows)),variant_rows=[dict(name=x['name'],executable=Path(x['argv'][0]).name,expected_exit=x['expected_exit']) for x in rows])
m.dump(O/'DENOMINATORS01.json',denominators)
receipt=dict(schema='mkar.game-plugins.full-baseline.preparation.v1',status='READY_NOT_RUN_AWAIT_PASSING_ALL31_AND_FINAL_VERIFIER_FREEZE',controller=m.pin(runner),denominators=m.pin(O/'DENOMINATORS01.json'),argument_preview=m.pin(O/'MAPPED_ARGUMENTS_PREVIEW01.json'),targets=59,variants=65,expected_exit_counts=denominators['expected_exit_counts'],source_freeze_deferred=True,artifact_snapshot_deferred_until_after_all31=True,current_R_build_hashed_or_locked=False,exclusive_output_exists=m.O.exists(),required_start_parameters=dict(all_receipt='Actual root-specified PASS31 result; current all-01 failure cannot pass guard',verifier='Actual final copied F/tools file from root handoff; required, no guessed tool name',verifier_sha256='Use exact root handoff SHA when supplied'),writable_roots=dict(output=str(m.O),temp_cache=str(m.O/'temp'),build=str(m.B)),readonly_cwd='Measured F cwd retained only for original relative/zero-arg source discovery; all measured disposable cwd roots remap to new output',same_original_inputs=True,bounded_tsv_copy_only_on_execution=True,prior_Q_immutable_manifest=str(R/'ORIGINAL_Q_BUILD_BEFORE01.json'),max_jobs=3,affinity_mask=15,first_error_stop=True,builds=0,tests_run=0,live_oracle_runs=0,local_model_requests=0,scope='Preparation only. Exact59/65 rather than inferred target inventory. Current R objects will include original copy+focused4+post-fixall31; no clean-build claim. All source/tool/actual artifact pins captured only at authorized final launch.')
m.dump(O/'PREPARATION01.json',receipt)
print(json.dumps(dict(controller=m.pin(runner),preparation=m.pin(O/'PREPARATION01.json'),targets=59,variants=65,expected_exit_counts=denominators['expected_exit_counts'],exclusive_output_exists=m.O.exists(),R_build_read=False),indent=2))
