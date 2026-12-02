"""Module-qualified strict overlay proof/receipt gate; no ownership/native credit.

Source and artifact pins are rechecked, actual symbol binaries are rerun, and
all nonpassing E2 functions are excluded as whole source-ABI obligations.
"""
from __future__ import annotations
import argparse,csv,hashlib,importlib.util,json,os,re,subprocess,sys,tempfile
from pathlib import Path
if __package__:
 from . import evidence as e,overlay_symbol_audit as a,overlay_source_memory_audit as semantic
 from .source_memory_audit import NATIVE_FIELD_REF_ERROR_UNDEFS,inspect_field_ref
 from .frame_leaf_gate import archive_member,coff_normalized_object
else:
 import evidence as e,overlay_symbol_audit as a,overlay_source_memory_audit as semantic
 from source_memory_audit import NATIVE_FIELD_REF_ERROR_UNDEFS,inspect_field_ref
 from frame_leaf_gate import archive_member,coff_normalized_object

SCHEMA='native_typed_v2_stage_b_overlay_v1'
REQUIRED_SOURCE_FILES=(
 'CMakeLists.txt','cmake/native_typed.cmake','cmake/native_typed_catalogue.cmake','cmake/native_typed_regression.cmake',
 'recomp/native_typed_v2.cpp','recomp/native_typed_v2.hpp','recomp/native_typed_v2_main.cpp',
 'recomp/native_typed_v2_overlay_main.cpp','recomp/native_source_boundary_contracts.hpp',
 'recomp/native_closure_codegen.cpp','recomp/native_closure_codegen.hpp','recomp/native_typed_ir.hpp',
 'recomp/native_typed_codegen.hpp','recomp/r5900.cpp','recomp/r5900.hpp','recomp/snr2.cpp','recomp/snr2.hpp',
 'recomp/elf.cpp','recomp/elf.hpp','runtime/include/ps2/os.hpp','runtime/include/ps2/fpu.hpp',
 'runtime/src/memory.cpp','runtime/include/ps2/memory.hpp','runtime/src/dmac.cpp',
 'tools/research/verify_native_typed_v2.py','tools/research/aot_inventory.py','tools/research/native_conversion/overlay_proof.py',
 'tools/research/native_conversion/evidence.py','tools/research/native_conversion/census.py',
 'tools/research/native_conversion/overlay.py','tools/research/native_conversion/e2.py',
 'tools/research/native_conversion/verify_overlay.py','tools/research/native_conversion/verify_e2.py',
 'tools/research/native_conversion/overlay_symbol_audit.py','tools/research/native_conversion/overlay_source_memory_audit.py',
 'tools/research/native_conversion/source_memory_audit.py','tools/research/native_conversion/audit_native_readonly.py',
 'tools/research/native_conversion/native_storage_contracts.py',
 'tools/research/native_conversion/frame_leaf_gate.py','tools/research/native_conversion/admission_gate.py',
 'tools/research/native_conversion/mechanical_evidence.py',
 'tests/test_native_typed_v2_e2.cpp','tests/test_native_typed_v2_alias.cpp',
 'tests/test_native_typed_v2_branch.cpp','tests/test_native_typed_v2_field_lifetime.cpp',
 'tests/test_native_typed_v2_source_roles.cpp',
)

def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def require(value,why):e.require(value,why)
def sha(path):return e.sha_bytes(Path(path).read_bytes())
def pin(path):return e.pin(path)
def verify_pins(pins):
 require(isinstance(pins,list)and pins,'missing_required_pin_list');paths=[]
 for item in pins:
  require(set(item)>={'path','sha256'},'malformed_pin');p=Path(item['path']);require(p.is_file()and sha(p)==item['sha256'],'stale_pin:'+str(p));paths.append(str(p.resolve()))
 require(len(paths)==len(set(paths)),'duplicate_pin_identity')

def static_projection(document):
    # This is the only mutable output subtree admitted after publication.
    # Preserve every static/module/image/AOT/family/catalogue field exactly.
    return {key:value for key,value in document.items()if key!='memory_abi_transform'}

def verify_static_snapshot(root,snapshot,expected_sha):
    require(Path(snapshot).is_file()and sha(snapshot)==expected_sha,'immutable_static_input_snapshot_changed')
    current=root/'research/ledger/aot_coverage_inventory.json'
    require(static_projection(load(current))==static_projection(load(snapshot)),'current_static_module_image_AOT_or_catalogue_projection_changed')
    return load(snapshot)

def original_images(parent,module,image_path,resident_path,static_snapshot):
    original_manifest=parent/'launchers/oracle_original_manifest.json';original=load(original_manifest)
    resident_key='games/mkarmageddon/disc/SLUS_214.10'
    require(resident_key in original,'original_resident_manifest_entry_missing')
    require(sha(resident_path)==original[resident_key]['sha256'],'original_resident_ELF_identity')
    static=load(static_snapshot)
    require(module in static['modules']and str(static['modules'][module].get('format','')).startswith('MWo3'),'static_original_MWo3_module_binding_missing')
    require(sha(image_path)==static['modules'][module]['source_ovl_sha256'],'static_original_MWo3_image_identity')
    return original_manifest,original


def catalogue_projection(rows):
    # The generator consumes ordered entry identity; analysis/accounting consumes
    # module, descriptor kind and explicit exclusion policy. Credit/evidence,
    # symbols and owner/prototype columns do not choose emitted functions.
    return [(r['module'],r['address'],r.get('catalogue_kind',''),r['status']=='out-of-scope-stubbed')for r in rows]

def read_catalogue(path):
    return list(csv.DictReader(Path(path).open(encoding='utf-8',newline='')))

def verify_catalogue_snapshot(root,snapshot,expected_sha):
    require(Path(snapshot).is_file()and sha(snapshot)==expected_sha,'immutable_catalogue_input_snapshot_changed')
    require(catalogue_projection(read_catalogue(root/'research/ledger/functions.csv'))==catalogue_projection(read_catalogue(snapshot)),
            'current_catalogue_module_entry_descriptor_or_exclusion_policy_changed')
    return read_catalogue(snapshot)

def verified_rows(root,analysis_path,e2_path,module,static_snapshot,catalogue_snapshot):
 analysis=load(analysis_path/'RUN_RECEIPT.json');measurement=load(e2_path/'E2_RECEIPT.json')
 historical=dict(analysis,inputs=dict(analysis['inputs']))
 for relative,snapshot,verify in [('research/ledger/aot_coverage_inventory.json',static_snapshot,verify_static_snapshot),
                               ('research/ledger/functions.csv',catalogue_snapshot,verify_catalogue_snapshot)]:
  current=str((root/relative).resolve());expected=analysis['inputs'].get(current)
  require(expected is not None,'analysis_input_pin_missing:'+relative)
  verify(root,snapshot,expected)
  # Retain exact old bytes and hash. Validate only the explicit consumed
  # static projection against current generated ledger outputs.
  del historical['inputs'][current];historical['inputs'][str(Path(snapshot).resolve())]=expected
 a.verify_receipt_pins(historical);a.verify_receipt_pins(measurement)
 rows=[json.loads(line)for line in(analysis_path/'overlay_conversion_rows.jsonl').read_text().splitlines()]
 catalogue=read_catalogue(catalogue_snapshot)
 expected={(r['module'],r['address'].lower())for r in catalogue if r['module']in analysis['modules']and r['status']!='out-of-scope-stubbed'}
 require(len(rows)==len(expected)and {(r['module'],r['address'])for r in rows}==expected,'full_module_catalogue_omission_extra_or_duplicate')
 require(len({(r['module'],r['image_sha256'],r['address'])for r in rows})==len(rows),'duplicate_image_qualified_catalogue_entry')
 cache={}
 for row in rows:
  module_meta=analysis['modules'][row['module']];raw=cache.setdefault(row['module'],Path(module_meta['image_path']).read_bytes())
  require(e.sha_bytes(raw)==row['image_sha256'],'original_raw_module_changed')
  header,segments=semantic.mwo3_segments(raw);body=row['original_bytes'];start=int(body['begin'],16);end=int(body['end_exclusive'],16);offset=body['file_offset']
  require(start==int(row['address'],16)and offset==start-header[2]and 64<=offset<offset+end-start<=len(raw),'original_module_entry_byte_range_mapping')
  require(e.sha_bytes(raw[offset:offset+end-start])==body['sha256'],'original_function_byte_identity_changed')
  source=row['aot_entry'];unit=Path(source['source']);require(sha(unit)==source['source_sha256'],'original_AOT_source_changed')
  text=unit.read_text();target=re.search(r'case '+str(source['switch_case'])+r'u: goto L_([0-9a-fA-F]+);',text)
  require(target is not None and int(target[1],16)==start,'original_AOT_selected_switch_target_changed')
  table=re.search(r'const std::uint16_t '+re.escape(source['entry_map'])+r'\[\d+\] = \{(.*?)\};',text,re.S)
  require(table is not None,'original_AOT_entry_map_missing');values=[int(v.strip().removesuffix('u'))for v in table[1].split(',')if v.strip()]
  require(values[source['map_index']]==source['switch_case'],'original_AOT_selected_entry_map_changed')
  require(row['analysis_status']in('typed_analysis_pass','typed_analysis_refused'),'missing_analysis_disposition')
  require(row['image_sha256']==analysis['modules'][row['module']]['image_sha256'],'wrong_image_namespace')
 passed=[r for r in rows if r['analysis_status']=='typed_analysis_pass']
 full_matrix=load(e2_path/'FUNCTION_MATRIX.json')
 require(measurement['candidate_functions']==len(passed)and measurement['comparison_observations']==len(measurement['observations']),'global_E2_cohort_omission_or_extra')
 require(measurement['observations_passed']==sum(o['exit_code']==0 for o in measurement['observations'])and measurement['observations_refused_or_failed']==sum(o['exit_code']!=0 for o in measurement['observations']),'global_E2_outcome_count_mismatch')
 partitions={}
 for current in sorted({r['module']for r in passed}):
  selected=[r for r in passed if r['module']==current];matrix=[r for r in full_matrix if r['module']==current]
  observations=[r for r in measurement['observations']if r['module']==current]
  sub=dict(measurement,observations=observations,candidate_functions=len(selected),comparison_observations=len(observations),
      observations_refused_or_failed=sum(o['exit_code']!=0 for o in observations),unverified_candidate_functions=sum(r['E2_membership']=='unverified'for r in matrix),
      constructed_all_measured_modes_pass=sum(r['E2_membership']!='unverified'for r in matrix))
  binary=e2_path/current.removesuffix('.ovl')/'overlay_e2.exe'
  checked=a.validate_e2_matrix(matrix,selected,sub,analysis_path/'RUN_RECEIPT.json',binary)
  partitions[current]=(selected,matrix,checked)
 require(sum(len(v[1])for v in partitions.values())==len(full_matrix),'E2_matrix_unknown_module_or_omitted_partition')
 require(sum(v[2]['comparison_observations']for v in partitions.values())==len(measurement['observations']),'E2_observation_unknown_module_or_omitted_partition')
 require(measurement['unverified_candidate_functions']==sum(len(v[2]['unverified_functions'])for v in partitions.values())and measurement['constructed_all_measured_modes_pass']==sum(v[2]['constructed_all_measured_modes_pass']for v in partitions.values()),'global_E2_membership_count_mismatch')
 require(module in partitions,'empty_overlay_typed_cohort')
 selected,matrix,model=partitions[module];bad={r['native_name']for r in matrix if r['E2_membership']=='unverified'}
 return rows,selected,matrix,bad,analysis,measurement,model

def allowed_error_symbols(header):
 field=inspect_field_ref(header)
 require(not field['issues'],'unproved_field_borrow_error_support')
 return NATIVE_FIELD_REF_ERROR_UNDEFS if field['error_support_allowed']else frozenset()

def candidate_functions(rows,matrix,bad):
 require(bad=={r['native_name']for r in matrix if r['E2_membership']=='unverified'},'E2_nonpass_set_changed')
 eligible=[r for r in rows if r['native_name']not in bad]
 names={r['native_name']for r in eligible}
 require(all(a.canonical_name(r['module'],callee)in names for r in eligible for callee in r['referenced_callees']),'unverified_or_cross_module_callee_required')
 return [{'module':r['module'],'image_sha256':r['image_sha256'],'address':r['address'],'native_name':r['native_name']}for r in eligible]

def artifact(root,value):
 path=Path(value).resolve();require(path.is_relative_to(root.resolve())and path.is_file(),'overlay_artifact_escaped_sealed_root');return path

def binary_check(argv,out,label):
 env=dict(os.environ,TMP=str(out/'temp'),TEMP=str(out/'temp'),TMPDIR=str(out/'temp'))
 try:p=subprocess.run([str(x)for x in argv],cwd=out,env=env,capture_output=True,text=True,timeout=20)
 except subprocess.TimeoutExpired:raise ValueError('actual_tool_timeout:'+label)
 require(p.returncode==0,'actual_tool_failed:'+label+':'+p.stdout+p.stderr)
 return p.stdout

def exact_object_identity(fresh,admitted):
    require(coff_normalized_object(fresh)==coff_normalized_object(admitted),
            'admitted_COFF_differs_from_fresh_source_code_data_symbols_or_relocations')

def verify_archive_source(root,proof,artroot,source,archive,analysis):
    # The actual approved source pathname/flags/includes are recompiled. Only
    # the COFF TimeDateStamp is normalized; immutable data and relocations are
    # compared too. This rejects stale same-symbol bodies independently of nm.
    cache=(Path(proof['common_build'])/'CMakeCache.txt').read_text()
    def tool(key):
        match=re.search(r'^'+key+r':[^=]+=(.+)$',cache,re.M);require(match is not None,'missing_canonical_build_tool:'+key)
        return Path(match[1]).resolve()
    cc=tool('CMAKE_CXX_COMPILER');ar=tool('CMAKE_AR');nm=tool('CMAKE_NM')
    require(str(cc)==proof['compiler']and sha(cc)==proof['compiler_sha256'],'canonical_compiler_identity_changed')
    require(str(ar)==proof['ar']and sha(ar)==proof['ar_sha256'],'canonical_archiver_identity_changed')
    require(str(nm)==proof['nm']and sha(nm)==proof['nm_sha256'],'canonical_nm_identity_changed')
    require(analysis['inputs'].get(str(cc))==sha(cc),'fresh_compiler_not_bound_to_actual_analysis_toolchain')
    names=binary_check([ar,'t',archive],artroot,'actual_archive_members').splitlines()
    require(names==['subset.o'],'unexpected_extra_or_wrong_archive_member')
    admitted=archive_member(archive.read_bytes(),'subset.o')
    temp=(artroot/'temp').resolve();require(temp.drive.lower()=='d:'and temp.is_relative_to(artroot),'unsafe_fresh_compile_temp')
    with tempfile.TemporaryDirectory(prefix='source-object-',dir=temp)as scratch:
        work=Path(scratch).resolve();require(work.is_relative_to(temp),'fresh_compile_output_escaped_task_temp')
        output=work/'fresh.o'
        argv=[cc,'-std=c++23','-O1','-Wall','-Wextra','-Werror','-I',artroot,'-I',root/'runtime/include','-c',source,'-o',output]
        env=dict(os.environ,TMP=str(work),TEMP=str(work),TMPDIR=str(work),PATH=str(cc.parent)+os.pathsep+os.environ.get('PATH',''))
        process=subprocess.run([str(v)for v in argv],cwd=artroot,env=env,capture_output=True,text=True,timeout=60)
        require(process.returncode==0,'fresh_actual_subset_source_compile_failed:'+process.stdout+process.stderr)
        exact_object_identity(output.read_bytes(),admitted)
    return {'status':'PASS','normalization':'COFF header TimeDateStamp bytes4:8 only','all_other_object_bytes_equal':True,'archive_members':names}

def validate_bundle(root,bundle_path,expected_functions=None):
 """Read-only ledger gate; pending/partial producer documents never pass."""
 proof=load(bundle_path)
 require(proof.get('schema')==SCHEMA+'_proof'and proof.get('status')=='PASS','overlay_proof_schema_or_status')
 return _validate_proof_document(root,proof,expected_functions)

def _validate_proof_document(root,proof,expected_functions=None):
 from verify_native_typed_v2 import FORBIDDEN_STAGE_B_TOKENS
 verify_pins(proof['pins']);verify_pins(proof['source_pins'])
 require(proof['forbidden_tokens']==list(FORBIDDEN_STAGE_B_TOKENS),'strict_forbidden_set_changed')
 verify_common_receipt(root,proof)
 require(proof['source_root']==str(root.resolve()),'wrong_canonical_source_root')
 require(sha(proof['static_inventory_snapshot'])==proof['static_inventory_snapshot_sha256'],'static_snapshot_field_mismatch')
 require(sha(proof['catalogue_snapshot'])==proof['catalogue_snapshot_sha256'],'catalogue_snapshot_field_mismatch')
 require(proof['module']in load(proof['static_inventory_snapshot'])['modules'],'unproved_static_module_identity')
 canonical={row['path']:row['sha256']for row in proof['source_pins']}
 require(all(str((root/rel).resolve())in canonical for rel in REQUIRED_SOURCE_FILES),'required_overlay_compiler_or_validator_source_omitted')
 require(proof.get('original_game_state_comparisons')==0 and proof.get('native_credit_added')==0,'overlay_scope_or_native_credit_false_claim')
 analysis_path=Path(proof['analysis_run']);e2_path=Path(proof['e2_run']);module=proof['module']
 all_rows,rows,matrix,bad,analysis,measurement,measured=verified_rows(root,analysis_path,e2_path,module,proof['static_inventory_snapshot'],proof['catalogue_snapshot'])
 expected=candidate_functions(rows,matrix,bad);require(expected,'empty_verified_overlay_function_set')
 require(proof['functions']==expected and (expected_functions is None or expected_functions==expected),'credited_module_function_list_differs_from_all_measured_closed_subset')
 require(proof['unverified_functions']==[r for r in matrix if r['E2_membership']=='unverified'],'hidden_E2_nonpass_or_changed_source_ABI_precondition')
 image=Path(analysis['modules'][module]['image_path']);image_sha=analysis['modules'][module]['image_sha256']
 invocation=[c for c in analysis['commands']if c['name']==module.removesuffix('.ovl')];require(len(invocation)==1 and len(invocation[0]['argv'])==8,'resident_qualified_actual_compiler_invocation_missing')
 resident=Path(invocation[0]['argv'][-2]);require(sha(resident)==invocation[0]['argv'][-1],'resident_source_context_changed')
 manifest,originals=original_images(root.parents[2],module,image,resident,proof['static_inventory_snapshot']);require(sha(manifest)==proof['input_manifest_sha256'],'original_input_manifest_changed')
 require(image_sha==proof['image_sha256']and sha(image)==image_sha,'module_original_image_mismatch')
 emitted_dir=analysis_path/module.removesuffix('.ovl');full_h=(emitted_dir/'overlay_native.hpp').read_text();full_c=(emitted_dir/'overlay_native.cpp').read_text()
 sliced_h,sliced_c=a.slice_sources(full_h,full_c,bad)
 artroot=Path(proof['artifact_root']).resolve();require(artroot.drive.lower()=='d:'and artroot.is_relative_to(Path('D:/Codex').resolve()),'overlay_artifact_root_not_admitted_D_storage');hpp=artifact(artroot,proof['header']);cpp=artifact(artroot,proof['source']);archive=artifact(artroot,proof['archive'])
 require(hpp.read_text()==sliced_h and cpp.read_text()==sliced_c.replace('#include "native_typed_retail_v2.hpp"','#include "subset.hpp"'),'subset_source_changed_beyond_exact_failed_function_removal')
 for text in(hpp.read_text(),cpp.read_text()):
  for token in proof['forbidden_tokens']:
   require(token not in text,'strict_overlay_forbidden_runtime_memory_token:'+token)
 semantic_result=semantic.audit_mwo3_generated_files(cpp,hpp,image,image_sha256=image_sha,module=module.removesuffix('.ovl'),resident_path=resident,resident_sha256=sha(resident),dmac_path=root/'runtime/src/dmac.cpp',loader_evidence_path=proof['loader_evidence'])
 require(semantic_result['passed']and not semantic_result['issues'],'source_memory_ABI_or_platform_service_prerequisite_refused')
 subset=[r for r in rows if r['native_name']not in bad]
 source_object=verify_archive_source(root,proof,artroot,cpp,archive,analysis)
 allowed=allowed_error_symbols(hpp.read_text())
 require(proof.get('nm'),'actual_symbol_binary_missing')
 if proof.get('nm'):
  nm=Path(proof['nm']);require(sha(nm)==proof['nm_sha256'],'actual_symbol_tool_changed')
  defined=binary_check([nm,'--defined-only','--demangle',archive],artroot,'overlay_archive_nm')
  undefined=a.undefs(binary_check([nm,'--undefined-only','--demangle',archive],artroot,'overlay_archive_undefs'))
  model=a.validate_model(hpp.read_text(),cpp.read_text(),subset,module,image_sha,defined,undefined,allowed)
  require(model==proof['archive_model'],'actual_archive_model_changed')
  e2_binary=e2_path/module.removesuffix('.ovl')/'overlay_e2.exe'
  names=binary_check([nm,'--defined-only','--demangle',e2_binary],artroot,'E2_executable_nm')
  e2_model=a.validate_model(full_h,full_c,rows,module,image_sha,names,[],allowed,allow_other_defined_functions=True)
  require(e2_model==proof['E2_symbol_model'],'actual_E2_binary_module_ABI_changed')
 for row in expected:
  for mode in ('baseline','heldout','alias'):
   original=next(r for r in rows if r['native_name']==row['native_name'])
   if mode=='alias'and sum(p['kind']in(5,6)for p in original['params'])<2:continue
   summary=binary_check([e2_path/module.removesuffix('.ovl')/'overlay_e2.exe',image,row['address'],mode],artroot,'actual_overlay_E2_'+row['address']+'_'+mode)
   require('E2 Differential Summary: total=1 passed=1 mismatches=0 timeouts=0'in summary,'actual_E2_did_not_compare_one_requested_function')
 require(all(row.get('status')=='REJECTED'for row in proof['negative_controls']),'required_overlay_negative_controls_failed')
 require({'missing_namespace','wrong_module_census','wrong_image_same_vma','cross_image_callee','missing_callee_ABI','hidden_guest_object_dependency','omitted_emitted_function','missing_E2_function','missing_heldout_E2_mode'}<={r['plant']for r in proof['negative_controls']},'required_negative_control_omitted')
 if bad:require('refused_or_timeout_E2_false_promotion'in {r['plant']for r in proof['negative_controls']},'missing_actual_nonpass_false_promotion_control')
 verify_pins(proof['pins']);verify_pins(proof['source_pins']);verify_common_receipt(root,proof)
 verify_static_snapshot(root,proof['static_inventory_snapshot'],proof['static_inventory_snapshot_sha256'])
 verify_catalogue_snapshot(root,proof['catalogue_snapshot'],proof['catalogue_snapshot_sha256'])
 return {'functions':expected,'analysis_dispositions':len(all_rows),'emitted':len(rows),'excluded_unverified':len(bad),'semantic':semantic_result,'source_object_identity':source_object,'E2':measured,'native_credit_added':0}


def verify_common_receipt(root,proof):
    # Reuse the unchanged strict main rule for shared compiler/unit/alias/
    # branch/lifetime/source-role controls and their actual executable pins.
    from aot_inventory import transform_measurement_files,verify_native_typed_v2_measurement
    common=load(proof['common_receipt']);common_proof=load(proof['common_proof'])
    group={'schema':'native_typed_v2_stage_b_v1','functions':common['functions'],
           'proof_path':proof['common_proof'],'proof_sha256':sha(proof['common_proof']),
           'receipt_path':proof['common_receipt'],'receipt_sha256':sha(proof['common_receipt'])}
    original_path=root.parents[2]/'launchers/oracle_original_manifest.json';original=load(original_path)
    resolver=transform_measurement_files(root,{'external_build_dir':proof['common_build']})
    catalogue=list(csv.DictReader((root/'research/ledger/functions.csv').open(encoding='utf-8',newline='')))
    verify_native_typed_v2_measurement(resolver,group,original,sha(original_path),catalogue)
    checks={r['name']:r for r in common['checks']}
    for name,marker in [('v2-alias','PASS alias calls checks=98 mismatches=0'),('v2-branch','PASS branch runtime checks=10'),('v2-field_lifetime','PASS field lifetime checks=4'),('v2-source_roles','"tests_passed":49')]:
        require(name in checks and checks[name]['status']=='PASS'and checks[name]['exit_code']==0,'common_regression_missing:'+name)
        require(marker in '\n'.join(checks[name]['tail']),'common_actual_control_summary_missing:'+name)
    return common


def produce(root,build,analysis_path,e2_path,assessment_path,loader_path,common_proof,common_receipt,out,module,static_snapshot,catalogue_snapshot):
    from verify_native_typed_v2 import FORBIDDEN_STAGE_B_TOKENS
    require(out.drive.lower()=='d:','new_artifacts_must_be_on_D');out.mkdir(parents=True,exist_ok=False);(out/'temp').mkdir()
    snapshot=out/'static_inventory_input.json';snapshot.write_bytes(Path(static_snapshot).read_bytes())
    catalogue_copy=out/'catalogue_input.csv';catalogue_copy.write_bytes(Path(catalogue_snapshot).read_bytes())
    all_rows,rows,matrix,bad,analysis,measurement,measured=verified_rows(root,analysis_path,e2_path,module,snapshot,catalogue_copy)
    verify_common_receipt(root,{'common_build':str(build),'common_proof':str(common_proof),'common_receipt':str(common_receipt)})
    source_pins=[pin(root/rel)for rel in REQUIRED_SOURCE_FILES]
    assessment=load(assessment_path);a.verify_receipt_pins({'inputs':assessment['inputs'],'outputs':assessment['outputs'],'commands':assessment['commands']})
    require(assessment['source_filtered_subset_dependency_closed']and assessment['resident_ELF_context_bound'],'unbound_module_or_callee_assessment')
    require(assessment['E2_unverified_functions']==sorted(bad),'assessment_nonpasses_hidden_or_changed')
    functions=candidate_functions(rows,matrix,bad);stem=module.removesuffix('.ovl');directory=analysis_path/stem
    full_h=(directory/'overlay_native.hpp').read_text();full_c=(directory/'overlay_native.cpp').read_text();h,c=a.slice_sources(full_h,full_c,bad)
    (out/'subset.hpp').write_text(h,encoding='utf-8',newline='\n');(out/'subset.cpp').write_text(c.replace('#include "native_typed_retail_v2.hpp"','#include "subset.hpp"'),encoding='utf-8',newline='\n')
    cache=(build/'CMakeCache.txt').read_text();tool=lambda name:Path(re.search(r'^'+name+r':[^=]+=(.+)$',cache,re.M)[1]);cc,nm,ar=[tool(n)for n in('CMAKE_CXX_COMPILER','CMAKE_NM','CMAKE_AR')]
    commands=[]
    def run(name,args):
        env=dict(os.environ,TMP=str(out/'temp'),TEMP=str(out/'temp'),TMPDIR=str(out/'temp'),PATH=str(cc.parent)+os.pathsep+os.environ.get('PATH',''))
        p=subprocess.run([str(v)for v in args],cwd=out,env=env,text=True,capture_output=True,timeout=60);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'name':name,'argv':[str(v)for v in args],'exit_code':p.returncode,'log':str(log),'log_sha256':sha(log)})
        require(p.returncode==0,'actual_producer_command_failed:'+name+':'+p.stdout+p.stderr);return p.stdout
    run('compile_module_strict_subset',[cc,'-std=c++23','-O1','-Wall','-Wextra','-Werror','-I',out,'-I',root/'runtime/include','-c',out/'subset.cpp','-o',out/'subset.o'])
    run('archive_module_strict_subset',[ar,'rcs',out/'strict_overlay.a',out/'subset.o'])
    defined=run('defined_module_symbols',[nm,'--defined-only','--demangle',out/'strict_overlay.a']);undefined=a.undefs(run('undefined_module_symbols',[nm,'--undefined-only','--demangle',out/'strict_overlay.a']))
    subset=[r for r in rows if r['native_name']not in bad];image=Path(analysis['modules'][module]['image_path']);image_sha=sha(image)
    allowed=allowed_error_symbols(h)
    model=a.validate_model(h,c,subset,module,image_sha,defined,undefined,allowed)
    executable=e2_path/stem/'overlay_e2.exe';e2_nm=run('actual_E2_symbols',[nm,'--defined-only','--demangle',executable])
    emodel=a.validate_model(full_h,full_c,rows,module,image_sha,e2_nm,[],allowed,allow_other_defined_functions=True)
    invocation=next(r['argv']for r in analysis['commands']if r['name']==stem);require(len(invocation)==8,'resident_context_invocation_missing');resident=Path(invocation[-2])
    original_manifest,_=original_images(root.parents[2],module,image,resident,snapshot)
    pins=[pin(p)for p in(common_proof,common_receipt,snapshot,catalogue_copy,analysis_path/'RUN_RECEIPT.json',analysis_path/'overlay_conversion_rows.jsonl',e2_path/'E2_RECEIPT.json',e2_path/'FUNCTION_MATRIX.json',assessment_path,loader_path,out/'subset.hpp',out/'subset.cpp',out/'subset.o',out/'strict_overlay.a',executable,cc,nm,ar,image,resident,original_manifest)]
    proof={'schema':SCHEMA+'_proof','status':'PENDING_VALIDATION','source_root':str(root.resolve()),'module':module,'image_sha256':image_sha,'functions':functions,
      'catalogue_snapshot':str(catalogue_copy),'catalogue_snapshot_sha256':sha(catalogue_copy),'static_inventory_snapshot':str(snapshot),'static_inventory_snapshot_sha256':sha(snapshot),'input_manifest_sha256':sha(original_manifest),'analysis_run':str(analysis_path),'e2_run':str(e2_path),'artifact_root':str(out),'header':str(out/'subset.hpp'),'source':str(out/'subset.cpp'),'archive':str(out/'strict_overlay.a'),
      'compiler':str(cc.resolve()),'compiler_sha256':sha(cc),'ar':str(ar.resolve()),'ar_sha256':sha(ar),'nm':str(nm.resolve()),'nm_sha256':sha(nm),'loader_evidence':str(loader_path),'common_build':str(build),'common_proof':str(common_proof),'common_receipt':str(common_receipt),
      'source_pins':source_pins,'pins':pins,'commands':commands,'archive_model':model,'E2_symbol_model':emodel,'forbidden_tokens':list(FORBIDDEN_STAGE_B_TOKENS),
      'unverified_functions':[r for r in matrix if r['E2_membership']=='unverified'],'negative_controls':assessment['negative_controls'],
      'original_game_state_comparisons':0,'native_credit_added':0,'scope':'Actual module-qualified strict compiled component E2; original states, ownership, production and native completion separate'}
    result=_validate_proof_document(root,proof,functions)
    proof['status']='PASS'
    proof_path=out/'OVERLAY_STAGE_B_PROOF.json';e.write_json(proof_path,proof)
    receipt={'schema':SCHEMA+'_receipt','status':'PASS','proof_path':str(proof_path),'proof_sha256':sha(proof_path),'functions':functions,'input_manifest_sha256':sha(original_manifest),
       'all_overlay_dispositions':len(all_rows),'emitted_candidates':len(rows),'excluded_unverified_functions':len(bad),'comparison_observations':measured['comparison_observations'],
       'actual_archive_sha256':sha(out/'strict_overlay.a'),'whole_eligible_function_modes_rerun':'PASS','full_object_identity':result['source_object_identity'],'original_game_state_comparisons':0,'native_credit_added':0}
    receipt_path=out/'OVERLAY_STAGE_B_RECEIPT.json';e.write_json(receipt_path,receipt)
    group={'schema':SCHEMA,'functions':functions,'proof_path':str(proof_path),'proof_sha256':sha(proof_path),'receipt_path':str(receipt_path),'receipt_sha256':sha(receipt_path)}
    e.write_json(out/'PROPOSED_ADDITIONAL_MEASUREMENT.json',group);return group


def verify_overlay_measurement(admitted_file,group,originals,input_manifest_sha256,rows):
    require(group.get('schema')==SCHEMA,'unsupported_overlay_group_schema')
    proof_path=admitted_file(group['proof_path'],evidence=True);receipt_path=admitted_file(group['receipt_path'],evidence=True)
    require(sha(proof_path)==group['proof_sha256']and sha(receipt_path)==group['receipt_sha256'],'overlay_proof_receipt_changed')
    proof,receipt=load(proof_path),load(receipt_path)
    require(receipt.get('schema')==SCHEMA+'_receipt'and receipt.get('status')=='PASS','overlay_receipt_schema_or_status')
    require(receipt['functions']==group['functions']and receipt['proof_sha256']==sha(proof_path),'overlay_receipt_function_or_proof_identity')
    require(receipt['input_manifest_sha256']==input_manifest_sha256==proof['input_manifest_sha256'],'overlay_original_input_manifest_identity')
    root=Path(proof['source_root']).resolve();require(admitted_file('tools/research/aot_inventory.py')==root/'tools/research/aot_inventory.py','overlay_source_root_differs_from_ledger_checkout')
    require(proof['image_sha256']==load(proof['static_inventory_snapshot'])['modules'][proof['module']]['source_ovl_sha256'],'overlay_static_original_module_identity')
    allowed={(r['module'],r['address'].lower())for r in rows if r['status']!='out-of-scope-stubbed'and r.get('catalogue_kind')=='callable'}
    require(all((r['module'],r['address'])in allowed for r in group['functions']),'overlay_group_uncatalogued_noncallable_or_out_of_scope')
    result=validate_bundle(root,proof_path,group['functions']);require(len(result['functions'])==len(group['functions']),'overlay_verified_function_membership_mismatch')
    require(receipt['full_object_identity']==result['source_object_identity'],'overlay_receipt_full_object_identity_changed')
    require(receipt['native_credit_added']==0 and receipt['original_game_state_comparisons']==0,'overlay_receipt_false_native_or_historical_scope')
    require(receipt['actual_archive_sha256']==sha(proof['archive'])and receipt['whole_eligible_function_modes_rerun']=='PASS','overlay_receipt_archive_or_runtime_check_mismatch')
    require(receipt['all_overlay_dispositions']==result['analysis_dispositions']and receipt['emitted_candidates']==result['emitted']and receipt['excluded_unverified_functions']==result['excluded_unverified'],'overlay_receipt_disposition_counts_changed')
    require(receipt['comparison_observations']==result['E2']['comparison_observations'],'overlay_receipt_observation_count_changed')
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--fork',required=True,type=Path);ap.add_argument('--build-dir',required=True,type=Path);ap.add_argument('--overlay-run',required=True,type=Path);ap.add_argument('--e2-run',required=True,type=Path);ap.add_argument('--assessment',required=True,type=Path);ap.add_argument('--loader-evidence',required=True,type=Path);ap.add_argument('--common-proof',required=True,type=Path);ap.add_argument('--common-receipt',required=True,type=Path);ap.add_argument('--out',required=True,type=Path);ap.add_argument('--module',default='MOVIER.ovl');ap.add_argument('--static-inventory-snapshot',required=True,type=Path);ap.add_argument('--catalogue-snapshot',required=True,type=Path);args=ap.parse_args()
    sys.path.insert(0,str(args.fork.resolve()/'tools/research'))
    group=produce(args.fork.resolve(),args.build_dir.resolve(),args.overlay_run.resolve(),args.e2_run.resolve(),args.assessment.resolve(),args.loader_evidence.resolve(),args.common_proof.resolve(),args.common_receipt.resolve(),args.out.resolve(),args.module,args.static_inventory_snapshot.resolve(),args.catalogue_snapshot.resolve())
    print(json.dumps({'status':'PASS','verified_module_functions':len(group['functions']),'native_credit_added':0}))
if __name__=='__main__':main()
