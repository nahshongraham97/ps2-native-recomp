"""Author current D-only emitter delivery; retain historical draft unchanged."""
from pathlib import Path
import json,hashlib
E=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');D=E/'emitter01';P=D/'proposal'
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
relative=['runtime/include/mka/retail_armory_rocks_emitter.hpp','runtime/src/native/retail_armory_rocks_emitter.cpp',
 'runtime/src/native/retail_armory_rocks_emitter_state.hpp','tests/test_retail_armory_rocks_emitter.cpp']
compile=json.loads((D/'static-compile01/STATIC_COMPILE01.json').read_text());assert all(x['exit_code']==0 for x in compile['results'])
files=[pin(P/x)for x in relative];assert files==compile['after']
old=json.loads((D/'EMITTER_IMPLEMENTATION_PLAN01.json').read_text())
out=dict(schema='mkar.armory-rocks.emitter-native-proposal.v2',status='D_ONLY_FROZEN_OBJECT_COMPILE_PASS_NOT_LINKED_OR_RUN_NOT_ADOPTED',
 files=files,prior_draft=pin(D/'EMITTER_IMPLEMENTATION_PLAN01.json'),object_compile=pin(D/'static-compile01/STATIC_COMPILE01.json'),
 source_freeze=pin(D/'static-compile01/SOURCE_FREEZE01.json'),canonical_base_headers=compile['canonical_after'],
 source_proofs=[pin(E/'EMITTER_CONTROL_CONTRACT01.json'),pin(D/'BACKGROUND_5001_SOURCE_CONTRACT.json'),pin(D/'BACKGROUND_5001_WORD_JOIN.json'),
  pin(D/'vif10301/OPTIMIZED_TOPOLOGY_SOURCE_CONTRACT.json'),pin(E/'task-helpers01/TASK_HELPERS_DELIVERY01.json'),pin(E/'motion01/basis01/TRANSFORM_NATIVE_DERIVATION.json')],
 api=dict(
  factory='NativeRetailArmoryRocksSceneBinding::create(Session,RockRenderOwner,Frames,World,shared SAME RetailSceneResources,loaded selector0x10 binding103,child0x0F binding104,concreteSmokeOwner,motionPolicy,positionPolicy,initially-empty failed_registration out,Failure)->shared Registration',
  ownership='Registration strongly retains actual e024 root/link + InitialGameTasks owner/stateless callback visitor + actual Binding; Binding weakly references Registration. No self-link cycle/global pending owner.',
  startup='NativeRetailArmoryRocksEmitter::start_from_291c00(Session,registration.binding(),actual selected source level2,Failure)',
  callback='emitter.apply_callback31(script_argument_nonzero,Failure) uses exact weak Task and saved source cookie, then actual effectful first-live E8 accessor; no kind search/input cast/data fallback.',
  update='Existing actual5001 priority15 source task invokes typed camera13C540 visitor before A010priority32. Emitter never flushes Frame itself. Smoke per-resource2FF210 update remains separate explicitly scoped component cadence.',
  cleanup='Registration.retire(Failure) revokes Binding, retires actual A010 then concrete Smoke/Render/Background resources, removes exact e024 link and immediately drops completed link progress, then releases only its own exact callback target. Scene retains journal on refusal and retries before module teardown.'),
 producer_mapping=[
  dict(source='291C00/130D00/12DE80',native='Actual Session TaskDomain supplies task then data source cookies; born plain A010priority32 requires typed data+real body. Native allocations occur before some source cookie/publication points; failure sequencing divergence retained, no manufactured token.'),
  dict(source='292030/12E930/130860',native='Pointer/cookie stale absence first; live exact task requires actual registry owner, fixed A010 birth, first-live E8 originally required-data identity+cookie. MainReentry propagates; ordinary effectful failure latches after_effect_unknown.'),
  dict(source='292090/29212C/292134->292268',native='Session timer subtract before suppression; full selected batch does not append, advance index or draw/reset interval. Only admitted capacity triggers six source random draws, append, round-robin advance, seventh interval draw.'),
  dict(source='292090 primary/secondary loops',native='Ascending source batch/index order; sum primary count before each batch update; swap-last removal increments index and skips moved rock. New fragments update in secondary loop same callback; pre-count zero restores captured localY.'),
  dict(source='2923E0 impact',native='Actual source-derived height random plus captured Background localY; real Smoke.spawn optional<bool> false ONLY actual pool exhaustion; still append up to7 real fragments. Unknown smoke binding propagates named failure.'),
  dict(source='291FC4/13BD00/13B180',native='Selector0x10 is decimal16, actualBG103Frame14 and104Frame16 child. Cache constructor actual modelling XYZ, update localY only, preserve current basis/other matrix fields and clear20000. Actual Frames dirty consumer runs through5001, never immediate A010 side flush.'),
  dict(source='212C60/212F50',native='Particle and draw-state/resource ownership remains Scene/Background-owned independently of A010 required-data cleanup. Exact owner matrices published by existing allocation-free Frame/World transaction.'),
 ],
 corrected_review_findings=[
  'All allocations/observer insertion are staged before final allocation-free bind-if-empty. An occupied callback is preserved; no arbitrary overwrite. Unpublished rollback retires only staged identity/registration and preserves caller-owned render/smoke/Background resources.',
  'Mandatory failed_registration out must initially be empty. Failed rollback retains the actual journal, without a hidden global/selfcycle. Callers must not alias return-assignment field with failed out; retain result OR failed journal before returning failure.',
  'Callback31 ordinary failed E8 walk or mismatched resolved data type latches unresolved effects; no replay. Source stale absence stays normal no-effect success. Data/cookie absence alone does not prove body cleanup during explicit retirement.',
  'Body reentry guard precedes effectful E8 access. Binding/task retirement and observation have explicit guards. Typed owner copies are deleted; constructors/source identity assignment remain controlled.',
  'No fixed FX32/retention-bit admission is proposed in this slice. Old registry_additions.cpp.txt is historical draft only; use separately frozen six helper files. Whole global FX groups/body remain unbound.'
 ],
 unit_scope=dict(status='OBJECT_COMPILE_PASS_ONLY_NO_LINK_NO_EXECUTION',
  input='one argv: actual original content volume; no hardcoded D input include',
  ownership='Actual Session/Core/World/Frames, authentic selected5material BG103/104 shared loader witnesses, real six-mesh rock owner, real authenticated smoke definition/owner.',
  public_cases=['actual born task/data/source cookies','unbound level refusal','normal first emission/round-robin','callback31 suppress/resume','actual Session timer subtraction','real A010 body/data retirement preserving independent Scene resources','stale callback absence after actual cleanup'],
  constructed_component_cases=['occupied callback+actual observer insertion allocation-failure sweep preserving prior callback/resources/e024 root','full7selected batch skips index/reset','swap-last skips moved falling rock','genuine6slot smoke exhaustion still appends7fragments','new fragments update same callback','pre-count restoration','actual5001 next-pass localY/Frame lag'],
  test_privacy='Conventional private business-state header under runtime/src/native; test-only friend definition exists only fixture TU. Production cpp compiled separately. No public setter, no fixture inclusion of production cpp; immutable fixture object remains separate for source plants.'),
 limits=['No link or test execution yet; root owns connected build/run/adoption. Both object compiles had zero diagnostics; objects stay private D.',
  'Prefix/default Session/BSS no-player5001 component only. Populated-player127120, arbitrary e024/e020 owner sets and general source-object flags remain named required behavior; never ignore them.',
  'Source task live eligibility controls still require source-aligned ingestion beyond existing explicitly sampled stable-pass inputs. No arbitrary mixed-callback Main correspondence claim.',
  'No wholeFX2FF06015-group closure: smoke per-resource2FF210 component cadence is explicit, never a fake global task body or hardcoded group key.',
  'Diagnostic rock83/smoke rendering only, no retail shader/raster or fullVU equivalence; retained finite AOT numeric policies explicit, physicalEE authority OPEN.',
  'No canonical edits/builds/oracle/game runs/model calls by this delivery controller; no function/native credit.' ],
 source_control_order=old['control_order'],controller=pin(Path(__file__)))
(D/'EMITTER_IMPLEMENTATION_PLAN02.json').write_text(json.dumps(out,indent=2)+'\n')
(D/'EMITTER_DELIVERY02.json').write_text(json.dumps(dict(schema='mkar.emitter-d-only-delivery.v2',plan=pin(D/'EMITTER_IMPLEMENTATION_PLAN02.json'),
 files=files,compile=pin(D/'static-compile01/STATIC_COMPILE01.json'),source_freeze=pin(D/'static-compile01/SOURCE_FREEZE01.json'),controller=pin(Path(__file__))),indent=2)+'\n')
print(json.dumps(dict(delivery=pin(D/'EMITTER_DELIVERY02.json'),plan=pin(D/'EMITTER_IMPLEMENTATION_PLAN02.json'),files=files),indent=2))
