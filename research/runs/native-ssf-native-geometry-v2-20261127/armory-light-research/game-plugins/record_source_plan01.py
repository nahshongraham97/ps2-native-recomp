from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
extra=' Current source recovery closes the inactive131 definition registry, five startup rows, Material/Atomic/world-leaf-sector registry identities and callback argument forwarding. The next implementation binds that pending native render-definition owner to the actual Core and retains named refusal at unproved pipeline creation and later world-plugin setup; it must not copy a PS2 pipeline/device graph or treat registration as successful rendering. This next binding is not yet implemented or tested.'
for root in (P,F):
 for name in ('README.md','TASK_BOARD.md','PORT_STATUS.md','AGENTS.md','ROADMAP.md'):
  path=root/name;t=path.read_text(encoding='utf-8');lines=t.splitlines();count=0
  for i,line in enumerate(lines):
   if line.startswith('**') and 'The actual127260 startup now performs typed Session-owned225D40' in line:
    assert extra not in line;lines[i]+=extra;count+=1
  assert count==1,(path,count);path.write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
for root in (P,F):
 path=root/'HANDOFF.md'
 if not path.is_file():continue
 t=path.read_text(encoding='utf-8')
 t=t.replace('**5S.9 / initial native Phase6:**','**Historical5S.9 / initial native Phase6 (superseded; current state in PORT_STATUS.md):**')
 t=t.replace('current roster 18, transformed 2/native 238.','roster then18, transformed2/native238; later corrected current ledger20/2/236 is owned by PORT_STATUS.md.')
 t=t.replace('**Renderer & Presentation Component Clients (15/15 Passing)**','**Historical renderer & presentation clients (15/15 at that checkpoint; current suite in PORT_STATUS.md)**')
 t=t.replace('Current actual headless startup stops at `1861B0: native renderer queue completion 126F90 is unbound` (`memory_owners`), with one placeholder call and zero game/movie frames.','Current actual headless startup stops at `127260: native game-plugin setup 126420 and later engine effects are unbound` (`memory_owners`) BEFORE1861B0 reset, with one placeholder call and zero game/movie frames. Direct reset component tests separately retain the required126F90 stop.')
 path.write_text(t,encoding='utf-8',newline='\n')
 path=root/'REPO_LAYOUT.md'
 if path.is_file():
  t=path.read_text(encoding='utf-8');marker='Current Armory rock raw/build/matching evidence'
  assert marker in t
  t=t.replace(marker,'Current game-plugin startup work and source proof use D:\\Codex\\work\\mkar-native-game-plugins-20261201. The preceding notification checkpoint is under D:\\Codex\\work\\mkar-native-queue-completion-20261201. Both extend the existing native-SSF work item; private inputs and tools remain in place.\n\n'+marker,1)
  path.write_text(t,encoding='utf-8',newline='\n')
path=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(path.read_bytes())
d['native_game_plugins_20261201']={'status':'SOURCE_DERIVED_IMPLEMENTATION_PENDING','previous_goal_turn':'PROGRESS: actual startup binding correction and native notification state implemented, verified and published; full native-only goal remains ACTIVE.','starting_fork':'d6416852e108d78f0257a15604771e79b74f5ddf','starting_parent':'b84edeb826ac870069357a58f3927f55e90b1e14','source_receipts':[{'path':str(p),'sha256':sha(p)}for p in [R/'source-proof01/WORD_JOIN01.json',R/'source-proof01/STARTUP_DEFINITIONS01.json',R/'native-review01/REGISTRY_CLASS_PROOF01.json',R/'native-review01/NATIVE_COVERAGE_REVIEW01.json']], 'plan':'Bind real inactive131 pending native render-definition catalogue to actual Core registration/lifetime and five source-ordered rows. Record Material/Atomic/world-leaf-sector rights as typed required effects until actual native destinations are bound. Engine activation must invoke proved native factories or fail by name; no empty callback, fake pipeline or PS2 device/graph transplant. Continue real126420 effects in order.','native_capacity':'Host-managed storage; source initial4 is not a resource quota. Distinct keys1001 and1 sharing one source template remain distinct.','source_order':{'registration':['2','10026','10006','1001','1'],'activation':['10026','10006','1001','1','2']},'verification':'Retained prior native59/65 binaries and29 clients/source hashes join current published source; unused prior verifier tool delta remains explicit. No new build or runtime claim yet.','ledger':{'verified_owners':20,'transformed':2,'native':236,'delta':0},'untracked_tool':{'status':'UNTRACKED_PRESERVED','sha256':'95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343'},'protection':'4730 hashes preserved; all new bulk workD; no oracle runs/model changes/branch changes.','contradictions':['Early decompiler orientation misidentified two object registries as Geometry/Clump; original constructors/readers prove Material, Atomic and world leaf sector.','HANDOFF.md still described current126F90 and roster18/native238; its live resume is corrected and prior numbers labelled historical.','Source30EBC0 has one omittedNOP in a split body; first strict contiguous sealer refusal is retained and no instruction silently omitted.'],'open':['Native pipeline factories and stream-rights destination behavior','ActualEngineOpen/Start/completion/deferredCPUeffects','Remaining126420 attached plugin lifetimes and actual source asset consumers','Whole-function admission and full native-only gameplay'], 'provenance':'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json (A1-A8) and AGENTS.md matching-source/native-data pilot. librw HEAD18532c2e13efbc1aa43f0b00b4459831f9414de0 read from Git objects under MIT for structural orientation only; original retail words are authority, no code copied, existing donor worktree deletions preserved.'}
path.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8',newline='\n')
print('SOURCE_PLAN_RECORDED_BEFORE_IMPLEMENTATION')
