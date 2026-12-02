"""Per-image constructed/held-out/alias E2 checks; reference VM is test-only.

Consumes actual field-view overlay outputs. Missing mappings and partial-width
aliases refuse. No historical saved-state/native admission credit is claimed.
"""
from __future__ import annotations
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,why):
    if not ok:raise ValueError(why)
def replace(s,a,b):require(s.count(a)==1,'Reference source shape changed:'+a[:80]);return s.replace(a,b,1)
TYPES={1:'std::uint8_t',2:'std::uint16_t',4:'std::uint32_t',8:'std::uint64_t',9:'float'}
def width(t):return 4 if t==9 else t

def dispatch(rows):
    lines=[];entries=[]
    for index,row in enumerate(rows):
        name=row['native_name'];params=row['params'];fields=[];args=[];mask=0;sizes=[512]*8
        out=[f'static E2Result invoke_{index}(std::uint64_t* gpr,float* fpr,E2SpanArg* spans) {{',
             '(void)gpr;(void)fpr;(void)spans;E2Result result{};',f'result.ret_kind={row["return_kind"]};']
        has_struct=any(p['kind'] in(5,6)for p in params)
        for p in params:
            reg=p['register'];kind=p['kind']
            if kind==0:args.append(f'static_cast<std::uint32_t>(gpr[{reg}])')
            elif kind==1:args.append(f'gpr[{reg}]')
            elif kind==2:args.append(f'fpr[{reg}]')
            else:
                require(kind in(5,6),'Non-native memory argument in strict overlay output')
                k=reg-4;mask|=1<<k;view=f'view_{reg}';out.append(f'mka::retail::generated_v2::{name}_arg{reg}_view {view}{{}};');args.append(view)
                for f in p['struct_fields']:
                    off,t=f['offset'],f['type'];w=width(t);ctype=TYPES[t];slot=f'slot_{reg}_{off:04x}';var=f'value_{reg}_{off:04x}'
                    sizes[k]=max(sizes[k],off+w)
                    out+=[f'std::uint64_t raw_{var}=0;for(unsigned j=0;j<{w}u;++j)raw_{var}|=std::uint64_t(spans[{k}].data[{off}u+j])<<(j*8u);',
                          f'{ctype} {var}='+ (f'std::bit_cast<float>(static_cast<std::uint32_t>(raw_{var}));' if t==9 else f'static_cast<{ctype}>(raw_{var});'),
                          f'mka::retail::generated_v2::NativeFieldRef<{ctype},true> {slot}({var});']
                    for prev in fields:
                        pk,po,pt,ps=prev;pw=width(pt)
                        if w==pw and (t==pt or {t,pt}=={4,9}):
                            out.append(f'if(spans[{k}].data+{off}u==spans[{pk}].data+{po}u){slot}=decltype({slot})({ps});')
                        else:
                            out.append(f'if(reinterpret_cast<std::uintptr_t>(spans[{k}].data)+{off}u<reinterpret_cast<std::uintptr_t>(spans[{pk}].data)+{po+pw}u && reinterpret_cast<std::uintptr_t>(spans[{pk}].data)+{po}u<reinterpret_cast<std::uintptr_t>(spans[{k}].data)+{off+w}u)throw std::logic_error("diagnostic_unproved_partial_width_alias");')
                    out.append(f'{view}.f_{off:04x}={slot};');fields.append((k,off,t,slot))
        call=f'mka::retail::generated_v2::{name}'+('_native_view'if has_struct else '')+'('+','.join(args)+')'
        ret=row['return_kind']
        if ret==0:out.append(call+';')
        elif ret in(1,2):out.append('result.ret_u64='+call+';')
        elif ret==3:out.append('result.ret_f32=std::bit_cast<std::uint32_t>('+call+');')
        else:raise ValueError('Raw pointer return in overlay candidate')
        for p in params:
            if p['kind']!=5:continue
            reg=p['register'];k=reg-4
            for f in p['struct_fields']:
                off,t=f['offset'],f['type'];w=width(t);value=f'view_{reg}.f_{off:04x}.get()'
                raw=f'std::bit_cast<std::uint32_t>({value})'if t==9 else f'static_cast<std::uint64_t>({value})'
                out.append(f'{{const std::uint64_t raw={raw};for(unsigned j=0;j<{w}u;++j)spans[{k}].data[{off}u+j]=std::uint8_t(raw>>(j*8u));}}')
        out+=['return result;','}'];lines+=out
        entries.append(f'{{0x{row["address"]}u,"{name}",{row["stack_frame_size"]}u,{mask}u,{ret},&invoke_{index},'+'{'+','.join(f'{v}u'for v in sizes)+'},'+str(sum(1<<(p['register']-4)for p in params if p['kind']==1))+'u},')
    return '\n'.join(lines)+'\nconst E2Entry kE2Entries[]={\n'+'\n'.join(entries)+'\n};\n'

def adapt_reference(s):
    s=replace(s,'#include "e2_dispatch.inc"','#include "e2_dispatch.inc"')
    begin=s.index('std::vector<ElfSeg> parse_elf(');end=s.index('\nstd::uint32_t elf_word',begin)
    s=s[:begin]+'''std::vector<ElfSeg> parse_elf(std::span<const std::uint8_t>b) {
 if(b.size()<64||le32(b,0)!=0x336f574du||64ull+le32(b,12)+le32(b,16)!=b.size())throw std::runtime_error("unbound_MWo3_reference_mapping");
 return {{le32(b,8)+64u,std::uint32_t(b.size()-64u),64u}};
}
'''+s[end:]
    s=replace(s,'    const bool wide_heldout = argc > 2 && std::string_view(argv[2]) == "--heldout64";','    const bool wide_heldout = heldout;')
    s=replace(s,'    bool timed_out{false};','    bool timed_out{false};\n    bool bad_memory{false};\n    int alias_base{-1};')
    begin=s.index('    const std::uint8_t* ro_ptr_at(');end=s.index('\n    std::uint8_t* ptr_at',begin)
    s=s[:begin]+'''    const std::uint8_t* ro_ptr_at(std::uint32_t,std::uint32_t)const{return nullptr;}
'''+s[end:]
    s=replace(s,'        if (!p) return T{};','        if (!p) {bad_memory=true;return T{};}')
    s=replace(s,'        if (!p) return;','        if (!p) {bad_memory=true;return;}')
    s=replace(s,'            const auto i = recomp::decode(elf_word(elf, segs, pc), pc);','''            bool mapped=false;for(const auto&s:segs)if(pc>=s.vaddr&&std::uint64_t(pc)-s.vaddr+4<=s.filesz)mapped=true;
            if(!mapped){bad_memory=true;return;}
            const auto i = recomp::decode(elf_word(elf, segs, pc), pc);''')
    s=replace(s,'            const auto ds = recomp::decode(elf_word(elf, segs, pc + 4), pc + 4);','''            mapped=false;for(const auto&s:segs)if(pc+4>=s.vaddr&&std::uint64_t(pc+4)-s.vaddr+4<=s.filesz)mapped=true;
            if(!mapped){bad_memory=true;return;}
            const auto ds = recomp::decode(elf_word(elf, segs, pc + 4), pc + 4);''')
    s=replace(s,'                       const std::array<std::vector<std::uint8_t>,8>& buffers) {',
              '                       const std::array<std::vector<std::uint8_t>,8>& buffers,const E2SpanArg* inputs) {')
    s=replace(s,'    for(unsigned k=0;k<8;++k)if((entry.mem_mask&(1u<<k)) && buffers[k]!=vm.spans[k])return false;',
              '''    if(vm.alias_base>=0){
        for(unsigned k=0;k<8;++k)if((entry.mem_mask&(1u<<k))&&inputs[k].data!=inputs[vm.alias_base].data){std::fprintf(stderr,"ALIAS_RELATION_MISMATCH\\n");return false;}
        return buffers[vm.alias_base]==vm.spans[vm.alias_base];
    }
    for(unsigned k=0;k<8;++k)if((entry.mem_mask&(1u<<k)) && buffers[k]!=vm.spans[k])return false;''')
    s=s.replace('matches_reference(e,vm,cpp_res,cpp_bufs)','matches_reference(e,vm,cpp_res,cpp_bufs,cpp_spans)')
    s=s.replace('matches_reference(e,vm,corrupted,cpp_bufs)','matches_reference(e,vm,corrupted,cpp_bufs,cpp_spans)')
    s=s.replace('matches_reference(e,vm,cpp_res,corrupted)','matches_reference(e,vm,cpp_res,corrupted,cpp_spans)')
    s=replace(s,'    const auto elf = read_file(argv[1]);','''    const bool heldout=argc>3&&std::string(argv[3])!="baseline";
    const bool alias=argc>3&&(std::string(argv[3])=="alias"||std::string(argv[3])=="alias_plant");
    const bool alias_plant=argc>3&&std::string(argv[3])=="alias_plant";
    const bool width_plant=argc>3&&std::string(argv[3])=="width_plant";
    const std::uint32_t selected=argc>2?std::stoul(argv[2],nullptr,16):0u;
    const auto elf = read_file(argv[1]);''')
    s=replace(s,'    const std::array<std::uint32_t, 5> small_seeds = {0u, 1u, 2u, 7u, 16u};','    const std::array<std::uint32_t,5> small_seeds=heldout?std::array<std::uint32_t,5>{3u,5u,11u,23u,31u}:std::array<std::uint32_t,5>{0u,1u,2u,7u,16u};')
    s=replace(s,'    const std::array<std::uint32_t, 6> scalar_seeds = {\n        0u, 1u, 0xFFFFFFFFu, 0x7FFFFFFFu, 0x80000000u, 0x12345678u\n    };','    const std::array<std::uint32_t,6> scalar_seeds=heldout?std::array<std::uint32_t,6>{0xa5a5a5a5u,0x55555555u,0xaaaaaaaau,0x80000001u,0xfffffffeu,0xdeadbeefu}:std::array<std::uint32_t,6>{0u,1u,0xffffffffu,0x7fffffffu,0x80000000u,0x12345678u};')
    s=replace(s,'        const auto& e = kE2Entries[ei];','        const auto& e = kE2Entries[ei];\n        if(selected&&e.entry!=selected)continue;')
    s=replace(s,'std::uint32_t rng = 0x9E3779B9u ^','std::uint32_t rng = (heldout?0x4b1d07e3u:0x9E3779B9u) ^')
    s=replace(s,'            vm.stack.assign(kStackSize, 0u);','            vm.stack.assign(kStackSize, 0u);\n            vm.r[28]=0x53504e5800000000ull+tc;')
    s=replace(s,'            vm.run(e.entry);','''            if(alias&&e.mem_mask) {
                unsigned base=0;while(!(e.mem_mask&(1u<<base)))++base;
                std::size_t extent=0;for(unsigned k=0;k<8;++k)if(e.mem_mask&(1u<<k))extent=std::max(extent,cpp_bufs[k].size());
                cpp_bufs[base].resize(extent);vm.spans[base].resize(extent);vm.alias_base=int(base);
                for(unsigned k=0;k<8;++k)if(e.mem_mask&(1u<<k)){cpp_spans[k]={cpp_bufs[base].data(),std::uint32_t(extent)};vm.r[4+k]=0x10000000u*(base+1u);}
            }
            vm.run(e.entry);
            if(vm.bad_memory){std::fprintf(stderr,"REFERENCE_UNMAPPED_MEMORY %s tc=%zu\\n",e.name,tc);fn_ok=false;break;}''')
    s=replace(s,'            const E2Result cpp_res = e.invoke(gpr, fpr, cpp_spans);','''            E2Result cpp_res;
            try{cpp_res=e.invoke(gpr,fpr,cpp_spans);}catch(const std::exception&error){std::fprintf(stderr,"NATIVE_PREREQUISITE_REFUSED %s tc=%zu %s\\n",e.name,tc,error.what());fn_ok=false;break;}''')
    s=replace(s,'            const bool match=matches_reference(e,vm,cpp_res,cpp_bufs,cpp_spans);',
              '''            if(width_plant)cpp_res.ret_u64=static_cast<std::uint8_t>(cpp_res.ret_u64);
            if(alias_plant&&vm.alias_base>=0)for(unsigned k=unsigned(vm.alias_base)+1;k<8;++k)if(e.mem_mask&(1u<<k)){cpp_spans[k].data=cpp_bufs[k].data();break;}
            const bool match=matches_reference(e,vm,cpp_res,cpp_bufs,cpp_spans);''')
    # Per-entry subprocesses cannot each contain both return and memory plants.
    # These two original corruption plants remain separately observed fields.
    s=replace(s,'    return (mismatches == 0 && skipped_timeout == 0 && defect_ret_caught && defect_buf_caught) ? 0 : 1;','    return (tested>0 && mismatches==0 && skipped_timeout==0)?0:1;')
    s=s.replace('(defect_ret_caught && defect_buf_caught) ? "REJECTED" : "FAILED"',
                '(defect_ret_caught && defect_buf_caught) ? "REJECTED" : "PARTIAL_PER_FUNCTION"')
    return '#include <string>\n#include <stdexcept>\n'+s

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--fork',required=True,type=Path);ap.add_argument('--run',required=True,type=Path);ap.add_argument('--build-reference',required=True,type=Path);ap.add_argument('--out',required=True,type=Path);args=ap.parse_args()
    root=args.fork.resolve();run=args.run.resolve();out=args.out.resolve();require(out.drive.lower()=='d:','Outputs must be on D:');out.mkdir(parents=True,exist_ok=False)
    receipt=json.loads((run/'RUN_RECEIPT.json').read_text());pins={str(Path(__file__).resolve()):sha(__file__)}
    for section in('inputs','outputs'):
        for p,h in receipt[section].items():require(sha(p)==h,'Stale overlay run:'+p)
    rows=[r for r in map(json.loads,(run/'overlay_conversion_rows.jsonl').read_text().splitlines())if r['analysis_status']=='typed_analysis_pass']
    source=root/'tests/test_native_typed_v2_e2.cpp';pins[str(source)]=sha(source);reference=source.read_text()
    cache=(args.build_reference/'CMakeCache.txt').read_text();compiler=Path(re.search(r'^CMAKE_CXX_COMPILER:[^=]+=(.+)$',cache,re.M)[1]);pins[str(compiler)]=sha(compiler)
    temp=out/'temp';temp.mkdir();env=dict(os.environ,TMP=str(temp),TEMP=str(temp),TMPDIR=str(temp));env['PATH']=str(compiler.parent)+os.pathsep+env.get('PATH','')
    commands=[];observations=[]
    (out/'PRODUCER_SNAPSHOT.py').write_bytes(Path(__file__).read_bytes())
    def pin_project_headers(paths,include_dirs):
        pending=list(paths);seen=set()
        while pending:
            path=Path(pending.pop()).resolve()
            if path in seen:continue
            seen.add(path);pins[str(path)]=sha(path)
            for include in re.findall(r'^\s*#\s*include\s*"([^"\n]+)"',path.read_text(),re.M):
                resolved=next((base/include for base in [path.parent,*include_dirs]if(base/include).is_file()),None)
                require(resolved is not None,'Unresolved project header:'+str(path)+':'+include);pending.append(resolved)
    for module in sorted({r['module']for r in rows}):
        stem=module.removesuffix('.ovl');target=out/stem;target.mkdir();selected=[r for r in rows if r['module']==module]
        for original,name in((run/stem/'overlay_native.hpp','native_typed_retail_v2.hpp'),(run/stem/'overlay_native.cpp','native_typed_retail_v2.cpp')):
            (target/name).write_bytes(original.read_bytes());pins[str(original)]=sha(original)
        require('NativeFieldRef' in(target/'native_typed_retail_v2.hpp').read_text(),'Field-view ABI required for alias E2')
        (target/'e2_dispatch.inc').write_text(dispatch(selected),encoding='utf-8');(target/'overlay_e2.cpp').write_text(adapt_reference(reference),encoding='utf-8')
        pin_project_headers([target/'overlay_e2.cpp',target/'native_typed_retail_v2.cpp',run/'source/r5900.cpp'],[target,run/'source',root/'runtime/include'])
        binary=target/'overlay_e2.exe';argv=[str(compiler),'-std=c++23','-O1','-static','-DE2_NO_MEMSPAN=1','-Wall','-Wextra','-Werror','-I',str(target),'-I',str(run/'source'),'-I',str(root/'runtime/include'),str(target/'overlay_e2.cpp'),str(target/'native_typed_retail_v2.cpp'),str(run/'source/r5900.cpp'),'-o',str(binary)]
        p=subprocess.run(argv,cwd=out,env=env,capture_output=True,text=True);(target/'compile.log').write_text(p.stdout+p.stderr);commands.append({'name':stem+'_compile','argv':argv,'exit_code':p.returncode});require(p.returncode==0,'E2 compile:'+p.stdout+p.stderr)
        image=receipt['modules'][module]['image_path']
        for row in selected:
            for mode in('baseline','heldout','alias'):
                if mode=='alias'and sum(p['kind']in(5,6)for p in row['params'])<2:continue
                argv=[str(binary),image,row['address'],mode];log=target/(row['address']+'_'+mode+'.log')
                try:p=subprocess.run(argv,cwd=out,env=env,capture_output=True,text=True,timeout=12);text=p.stdout+p.stderr;code=p.returncode
                except subprocess.TimeoutExpired as error:text=str(error);code='PROCESS_TIMEOUT'
                log.write_text(text,encoding='utf-8');observations.append({'module':module,'image_sha256':row['image_sha256'],'address':row['address'],'native_name':row['native_name'],'mode':mode,'argv':argv,'exit_code':code,'log':str(log),'log_sha256':sha(log),'summary':text.splitlines()[-1:]})
            if len(observations)%50<3:print(f'{module}: {len(observations)} actual comparison observations',flush=True)
        # Corrupt real positive cases and require normal comparator rejection.
        plants=[]
        def plant(label,argv,marker):
            p=subprocess.run(argv,cwd=out,env=env,capture_output=True,text=True,timeout=12);log=target/(label+'.log');log.write_text(p.stdout+p.stderr)
            require(p.returncode==1 and marker in p.stdout+p.stderr,'Planted '+label+' did not reach expected comparison rejection')
            plants.append({'plant':label,'argv':argv,'exit_code':p.returncode,'expected_exit_code':1,'rejection_marker':marker,'log':str(log),'log_sha256':sha(log)})
        constant=next((r for r in selected if r['address']=='007f7128'),None)
        require(constant is not None,'Original return-delay plant function absent')
        plant('width_truncation_u32_to_u8',[str(binary),image,constant['address'],'width_plant'],'MISMATCH')
        raw=bytearray(Path(image).read_bytes());offset=constant['original_bytes']['file_offset'];end=offset+int(constant['original_bytes']['end_exclusive'],16)-int(constant['original_bytes']['begin'],16)
        delay_offset=next(o+4 for o in range(offset,end-4,4)if raw[o:o+4]==bytes.fromhex('0800e003') and int.from_bytes(raw[o+4:o+8],'little')==0x24020100)
        raw[delay_offset:delay_offset+4]=bytes(4);mutated=target/'planted_return_delay_NOP.ovl';mutated.write_bytes(raw)
        plant('original_return_delay_instruction_removed',[str(binary),str(mutated),constant['address'],'heldout'],'MISMATCH')
        alias_row=next(r for r in selected if any(o['address']==r['address']and o['mode']=='alias'and o['exit_code']==0 for o in observations))
        plant('same_alias_projection_broken',[str(binary),image,alias_row['address'],'alias_plant'],'ALIAS_RELATION_MISMATCH')
    for p,h in pins.items():require(sha(p)==h,'Source changed during E2:'+p)
    matrix=[]
    for row in rows:
        actual=[o for o in observations if o['module']==row['module']and o['image_sha256']==row['image_sha256']and o['address']==row['address']]
        failures=[o for o in actual if o['exit_code']!=0]
        reasons=[]
        for o in failures:
            log=Path(o['log']).read_text()
            reason='unproved_partial_width_alias'if'diagnostic_unproved_partial_width_alias'in log else'reference_bounded_timeout'if'bounded-timeout'in log else'comparison_failure_or_prerequisite_refusal'
            if reason not in reasons:reasons.append(reason)
        matrix.append({'module':row['module'],'image_sha256':row['image_sha256'],'address':row['address'],'native_name':row['native_name'],
            'observed_modes':[{k:o[k]for k in('mode','exit_code','log','log_sha256')}for o in actual],
            'E2_membership':'unverified'if failures else'constructed_component_all_measured_modes_pass_only',
            'membership_reasons':reasons or['All required constructed baseline, held-out and applicable alias observations passed; original game-state/caller/lifetime/ownership proof remains separate'],
            'original_game_state_comparisons':0,'native_admission':'OPEN','credit_added':0})
    (out/'FUNCTION_MATRIX.json').write_text(json.dumps(matrix,indent=2)+'\n')
    result={'schema':'mkar.overlay-e2-measurement/v1','scope':'Constructed non-null args and independent held-out seed corpus; no original61-state/historical-invocation/native admission',
        'run_receipt':str(run/'RUN_RECEIPT.json'),'run_receipt_sha256':sha(run/'RUN_RECEIPT.json'),'inputs':pins,'commands':commands,'observations':observations,
        'candidate_functions':len(rows),'comparison_observations':len(observations),'observations_passed':sum(o['exit_code']==0 for o in observations),
        'observations_refused_or_failed':sum(o['exit_code']!=0 for o in observations),'comparison_plants':plants,
        'GP_prerequisite_controls':{'path':str(run/'controls.log'),'sha256':sha(run/'controls.log'),'scope':'GP copy, compare, address construction refuse before provenance; never fold unknown GP to zero'},
        'function_matrix':str(out/'FUNCTION_MATRIX.json'),'constructed_all_measured_modes_pass':sum(r['E2_membership']!='unverified'for r in matrix),
        'unverified_candidate_functions':sum(r['E2_membership']=='unverified'for r in matrix),'original_game_state_comparisons':0,
        'outputs':{str(p):sha(p)for p in out.rglob('*')if p.is_file()},'native_admission':'OPEN','credit_added':0}
    (out/'E2_RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('candidate_functions','comparison_observations','observations_passed','observations_refused_or_failed')}))
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError)as e:print('REFUSED:',e);raise SystemExit(2)
