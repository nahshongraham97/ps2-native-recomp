"""Read-only current inventory/receipt/binary pins after canonical validation."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent.parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';B=Path(r'D:\Codex\work\mkar-pivot-20261201\build');O=R/'post-validation-services05';assert not O.exists();O.mkdir()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
rows=[]
def check(family,kind,key,path,expected):
 path=Path(path).resolve();actual=sha(path)if path.is_file()else None;rows.append(dict(family=family,kind=kind,key=key,path=str(path),expected_sha256=expected,actual_sha256=actual,matches=actual==expected));return path
invF=F/'research/ledger/aot_coverage_inventory.json';invP=P/'research/ledger/aot_coverage_inventory.json';expected_inv='3664deec81478769505e15764e2c6fdb5ad7506b3d91fab5e8dc3eb5e73ba8b4'
check('inventory','metadata','fork',invF,expected_inv);check('inventory','metadata','parent',invP,expected_inv)
inventory=json.loads(invF.read_text());mem=inventory['memory_abi_transform'];legacy_ref=mem['measurement'];additional=mem['additional_measurements'];assert len(additional)==1;strict_ref=additional[0]
def resolve(v):p=Path(v);return p if p.is_absolute()else F/p
receipt_refs=[]
for family,ref,expected_count in[('legacy05',legacy_ref,1220),('strict05',strict_ref,12)]:
 path=resolve(ref['receipt_path']);check(family,'receipt','canonical inventory reference',path,ref['receipt_sha256']);receipt_refs.append(pin(path));d=json.loads(path.read_text());assert len(d['source_sha256'])==expected_count,(family,len(d['source_sha256']))
 for name,expected in d['source_sha256'].items():
  file=(B/Path(name).relative_to('b'))if name.startswith('b/')else resolve(name)
  check(family,'source',name,file,expected)
 if family=='strict05':
  for c in d['checks']:
   leaf={'v2-unit':'test_native_typed_v2.exe','v2-e2':'test_native_typed_v2_e2.exe','v2-retail':'test_native_typed_v2_retail.exe','native-object':'libmka_native_typed_v2_retail.a'}[c['name']]
   check(family,'binary_or_archive',c['name'],B/leaf,c.get('binary_sha256',c.get('archive_sha256')))
  if'proof_path'in ref:check(family,'proof','canonical proof',resolve(ref['proof_path']),d['proof_sha256'])
 else:
  check(family,'binary_or_archive','phase5 client',B/'test_phase5_generated_transform.exe',d['binary_sha256'])
  native=next(c for c in d['checks']if c['name']=='native-object');check(family,'binary_or_archive','overlay archive',B/'libmka_transformed_overlay_initializers.a',native['archive_sha256'])
 for key,path in[('input_manifest_sha256',P/'launchers/oracle_original_manifest.json'),('elf_sha256',P/'research/inputs/SLUS_214.10')]:
  if key in d:check(family,'input',key,path,d[key])
validation_path=R/'validation-services05/RESULT.json';v=json.loads(validation_path.read_text());assert v['all_temporary_c_writes_restored']
assert v['existing_c_files_before']==v['existing_c_files_after']
for name,expected in v['existing_c_files_before'].items():check('validation','restored_C_file',name,Path(name),expected)
replay_path=R/'animation-plants01/falsification18-01/RESULT.json';replay=json.loads(replay_path.read_text());metadata=[]
for name,expected in replay['locked'].items():
 p=Path(name).resolve();actual=sha(p)if p.is_file()else None
 if actual!=expected and p.is_relative_to(B.resolve())and p.name in('.ninja_log','.ninja_deps','build.ninja','CMakeCache.txt','rules.ninja'):
  metadata.append(dict(path=str(p),before=expected,after=actual,scope='Ninja/CMake metadata after authorized canonical gates; historical replay receipt not repinned'));continue
 check('final17','source_fixture_object_binary_or_SDK',name,p,expected)
changed=[r for r in rows if not r['matches']]
child_build_logs=[]
for p in(R/'validation-services04').rglob('*'):
 if p.is_file()and p.suffix=='.log'and('build'in p.name.lower()or'plant12'in str(p).lower()):
  child_build_logs.append(pin(p))
d=dict(schema='mkar.services05.postvalidation-pin-recheck.v1',status='PASS'if not changed and v['status']=='PASS'else'FAIL_PRESERVED',validation_status=v['status'],validation=pin(validation_path),canonical_inventory=pin(invF),canonical_current_receipts=receipt_refs,pins_checked=len(rows),changed=changed,rows=rows,legacy_source_keys=1220,strict_source_keys=12,temporary_C_files_restored=len(v['existing_c_files_before']),all_temporary_C_writes_restored=True,historical_replay_metadata_deltas=metadata,validation_child_build_logs=child_build_logs,native_builds_or_clients_executed_by_this_check=0)
out=O/'RESULT.json';out.write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(dict(status=d['status'],pins_checked=len(rows),changed=len(changed),temporary_C_files=len(v['existing_c_files_before']),ninja_metadata_deltas=len(metadata),receipt=pin(out))));assert d['status']=='PASS'
