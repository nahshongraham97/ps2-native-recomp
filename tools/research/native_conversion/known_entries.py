"""Read-only census of every pinned original AOT dispatch entry outside CSV.

Dispatch labels are not counted as additional functions. All source-entry roles
and native coverage remain explicit obligations; native completion fails closed.
"""
from pathlib import Path
import argparse,bisect,collections,csv,hashlib,importlib.util,json,os,re,struct,sys

def file_sha(path):
 with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--fork',required=True,type=Path);ap.add_argument('--out',required=True,type=Path);a=ap.parse_args();F=a.fork.resolve();P=F.parents[2];O=a.out.resolve();assert O.drive.lower()=='d:';O.mkdir(parents=True,exist_ok=False)
 sys.path[:0]=[str(F/'tools/research'),str(F/'tools/research/native_conversion')];import inventory as census;from evidence import elf_segments
 inputs=census.Inputs();inv=inputs.obj(F/'research/ledger/aot_coverage_inventory.json');catalogue=list(csv.DictReader(inputs.text(F/'research/ledger/functions.csv').splitlines()));catalogue_keys={(r['module'],int(r['address'],16))for r in catalogue};scoped_keys={(r['module'],int(r['address'],16))for r in catalogue if r['status']!='out-of-scope-stubbed'}
 inputs.read(__file__);inputs.read(F/'tools/research/native_conversion/inventory.py');inputs.read(F/'tools/research/aot_inventory.py');directory=F/'build/generated-aot/phase4-all';table=inputs.text(directory/'table.cpp');census.require(census.digest(table.encode())==inv['entry_measurement']['table_sha256'],'Pinned AOT table changed')
 groups={'kUnits':('SLUS_214.10',0)};dynamic_names={r['name']for r in inv['entry_measurement']['dynamic_window_inputs']}
 for name,base,span,group,count in re.findall(r'\{"([^"\n]+)",\s*0x([0-9a-fA-F]+)u,\s*0x([0-9a-fA-F]+)u,\s*\w+,\s*\d+u,\s*(\w+),\s*(\d+)u\}',table):
  census.require(group not in groups,'Duplicate registered group');groups[group]=(name+'.ovl',int(base,16))
 units=[];entries=[];source_hashes={};module_counts=collections.Counter();family_counts=collections.Counter();catalogue_covered=set();seen=set()
 for group,body in re.findall(r'const ps2::UnitInfo (\w+)\[\] = \{(.*?)\};',table,re.S):
  census.require(group in groups,'Unregistered actual AOT group');module,fixed=groups[group];dynamic=module[:-4]in dynamic_names
  for base,size,function,entry_map in re.findall(r'\{0x([0-9a-fA-F]+)u,\s*(\d+)u,\s*&(\w+),\s*(\w+)\}',body):
   source=directory/(function+'.cpp');text=inputs.text(source);source_hashes[source.name]=inputs.pins[str(source)];census.require(source_hashes[source.name]==inv['entry_measurement']['source_sha256'].get(source.name),'Stale pinned AOT source')
   start=fixed+int(base,16);size=int(size);array=re.search(r'const std::uint16_t '+re.escape(entry_map)+r'\[(\d+)\] = \{(.*?)\};',text,re.S);census.require(array is not None,'Missing actual entry map');values=[int(v.strip().removesuffix('u'))for v in array[2].split(',')if v.strip()];census.require(len(values)==int(array[1])and len(values)*4==size,'Actual entry map size changed')
   pairs=re.findall(r'case (\d+)u: goto L_([0-9a-fA-F]+);',text);targets={int(k):int(v,16)for k,v in pairs};census.require(len(targets)==len(pairs),'Duplicate actual switch case');idx=len(units);units.append({'module':module,'group':group,'source':str(source),'sha256':source_hashes[source.name],'begin':f'{start:08x}','size':size,'entry_map':entry_map,'nonzero_dispatch_entries':sum(bool(v)for v in values),'dynamic_reference_family':dynamic})
   for offset,case in enumerate(values):
    if not case:continue
    pc=start+4*offset;key=(module,pc);census.require(key not in seen and targets.get(case)==pc,'Duplicate/wrong module-qualified selected map/switch target');seen.add(key);module_counts[module]+=1
    if key in catalogue_keys:catalogue_covered.add(key);continue
    if dynamic:family_counts[module]+=1;continue
    entries.append((module,pc,idx,offset,case))
 census.require(source_hashes==inv['entry_measurement']['source_sha256']and len(units)==inv['entry_measurement']['total_units'],'Source set/unit denominator changed')
 print('Exact static noncatalogue dispatch records:',len(entries),flush=True)
 # Reuse the existing source-proved noncatalogue witness authority. It remains
 # a separate source role, never a function-count or ownership promotion.
 import measure_renderer_scope as scope_module
 scope=scope_module.measure_scope(P,F,ledger_rows=catalogue,bounded=True);outside={int(r['address'],16):r for r in scope['source_proved_starts_outside_in_scope_raw_catalogue_not_counted']};(O/'SOURCE_PROVED_EXTRA_STARTS.json').write_text(json.dumps({'scope_status':scope['result'],'entries':list(outside.values()),'pins':scope['pins'],'native_credit_added':0},indent=2))
 for name,pin in scope['pins'].items():
  prefix,relative=name.split('/',1);census.require(census.digest(inputs.read((F if prefix=='fork'else P)/relative))==pin['sha256'],'Scope witness changed')
 export=P/'research/runs/ghidra-function-coverage-20261118/export-20261118-230132-1875-18160';body_path=export/'function-bodies.tsv';body_rows=list(csv.DictReader(inputs.text(body_path).splitlines(),delimiter='\t'));range_starts=collections.defaultdict(list)
 for r in body_rows:range_starts[int(r['start'],16)].append({'entry':r['entry'].lower(),'begin':r['start'].lower(),'end_exclusive':f'{int(r["end"],16)+1:08x}'})
 images={};raw_image=inputs.read(P/'research/inputs/SLUS_214.10');census.require(census.digest(raw_image)==inv['sources']['pinned_elf']['sha256'],'Original ELF image changed');segments=elf_segments(raw_image);images['SLUS_214.10']=(raw_image,segments,census.digest(raw_image))
 for module in('MOVIER.ovl','GAMER.ovl'):
  raw=inputs.read(P/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon'/module);census.require(census.digest(raw)==inv['modules'][module]['source_ovl_sha256'],'Original MWo3 image changed');header=struct.unpack_from('<16I',raw);census.require(raw[:4]==b'MWo3'and 64+header[3]+header[4]==len(raw),'Original MWo3 mapping invalid');images[module]=(raw,[dict(vaddr=header[2],file_offset=0,file_size=len(raw),memory_size=len(raw))],census.digest(raw))
 def original(pc,module):
  if module not in images:return None
  raw,segs,digest=images[module];found=[s for s in segs if s['vaddr']<=pc and pc+4<=s['vaddr']+s['file_size']]
  if len(found)!=1:return None
  off=found[0]['file_offset']+pc-found[0]['vaddr'];return off,raw[off:off+4]
 extras_main={pc for m,pc,*_ in entries if m=='SLUS_214.10'};listed={};direct=collections.defaultdict(list);listing_path=export/'instructions.tsv';inputs.read(listing_path)
 with listing_path.open(encoding='utf-8')as stream:
  for row in csv.DictReader(stream,delimiter='\t'):
   pc=int(row['address'],16);data=bytes.fromhex(row['bytes']);matched=original(pc,'SLUS_214.10')
   if pc in extras_main:
    listed[pc]={'function_entry':row['function_entry'].lower(),'flow_type':row['flow_type'],'in_delay_slot':row['in_delay_slot']=='true','original_word_joined':matched is not None and matched[1]==data}
   if matched is None or data!=matched[1]or len(data)!=4:continue
   word=int.from_bytes(data,'little');op=word>>26;target=None;kind=None
   if op in(2,3):target=((pc+4)&0xf0000000)|((word&0x3ffffff)<<2);kind='direct_JAL_target'if op==3 else'direct_J_target'
   if target in extras_main:direct[target].append({'source_pc':f'{pc:08x}','word_le':f'{word:08x}','listed_owner':row['function_entry'].lower(),'kind':kind})
 counts=collections.Counter();rows_path=O/'NONCATALOGUE_SOURCE_ENTRIES.jsonl'
 with rows_path.open('w',encoding='utf-8',newline='\n')as stream:
  for module,pc,unit,index,case in entries:
   own=listed.get(pc)if module=='SLUS_214.10'else None;ranges=range_starts.get(pc,[])if module=='SLUS_214.10'else[];proved=outside.get(pc)if module=='SLUS_214.10'else None
   role='unclassified_AOT_dispatch_target_not_proved_function'
   if own and own['original_word_joined']:role='original_listed_owned_instruction_label_not_independent_function'
   if ranges:role='original_nonprimary_body_range_start_or_fragment'
   if direct.get(pc)and module=='SLUS_214.10'and any(e['kind']=='direct_JAL_target'for e in direct[pc]):role='original_listed_direct_call_target_entry_ABI_unclassified'
   if proved:role='existing_individually_source_proved_extra_start_ABI_native_coverage_open'
   counts[(module,role)]+=1;word=original(pc,module);image_sha=images[module][2]if module in images else None
   record={'module':module,'image_sha256':image_sha,'address':f'{pc:08x}','AOT_source_unit':unit,'entry_map_index':index,'selected_switch_case':case,'classification':role,'original_file_offset':word[0]if word else None,'original_word_bytes':word[1].hex()if word else None,'listing_metadata':own,'body_ranges_starting_here':ranges,'direct_original_transfer_evidence':direct.get(pc,[])if module=='SLUS_214.10'else[],'existing_source_proved_witness':proved,'native_coverage':'OPEN; source role/entry ABI or containing function/resume coverage requires proof','function_count_credit_added':0}
   stream.write(json.dumps(record,separators=(',',':'))+'\n')
 for path,expected in inputs.pins.items():census.require(census.sha(path)==expected,'Input changed while scanning:'+path)
 report={'schema':'mkar.known-AOT-source-entry-obligations/v1','status':'ALL_PINNED_AOT_MAP_ENTRIES_ACCOUNTED_NATIVE_COMPLETION_REFUSED','scope':'Known selected AOT dispatch targets only; not an original-function count or complete producer/consumer inventory','catalogue_denominator_unchanged':True,'catalogue_in_scope_raw':len(scoped_keys),'catalogue_dispatch_entries_covered_including_excluded':len(catalogue_covered),'catalogue_in_scope_dispatch_entries_covered':len(catalogue_covered&scoped_keys),'catalogue_excluded_dispatch_entries_covered':len(catalogue_covered-scoped_keys),'all_nonzero_dispatch_entries':sum(module_counts.values()),'module_dispatch_counts':dict(module_counts),'noncatalogue_static_dispatch_entries':len(entries),'existing_dynamic_reference_entries_separate':dict(family_counts),'classification_counts':[{'module':m,'classification':r,'count':n}for(m,r),n in sorted(counts.items())],'units':units,'inputs':inputs.pins,'outputs':{str(p):file_sha(p)for p in(rows_path,O/'SOURCE_PROVED_EXTRA_STARTS.json')},'native_completion':False,'native_credit_added':0,'open_obligations':['Unclassified dispatch label versus function/alternate-call/resume-entry roles','Native whole-function coverage including original noncontiguous fragments','Distinct unknown dynamic/service producer and consumer inventories remain OPEN']}
 (O/'RUN_RECEIPT.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:report[k]for k in('all_nonzero_dispatch_entries','noncatalogue_static_dispatch_entries','native_completion')}))
if __name__=='__main__':main()
