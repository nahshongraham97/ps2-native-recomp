from pathlib import Path
import json,hashlib
R=Path(r'D:\Codex\work\mkar-retail-scene-reset-20261130');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
receipt=R/'final-gates01/RESULT.json';assert json.loads(receipt.read_bytes())['status']=='PASS_NATIVE_SCENE_FOG_COMPONENT_CLOSEOUT_GATES'
status=('The actual125D60 five-field scalar reset is implemented after181A30 camera detachment in one persistent nativeSession fog state; originalRGB/auxiliary birth is1.0, enableBSSzero. Five focused clients pass:37477reset checks include1385 retained-AOT constructed rows. All12runtime-source plants,2canonical and2private positives pass; active fog refuses byname beforeGPU submission. Fresh59-target/65-variant baseline,28component clients,headless,negative,fullvalidation,ledger sync and4730protected hashes pass. Source210570 is a separate scene-scalar-to-particle500 publication, not input polling; its source-proved unbuilt replacement is next. Full1861B0/residency/completion,activefog/lighting/VU equivalence,FX32 ownership/scheduling and nativegameplay/admission remainOPEN. Ledger20/2/236 unchanged; component verification grants no admission or credit.')
for root in(P,F):
 for name in ['AGENTS.md','HANDOFF.md','ROADMAP.md','TASK_BOARD.md','PORT_STATUS.md']:
  p=root/name;text=p.read_text();lines=[s for s in text.splitlines()if 'The native reset dependency now implements the actual125D60' in s];assert len(lines)==1,(p,lines)
  line=lines[0];prefix=line.split('The native reset dependency')[0];p.write_text(text.replace(line,prefix+status),newline='\n')
 p=root/'README.md';t=p.read_text();old='The subsequent native125D60 scalar body';matches=[s for s in t.splitlines()if old in s];print('README matching lines',len(matches))
 # Preserve surrounding prior rock checkpoint; replace only current-phase wording.
 if matches:
  line=matches[0];start=line.index(old);t=t.replace(line,line[:start]+'The native125D60 scalar reset and pre-GPU active-fog refusal now pass focused, baseline and project gates; full1861B0, activefog rendering and nativegameplay remainOPEN. Ledger20/2/236 unchanged.')
 else:
  marker='See [live status](PORT_STATUS.md).';assert marker in t
  t=t.replace(marker,marker+' Native125D60 scalar reset and pre-GPU active-fog refusal pass the current component/baseline gates; full1861B0 and nativegameplay remainOPEN.',1)
 p.write_text(t,newline='\n')
q=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(q.read_bytes());phase=d['native_scene_reset_fog_20261130']
phase.update(status='PASS_NATIVE_SCENE_FOG_COMPONENT; GAMEPLAY_AND_ADMISSION_OPEN',implementation_status=status,final_verification={n:pin(R/s)for n,s in dict(baseline='baseline-01/RESULT.json',all_components='all-01/RESULT.json',headless='headless-01/RESULT.json',negative='negative-01/RESULT.json',validation='validation-01/RESULT.json',prototype_regression='prototype-refresh-01/VERIFICATION.json',strict12_source_plants='fog-falsification02/RESULT.json',independent_recheck='fog-falsification02/INDEPENDENT_RECHECK.json',timestamp_only_join='source-comment-correction01/TIMESTAMP_ONLY_JOIN01.json',source_audit='final-source-audit01/AUDIT01.json',closeout='final-gates01/RESULT.json').items()},remaining='Publish this verified component on bothmain; then implement actual210570 publication using its distinct Session fields, without inventing scene-scalar producers/consumers or input polling. Full native-only objective remainsACTIVE andOPEN.')
phase['failed_attempts'].append('After correcting exactly2misleading210570 comments, rawobject/archive SHA comparison failed; preserved failure. Exact prior hashes were recovered by changing only the4byteAMD64COFFTimeDateStamp in memory. A.text codeflip was rejected. Original12plant receipts remain raw/different; this joins identicalcode, not a matching/admission normalization.')
phase['contradictions']+=['Historical210570 input-polling/calibration and Xbox26A9C0 role were unproved; complete16B original publishes scene6600B4 to particle500/787BF0. Both aredistinct from material-step64DE94.','Current12plant locked3893file equality was measured at its completedaudit, before the later2comment-only source correction. Currentbaseline passes correctedsource; exact timestamp-only join connects identicalcode, without claiming rawhash equality.']
phase['reference_kind']='1385 independently retained-AOT constructed inputs;0actual-entrycaptures, not original61state whole-function acceptance.'
q.write_text(json.dumps(d,indent=2)+'\n',newline='\n');(R/'CURRENT_DOCUMENT_CLOSEOUT01.json').write_text(json.dumps(dict(status='COMPONENT_ONLY_NO_CREDIT',text=status,workitem=pin(q),ledger_delta=0),indent=2)+'\n',newline='\n')
print('CURRENT_DOCS_COMPONENT_CLOSEOUT')
