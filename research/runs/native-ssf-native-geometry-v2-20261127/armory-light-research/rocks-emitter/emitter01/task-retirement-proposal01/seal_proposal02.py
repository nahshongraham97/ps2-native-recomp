"""Freeze reviewed D-only guard proposal; no canonical edits/compile/run."""
from pathlib import Path
import hashlib,json,difflib
D=Path(__file__).resolve().parent
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
old=json.loads((D/'PROPOSAL01.json').read_text())
names=[str(Path(x['path']).relative_to(D/'proposal')).replace('\\','/')for x in old['files']]
assert [pin(F/n)for n in names]==old['canonical_before']
cpp=(D/'proposal/runtime/src/native/retail_task_registry.cpp').read_text()
body=cpp.split('std::optional<bool> NativeRetailTaskRegistry::task_payload_release_allowed_from_12ee70(',1)[1].split('bool NativeRetailTaskRegistry::clear_current_task',1)[0]
assert 'if(link.flags)'in body and 'nonzero active link flags unbound'in body
assert 'return current_!=task && !task->retain_flag2_;'in body
assert all(x not in body for x in ['current_.reset','selected_.reset','retire_active(','release_task_payload(','task->cookie_='])
emitter=(D/'proposal/runtime/src/native/retail_armory_rocks_emitter.cpp').read_text()
retirement=emitter.split('bool NativeRetailArmoryRocksEmitter::retire_task(',1)[1].split('std::optional<RetailArmoryRocksEmitterObservation>',1)[0]
assert retirement.index('task_payload_release_allowed_from_12ee70')<retirement.index('armory_rocks_data_from_12e930')<retirement.index('retire_link(')
patch=[]
for n in names:
 a=(D/'before'/n).read_text().splitlines(True);b=(D/'proposal'/n).read_text().splitlines(True)
 patch.extend(difflib.unified_diff(a,b,fromfile=n+'.before',tofile=n))
(D/'RETIREMENT_PROPOSAL02.patch').write_text(''.join(patch))
receipt=dict(schema='mkar.emitter-retirement-preflight-proposal.v2',status='FROZEN_D_ONLY_NOT_COMPILED_OR_RUN',
 source_contract=old['source_contract'],prior_preliminary=pin(D/'PROPOSAL01.json'),
 canonical_before=old['canonical_before'],files=[dict(**pin(D/'proposal'/n),canonical_relative=n)for n in names],
 exact_scoped_diff=pin(D/'RETIREMENT_PROPOSAL02.patch'),controller=pin(Path(__file__)),
 query_api='optional<bool> task_payload_release_allowed_from_12ee70(const shared_ptr<NativeRetailTaskObject>&,Failure&) const noexcept',
 query_contract=['Read-only owner-thread/callout/unknown-effect admission, exact actual owned ACTIVE link and live cached-cookie/body validation.',
  'Any nonzero active-link flags refuse by explicit unbound name. No generic flag behavior is relaxed.',
  'Engagedfalse means source current/retentionbit2 prevents release; engagedtrue only those two guards permit release. Missing/foreign/inactive/pending/retired identities fail byname.',
  'No clearcurrent, selected change, cookie store, E8 lookup, unlink, cleanup, allocation or callback.'],
 native_safety_divergence='Emitter refuses BEFORE original-style destructive unlink when current/retention guard blocks payload release. Actual active task remains reachable for later proved12F030 cancellation. Existing generic retire_link semantics unchanged.',
 fixture_changes=['All prior positive assertions preserved; actualA010 data/body retirement occurs AFTER explicit source12F030 cancellation, without pretending host pass return releasescurrent.',
  'Negative direct close proves current guard refusal preserves exact active object/cachedcookie/link counts, actual body/data and opaque World identities/visibility.',
  'Nonzero linkflag1/2/80 named refusal tests restorezero; noncurrent actual5001 demonstrates release allowed, then retentionbit2false guard, then restore.',
  'Before12F030 prove root contains ONLY exact native5001+A010 identities and no retained/pending task. Source cancellation retires both, then fixture drops completed camera-task progress instead of retrying stale link.',
  'Scene resource independence still asserted after real task cleanup. No universal125D60 cancel, fake NOP task, arbitraryclearcurrent or full1861B0 admission.'],
 required_next=['Root review/adoption and connected compile/run. No source correctness pass inferred from this seal.','GPU sibling must perform same known-root explicit preclose before Registration/125D60 resource cleanup.'],
 canonical_edits=0,builds=0,runs=0,oracle_runs=0,model_calls=0)
(D/'PROPOSAL02.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(dict(receipt=pin(D/'PROPOSAL02.json'),files=receipt['files']),indent=2))
