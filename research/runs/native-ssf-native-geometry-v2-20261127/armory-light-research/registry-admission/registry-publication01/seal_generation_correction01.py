"""Append-only factual correction; inspect existing outputs/logs, never run generators."""
from pathlib import Path
import hashlib,json,re,subprocess
O=Path(__file__).resolve().parent;R=O.parent;B=R/'build';Q=Path(r'D:\Codex\work\mkar-native-queue-completion-20261201');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
H=lambda b:hashlib.sha256(b).hexdigest()
def pin(p):p=Path(p);v=p.read_bytes();return dict(path=str(p),bytes=len(v),sha256=H(v))
def read(p):return json.loads(Path(p).read_bytes())
def save(name,value):p=O/name;assert not p.exists();p.write_text(json.dumps(value,indent=2)+'\n',newline='\n');return pin(p)
logs=sorted(O.glob('*/BUILD.stdout.log'));assert {p.parent.name for p in logs}=={'focused-01','baseline-after01','all-01','all-02'}
occurrences=[];non_generating=[];unknown=[];forbidden=[]
for path in logs:
 for number,line in enumerate(path.read_text(errors='replace').splitlines(),1):
  if not re.match(r'^\[\d+/\d+\]',line):continue
  recipe=re.sub(r'^\[\d+/\d+\]\s*','',line);scripts=re.findall(r'[\\/]([A-Za-z0-9_]+\.py)',recipe)
  if any(name in recipe for name in('hydrate_retail_inputs.py','reproduce_aot_pipeline.py','generate_ledgers.py')):forbidden.append(dict(log=str(path),line=number,recipe=recipe))
  if re.search(r'&&\s+[^\r\n]*[\\/]native_typed_recomp\.exe\s',recipe):kind='native_typed_recomp'
  elif scripts==['transform_generated_units.py'] and '--out-dir'in recipe:
   kind='overlay_transform'if 'overlay_initializer_contract.json'in recipe else'index_transform'if'index_selection_contract.json'in recipe else'UNKNOWN_TRANSFORM'
  elif scripts==['generate_stack_reference_slices.py']:kind='stack_reference'
  elif scripts==['check_acceptance.py']and'--audit-cpu-raster'in recipe:
   non_generating.append(dict(log=pin(path),line=number,recipe=recipe,kind='read_only_cpu_raster_audit'));continue
  elif scripts:unknown.append(dict(log=str(path),line=number,recipe=recipe));continue
  elif re.search(r'[\\/](?:eerecomp|vurecomp)(?:\.exe)?["\s]',recipe) and not re.search(r'(?: -c | -o |llvm-ar|llvm-ranlib)',recipe):forbidden.append(dict(log=str(path),line=number,recipe=recipe));continue
  else:continue
  assert kind!='UNKNOWN_TRANSFORM';occurrences.append(dict(kind=kind,log=pin(path),line=number,recipe=recipe,recipe_sha256=H(recipe.encode())))
assert not unknown and not forbidden,(unknown,forbidden)
assert len(occurrences)==7 and sum(x['kind']=='native_typed_recomp'for x in occurrences)==4
unique={x['recipe_sha256']:dict(kind=x['kind'],recipe=x['recipe'],recipe_sha256=x['recipe_sha256'])for x in occurrences};assert len(unique)==4
# Verify retained retail AOT inputs against actual inventory; no fresh generation.
invpath=P/'research/ledger/aot_coverage_inventory.json';inv=read(invpath);generated=P/inv['sources']['reproduced_table_cpp']['rel_path'];unitroot=generated.parent;units=[]
for name,h in inv['entry_measurement']['source_sha256'].items():
 x=pin(unitroot/name);assert x['sha256']==h;units.append(x)
assert len(units)==395 and pin(generated)['sha256']==inv['entry_measurement']['table_sha256']==inv['sources']['reproduced_table_cpp']['sha256']
assert {p.name for p in unitroot.glob('*.cpp')}==set(inv['entry_measurement']['source_sha256'])|{'table.cpp'}
assert pin(P/'research/inputs/SLUS_214.10')['sha256']==inv['sources']['pinned_elf']['sha256']
vu=P/inv['sources']['reproduced_vu1_table_cpp']['rel_path'];assert pin(vu)['sha256']==inv['sources']['reproduced_vu1_table_cpp']['sha256']
recomp=[]
for name in subprocess.check_output(['git','ls-files','recomp'],cwd=F,text=True).splitlines():
 path=F/name;assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+name],cwd=F);recomp.append(pin(path))
# Exact current declared output families from four observed recipe destinations.
output_dirs={'native_typed_recomp':B/'native-typed-retail-0ecedd02076d69600b5d7a21210ea6ebfa9eebab69559492e88942ce9b37cb77','overlay_transform':B/'native-overlay-initializers','index_transform':B/'native-index-selection','stack_reference':B/'generated-stack-reference'}
output_rows=[]
for kind,directory in output_dirs.items():
 assert directory.resolve().is_relative_to(Path(r'D:\Codex').resolve())
 for path in sorted(directory.iterdir()):
  if not path.is_file():continue
  assert path.suffix in('.cpp','.hpp','.json'),('Unexpected direct output',path)
  relative=path.relative_to(B);old=Q/'build'/relative
  oldpin=pin(old)if old.is_file()else None
  output_rows.append(dict(kind=kind,current=pin(path),old_Q=oldpin,byte_identical_to_old_Q=None if oldpin is None else oldpin['sha256']==pin(path)['sha256']))
assert len(output_rows)==27
scripts=[F/'tools/research/transform_generated_units.py',F/'tools/research/generate_stack_reference_slices.py',F/'tools/research/native_build_paths.py']
inputs=[P/'research/inputs/SLUS_214.10',P/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon/SLUS_214.10',F/'recomp/overlay_initializer_contract.json',F/'recomp/index_selection_contract.json',F/'build/oracle-telemetry/stack-frame-analysis-current/SLICES.json']
plan=read(O/'EXECUTED_PLAN01.json');tools=[pin(B/'native_typed_recomp.exe'),plan['tools']['compiler'],pin(Path(r'C:\Python315\python.exe'))]
for x in tools:assert pin(x['path'])==x
input_output=save('GENERATION_INPUT_OUTPUT_PINS01.json',dict(schema='mkar.registry-generation.input-output-pins.v1',scripts=[pin(p)for p in scripts],recomp_head_unchanged=recomp,executables=tools,explicit_inputs=[pin(p)for p in inputs],retained_AOT_units=units,retained_AOT_table=pin(generated),retained_VU_table=pin(vu),current_generated_outputs=output_rows,old_Q_build_comparison='Existing frozen Q/build direct counterpart by identical relative path only; no path guessing, regeneration or replacement.',counts=dict(retained_AOT_units=len(units),generated_outputs=len(output_rows),old_Q_counterparts=sum(x['old_Q']is not None for x in output_rows),old_Q_byte_identical=sum(x['byte_identical_to_old_Q']is True for x in output_rows))))
fail_log=O/'ledger-review01/AUDIT_EXECUTION01.log';assert fail_log.is_file() and b'Baseline executed forbidden generation'in fail_log.read_bytes();assert not(O/'prototype-refresh01').exists()
failed=save('FAILED_AUDIT_GUARD_RECEIPT01.json',dict(status='PRESERVED_GUARD_REFUSAL_BEFORE_AUDITS_OR_METADATA',controller=pin(O/'refresh_prototypes_audit_only01.py'),log=pin(fail_log),reason='Initial refresh incorrectly asserted blanket absence of native/reference output generation in baseline. Actual historical recipes discovered. No audit/compiler/metadata action was executed before this guard refusal.',original_result_rewritten=False,audit_runs=0,compiler_runs_by_failed_attempt=0,canonical_writes=0))
correction=save('GENERATION_SCOPE_CORRECTION01.json',dict(schema='mkar.registry-generation.scope-correction.v1',status='FACTUAL_SCOPE_CORRECTION_LIMITED_D_OUTPUT_REGENERATION_OBSERVED',controller=pin(__file__),corrected_claim='Prior blanket no-generation/generator_runs0 description of registry publication build is FALSE. Raw prior records remain unchanged and superseded only in this scope.',accurate_scope='Retained full395 retail AOT units/table, originalELF and VUtable remain byte-identical to inventory. Existing CMake regenerated limited native typed output, two transformed prototype outputs/selftests and test-only stack references on D. This is not hydration or full retail AOT/VU regeneration.',user_skipped_scripts=['hydrate_retail_inputs.py','reproduce_aot_pipeline.py','generate_ledgers.py'],user_skipped_script_invocations_found=0,full_retail_AOT_or_VU_generator_invocations_found=0,observed_generator_occurrences=occurrences,exact_recipe_allowlist=list(unique.values()),other_script_actions=non_generating,input_output_pins=input_output,failed_audit_guard=failed,counts=dict(actual_generator_invocations=len(occurrences),unique_generator_recipes=len(unique),native_typed_invocations=4,overlay_transform_invocations=1,index_transform_invocations=1,stack_reference_invocations=1,retained_AOT_units=395,retained_AOT_table=1,output_files=27),limits=['Absence of full AOT/VU regeneration established for actual logged build-command surface plus immutable input hashes, not a whole-machine process-history proof.','Output-byte identity does not imply generator was skipped; actual recipes establish it ran.','Only existing baseline recipes are described. Correction performs no generator/build/compile/native execution, no source/ledger/input modification.','Original failed all01 and prior generation-count claims retained; no failures overwritten.','No ownership/transformed/native credit changes or world implementation admission.']))
files=[correction,input_output,failed,pin(fail_log),pin(O/'refresh_prototypes_audit_only01.py'),pin(__file__)]
print(json.dumps(save('GENERATION_CORRECTION_DELIVERY.json',dict(status='READY_AUTHORED_CORRECTION_ALLOWLIST_ONLY',authoritative_correction=correction,publish_files=files,raw_generated_sources_and_binaries_excluded=True,recursive_reference_following=False))))
