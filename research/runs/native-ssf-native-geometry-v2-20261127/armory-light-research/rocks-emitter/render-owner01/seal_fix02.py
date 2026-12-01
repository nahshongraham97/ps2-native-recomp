import hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
failure=D.parent/'connected01/build.stdout.log'
if failure.exists():
 retained=D/'build-failure01/build.stdout.original.log'
 if not retained.exists():retained.write_bytes(failure.read_bytes())
else:retained=None
row=dict(schema='mkar.armory-rock-render.fix02.v1',status='RETAINED_FIRST_CONNECTED_COMPILER_FAILURE_AND_SEPARATE_STATIC_ADMISSION_FIX',
 prior_freeze=pin(D/'CANONICAL_FREEZE_01.json'),current_freeze=pin(D/'CANONICAL_FREEZE_02.json'),
 first_failure_log=pin(retained) if retained else None,pre_fix_source_snapshots=[pin(p) for p in sorted((D/'build-failure01').glob('*.before'))],
 failures=[dict(kind='compiler',detail='World membership lambda dereferenced incomplete NativeRetailWorldRecord before its later same-TU definition; retained actual compiler failure, never counted as passing validation.',fix='Private admits_live_world helper implemented after actual record definition; live/not-retired/not-destroying membership retained.'),
 dict(kind='static_required_loader_admission',detail='Diagnostic render owner incorrectly supplied armory_source_submission; existing loader explicitly rejects that source-only field under diagnostics.',fix='Separate explicit diagnostic_initial_visibility, accepted only diagnostic policies and explicitly refused for retail-lit policy. Source submission guard unchanged; direct named refusal assertion authored.'),
 dict(kind='source_property_domain_correction',detail='Source158050 mode0 emits identity basis/finite translation with properties3, rejected by prior0/20003 batch domain.',fix='properties3 accepted only exact identity basis; source157F40 properties0 remains finite general;20003 still exact whole identity. Positive3 placement and negative3/nonidentity test authored.')],
 property_authority=[pin(D.parent/'motion01/MOTION_NATIVE_DERIVATION.json'),pin(D.parent/'motion01/WORD_JOIN_RECEIPT.json')],
 parent_authorization='Directly required private helper plus archive header/cpp and diagnostic loader assertion explicitly approved; original nine files otherwise remain bounded.',
 limits=['No local compiler or game/oracle execution. Parent owns connected tests.','Current source-native property contract is finite diagnostic admission, not general floating-point equivalence.'])
(D/'FIX02_CORRECTION_RECEIPT.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8')
