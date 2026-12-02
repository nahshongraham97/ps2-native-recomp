from pathlib import Path
import argparse,importlib.util,json,csv,copy,hashlib
ap=argparse.ArgumentParser();ap.add_argument('--fork',type=Path,required=True);ap.add_argument('--verifier',type=Path,required=True);ap.add_argument('--sample-run',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();out=a.out.resolve();assert out.drive.lower()=='d:';out.mkdir(exist_ok=False)
spec=importlib.util.spec_from_file_location('known_entry_validator',a.verifier);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
inv=json.loads((a.fork/'research/ledger/aot_coverage_inventory.json').read_text());catalogue=list(csv.DictReader((a.fork/'research/ledger/functions.csv').open(encoding='utf-8',newline='')));expected=v.expected_entries(a.fork,inv,catalogue)
with(a.sample_run/'NONCATALOGUE_SOURCE_ENTRIES.jsonl').open()as stream:sample=[json.loads(next(stream))for _ in range(20)]
subset={(r['module'],r['address']):expected[(r['module'],r['address'])]for r in sample};v.validate_records(sample,subset);tests=[]
for label,rows in [('omission',sample[:-1]),('duplicate',sample+[sample[0]]),('wrong_module',[dict(sample[0],module='OTHER.ovl')]+sample[1:]),('wrong_image',[dict(sample[0],image_sha256='0'*64)]+sample[1:]),('wrong_case',[dict(sample[0],selected_switch_case=0)]+sample[1:]),('wrong_map_index',[dict(sample[0],entry_map_index=sample[0]['entry_map_index']+1)]+sample[1:]),('invented_function_credit',[dict(sample[0],function_count_credit_added=1)]+sample[1:])]:
 try:v.validate_records(rows,subset)
 except ValueError as e:tests.append({'case':label,'status':'REJECTED','reason':str(e)})
 else:raise AssertionError(label+' accepted')
unit=a.fork/'build/generated-aot/phase4-all/unit_0003.cpp'
try:v.require(v.sha(unit)=='0'*64,'stale_original_AOT_unit')
except ValueError as e:tests.append({'case':'stale_original_unit_pin','status':'REJECTED','reason':str(e)})
else:raise AssertionError('stale pin accepted')
result={'schema':'mkar.known-entry-metadata-controls/v1','status':'METADATA_CONTROLS_PASS_NO_NATIVE_ADMISSION','actual_map_records_reconstructed':len(expected),'sample_records_validated':len(sample),'negative_controls':tests,'stale_historical_run_not_relabelled':True,'native_credit_added':0,'inputs':{str(p):v.sha(p)for p in(__file__,a.verifier,unit,a.sample_run/'RUN_RECEIPT.json')}};(out/'CONTROLS.json').write_text(json.dumps(result,indent=2));print(json.dumps({'controls':len(tests),'actual_map_records':len(expected),'native_credit_added':0}))
