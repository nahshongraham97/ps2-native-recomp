"""Seal only actual4-target/source-identical focus; no build/replay side effects."""
from pathlib import Path
import argparse,hashlib,json
A=argparse.ArgumentParser();A.add_argument('--receipt',type=Path,required=True);A.add_argument('--output',type=Path,required=True);A.add_argument('--reviewed-decoder-delta',type=Path);a=A.parse_args()
O=Path(__file__).parent;plan_path=O/'SOURCE_PLANT_PLAN18_PREPARED.json';plan=json.loads(plan_path.read_text());F=Path(plan['source_root'])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p))
def checked(row):
 p=Path(row['path']);assert p.is_file()and sha(p)==row['sha256'],('Pinned input mismatch',p);return p
assert a.output.drive.upper()=='D:'and not a.output.exists()and not a.output.resolve().is_relative_to(F.resolve())
d=json.loads(a.receipt.read_text());assert d['schema']=='mkar.animation-services.buildless-focus.v2'and d['status']=='PASS'and d['source_changes']==[]
assert d['build_performed'] is False and d['build']['status']=='NOT_RUN_BUILDLESS_REPLAY'and d['build']['exit_code']is None
assert d['artifact_changes']==[]and d['sdk_dependency_changes']==[]
assert d['build_targets']==d['targets_executed']==d['targets_passed']==4
parent=json.loads(checked(d['parent_full_suite']).read_text());assert parent['schema']=='mkar.stageb.full-suite.v1'and parent['status']=='PASS'and parent['source_changed']==[]and parent['input_changed']==[]
expected={'test_native_retail_world_object_services','test_native_retail_animation_types','test_native_retail_hanim','test_native_retail_skin_plugins'}
assert {r['target']for r in d['results']}==expected and all(r['exit_code']==0 and r['status']=='PASS'for r in d['results'])
assert checked(d['authored_plan']).resolve()==plan_path.resolve()
sources=json.loads(checked(d['source_manifest']).read_text());artifacts=json.loads(checked(d['artifact_manifest']).read_text());deps=json.loads(checked(d['dependency_manifest']).read_text())
delta=None
if a.reviewed_decoder_delta:
 delta=json.loads(a.reviewed_decoder_delta.read_text());rel=plan['pending_decoder']['path'];assert delta['path']==rel and delta['reviewed_by']=='root'and delta['change_scope']=='ONE_AUTHORED_LINE_RAW_NONNUMERIC_MATRIX_LANES'
 before=checked(plan['pending_decoder']['before']);old=before.read_text();new=(F/rel).read_text();old_line=delta['old_line'];new_line=delta['new_line']
 assert '\n'not in old_line and '\n'not in new_line and '\r'not in old_line and '\r'not in new_line
 assert old.count(old_line)==1 and old.replace(old_line,new_line,1)==new,'Only exact reviewed one-line decoder change allowed'
 assert delta['before_sha256']==sha(before)and delta['after_sha256']==sha(F/rel)
 assert sources.get(rel)==delta['after_sha256']
 plan['frozen_source_pins'][rel]=delta['after_sha256'];plan['reviewed_decoder_delta']=pin(a.reviewed_decoder_delta)
for rel,digest in plan['frozen_source_pins'].items():
 assert sources.get(rel)==digest and sha(F/rel)==digest,('Source epoch differs; review a new plan, never silently repin',rel)
for r in d['results']:
 exe=checked(r['binary']);assert artifacts.get(exe.name,{}).get('sha256')==r['binary']['sha256']
 assert str(exe.resolve())in deps and deps[str(exe.resolve())]['sha256']==r['binary']['sha256']
 checked(r['stdout']);checked(r['stderr'])
closure=Path(d['dependency_manifest']['path']).parent;families=json.loads((closure/'FAMILIES.json').read_text())
assert set(families)=={'registry','hanim','skin','world_objects'},'Actual four-family Ninja/SDK closure required'
for v in families.values():checked(v['fixture_object']);checked(v['binary'])
fixture=(F/'tests/test_retail_skin_plugins.cpp').read_text();begin=fixture.index('void check(bool okay');check=fixture[begin:fixture.index('\n}\n}',begin)+2]
assert 'std::exit(EXIT_FAILURE);'in check and 'throw'not in check
assert len(plan['plants'])==17 and len(plan['positive_controls'])==2
for row in plan['plants']:
 assert all((F/row['source']).read_text().count(e['old'])==1 for e in row['edits'])
 assert (F/plan['families'][row['family']]['fixture']).read_text().count('"'+row['expected_assertion']+'"')==1
plan['build_receipt']=pin(a.receipt);plan['artifact_manifest']=d['artifact_manifest'];plan['status']='SEALED_ACTUAL_FOUR_TARGET_BUILDLESS_FOCUS_SEVENTEEN_PLANTS_NOT_RUN'
plan['seal_limits']=['ActualCPU component positive execution only; no rendererGPU guard execution claim.','Exactly2private positives and17normal-exit named failures still required; compile/crash/timeout never count.','No threshold decrease or historical Skin decoder census repin implied.']
with a.output.open('x',encoding='utf-8')as h:json.dump(plan,h,indent=2);h.write('\n')
print(json.dumps(pin(a.output)))
