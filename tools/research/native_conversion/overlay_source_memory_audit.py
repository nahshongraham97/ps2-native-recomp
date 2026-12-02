"""Actual MWo3 source-qualified negative semantic gate, no synthetic ELF."""
from pathlib import Path
import json,hashlib,re,struct
try:
 from . import source_memory_audit as s
 from . import evidence as e
except ImportError:
 import source_memory_audit as s
 import evidence as e

def mwo3_segments(raw):
 e.require(len(raw)>=64 and raw[:4]==b'MWo3','actual_MWo3_header_required')
 header=struct.unpack_from('<16I',raw);base=header[2]
 e.require(base and not base%16 and 64+header[3]+header[4]==len(raw) and base+len(raw)+header[5]<=2**32,'MWo3_authenticated_extent_bounds')
 # Source bytes only; declared zero fill is separate and is covered here by
 # authenticated resident PT_LOAD memory intervals, never fabricated ELF bytes.
 return header,[dict(vaddr=base,file_offset=0,file_size=64,memory_size=64,flags=0),dict(vaddr=base+64,file_offset=64,file_size=len(raw)-64,memory_size=len(raw)-64,flags=1)]

def audit_mwo3_generated_files(cpp_path,hpp_path,image_path,*,image_sha256,module,resident_path,resident_sha256,dmac_path,gp_binding=None,readonly_bindings=(),loader_evidence_path=None):
 e.require(re.fullmatch(r'[A-Za-z0-9_]+',module) is not None,'module_namespace_identity')
 raw=Path(image_path).read_bytes();resident=Path(resident_path).read_bytes()
 e.require(e.sha_bytes(raw)==image_sha256,'MWo3_source_image_hash_mismatch')
 e.require(e.sha_bytes(resident)==resident_sha256,'resident_source_image_hash_mismatch')
 e.require(gp_binding is None and not readonly_bindings,'unproved_overlay_GP_or_readonly_binding')
 header,segments=mwo3_segments(raw);resident_segments=e.elf_segments(resident);policy=s.source_alias_policy_from_source(Path(dmac_path).parent/"memory.cpp")
 zero_roles=[]
 if header[5]:
  e.require(loader_evidence_path is not None,'overlay_zero_storage_loader_evidence_unbound')
  proof=json.loads(Path(loader_evidence_path).read_text())
  e.require(proof.get('schema')=='mkar.authenticated-source-interval-evidence/v1','overlay_zero_storage_loader_evidence_schema')
  for pin in proof['source_pins']:e.require(e.sha_bytes(Path(pin['path']).read_bytes())==pin['sha256'],'stale_overlay_loader_evidence_source')
  selected=[row for row in proof['selected_modules']if row['module']==module and row['source_image_sha256']==image_sha256]
  e.require(len(selected)==1 and selected[0]['conditional_full_read_zero_fill_interval']==[header[2]+len(raw),header[2]+len(raw)+header[5]],'overlay_zero_storage_loader_formula_or_image_mismatch')
  e.require(any(pin['sha256']==resident_sha256 for pin in proof['source_pins']),'overlay_loader_resident_source_mismatch')
  for function in proof['original_functions']:
   offset=function['elf_file_offset'];count=function['word_count'];e.require(e.sha_bytes(resident[offset:offset+count*4])==function['original_bytes_sha256'],'stale_original_loader_body')
  zero_roles=s.source_address_roles([dict(vaddr=header[2]+len(raw),file_offset=0,file_size=0,memory_size=header[5])],image_identity=module+':'+image_sha256+':loader_conditional_zero_storage',alias_policy=policy)
 roles=s.source_address_roles(segments,image_identity=module+':'+image_sha256,alias_policy=policy)+zero_roles+s.source_address_roles(resident_segments,image_identity='resident:'+resident_sha256,alias_policy=policy)
 cpp=Path(cpp_path).read_text();hpp=Path(hpp_path).read_text();prefix='overlay_'+module+'_fn_'
 result=s.audit_generated_source(cpp,hpp,image=raw,segments=segments,regions=[],device_role=s.device_values_from_source(dmac_path),source_roles=roles)
 for label,text in (('implementation',cpp),('header',hpp)):
  if len(re.findall(r'namespace\s+mka::retail::generated_v2\s*\{',e.mask_cpp(text)))!=1:result['issues'].append({'code':'missing_or_ambiguous_generated_module_namespace','source':label})
 functions=s.ro.functions(cpp);defined={f['name']for f in functions};qualified={name for name in defined if re.search(r'_fn_[0-9a-fA-F]{8}',name)}
 for name in sorted(qualified):
  if not name.startswith(prefix):result['issues'].append({'function':name,'code':'missing_or_cross_image_function_namespace'})
 for function in functions:
  for call in s.ro.calls(function):
   name=call['name']
   if re.search(r'(?:^|_)fn_[0-9a-fA-F]{8}',name) and (not name.startswith(prefix) or name not in defined):
    result['issues'].append({'function':function['name'],'code':'unbound_or_cross_image_generated_callee','callee':name})
 result.update(schema='mkar.MWo3-generated-native-semantic-audit/v1',passed=not result['issues'],module=module,image_sha256=image_sha256,
  resident_sha256=resident_sha256,actual_file_segments=segments,declared_zero_storage={'begin':header[2]+len(raw),'end_exclusive':header[2]+len(raw)+header[5],
  'role':'conditional loader request; resident PT_LOAD memory role is authenticated separately; no byte/owner inference'},
  source_alias_policy=policy,inputs=[e.pin(p)for p in(cpp_path,hpp_path,image_path,resident_path,dmac_path,Path(__file__),Path(s.__file__),Path(e.__file__),Path(s.ro.__file__))],
  loader_evidence=e.pin(loader_evidence_path)if loader_evidence_path else None,GP_binding='UNBOUND; analyzer must reject all GP observables',readonly_binding='UNBOUND; no inherited const regions',native_credit_added=0)
 result['affected_functions']=sorted(set(result['affected_functions'])|{r['function']for r in result['issues']if r.get('function')})
 return result
