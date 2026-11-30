from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
def read(p):return json.loads(p.read_bytes())
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n',newline='\n')
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
assert read(W/'falsifier-02/RESULT.json')['status']=='PASS_NAMED_NATIVE_CAPABILITIES_ONLY'
status=('The native visibility/queue component passes the current 59-target/65-variant baseline, 28 component clients, '
        'headless/negative prefix gates, 25 earlier plant groups and 32 runtime-source plants with five positive controls. '
        'The hidden RX6800XT GPU test passes 6307 checks with 42 depth-written pixels, source-predicate hide/show, '
        'signed queue order and stable ties measured after the first draw. A move-only native submission borrow closes '
        'the display-callout mutation/lifetime gap. Source151DC0 invokes wall-hider ID30 after its yield; '
        '1817C0/1817F0 provide camera/follow transform channels, not proved player-state providers. '
        'Next implement the actual ARMORY_ROCKS/FX owners, source clock/random/geometry boundaries and callback31/task ingress; '
        'do not skip the four live wall FX handles. Key45 depth, full scene ingress, inherited raster, numerical equivalence and gameplay remain OPEN. '
        'Ledger20 verified owners/2 transformed/236 native unchanged; component verification adds zero credit.')
old=('Native visibility/queue follow-up is in progress on main. Source151DC0 invokes Armory wall-hiderID30 afterits earlier yield; '
     'camera-transform and generation-checked follow-transform inputs are distinct from an assumed gameplayer. '
     'Initial lifetime-bound submission and predicate/GPU controls passed; review found an admitted display-callout mutation gap. '
     'The native borrow fix and stronger GPU controls are implemented and await verification. '
     'The published light/raster component remains valid only within its diagnostic placement/visibility scope; '
     'actual FX/callback/task/queue ingress and gameplay remain OPEN. Ledger20/2/236 unchanged.')
for root in (P,F):
    for name in ('AGENTS.md','HANDOFF.md','PORT_STATUS.md','ROADMAP.md','TASK_BOARD.md'):
        p=root/name;t=p.read_text();assert t.count(old)==1,(p,t.count(old));p.write_text(t.replace(old,status),newline='\n')
    p=root/'NATIVE_PORT_EXECUTION_CONTRACT.md';t=p.read_text()
    t=t.replace('actual native player/task scheduling','actual native view-transform/task scheduling')
    needle='Preserve the diagnostic policy.'
    assert t.count(needle)==1
    t=t.replace(needle,needle+' The later visibility/queue component proves only the bounded B1/B2 axis predicate and constant-depth non45 ordering, with native lifetime protection across display callouts. Original wall FX/callback31/task ingress and full render admission remain required; direct frame/visibility diagnostic inputs never substitute for them.')
    p.write_text(t,newline='\n')
for root in (P,F):
    p=root/'README.md';t=p.read_text();oldline=next(line for line in t.splitlines() if line.startswith('The unskinned Armory diagnostic component uses'))
    t=t.replace(oldline,'The unskinned Armory visibility/queue diagnostic component passes6307 GPU checks on RX6800XT, including source-predicate hide/show, signed queue order, stable ties and display-callout lifetime guards. Its42pixels retain explicit placement; actual view-transform/task, wall FX/callback31 and complete queue ingress are OPEN. General numerical equivalence, skinned/point/ID138/activeUV and whole-game acceptance remain OPEN. Ledger20/2/236 unchanged. See [live status](PORT_STATUS.md).')
    p.write_text(t,newline='\n')
record=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';j=read(record);block=j['retail_visibility_queue_20261130']
history=dict(block)
component=dict(
 schema='mkar.native-armory-visibility-queue.component.v1',status='PASS_BOUNDED_NATIVE_COMPONENT_ONLY',
 starting_fork='259ba10a674a488f27fd423e2a72f751a03941cd',starting_parent='044597159d95dfbb5484efd8ee460544803a965c',
 build=pin(W/'scene-focused-build-02/BUILD.json'),focused=pin(W/'focused-03/RESULT.json'),
 compiler_flags=['-O3','-DNDEBUG','-std=gnu++20'],max_build_jobs=4,
 source_proofs={n:pin(W/n) for n in ('queue/ORIGINAL_WORD_JOIN.json','queue/GP_IDENTITY.json','queue/VIEW_QUEUE_OBSERVATIONS.json','visibility/VISIBILITY_SOURCE_CONTRACT.json','visibility/AXIS_PREDICATE_PROOF.json','invocation/INVOCATION_FINAL_RECEIPT.json','invocation/FX_FIELD_REFERENCE_RECEIPT.json','invocation/callback31/CALLBACK31_RECEIPT.json','invocation/rocks-boundary/ROCKS_BOUNDARY_CONTRACT.json')},
 native_behavior=['Native host ordering by signed int32 key and enqueue index; non45 constant-depth source family only; no guest tree/pool limit.',
 'B1/B2 strict axis predicate within proved binary32 normal/signed-zero coordinate domain bounded by2^60; not general EE MADD equivalence.',
 'Same-World weak lifetime tokens with atomic batch validation, allocation rollback, thread/Session/reentry checks and fresh identity on reinsertion.',
 'Move-only scene borrow retains World/module across display callouts, refuses mutation and explicit destruction, revokes admission immediately on forced retirement and completes deferred storage cleanup on release.',
 'Renderer retains camera/frame/material/texture/raster owners and caller Scene, validates unknown queue input before begin/clear and checks admission after display callouts.'],
 independent_expected_behavior='Original ELF joins, source payload constants, actual script/caller effects and distinct single-material GPU depth references; tests do not run the original wall task.',
 measured=dict(world_allocation_failure_cuts=3,queue_vectors=9,stable_ties=1024,axis_vectors=56,gpu_checks=6307,depth_pixels=42,spec_changed_pixels=42,main_frames=12,direct_queue_frames=1,first_draw_depth_snapshots=2,original_world_assertion_lines_preserved=39),
 source_draw_policy='Diagnostic placement, explicit source key/visibility ingress and source-derived pure axis predicate; not full retail visibility/FX/task admission.',
 graphics='Hidden-window hardware OpenGL on AMD Radeon RX6800XT; diagnostic depth/color readbacks, not acceptance frames.',
 frames='12 NativeMain frames plus1 direct queue frame; two draw-prefix readbacks are not additional frames.',
 audio='NONE; no endpoint opened; not audio verification',original_game_runs=0,
 falsification=pin(W/'falsifier-02/RESULT.json'),source_plants=32,positive_controls=5,
 earlier_failure=pin(W/'falsifier-01/RESULT.json'),expected_assertion_correction=pin(W/'FALSIFIER_ASSERTION_ORDER_CORRECTION.json'),
 baseline=pin(W/'baseline-02/RESULT.json'),component_clients=pin(W/'all-02/RESULT.json'),headless=pin(W/'headless-02/RESULT.json'),negative=pin(W/'negative-02/RESULT.json'),earlier_plants=pin(W/'validation-01/RESULT.json'),
 prototypes=pin(W/'prototype-refresh-02/VERIFICATION.json'),
 provenance=dict(owner_amendments=pin(F/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json'),source_authority='Hash-pinned PS2 ELF and Armory MKO/SSF original inputs; Xbox is read-only reference, no Xbox algorithm adopted.',A1_A8='Inherited owner amendments remain in force: independent dependencies, evidence-based ownership, no invented class names, pinned private inputs, bounded counts, separate tier accounting, pending owner decisions and preserved additive launcher provenance. This component does not alter any admission rule.',matching='No new compiler byte matches claimed; disassembly/caller/data contracts used for these native GPU/ownership boundaries. Prior producer matches remain historical evidence.'),
 intentional_native_divergences=['Host containers replace source queue nodes and fixed250-item pool; ordering retained within proved non45 family.',
 'Explicit numeric-domain/unknown-key/missing-input refusal replaces unsupported guesses; no fallback.',
 'Allocation, lifetime, reentry and Session guards fail closed before publishing partial state.',
 'Render visibility boolean represents render eligibility only; not full source show setter atomic flag/collision semantics.'],
 not_verified=['Actual source wall task scheduling, all six rules, camera/follow provider ingress, live wall FX handles4007/18007/28007/38007, callback31/ARMORY_ROCKS native effects.',
 'Key45 depth producer, full source queue/clump traversal and mixed-pass order, inherited source raster.',
 'General EE arithmetic/trig/VU equivalence, original queue execution comparison (all six saved queues empty).',
 'Skinned lighting, point lights, ID138, activeUV, whole-function ownership/transformation/differential admission, connected native gameplay/audio.'],
 contradictions=['Prior player-heading/provider wording was unsupported:1817C0 and1817F0 are camera/follow-transform channels; legacy native API naming is not source proof.',
 'Scene0 initial entry+64 calls ID30 after151DC0 resumes from yield; absence of ordinary direct script call did not imply unreachable.',
 'Show setter overwrites atomic byte with4; prior OR4 interpretation is withdrawn. The current render-only bool does not admit collision effects.',
 'The wall script contains47 commands, not46. Serialized zero FX fields do not establish absence; all six snapshots have four live handles.',
 'Initial GPU pass omitted display-callout mutation; scope fixes and stronger controls supersede it.',
 'First falsifier expected a later draw-count assertion but unchanged earlier scene-yield check rejected the mutant; original result preserved and plan-only corrected.'],
 ledger=dict(verified_owners=20,transformed=2,native=236,delta=0),whole_game_acceptance='OPEN')
save(W/'NATIVE_VISIBILITY_QUEUE_COMPONENT.json',component)
save(W/'PRE_CLOSEOUT_RECORD.json',history)
block.clear();block.update(status='PASS_BOUNDED_NATIVE_COMPONENT_ONLY',starting_fork=component['starting_fork'],starting_parent=component['starting_parent'],component=pin(W/'NATIVE_VISIBILITY_QUEUE_COMPONENT.json'),historical_in_progress_record=pin(W/'PRE_CLOSEOUT_RECORD.json'),findings=component['native_behavior'],measured=component['measured'],not_verified=component['not_verified'],contradictions=component['contradictions'],next='Implement ARMORY_ROCKS native owner, actual clock/random/geometry/FX dependencies, callback31 and wall-task ingress from the sealed boundary contract. No success stubs or oracle closure work.',ledger=component['ledger'],scope='Source-derived, compiled and tested native component only; original execution and native gameplay admission remain OPEN.')
save(record,j)
print('UPDATED_CURRENT_DOCS_AND_COMPONENT_RECORD')
