"""Fail-closed metadata validation for the noncatalogue AOT dispatch census."""
from pathlib import Path
import argparse,csv,hashlib,json,re,copy

def sha(path):
 with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def require(ok,why):
 if not ok:raise ValueError(why)
def expected_entries(root,inventory,rows):
 directory=root/'build/generated-aot/phase4-all';table=(directory/'table.cpp').read_text();require(sha(directory/'table.cpp')==inventory['entry_measurement']['table_sha256'],'stale_original_AOT_table')
 groups={'kUnits':('SLUS_214.10',0)};dynamic={r['name']for r in inventory['entry_measurement']['dynamic_window_inputs']}
 for name,base,span,group,count in re.findall(r'\{"([^"\n]+)",\s*0x([0-9a-fA-F]+)u,\s*0x([0-9a-fA-F]+)u,\s*\w+,\s*\d+u,\s*(\w+),\s*(\d+)u\}',table):groups[group]=(name+'.ovl',int(base,16))
 catalogue={(r['module'],int(r['address'],16))for r in rows};expected={};units=0;sources={};images={'SLUS_214.10':inventory['sources']['pinned_elf']['sha256']}
 for module in('GAMER.ovl','MOVIER.ovl'):images[module]=inventory['modules'][module]['source_ovl_sha256']
 for group,body in re.findall(r'const ps2::UnitInfo (\w+)\[\] = \{(.*?)\};',table,re.S):
  require(group in groups,'unknown_AOT_group');module,fixed=groups[group]
  for base,size,function,entry_map in re.findall(r'\{0x([0-9a-fA-F]+)u,\s*(\d+)u,\s*&(\w+),\s*(\w+)\}',body):
   source=directory/(function+'.cpp');text=source.read_text();sources[source.name]=sha(source);require(sources[source.name]==inventory['entry_measurement']['source_sha256'][source.name],'stale_original_AOT_unit')
   array=re.search(r'const std::uint16_t '+re.escape(entry_map)+r'\[(\d+)\] = \{(.*?)\};',text,re.S);require(array is not None,'missing_map');values=[int(v.strip().removesuffix('u'))for v in array[2].split(',')if v.strip()];require(len(values)==int(array[1])and len(values)*4==int(size),'map_extent')
   pairs=re.findall(r'case (\d+)u: goto L_([0-9a-fA-F]+);',text);targets={int(k):int(v,16)for k,v in pairs};require(len(targets)==len(pairs),'duplicate_switch')
   for offset,case in enumerate(values):
    if not case:continue
    pc=fixed+int(base,16)+offset*4;require(targets.get(case)==pc,'wrong_selected_target')
    if module[:-4]in dynamic or(module,pc)in catalogue:continue
    key=(module,f'{pc:08x}');require(key not in expected,'duplicate_source_entry');expected[key]=(units,offset,case,images.get(module))
   units+=1
 require(sources==inventory['entry_measurement']['source_sha256']and units==inventory['entry_measurement']['total_units'],'source_or_unit_omission')
 return expected

def validate_records(records,expected):
 pending=set(expected);counts={}
 for row in records:
  key=(row['module'],row['address']);require(key in pending,'missing_duplicate_extra_or_wrong_module_entry');pending.remove(key)
  require((row['AOT_source_unit'],row['entry_map_index'],row['selected_switch_case'],row['image_sha256'])==expected[key],'wrong_original_map_or_image_identity')
  require(row['function_count_credit_added']==0 and row['native_coverage'].startswith('OPEN'),'dispatch_target_false_function_or_native_credit')
  counts[row['classification']]=counts.get(row['classification'],0)+1
 require(not pending,'noncatalogue_original_entry_omission')
 return counts

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--fork',type=Path,required=True);ap.add_argument('--run',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();root=a.fork.resolve();out=a.out.resolve();require(out.drive.lower()=='d:','new_outputs_on_D');out.mkdir(parents=True,exist_ok=False)
 report=json.loads((a.run/'RUN_RECEIPT.json').read_text());require(report['native_completion']is False and report['native_credit_added']==0,'false_native_completion_or_credit')
 for path,value in report['inputs'].items():require(sha(path)==value,'stale_source_input:'+path)
 for path,value in report['outputs'].items():require(sha(path)==value,'stale_source_output:'+path)
 inventory=json.loads((root/'research/ledger/aot_coverage_inventory.json').read_text());catalogue=list(csv.DictReader((root/'research/ledger/functions.csv').open(encoding='utf-8',newline='')));expected=expected_entries(root,inventory,catalogue)
 path=a.run/'NONCATALOGUE_SOURCE_ENTRIES.jsonl'
 with path.open()as stream:counts=validate_records(map(json.loads,stream),expected)
 require(sum(counts.values())==report['noncatalogue_static_dispatch_entries'],'reported_dispatch_denominator_mismatch')
 with path.open()as stream:small=[json.loads(next(stream))for _ in range(20)]
 sample={(r['module'],r['address']):expected[(r['module'],r['address'])]for r in small};tests=[]
 for name,records in [('omission',small[1:]),('duplicate',small+[small[0]]),('wrong_module',[dict(small[0],module='OTHER.ovl')]+small[1:]),('wrong_image',[dict(small[0],image_sha256='0'*64)]+small[1:]),('wrong_map',[dict(small[0],selected_switch_case=0)]+small[1:]),('false_function_credit',[dict(small[0],function_count_credit_added=1)]+small[1:])]:
  try:validate_records(records,sample)
  except ValueError as error:tests.append({'case':name,'status':'REJECTED','reason':str(error)})
  else:raise ValueError('plant_accepted:'+name)
 # The normal verifier tests every real source pin before trusting the rows.
 altered=dict(report['inputs']);first=next(iter(altered));altered[first]='0'*64
 try:
  for p,v in altered.items():require(sha(p)==v,'stale_source_input:'+p)
 except ValueError as error:tests.append({'case':'stale_input','status':'REJECTED','reason':str(error)})
 else:raise ValueError('stale_input_plant_accepted')
 result={'schema':'mkar.known-AOT-entry-census-validation/v1','status':'SOURCE_LABEL_ACCOUNTING_AND_CONTROLS_PASS_NATIVE_COMPLETION_REFUSED','records_verified':sum(counts.values()),'classification_counts':counts,'negative_controls':tests,'input_report_sha256':sha(a.run/'RUN_RECEIPT.json'),'producer_sha256':sha(__file__),'native_credit_added':0};(out/'VALIDATION.json').write_text(json.dumps(result,indent=2));print(json.dumps({'records_verified':result['records_verified'],'negative_controls':len(tests),'native_credit_added':0}))
if __name__=='__main__':main()
