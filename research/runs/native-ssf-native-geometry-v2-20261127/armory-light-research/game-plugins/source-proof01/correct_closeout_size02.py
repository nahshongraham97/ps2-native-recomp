from pathlib import Path
import json,hashlib
D=Path(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=H(b))
def put(n,j):
 p=D/n;assert not p.exists();p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8',newline='\n');return pin(p)
a=json.loads((D/'matching01/RESULT01.json').read_bytes());b=json.loads((D/'matching02/RESULT02.json').read_bytes());first=sorted(set(x['emitted_bytes'] for x in a['cells'] if x['function']=='0030E690'));second=sorted(set(x['emitted_bytes'] for x in b['cells']));assert first==[80] and second==[92]
old=D/'MATCHING_CLOSEOUT01.json';j=json.loads(old.read_bytes());row=next(x for x in j['per_function'] if x['entry']=='0030e690');bad=row['limit'];row['limit']='Draft1compiled80B;draft2compiled92B;originalwholebody88B. Differentload/register/control-blocklayout; bothwholebodymismatches. No trimming/patching/furthersearch.';row['draft_emitted_bytes']=[80,92];j['corrects_prior_closeout']=pin(old);j['correction_controller']=pin(__file__);j['status']='STOP_AFTER_TWO_DRAFTS_SOURCE_PROOF_SEPARATE_CORRECTED_SIZE_NOTE';j['limits'].append('Priorcloseout01proseincorrectlysaidbothdrafts80B. Actualsigned/pinnedcompilerresultsalwaysrecorded80Band92B;countsandstatusesunchanged. Originalsummaryandobjectsretained.')
corrected=put('MATCHING_CLOSEOUT02.json',j)
c=dict(schema='MKA_MATCHING_CLOSEOUT_EXPLICIT_CORRECTION_V1',status='PROSE_CORRECTION_ONLY_ACTUAL_RESULTS_UNCHANGED',prior=pin(old),corrected=corrected,actual_results=[pin(D/'matching01/RESULT01.json'),pin(D/'matching02/RESULT02.json')],old_claim=bad,proved_sizes=dict(original=88,draft1_all6=80,draft2_all6=92),unchanged='All24compileattempts/counts/statuses/object/source/contracthashes. No compilerfailureortrimmedcomparison. Nativeprefix/lifecycleprooffactsunchanged.',canonical_changes=0,builds=0)
correction=put('MATCHING_CLOSEOUT_CORRECTION02.json',c)
m=json.loads((D/'DELIVERY02.json').read_bytes());m['schema']='MKA_GAME_PLUGIN131_FINAL_DELIVERY_V3';m['status']='SEALED_WITH_EXPLICIT_SIZE_NOTE_CORRECTION';m['supersedes_manifest']=pin(D/'DELIVERY02.json');m['final_matching_summary']=corrected;m['matching_correction']=correction;m['metadata_publication']='Publishcorrectedcloseout02withcorrectionreceipt;priorcloseout01/DELIVERY02retainedashistory,notstandalonecurrentclaim.'
print(json.dumps(corrected,indent=2));print(json.dumps(correction,indent=2));print(json.dumps(put('DELIVERY03.json',m),indent=2))
