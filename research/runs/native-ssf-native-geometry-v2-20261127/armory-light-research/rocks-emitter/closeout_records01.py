from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def read(p):return json.loads(p.read_bytes())
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
def main():
 assert read(R/'final-gates01/RESULT.json')['status']=='PASS_NATIVE_ARMORY_ROCK_EFFECTS_COMPONENT_CLOSEOUT_GATES'
 status=('The ARMORY_ROCKS emitter/motion/full-transform/fixed-smoke component is verified on authentic Armory data with actual native5001/A010 traversal, shared Session step/random owners and exact-handle resource journals. The strengthened hidden-window GPU fixture passes3661 checks with11 rock-depth pixels,1169 smoke-color pixels and2114 changed pixels; rendering is diagnostic unlit rawRGBA8. The59-target/65-variant baseline,28component clients, headless/negative/validation gates and34source plants with8private positive controls pass. Original125D60 is scalar-only; the component explicitly precloses its known-only task root through source12F030 before the broader native resource-release seam. Full1861B0/globalFX scheduling, retail lighting/VU equivalence, ownership admission and native gameplay remain OPEN. Ledger20/2/236 unchanged; no new admission or credit.')
 for root in(P,F):
  for name in('AGENTS.md','TASK_BOARD.md','PORT_STATUS.md','HANDOFF.md','ROADMAP.md'):
   path=root/name;text=path.read_text()
   old=[line for line in text.splitlines()if 'The ARMORY_ROCKS emitter phase has passing source-pinned component results'in line]
   assert len(old)==1,(path,len(old));prefix=old[0].split('The ARMORY_ROCKS emitter phase')[0]
   path.write_text(text.replace(old[0],prefix+status),newline='\n')
  path=root/'README.md';text=path.read_text()
  old=[line for line in text.splitlines()if line.startswith('The Armory dependency component adds a Session-bound current step')]
  assert len(old)==1,path
  replacement='The Armory rock component now includes source-proved emission, motion, full transforms and fixed smoke with native resource ownership. Authentic hidden-window GPU readbacks and34source plants pass; diagnostic unlit rawRGBA8 is explicit. Full scene-reset/globalFX scheduling, retail lighting/VU equivalence and native gameplay remain OPEN. Ledger20/2/236 unchanged. See [live status](PORT_STATUS.md).'
  path.write_text(text.replace(old[0],replacement),newline='\n')
  path=root/'NATIVE_PORT_EXECUTION_CONTRACT.md';text=path.read_text()
  needle='Closed random output equivalence is against a retained AOT numeric policy, not physical EE or whole-function/native admission.'
  assert text.count(needle)==1,path
  text=text.replace(needle,needle+' The later Armory rock emitter/motion/full-transform/fixed-smoke component keeps that policy and actual live traversal. Authentic GPU tests use diagnostic unlit rawRGBA8, not original VU/lighting parity. Original125D60 clears scalar fields; the component precloses only its proved two-task root through actual12F030 before its broader native resource-release seam. This does not implement the intervening1861B0 effects or globalFX2FF060 cadence; these and gameplay/admission stay OPEN. Source-proved native lifetime preflight and bounds/identity refusal are explicit safety divergences.')
  path.write_text(text,newline='\n')
  path=root/'REPO_LAYOUT.md';text=path.read_text()
  needle='**Audited & Consolidated: 2026-11-24 (Phase 2).**';assert text.count(needle)==1
  text=text.replace(needle,'Current Armory rock raw/build/matching evidence remains on D:\\Codex\\work\\mkar-armory-rocks-emitter-20261130; the authored compact publication is nested in the existing fork work-item record under armory-light-research/rocks-emitter/. Original assets, compiler binaries, instruction listings, reference vectors and oracle data remain private and in place. The runtime additions use the existing native Session, task, Frame, World and Scene owners; no new oracle route or executable package is introduced.\n\n'+needle)
  path.write_text(text,newline='\n')
 q=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=read(q);phase=d['native_armory_rocks_emitter_20261130']
 phase.update(status='PASS_NATIVE_ARMORY_ROCK_EFFECTS_COMPONENT; GAMEPLAY_AND_ADMISSION_OPEN',implementation_status=status,
 next='Bind full source1861B0 reset/scalar producers and globalFX2FF060 scheduling from verified callers, keeping existing owners and arithmetic policy. Retail lights/skinned/point/ID138/activeUV/originalVU and full gameplay remain separate open work.',
 final_verification={name:pin(R/path)for name,path in dict(baseline='baseline-02/RESULT.json',all_components='all-02/RESULT.json',headless='headless-01/RESULT.json',negative='negative-01/RESULT.json',validation='validation-03/RESULT.json',earlier21_source_plants='model01/falsification19/RESULT.json',connected13_source_plants='connected-falsification01/RESULT.json',source_audit='final-source-audit01/AUDIT01.json',closeout='final-gates01/RESULT.json').items()},
 source_provenance=dict(owner_amendments=pin(F/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json'),matching_source_pilot='Existing AGENTS.md matching-source/native-data pilot; original ranges/little-endian words/ABI/delay slots retained privately and public range/hash projections indexed. Component tests/matches add zero admission.',arithmetic_policy='Same retained-AOT numeric policy corrected in3b41f4a3; no new host arithmetic convention.',xbox='No Xbox algorithm or cross-map restored.'),
 not_verified=['Full1861B0 reset effect order/scalar bindings and production mode-selected rock factory scheduling.','FullglobalFX2FF060/default-group and other resource-owner kinds; explicit per-resource component cadence only.','Original VU execution/raster/lighting equivalence, populatedactor camera path and physicalEE numeric equivalence.','Retail light producers, skinned lighting, point lights,ID138,activeUV.','Whole-function ownership/transformation/differential admission, complete native gameplay,input,audio; clean-checkout full-game run.','Last-reference drop while a cleanup refusal remains blocked is unsupported; callers must retain and retry the mandatory failed-cleanup journal.'],
 failed_attempts=phase['connected_implementation_verified_prefix_05']['failures_preserved']+['all-01:27/28; old SSF scene fixture expected only3ancestry frames, while authentic source and shared clump graph retain all5. Assertion updated to source-proved5, production unchanged;all-02passes28/28.','validation-01:9stale line-bound evidence anchors; only unchanged published assertion/source lines mechanically relocated in ledgers and one hardcoded validator anchor, validation-02 then refused the stale broad two-prototype source measurement; freshbaseline/prototype measurement refresh retained bothfunctions and allgates, then freshvalidation03.'],
 ledger=dict(verified_owners=20,transformed=2,native=236,delta=0),whole_game_acceptance='OPEN')
 phase['scene_lifetime_integration']='Scene holds shared exact-handle rock/smoke/background journals and observed registration; native diagnostic125D60 retains Scene on refusal. Original125D60 is scalar-only; fixture proves only explicit12F030 two-task preclose plus broader native resource-release seam, not full1861B0.'
 phase['connected_implementation_verified_prefix_05']['remaining']='Historical prefix before final connected13plants/baseline/gates; superseded by final_verification. Limits remain listed in not_verified.'
 save(q,d);save(R/'CURRENT_DOCUMENT_CLOSEOUT01.json',dict(status='COMPONENT_ONLY_NO_CREDIT',text=status,work_item=pin(q),ledger_delta=0))
 print('UPDATED_ARMORY_ROCK_COMPONENT_CLOSEOUT_DOCS',flush=True)
if __name__=='__main__':main()

