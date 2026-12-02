"""Module-qualified overlay object/ABI evidence and source-blocked closure gate.

This is a bounded negative assessment, never Tier3/native admission. Generated
body slicing preserves exact original generated text; image-address returns and
failed E2 rows are excluded only as named unresolved prerequisites, not hidden.
"""
from __future__ import annotations
import argparse,copy,hashlib,importlib.util,json,os,re,struct,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
NS='mka::retail::generated_v2'
NAME=r'overlay_([A-Za-z0-9_]+)_fn_([0-9a-f]{8})(_native_view)?'

def require(ok,message):
    if not ok:raise ValueError(message)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical_name(module,address):return'overlay_'+module.removesuffix('.ovl')+'_fn_'+address
def mask(text):return re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',lambda m:''.join('\n'if c=='\n'else' 'for c in m[0]),text)
def balanced(text,start):
    require(text[start]=='{','brace start');depth=0
    for i in range(start,len(text)):
        depth+=text[i]=='{';depth-=text[i]=='}'
        if not depth:return i+1
    raise ValueError('unbalanced generated source')
def parameters(text):
    return[p.strip()for p in text.split(',')if p.strip()]
def normalize_type(text,has_argument=False):
    text=text.strip()
    if has_argument:text=re.sub(r'\s+arg_[A-Za-z0-9_]+\s*$','',text)
    text=text.replace(NS+'::','')
    for a,b in(('std::uint64_t','unsigned long long'),('std::uint32_t','unsigned int'),('std::uint16_t','unsigned short'),('std::uint8_t','unsigned char')):text=text.replace(a,b)
    const=bool(re.search(r'\bconst\b',text));text=re.sub(r'\bconst\b','',text)
    return re.sub(r'\s+','',text)+('const'if const else'')

def source_functions(cpp):
    masked=mask(cpp);result={}
    pattern=re.compile(r'^([^\n;{}]+?)\b('+NAME+r')\(([^;\n]*)\)\s*\{',re.M)
    for m in pattern.finditer(masked):
        name=m[2];require(name not in result,'duplicate generated definition '+name);brace=masked.index('{',m.start());end=balanced(masked,brace)
        result[name]={'name':name,'return':m[1].strip(),'params':parameters(m[6]),'start':m.start(),'end':end,'body':masked[brace+1:end-1],
                      'body_sha256':hashlib.sha256(cpp[m.start():end].encode()).hexdigest()}
    return result
def source_declarations(header):
    result={};masked=mask(header)
    for m in re.finditer(r'^([^\n;{}]+?)\b('+NAME+r')\(([^;\n]*)\);',masked,re.M):
        name=m[2];require(name not in result,'duplicate generated declaration '+name)
        result[name]={'return':m[1].strip(),'params':parameters(m[6]),'start':m.start(),'end':m.end()}
    return result
def namespace_extent(text):
    masked=mask(text);m=list(re.finditer(r'namespace\s+mka::retail::generated_v2\s*\{',masked))
    require(len(m)==1,'missing or ambiguous generated module namespace');begin=masked.index('{',m[0].start());return begin,balanced(masked,begin)
def parse_nm(text):
    result={}
    for line in text.splitlines():
        if not re.match(r'^\s*[0-9a-fA-F]+\s+[TWtw]\s+',line):continue
        symbol=re.sub(r'^\s*[0-9a-fA-F]+\s+[TWtw]\s+','',line)
        if 'overlay_'not in symbol:continue
        m=re.fullmatch(re.escape(NS)+r'::('+NAME+r')\((.*)\)',symbol)
        require(m is not None,'wrong native object namespace/module symbol: '+symbol)
        name=m[1];require(name not in result,'duplicate native object definition '+name);result[name]=parameters(m[5])
    return result
def undefs(text):return sorted({line.strip()[2:].strip()for line in text.splitlines()if line.strip().startswith('U ')})

def authenticated_address_findings(rows,images,resident_elf=None):
    """Decode exact LUI/JR/ADDIU leaves and original MWo3 file/BSS ranges.

    An address observable is a refusal prerequisite, not a native pointer/handle
    contract. Nothing is admitted by a numeric address whitelist.
    """
    result=[];resident_intervals=[]
    if resident_elf is not None:
        try:
            from .evidence import elf_segments
        except ImportError:
            from evidence import elf_segments
        resident_intervals=[[r['vaddr'],r['vaddr']+r['memory_size']]for r in elf_segments(resident_elf)]
        require(all(0<=start<=end<=2**32 for start,end in resident_intervals),'resident source interval overflow')
    for row in rows:
        raw=images[row['module']];require(hashlib.sha256(raw).hexdigest()==row['image_sha256'],'wrong source image')
        require(len(raw)>=64 and raw[:4]==b'MWo3','actual MWo3 image required; fake ELF mapping refused')
        header=struct.unpack('<16I',raw[:64]);base=header[2];b=row['original_bytes'];size=int(b['end_exclusive'],16)-int(b['begin'],16)
        require(base and base%16==0 and 64+header[3]+header[4]==len(raw)and base+len(raw)+header[5]<=2**32,'MWo3 file/BSS range identity')
        require(b['file_offset']==int(b['begin'],16)-base and 0<=b['file_offset']<b['file_offset']+size<=len(raw),'actual MWo3 function mapping')
        data=raw[b['file_offset']:b['file_offset']+size];require(hashlib.sha256(data).hexdigest()==b['sha256'],'original function body changed')
        if len(data)!=12:continue
        hi,jr,lo=struct.unpack('<3I',data)
        if hi>>26!=15 or(hi>>16&31)!=2 or jr!=0x03e00008 or lo>>26!=9 or(lo>>21&31)!=2 or(lo>>16&31)!=2:continue
        imm=lo&65535;imm-=65536 if imm&32768 else 0;value=(((hi&65535)<<16)+imm)&0xffffffff
        module_match=base<=value<base+len(raw)+header[5]
        resident_matches=[interval for interval in resident_intervals if interval[0]<=value<interval[1]]
        if not module_match and not resident_matches:continue
        result.append({'module':row['module'],'image_sha256':row['image_sha256'],'address':row['address'],
            'code':'authenticated_original_image_address_result_unbound','returned_value':f'{value:08x}',
            'role':('file-backed image address'if value<base+len(raw)else'conditional full-file-read requested zero-fill address')if module_match else'resident ELF-declared original source address',
            'original_body_sha256':b['sha256'],'original_words':[f'{w:08x}'for w in(hi,jr,lo)],
            'image_mapping':{'base':f'{base:08x}','file_bytes':len(raw),'header_requested_zero_fill_bytes':header[5]},
            'resident_ELF_matching_declared_memory_intervals':resident_matches,
            'scope':'Source-address observable requires native data/handle contract; no numeric range grants admission'})
    return result

def validate_model(header,cpp,rows,module,image_sha,nm_text,undefined_symbols,allowed_error_support,*,blocked_source_addresses=(),allow_other_defined_functions=False):
    required={r['native_name']:r for r in rows}
    require(len(required)==len(rows),'duplicate module-qualified census row')
    for name,row in required.items():
        require(row['module']==module and row['image_sha256']==image_sha,'wrong module/image census row')
        require(name==canonical_name(module,row['address']),'wrong module-qualified native name')
    decl=source_declarations(header);defs=source_functions(cpp);symbol=parse_nm(nm_text)
    if not allow_other_defined_functions:
        for line in nm_text.splitlines():
            if re.match(r'^\s*[0-9a-fA-F]+\s+[TWtw]\s+',line):
                name=re.sub(r'^\s*[0-9a-fA-F]+\s+[TWtw]\s+','',line)
                require(name.startswith(NS+'::overlay_'),'unallowed defined object function '+name)
    for text in(header,cpp):
        for token in re.finditer(r'\boverlay_([A-Za-z0-9_]+)_fn_[0-9a-f]{8}',mask(text)):
            require(token[1]==module.removesuffix('.ovl'),'cross-image generated type or function identifier')
    wanted=set(required);views={name+'_native_view'for name,row in required.items()if any(p['kind']in(5,6)for p in row['params'])};all_names=wanted|views
    require(set(decl)==all_names,'header declaration omission/extra/missing callee ABI')
    require(set(defs)==all_names,'definition omission/extra/missing callee ABI')
    require(set(symbol)==all_names,'actual object symbol omission/extra')
    hb,he=namespace_extent(header);cb,ce=namespace_extent(cpp)
    for name in all_names:
        require(hb<decl[name]['start']<decl[name]['end']<he,'header declaration outside namespace')
        require(cb<defs[name]['start']<defs[name]['end']<ce,'definition outside namespace')
        require(normalize_type(decl[name]['return'])==normalize_type(defs[name]['return']),'return ABI declaration/definition mismatch '+name)
        hd=[normalize_type(p,True)for p in decl[name]['params']];dd=[normalize_type(p,True)for p in defs[name]['params']]
        require(hd==dd,'parameter ABI declaration/definition mismatch '+name)
        require(hd==[normalize_type(p)for p in symbol[name]],'actual object parameter ABI mismatch '+name)
    graph={};call_sites=[]
    for name,row in required.items():
        algorithm=name+'_native_view'if name+'_native_view'in defs else name;targets=set()
        for call in re.finditer(r'\b(overlay_[A-Za-z0-9_]+_fn_[0-9a-f]{8}(?:_native_view)?|fn_[0-9a-f]{8})\s*\(',defs[algorithm]['body']):
            target=call[1];require(target.startswith('overlay_'+module.removesuffix('.ovl')+'_fn_'),'cross-image or unqualified callee ABI '+target)
            require(target in defs,'missing generated callee ABI '+target)
            base=target.removesuffix('_native_view');require(base in required,'callee outside module census '+base)
            if base!=name:targets.add(base);call_sites.append({'caller':name,'callee':base,'actual_symbol':target})
        expected={canonical_name(module,address)for address in row['referenced_callees']}
        require(targets==expected,'actual source callee graph differs from analyzed module '+name);graph[name]=sorted(targets)
    disallowed=set(undefined_symbols)-set(allowed_error_support)
    require(not disallowed,'unallowed object dependency '+str(sorted(disallowed)))
    blocked=set()
    for finding in blocked_source_addresses:
        require(finding['module']==module and finding['image_sha256']==image_sha,'wrong image source-role finding')
        name=canonical_name(module,finding['address']);require(name in required,'source-role finding outside emitted cohort')
        require(finding['original_body_sha256']==required[name]['original_bytes']['sha256'],'source-role original body pin mismatch')
        require(finding['code']=='authenticated_original_image_address_result_unbound','unsupported source-role finding kind')
        blocked.add(name)
    return {'entry_functions':len(required),'native_view_functions':len(views),'actual_defined_functions':len(symbol),
        'undefined_symbols':undefined_symbols,'disallowed_undefined_symbols':[],'callee_edges':graph,'call_sites':call_sites,
        'source_blocked_functions':sorted(blocked),'function_models':{n:{'return':defs[n]['return'],'params':defs[n]['params'],'body_sha256':defs[n]['body_sha256']}for n in sorted(all_names)}}

def slice_sources(header,cpp,excluded):
    defs=source_functions(cpp);decls=source_declarations(header);drops=set(excluded)|{n+'_native_view'for n in excluded if n+'_native_view'in defs}
    ranges=[(defs[n]['start'],defs[n]['end'])for n in drops]
    for start,end in sorted(ranges,reverse=True):cpp=cpp[:start]+cpp[end:]
    ranges=[(decls[n]['start'],decls[n]['end'])for n in drops]
    masked=mask(header)
    for m in re.finditer(r'\bstruct\s+('+NAME+r'_arg\d+(?:_view)?)\s*\{',masked):
        if any(m[1].startswith(n+'_arg')for n in excluded):
            end=balanced(masked,masked.index('{',m.start()));require(masked[end]==';','struct terminator');ranges.append((m.start(),end+1))
    for start,end in sorted(ranges,reverse=True):header=header[:start]+header[end:]
    return header,cpp

def negative_controls(header,cpp,rows,module,image_sha,nm_text,undefined,allowed,findings):
    tests=[]
    def reject(label,hh=header,cc=cpp,rr=rows,nn=nm_text,uu=undefined,ff=findings,needle=''):
        try:validate_model(hh,cc,rr,module,image_sha,nn,uu,allowed,blocked_source_addresses=ff)
        except ValueError as error:
            require(needle in str(error),'unexpected plant rejection '+label+':'+str(error));tests.append({'plant':label,'status':'REJECTED','reason':str(error)})
        else:raise ValueError('plant accepted '+label)
    reject('missing_namespace',hh=header.replace('namespace '+NS,'namespace unrelated',1),needle='namespace')
    rr=copy.deepcopy(rows);rr[0]['module']='GAMER.ovl';reject('wrong_module_census',rr=rr,needle='wrong module/image')
    rr=copy.deepcopy(rows);rr[0]['image_sha256']='0'*64;reject('wrong_image_same_vma',rr=rr,needle='wrong module/image')
    caller=next(row for row in rows if row['referenced_callees']);target=canonical_name(module,caller['referenced_callees'][0])
    body=source_functions(cpp)[caller['native_name']+'_native_view'if any(p['kind']in(5,6)for p in caller['params'])else caller['native_name']]
    part=re.sub(r'\b'+re.escape(target)+r'(?=(?:_native_view)?\s*\()',target.replace('MOVIER','GAMER'),cpp[body['start']:body['end']],count=1)
    mutated=cpp[:body['start']]+part+cpp[body['end']:]
    reject('cross_image_callee',cc=mutated,needle='cross-image')
    declarations=source_declarations(header);name=target+'_native_view'if target+'_native_view'in declarations else target;d=declarations[name]
    reject('missing_callee_ABI',hh=header[:d['start']]+header[d['end']:],needle='declaration omission')
    reject('hidden_guest_object_dependency',uu=undefined+['_ZN3ps24callERNS_3CpuEjj'],needle='unallowed object dependency')
    reject('hidden_defined_guest_object_function',nn=nm_text+'\n00000000 T ps2::read_guest_memory(unsigned int)\n',needle='unallowed defined object function')
    rr=rows[:-1];reject('omitted_emitted_function',rr=rr,needle='declaration omission')
    # A current guarded cohort can have zero authenticated address findings.
    # This deliberately malformed finding is a negative input only; it is never
    # added to the real source findings or used to exclude/credit a function.
    bad=copy.deepcopy(findings)if findings else[{'module':module,'image_sha256':image_sha,'address':rows[0]['address'],
        'code':'authenticated_original_image_address_result_unbound','original_body_sha256':rows[0]['original_bytes']['sha256']}]
    bad[0]['original_body_sha256']='0'*64;reject('stale_source_role_body',ff=bad,needle='body pin')
    return tests

def validate_e2_matrix(matrix,rows,receipt,run_receipt_path,e2_binary):
    """Require the complete source-qualified measured-mode matrix, never credit."""
    require(Path(receipt['run_receipt']).resolve()==run_receipt_path.resolve()and receipt['run_receipt_sha256']==sha(run_receipt_path),'E2 source analysis receipt stale/wrong run')
    key=lambda r:(r['module'],r['image_sha256'],r['address'],r['native_name'])
    required={key(r):r for r in rows};actual={key(r):r for r in matrix}
    require(len(actual)==len(matrix)and set(actual)==set(required),'E2 matrix omission/duplicate/wrong module/image')
    observations={}
    for obs in receipt['observations']:
        k=key(obs)+(obs['mode'],);require(k not in observations,'duplicate E2 receipt observation');observations[k]=obs
    wanted=set();failed=[];checked_logs=[]
    for k,row in required.items():
        measurement=actual[k];modes={o['mode']:o for o in measurement['observed_modes']}
        expected={'baseline','heldout'}|({'alias'}if sum(p['kind']in(5,6)for p in row['params'])>=2 else set())
        require(len(modes)==len(measurement['observed_modes'])and set(modes)==expected,'E2 required baseline/heldout/alias observation omitted/duplicated')
        nonpasses=[]
        for mode,observation in modes.items():
            obskey=k+(mode,);wanted.add(obskey);require(obskey in observations,'matrix observation absent from E2 receipt')
            bound=observations[obskey]
            require(all(observation[field]==bound[field]for field in('exit_code','log','log_sha256')),'matrix observation differs from E2 receipt')
            require(Path(bound['argv'][0]).resolve()==e2_binary.resolve(),'E2 observation used different executable')
            require(Path(bound['argv'][1]).resolve()==Path(row['original_bytes']['image_path']).resolve(),'E2 observation did not use actual source MWo3 image')
            require(bound['argv'][2:]==[row['address'],mode],'E2 observation wrong entry/mode')
            log=Path(observation['log']);require(sha(log)==observation['log_sha256'],'stale E2 observation log')
            checked_logs.append(str(log.resolve()))
            if observation['exit_code']!=0:nonpasses.append(observation)
            else:require('E2 Differential Summary: total=1 passed=1 mismatches=0 timeouts=0'in log.read_text(),'successful E2 observation lacks actual comparison summary')
        expected_membership='unverified'if nonpasses else'constructed_component_all_measured_modes_pass_only'
        require(measurement['E2_membership']==expected_membership,'E2 failure/refusal promoted as measured pass')
        require(measurement['original_game_state_comparisons']==0 and measurement['credit_added']==0,'constructed E2 scope/credit changed')
        if nonpasses:failed.append({'native_name':row['native_name'],'module':row['module'],'image_sha256':row['image_sha256'],
            'address':row['address'],'membership_reasons':measurement['membership_reasons'],'nonpassing_modes':nonpasses})
    require(set(observations)==wanted,'E2 receipt extra/missing observation')
    require(receipt['candidate_functions']==len(rows)and receipt['comparison_observations']==len(wanted),'E2 receipt cohort totals mismatch')
    require(receipt['observations_refused_or_failed']==sum(len(r['nonpassing_modes'])for r in failed),'E2 receipt nonpass total mismatch')
    require(receipt['unverified_candidate_functions']==len(failed)and receipt['constructed_all_measured_modes_pass']==len(rows)-len(failed),'E2 receipt measured membership totals mismatch')
    require(receipt['original_game_state_comparisons']==0 and receipt['credit_added']==0,'E2 receipt scope/credit changed')
    return{'candidate_functions':len(rows),'comparison_observations':len(wanted),'observations_passed':len(wanted)-sum(len(r['nonpassing_modes'])for r in failed),
        'unverified_functions':failed,'constructed_all_measured_modes_pass':len(rows)-len(failed),'checked_log_paths':checked_logs,
        'original_game_state_comparisons':0,'native_credit_added':0}

def e2_negative_controls(matrix,rows,receipt,run_receipt_path,e2_binary):
    tests=[]
    def reject(label,mutated):
        try:validate_e2_matrix(mutated,rows,receipt,run_receipt_path,e2_binary)
        except ValueError as error:tests.append({'plant':label,'status':'REJECTED','reason':str(error)})
        else:raise ValueError('plant accepted '+label)
    reject('missing_E2_function',matrix[:-1]);bad=copy.deepcopy(matrix);bad[0]['module']='GAMER.ovl';reject('wrong_E2_image_module',bad)
    bad=copy.deepcopy(matrix);bad[0]['observed_modes']=[m for m in bad[0]['observed_modes']if m['mode']!='heldout'];reject('missing_heldout_E2_mode',bad)
    bad=copy.deepcopy(matrix);failed=next((r for r in bad if r['E2_membership']=='unverified'),None)
    if failed:
        failed['E2_membership']='constructed_component_all_measured_modes_pass_only';reject('refused_or_timeout_E2_false_promotion',bad)
    return tests

def verify_receipt_pins(receipt):
    """Reject stale producer/compiler/runtime/artifact inputs without repinning."""
    checked={}
    for group in('inputs','outputs'):
        require(isinstance(receipt[group],dict)and receipt[group],'missing producer receipt pin group '+group)
        for path,expected in receipt[group].items():
            require(isinstance(expected,str)and re.fullmatch(r'[0-9a-f]{64}',expected),'malformed receipt pin')
            require(Path(path).is_file()and sha(path)==expected,'stale producer receipt '+group+' pin: '+path)
        checked[group]=len(receipt[group])
    logged=0;artifact_bound=0
    for command in receipt['commands']:
        require(command['exit_code']==0,'failed producer build/analysis command')
        if 'log'in command or'log_sha256'in command:
            require('log'in command and'log_sha256'in command,'incomplete producer command log binding')
            require(Path(command['log']).is_file()and sha(command['log'])==command['log_sha256'],'stale producer command log');logged+=1
        else:
            argv=command['argv'];require('-o'in argv and command['name'].endswith('_compile'),'unlogged noncompile producer command')
            output=argv[argv.index('-o')+1]
            require(output in receipt['outputs'],'unlogged compile artifact not output-pinned')
            require(argv[0]in receipt['inputs'],'unlogged compiler binary not input-pinned')
            sources=[arg for arg in argv if Path(arg).suffix in('.cpp','.cc','.cxx','.c')]
            require(sources and all(arg in receipt['inputs']for arg in sources),'unlogged compile source not input-pinned')
            artifact_bound+=1
    checked['command_logs']=logged;checked['unlogged_compile_commands_with_exact_compiler_source_output_pins']=artifact_bound
    return checked

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--fork',required=True,type=Path);ap.add_argument('--run',type=Path);ap.add_argument('--overlay-run',type=Path);ap.add_argument('--e2-run',type=Path);ap.add_argument('--build-reference',required=True,type=Path);ap.add_argument('--out',required=True,type=Path);a=ap.parse_args()
    require(a.run or(a.overlay_run and a.e2_run),'provide --run or both --overlay-run and --e2-run')
    out=a.out.resolve();require(out.drive.lower()=='d:','new files must be on D:');out.mkdir(parents=True,exist_ok=False);(out/'temp').mkdir()
    overlay_run=(a.overlay_run or a.run/'overlay').resolve();e2_run=(a.e2_run or a.run/'e2').resolve();fork=a.fork.resolve();sys.path.insert(0,str(fork/'tools/research'))
    from native_conversion.source_memory_audit import inspect_field_ref,NATIVE_FIELD_REF_ERROR_UNDEFS
    import native_conversion.source_memory_audit as policy
    analysis_receipt=json.loads((overlay_run/'RUN_RECEIPT.json').read_text());e2_receipt=json.loads((e2_run/'E2_RECEIPT.json').read_text())
    source_binding={'analysis':verify_receipt_pins(analysis_receipt),'E2':verify_receipt_pins(e2_receipt)}
    all_rows=[json.loads(line)for line in(overlay_run/'overlay_conversion_rows.jsonl').read_text().splitlines()];rows=[r for r in all_rows if r['analysis_status']=='typed_analysis_pass'];require(len(all_rows)==2538,'complete overlay denominator changed')
    identities={(r['module'],r['image_sha256'],r['address'])for r in all_rows};require(len(identities)==len(all_rows),'duplicate full overlay catalogue identity')
    require({r['module']for r in rows}=={'MOVIER.ovl'},'new module requires explicit object assessment');module='MOVIER.ovl';image_sha=rows[0]['image_sha256']
    directory=overlay_run/'MOVIER';header=(directory/'overlay_native.hpp').read_text();cpp=(directory/'overlay_native.cpp').read_text();compiled=(directory/'overlay_compile.cpp').read_text()
    require(cpp.replace('#include "native_typed_retail_v2.hpp"','#include "overlay_native.hpp"')==compiled,'compiled source differs beyond generated header include')
    require(inspect_field_ref(header)['error_support_allowed'],'NativeFieldRef error support unproved')
    cache=(a.build_reference/'CMakeCache.txt').read_text();tool=lambda name:Path(re.search(r'^'+name+r':[^=]+=(.+)$',cache,re.M)[1]);nm,ar,cc=[tool(n)for n in('CMAKE_NM','CMAKE_AR','CMAKE_CXX_COMPILER')]
    env=dict(os.environ,TMP=str(out/'temp'),TEMP=str(out/'temp'),TMPDIR=str(out/'temp'));env['PATH']=str(cc.parent)+os.pathsep+env.get('PATH','');commands=[]
    def run_command(label,argv):
        p=subprocess.run([str(v)for v in argv],cwd=out,env=env,capture_output=True,text=True);log=out/(label+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'name':label,'argv':[str(v)for v in argv],'exit_code':p.returncode,'log':str(log),'log_sha256':sha(log)});require(p.returncode==0,'command failed '+label+':'+p.stdout+p.stderr);return p.stdout
    obj=directory/'overlay_native.o';full_archive=out/'all_emitted_overlay.a';run_command('archive_full',[ar,'rcs',full_archive,obj])
    defined=run_command('full_defined',[nm,'--defined-only','--demangle',full_archive]);undefined=undefs(run_command('full_undefined',[nm,'--undefined-only','--demangle',full_archive]))
    images={module:Path(rows[0]['original_bytes']['image_path']).read_bytes()};resident_path=None;resident_elf=None
    module_command=next(c for c in analysis_receipt['commands']if c['name']=='MOVIER')
    if len(module_command['argv'])==8:
        resident_path=Path(module_command['argv'][-2]);resident_elf=resident_path.read_bytes()
        require(hashlib.sha256(resident_elf).hexdigest()==module_command['argv'][-1],'resident ELF CLI identity pin changed')
        require(analysis_receipt['inputs'].get(str(resident_path))==module_command['argv'][-1],'resident ELF not bound in analysis receipt inputs')
    findings=authenticated_address_findings(rows,images,resident_elf)
    model=validate_model(header,cpp,rows,module,image_sha,defined,undefined,NATIVE_FIELD_REF_ERROR_UNDEFS,blocked_source_addresses=findings)
    object_defined=run_command('object_defined',[nm,'--defined-only','--demangle',obj]);object_undefined=undefs(run_command('object_undefined',[nm,'--undefined-only','--demangle',obj]))
    object_model=validate_model(header,cpp,rows,module,image_sha,object_defined,object_undefined,NATIVE_FIELD_REF_ERROR_UNDEFS,blocked_source_addresses=findings)
    require(model==object_model,'archived actual object has different symbol/ABI/dependency model')
    e2_binary=e2_run/'MOVIER/overlay_e2.exe'
    require((e2_run/'MOVIER/native_typed_retail_v2.cpp').read_text()==cpp,'E2 native source differs from emitted module')
    require((e2_run/'MOVIER/native_typed_retail_v2.hpp').read_text()==header,'E2 native header differs from emitted module')
    e2_symbols=run_command('E2_defined',[nm,'--defined-only','--demangle',e2_binary])
    e2_binding=validate_model(header,cpp,rows,module,image_sha,e2_symbols,[],NATIVE_FIELD_REF_ERROR_UNDEFS,blocked_source_addresses=findings,allow_other_defined_functions=True)
    tests=negative_controls(header,cpp,rows,module,image_sha,defined,undefined,NATIVE_FIELD_REF_ERROR_UNDEFS,findings)
    matrix=json.loads((e2_run/'FUNCTION_MATRIX.json').read_text())
    measured=validate_e2_matrix(matrix,rows,e2_receipt,overlay_run/'RUN_RECEIPT.json',e2_binary)
    tests+=e2_negative_controls(matrix,rows,e2_receipt,overlay_run/'RUN_RECEIPT.json',e2_binary)
    for label,receipt in(('stale_analysis_source_pin',analysis_receipt),('stale_E2_source_pin',e2_receipt)):
        planted=copy.deepcopy(receipt);planted['inputs'][next(iter(planted['inputs']))]='0'*64
        try:verify_receipt_pins(planted)
        except ValueError as error:tests.append({'plant':label,'status':'REJECTED','reason':str(error)})
        else:raise ValueError('plant accepted '+label)
    e2_bad={r['native_name']for r in matrix if r['E2_membership']=='unverified'};excluded=e2_bad|set(model['source_blocked_functions']);remaining={r['native_name']for r in rows}-excluded
    require(not{callee for caller in remaining for callee in model['callee_edges'][caller]}-remaining,'excluded/unverified callee remains required by provisional subset')
    subset_rows=[r for r in rows if r['native_name']in remaining];sh,sc=slice_sources(header,cpp,excluded);(out/'subset.hpp').write_text(sh);(out/'subset.cpp').write_text(sc.replace('#include "native_typed_retail_v2.hpp"','#include "subset.hpp"'))
    run_command('compile_subset',[cc,'-std=c++23','-O1','-Wall','-Wextra','-Werror','-I',out,'-I',fork/'runtime/include','-c',out/'subset.cpp','-o',out/'subset.o'])
    run_command('archive_subset',[ar,'rcs',out/'provisional_source_filtered_overlay.a',out/'subset.o'])
    sd=run_command('subset_defined',[nm,'--defined-only','--demangle',out/'provisional_source_filtered_overlay.a']);su=undefs(run_command('subset_undefined',[nm,'--undefined-only','--demangle',out/'provisional_source_filtered_overlay.a']))
    subset_model=validate_model(sh,sc,subset_rows,module,image_sha,sd,su,NATIVE_FIELD_REF_ERROR_UNDEFS)
    inputs=[Path(__file__),Path(__file__).with_name('evidence.py'),directory/'overlay_native.hpp',directory/'overlay_native.cpp',directory/'overlay_compile.cpp',obj,overlay_run/'RUN_RECEIPT.json',overlay_run/'overlay_conversion_rows.jsonl',e2_run/'FUNCTION_MATRIX.json',e2_run/'E2_RECEIPT.json',e2_binary,e2_run/'MOVIER/native_typed_retail_v2.cpp',e2_run/'MOVIER/native_typed_retail_v2.hpp',Path(rows[0]['original_bytes']['image_path']),Path(policy.__file__),fork/'runtime/include/ps2/fpu.hpp',nm,ar,cc]+([resident_path]if resident_path is not None else[])
    result={'schema':'mkar.overlay-object-ABI-assessment/v1','status':'ACTUAL_OBJECT_ARCHIVE_E2_ABI_MEASURED_ADMISSION_UNDETERMINED',
        'inputs':{str(p.resolve()):sha(p)for p in inputs},'commands':commands,'all_overlay_entries':len(all_rows),'emitted_entries':len(rows),
        'analysis_refusals':len(all_rows)-len(rows),'producer_receipt_source_bindings':source_binding,'full_object':model,'actual_object_equals_archive_model':True,'source_address_findings':findings,'resident_ELF_context_bound':resident_path is not None,'source_address_scan_scope':'authenticated exact LUI/JR/ADDIU return leaves against selected module full-file/requested-fill and resident ELF PT_LOAD memsz intervals; not a whole-program numeric-role proof','E2_measurement_matrix':measured,
        'E2_symbol_binding':{'actual_defined_functions':e2_binding['actual_defined_functions'],'entry_functions':e2_binding['entry_functions'],
            'native_view_functions':e2_binding['native_view_functions'],'scope':'Diagnostic executable symbol binding only; its reference VM is never a native-object dependency'},
        'E2_unverified_functions':sorted(e2_bad),'excluded_functions':sorted(excluded),'provisional_source_filtered_entries':len(remaining),
        'provisional_source_filtered_object':subset_model,'source_filtered_subset_dependency_closed':True,
        'negative_controls':tests,'outputs':{str(p):sha(p)for p in out.iterdir()if p.is_file()},
        'Tier3_eligible_count':None,'Tier3_admission':'UNDETERMINED_PENDING_GENERIC_IMAGE_ROLE_GUARD_REVIEW',
        'native_Tier4_admission':'OPEN','transformed_credit_added':0,'native_credit_added':0,
        'scope':'Exact generated object/archive/E2 symbols, ABI, module-local callee closure and source-qualified constructed observation evidence only. Any actual source address findings and all E2 nonpasses remain explicit. The filtered archive is not a new E2 measurement or promoted.'}
    (out/'ASSESSMENT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('all_overlay_entries','emitted_entries','analysis_refusals','provisional_source_filtered_entries','Tier3_admission')}))
if __name__=='__main__':
    try:main()
    except(ValueError,KeyError)as error:print('REFUSED:',error);raise SystemExit(2)
