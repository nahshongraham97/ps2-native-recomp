from pathlib import Path
import json,hashlib,re
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
def pin(p):
 b=p.read_bytes();return dict(path=str(p),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
receipt=json.loads((R/'NATIVE_PRODUCER_COMPONENT.json').read_bytes())
receipt['status']='PASS_DIAGNOSTIC_NATIVE_PRODUCER_COMPONENT; RETAIL_DRAW_ADMISSION_OPEN'
receipt['source_snapshot']=pin(R/'baseline-03/SOURCES_BEFORE.json')
receipt['forced_visibility']=True
receipt['retail_draw_equivalence']='NOT_ESTABLISHED'
receipt['saved_raster_context']=pin(R/'raster-saved-context01/RESULT.json')
receipt['wall_hider_command']=pin(R/'mko-queuekey02/MKO_QUEUEKEY_COMMAND_RECEIPT.json')
receipt['source_derived_scope']='Source-derived native data/owners and bounded math/raster component through225D40/Main/125D60. Authentic geometry is drawn with explicit diagnostic placement and visibility; this is not a reproduced retail frame or actual drawn5818D0 admission.'
receipt['limits'].insert(0,'All6 saved B1/B2 atomics have render bit4 clear. Native fixture explicitly forces visibility. Actual wall-hider/task entry, later visibility, queue ordering and inherited per-pass raster state remain OPEN.')
receipt['preserved_failed_attempts'].append('Constructor queue key42 was not the observed key: saved descriptors use56. This is ordering metadata, not a proved light type or active draw. A matching conditional wall-hider command was found, but its actual invocation is not established.')
receipt['preserved_failed_attempts'].append('Falsifier preflight01 refused an escaped JSON output marker before any mutants ran. Only checker metadata changed; all fixture assertions stayed unchanged.')
(R/'NATIVE_PRODUCER_COMPONENT_CORRECTED.json').write_text(json.dumps(receipt,indent=2)+'\n',newline='\n')
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes())
u=d['retail_light_producer_20261130']
u['status']=receipt['status'];u['component']=pin(R/'NATIVE_PRODUCER_COMPONENT_CORRECTED.json')
u['saved_raster_context']=receipt['saved_raster_context'];u['wall_hider_command']=receipt['wall_hider_command']
u['limits']=u['open_limits']=receipt['limits'];u['failed_attempts_and_corrections']=receipt['preserved_failed_attempts']
u['matching']['light_helpers']=pin(R/'light-matching01/MATCHING_SUMMARY.json')
u['next']='Publish verified diagnostic component and source limits on both main branches, then implement actual native wall-hider/visibility/queue and player/task continuation producers from original consumers. Do not turn forced visibility into retail admission.'
p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
resume=('The diagnostic native light/raster component passes: source asset743checks/9allocation cuts, raster23vectors, owner19allocation cuts, frame362checks and RX6800XT GPU6234checks/5frames. Its42background pixels use explicit placement/visibility. All6retail B1/B2 snapshots have render bit4 CLEAR and queue key56, so actual draw/wall-hider/queue admission remains OPEN, along with native player/task binding, mode7 and general numerical equivalence. Ledger20/2/236 unchanged; whole-game OPEN.')
for base in [P,F]:
 for name,label in [('AGENTS.md','Exact resume'),('TASK_BOARD.md','Exact resume'),('HANDOFF.md','Current component task')]:
  p=base/name;s=p.read_text()
  s,n=re.subn(r'^\*\*'+label+r':\*\*[^\n]*',lambda _:'**'+label+':** '+resume,s,flags=re.M);assert n==1
  p.write_text(s,newline='\n')
 for name,pattern,label in [
  ('ROADMAP.md',r'^\*\*Current material/light slice[^\n]*','**Current material/light slice (2026-11-30):** '),
  ('PORT_STATUS.md',r'^\*\*Current lighting dependency[^\n]*','**Current lighting dependency (2026-11-30):** ')]:
  p=base/name;s=p.read_text();s,n=re.subn(pattern,lambda _:label+resume,s,flags=re.M);assert n==1
  p.write_text(s,newline='\n')
 p=base/'README.md';s=p.read_text()
 s,n=re.subn(r'^The unskinned Armory component[^\n]*',
  lambda _:'The unskinned Armory diagnostic component uses source-derived native light/raster owners and passes6234GPU checks on RX6800XT. Its42pixels use explicit placement/visibility: all6retail B1/B2 snapshots have their render bit clear, so actual wall-hider/queue/draw admission remains OPEN. Native task/player binding, general numerical equivalence, skinned/point/ID138/activeUV and whole-game acceptance remain OPEN. Ledger20/2/236 unchanged. See [live status](PORT_STATUS.md).',s,flags=re.M)
 assert n==1;p.write_text(s,newline='\n')
 p=base/'NATIVE_PORT_EXECUTION_CONTRACT.md';s=p.read_text()
 old='It does not admit actual native player/task scheduling, mode7 or general numerical equivalence.'
 new='Diagnostic placement/visibility is explicit: the six saved B1/B2 atomics have their render bit clear. Actual wall-hider/queue/draw admission and inherited raster state remain OPEN. It does not admit actual native player/task scheduling, mode7 or general numerical equivalence.'
 assert s.count(old)==1;p.write_text(s.replace(old,new),newline='\n')
print('RECORDED_DRAW_ELIGIBILITY_LIMIT',pin(R/'NATIVE_PRODUCER_COMPONENT_CORRECTED.json')['sha256'])
