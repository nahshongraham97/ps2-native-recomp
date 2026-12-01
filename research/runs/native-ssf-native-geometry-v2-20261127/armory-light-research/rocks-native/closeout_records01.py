from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
W=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\wall-visibility01')
def read(p):return json.loads(p.read_bytes())
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n',newline='\n')
assert read(R/'RECEIPTS_AND_PROTECTION01.json')['status']=='PASS_CURRENT_NATIVE_ARMORY_DEPENDENCY_RECEIPTS'
status=('The ARMORY_ROCKS task/current-step/random dependencies pass nine native clients, the59-target/65-variant baseline,28component clients, headless/negative prefix gates,25earlier plant groups and41source plants with8positive controls. Main refresh now updates one Session-bound current-step owner; distinct zero writes and lifetime/allocation guards are tested. The closed13-pair random mapping passes851968unique retained-AOT-policy outputs and1704065native test checks; physical EE/whole-function equivalence remains OPEN. The visibility/queue GPU regression still passes6307checks. Actual rock emitter/motion/transform/smoke/render ownership, callback31/wall-task ingress, per-node live task gates and nonzero manual-step numerics remain required. Implement those actual effects next, without success stubs. Ledger20/2/236 unchanged; no new admission or credit.')
for root in(P,F):
    for name in('AGENTS.md','TASK_BOARD.md','PORT_STATUS.md','HANDOFF.md','ROADMAP.md'):
        p=root/name;t=p.read_text();old=[x for x in t.splitlines()if 'ARMORY_ROCKS native integration is in progress on main.'in x]
        assert len(old)==1,(p,len(old));prefix=old[0].split('ARMORY_ROCKS native integration')[0]
        p.write_text(t.replace(old[0],prefix+status),newline='\n')
    p=root/'README.md';t=p.read_text();line=next(x for x in t.splitlines()if x.startswith('The unskinned Armory visibility/queue diagnostic component'))
    replacement='The Armory dependency component adds a Session-bound current step, typed A010 task data/lifecycle and a closed retained-AOT random policy. Nine focused clients and41source plants pass; the existing visibility/queue GPU regression passes6307checks. Actual emitter, motion, smoke, render/task ingress and whole-game acceptance remain OPEN. Ledger20/2/236 unchanged. See [live status](PORT_STATUS.md).'
    p.write_text(t.replace(line,replacement),newline='\n')
    p=root/'NATIVE_PORT_EXECUTION_CONTRACT.md';t=p.read_text();needle='Original wall FX/callback31/task ingress and full render admission remain required; direct frame/visibility diagnostic inputs never substitute for them.'
    assert t.count(needle)==1
    t=t.replace(needle,needle+' The subsequent task/current-step/random dependency component is also bounded: A010 requires actual owned data/body/cookie producers; boolean gate parameters are stable-pass component inputs. Session step reads never refresh settings, and the nonzero122B90 inverse/root branch remains unimplemented. Closed random output equivalence is against a retained AOT numeric policy, not physical EE or whole-function/native admission.')
    p.write_text(t,newline='\n')
component=dict(schema='mkar.native-armory-rocks.dependencies.v1',status='PASS_NATIVE_DEPENDENCIES_ONLY_ACTUAL_EMITTER_OPEN',
 starting_repos=read(R/'START.json')['repos'],source_authority='Pinned PS2 ELF and original Armory inputs; original words/callers and retained AOT arithmetic policy are kept as different evidence tiers.',
 source_contracts={str(p.relative_to(W)):pin(p)for p in(W/'next-clock01/CLOCK_AND_A010_SOURCE_CONTRACT.json',W/'next-random01/RANDOM_ADAPTER_SOURCE_CONTRACT.json',W/'invocation/rocks-boundary/ROCKS_BOUNDARY_CONTRACT.json')},
 implementation=['NativeRegistry live successor after callouts, typed born A010 required-data policy, same-data lifetime validation, ordered E8/EC/plain-body cleanup and guarded reentry.',
 'One Session-bound native current-step owner; Main uses its actual source refresh.17A9A0 changes only step;122B90 signed-zero branch writes its distinct companions and returns input. Reads do not refresh.',
 'Weak actual Session identity on retained step with per-operation strong leases; refresh retains its Session until its mutation guard is destroyed.',
 'Closed adapter-specific integer scalar mapping for13source amplitude/adapter pairs and signed-zero controls, one shared NativeRetailRandom draw. No generic CPU/FPU/ISA/device helper or private reference dependency in production.'],
 verified=dict(focused_clients=9,baseline_targets=59,baseline_variants=65,run_check_clients=28,source_plants=41,positive_controls=8,earlier_plant_groups=25,
 random_unique_outputs=851968,random_native_checks=1704065,fresh_integer_rng_rows=20252,gpu_checks=6307,gpu_depth_pixels=42,gpu_spec_changed_pixels=42,
 gpu_main_frames=12,gpu_direct_queue_frames=1),
 run_records={n:pin(R/n)for n in('focused-02/RESULT.json','baseline-01/RESULT.json','all-01/RESULT.json','headless-01/RESULT.json','negative-01/RESULT.json','validation-02/RESULT.json','prototype-refresh-01/VERIFICATION.json','dependency-build-03/BUILD.json','falsifier-01/RESULT.json','RECEIPTS_AND_PROTECTION01.json','PRODUCTION_SOURCE_AUDIT01.json')},
 policy_comparison=dict(host_nearest_mismatches=236148,total_reference_outputs=851968,private_candidate_mismatches=0,physical_EE_equivalence='OPEN',original_game_runs=0),
 frames='12 Main plus1 direct queue diagnostic GPU frames. Headless60-frame prefix is asset-less and not gameplay. No new accepted-game frames.',
 audio='NONE; no endpoint/audio verification',
 intentional_divergences=['Unknown/later task flags, self-unlinked/replaced current links, missing/unproved data bindings and unresolved numeric policies refuse explicitly.',
 'Nonzero manual-step branch refuses before writes; this is an explicitly partial zero-branch API, not whole122B90.',
 'Host lifetime/allocation/reentry guards protect source publication. There are no source pool/PS2 memory/device limits added.'],
 not_verified=['Actual ARMORY_ROCKS owner creation/body, its transform and per-instance motion, smoke/fragment effects, render pipeline and lifetime retirement.',
 'Actual callback31/wall-task/FX ingress, dynamic per-node task gates, birth/first-pass timing and full source game-loop cadence.',
 'Nonzero manual122B90 arithmetic and selected manual-step/zero writer ingress.',
 'General/random physical EE equivalence, ownership/full-function transformation/differential admission and complete native game/audio/input.'],
 contradictions=['Independent ordinary host floating-point graph is not equivalent to retained AOT adapter policy:236148of851968differ. Do not use ordinary RNE as the default for these source mappings.',
 'Zero game step is not dispatcher pause or emission suppression. Existing rock updates and fixed-one task readiness are distinct.',
 'Native traversal previously saved next before all callouts. Original live path reloads after callouts; stale path still saves next.',
 'Old Main factor array and independently refreshed material step were two writable states. Main now uses the same Session owner, but no production material/rock task construction is claimed.',
 'Existing line-bound legacy evidence moved after source/test additions; only identical preserved lines were mechanically relocated. This is reference maintenance, not new credit.'],
 failed_attempts=['Private reference first loader failed before main due missing per-process compiler-bin DLL path; same pinned binary then passed.','Focused runner initially omitted the frozen integer-RNG TSV argument; corrected only the refused invocation and not-yet-run adapter client, preserving earlier passes.',
 'First validation found stale legacy line references; original assertions were preserved and exact line mapping repaired before fresh validation.',
 'Ledger reference preview refused an assumed count; exact inspected address/path set used instead.',
 'First falsifier preflight refused a missing authentic lighting asset pin; collector path escaping failed once before creating its replacement receipt. Both failed records preserved; exact source/asset/checker/fixture unchanged.'],
 provenance=dict(owner_amendments=pin(F/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json'),matching_source_pilot='Existing AGENTS.md/contract rules retained. No new compiler byte-match or ownership/native admission claimed.',xbox='No Xbox algorithm adopted for these PS2-specific game/runtime effects; Xbox renderer comparison remains separate.'),
 ledger=dict(verified_owners=20,transformed=2,native=236,delta=0),whole_game_acceptance='OPEN')
save(R/'NATIVE_ARMORY_DEPENDENCIES_COMPONENT.json',component)
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';j=read(p);b=j['retail_armory_rocks_20261130']
b.update(status=component['status'],component=pin(R/'NATIVE_ARMORY_DEPENDENCIES_COMPONENT.json'),verified=component['verified'],not_verified=component['not_verified'],contradictions=component['contradictions'],failed_attempts=component['failed_attempts'],next='Implement actual typed ARMORY_ROCKS emitter, motion/transform/smoke/render ownership and callback31/task ingress from sealed source; bind per-node live controls and current-step callers. No no-op effects, guessed cadence or fallback.')
save(p,j);print('UPDATED_NATIVE_DEPENDENCY_CLOSEOUT_RECORDS',flush=True)
