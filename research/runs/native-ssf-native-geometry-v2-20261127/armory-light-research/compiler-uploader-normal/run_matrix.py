"""Bounded private compiler check; no repository writes, oracle or model execution.

Public receipt/source may be reviewed separately. ELF bytes, objects, compiler
binaries and native probe executable remain private on D: and are not deliverables.
"""
from pathlib import Path
import datetime, hashlib, importlib.util, json, os, re, shutil, struct, subprocess, sys, time
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
PARENT=Path('/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation')
FORK=PARENT/'external/forks/ps2-native-recomp'
SOURCE=Path('/mnt/d/Codex/work/mkar-material-light-20261130/source')
TOOL=Path('/opt/mkar-decomp/toolchain')
ELF=PARENT/'research/inputs/SLUS_214.10'
EXPECTED='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(path):return {'path':str(path),'sha256':sha(path.read_bytes()),'bytes':path.stat().st_size}
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def data(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def no_oracle():
    # Read-only inspection; never stop, kill, reserve or alter another process.
    argv=['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command',
          'Get-Process | Where-Object { $_.ProcessName -match "^(ps2run|pcsx2|pcsx2-qt|pcsx2-avx2)$" } | Select-Object ProcessName,Id,Path | ConvertTo-Json -Compress']
    result=subprocess.run(argv,capture_output=True,text=True,timeout=30)
    if result.returncode:raise RuntimeError('Windows process inspection refused: '+result.stderr)
    windows=json.loads(result.stdout) if result.stdout.strip() else []
    if isinstance(windows,dict):windows=[windows]
    linux=[]
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit():
            try:
                comm=(entry/'comm').read_text().strip()
                if re.match(r'^(?:ps2run|pcsx2)(?:[.-].*)?$',comm,re.I):linux.append({'pid':int(entry.name),'comm':comm})
            except (FileNotFoundError,PermissionError,ProcessLookupError):pass
    check={'time_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'windows':windows,'wsl':linux,'windows_command':argv}
    if windows or linux:raise RuntimeError('Live oracle found; do not run compilers: '+json.dumps(check))
    return check
def main():
    assert shutil.disk_usage('/mnt/d').free>=12*(1<<30)
    output=ROOT/'matrix-02';assert not output.exists(),'Preserve prior runs: fresh output required'
    output.mkdir();temp=output/'temp';temp.mkdir()
    if hasattr(os,'sched_setaffinity'):
        available=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{available[0]})
    env=dict(os.environ,TMPDIR=str(temp),TMP=str(temp),TEMP=str(temp),PYTHONDONTWRITEBYTECODE='1',
             XDG_CACHE_HOME=str(temp/'cache'),MAKEFLAGS='-j1',CMAKE_BUILD_PARALLEL_LEVEL='1',CARGO_BUILD_JOBS='1')
    raw=ELF.read_bytes();assert sha(raw)==EXPECTED
    assert raw[:6]==b'\x7fELF\x01\x01'
    header=struct.unpack_from('<16sHHIIIIIHHHHHH',raw)
    segments=[];gp=None
    for i in range(header[10]):
        p=struct.unpack_from('<8I',raw,header[5]+i*header[9])
        if p[0]==1:segments.append({'offset':p[1],'vaddr':p[2],'filesz':p[4],'memsz':p[5],'flags':p[6]})
        if p[0]==0x70000000 and p[4]>=24:gp=struct.unpack_from('<I',raw,p[1]+20)[0]
    from elftools.elf.elffile import ELFFile
    with ELF.open('rb') as stream:
        reginfo=ELFFile(stream).get_section_by_name('.reginfo')
        assert reginfo and reginfo['sh_size']==24
        gp=struct.unpack_from('<I',reginfo.data(),20)[0]
        gp_pin={'section':'.reginfo','file_offset':reginfo['sh_offset'],'bytes':24,'sha256':sha(reginfo.data())}
    assert gp==6635760,('GP not independently joined',gp)
    def original(start,end):
        n=end-start+1
        segment=next(s for s in segments if s['vaddr']<=start and start+n<=s['vaddr']+s['filesz'])
        off=segment['offset']+start-segment['vaddr'];body=raw[off:off+n]
        return body,{'address':f'{start:08X}','end_inclusive':f'{end:08X}','bytes':n,'words':n//4,
                     'file_offset':off,'pt_load':segment,'sha256':sha(body)}
    uploader,uploader_pin=original(0x1D2670,0x1D2B3F)
    listing=data(SOURCE/'ins_001d2670.json');meta=listing['meta'];instructions=listing['listing']['items']
    assert int(meta['body_start'],16)==0x1D2670 and int(meta['body_end'],16)==0x1D2B3F and meta['body_size']==1232
    assert len(instructions)==308
    for i,row in enumerate(instructions):
        assert int(row['address'],16)==0x1D2670+4*i
        assert bytes.fromhex(row['bytes'])==uploader[4*i:4*i+4]
    assert uploader==(SOURCE/'ins_001d2670.original.bin').read_bytes()
    block,block_pin=original(0x318588,0x31860F)
    # End PC31860C includes its4byte word; range is inclusive through31860F.
    block_pin['last_instruction']='0031860C'
    full_meta=data(ROOT/'meta_003182b0.json');full_listing=data(ROOT/'ins_003182b0.json')
    assert int(full_meta['address'],16)==0x3182B0 and int(full_meta['body_end'],16)==0x31882F
    assert full_meta['body_size']==1408 and not full_listing['has_more']
    full,full_pin=original(0x3182B0,0x31882F)
    assert len(full_listing['items'])==352
    for i,row in enumerate(full_listing['items']):
        assert int(row['address'],16)==0x3182B0+4*i
        assert bytes.fromhex(row['bytes'])==full[4*i:4*i+4]
    selected=[row for row in full_listing['items'] if 0x318588<=int(row['address'],16)<=0x31860C]
    assert len(selected)==34 and b''.join(bytes.fromhex(row['bytes']) for row in selected)==block
    (output/'block.joined.private.txt').write_text('\n'.join(f'{r["address"]} {r["bytes"]} {r["instruction"]}' for r in selected)+'\n')
    private_original={'elf_sha256':EXPECTED,'main_gp':gp,'functions':[dict(uploader_pin,raw_hex=uploader.hex())]}
    save(output/'ORIGINALS.private.json',private_original)
    checker_path=FORK/'tools/research/compiler_matching_linux.py'
    spec=importlib.util.spec_from_file_location('strict_original_checker',checker_path)
    checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
    decisions=PARENT/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json'
    decision=data(decisions)
    def locate_amendments(value):
        if isinstance(value,dict):
            if isinstance(value.get('amendments'),dict) and all('A'+str(i) in value['amendments'] for i in range(1,9)):return value['amendments']
            for v in value.values():
                found=locate_amendments(v)
                if found:return found
        return None
    amendments=locate_amendments(decision);assert amendments
    agents=PARENT/'AGENTS.md'
    pilot=next(p for p in re.split(r'\n\s*\n',agents.read_text()) if 'matching-source/native-data pilot' in p)
    (ROOT/'matching_source_pilot_paragraph.txt').write_text(pilot+'\n')
    receipt={'schema':'mkar.armory.compiler-bounded-probe.v1','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
             'status':'RUNNING','elf':pin(ELF),'pt_load_segments':segments,'main_gp':gp,'main_gp_source':gp_pin,
             'original_uploader':dict(uploader_pin,listing_all_words_joined=True,extent_verified=True,abi_observed='a0 Light; a1 inverse Matrix; f12 h; f13 g; candidate C parameter allocation remains a hypothesis'),
             'interior_block':dict(block_pin,status='WHOLE_FUNCTION_MATCH_NOT_APPLICABLE',containing_function=full_pin,
                 reason='No standalone original function boundary: entry3182B0, interior318588..31860C, exits/branches continue to318610. Probe function only covers scalar calculation on supplied inverse AT row, not frame/inversion callees or original stack/control-flow context.'),
             'inputs':[pin(ROOT/'PROGRAM_INFO.json'),pin(SOURCE/'ins_001d2670.json'),pin(SOURCE/'dec_001d2670.json'),pin(ROOT/'meta_003182b0.json'),pin(ROOT/'ins_003182b0.json')],
             'provenance':{'parent_owner_decision':pin(decisions),'amendments_A1_A8':amendments,
                'parent_agents':pin(agents),'matching_source_pilot_paragraph':pin(ROOT/'matching_source_pilot_paragraph.txt'),
                'matching_source_pilot_contract':pin(PARENT/'NATIVE_PORT_EXECUTION_CONTRACT.md'),
                'rules':['Compiler experiment separate from admission; preserve original AOT.','Whole original untrimmed function bytes and supported original-address relocations required.','Defined/local placement unknown remains refused.','Matching-source/native-data pilot does not prove native64bit layouts, ABI, callees, ownership or production integration.']},
             'driver':pin(Path(__file__)),'checker':pin(checker_path),'prior_driver':pin(Path('/mnt/d/Codex/work/mkar-material-light-20261130/matching_driver.py')),
             'cpu_affinity':sorted(os.sched_getaffinity(0)),'concurrency':1,'canonical_sources_edited':False,'oracle_executions':0,'model_calls':0,
             'ownership_admissions':0,'transformed_credit_added':0,'native_credit_added':0,'process_checks':[],'cells':[]}
    sources=[('uploader',ROOT/'uploader_candidate.c','func_001D2670'),('constructed_interior_scalar_probe',ROOT/'normal_scale_probe.c','constructed_normal_scale')]
    receipt['drafts']={name:pin(path) for name,path,_ in sources}
    save(output/'RESULT.json',receipt)
    for build in ('3.0.1b198-051011','3.0.1b205-051227','3.0.1b210-060308'):
        compiler=TOOL/'mwcps2'/build/'mwccps2.exe'
        for opt in ('-O3','-O4'):
            receipt['process_checks'].append(no_oracle())
            for kind,source,symbol in sources:
                assert not any(token in source.read_bytes() for token in (b'__asm',b'INCLUDE_ASM',b'g_ram',b'c.r['))
                obj=output/(kind+'_'+build+'_'+opt[1:]+'.o')
                argv=[str(TOOL/'bin/wibo'),str(compiler),'-c','-nostdinc','-stderr',opt,'-sdatathreshold','8',str(source),'-o',str(obj)]
                start=time.perf_counter();cell={'build':build,'optimization':opt,'scope':kind,'argv':argv,'source':pin(source),'compiler':pin(compiler),'wrapper':pin(TOOL/'bin/wibo')}
                try:
                    run=subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True,timeout=60,env=env)
                    cell.update(exit_code=run.returncode,seconds=time.perf_counter()-start,stdout=run.stdout.decode(errors='replace'),stderr=run.stderr.decode(errors='replace'))
                    if run.returncode:
                        cell['status']='COMPILE_REFUSED'
                    else:
                        cell['object_sha256']=sha(obj.read_bytes())
                        with obj.open('rb') as stream:
                            e=ELFFile(stream);sym=e.get_section_by_name('.symtab').get_symbol_by_name(symbol)
                            if sym:cell['emitted_function_bytes']=sym[0]['st_size']
                        if kind=='uploader':
                            try:
                                candidate,relocs=checker.object_bytes(obj,symbol)
                                linked=checker.relocate(candidate,relocs,gp,0x1D2670)
                                cell.update(status='BYTE_EXACT' if linked==uploader else 'MISMATCH',untrimmed_candidate_sha256=sha(linked),relocations=relocs,
                                    differing_words=sum(linked[i:i+4]!=uploader[i:i+4] for i in range(0,max(len(linked),len(uploader)),4)))
                            except ValueError as error:cell.update(status='STRICT_CHECK_REFUSED',reason=str(error))
                        else:cell.update(status='COMPILED_CONSTRUCTED_KERNEL_ONLY',original_comparison='NOT_APPLICABLE_INTERIOR_BLOCK')
                        dump=subprocess.run([str(TOOL/'bin/mipsel-none-elf-objdump'),'-dr',str(obj)],capture_output=True,env=env,timeout=30)
                        (output/(obj.stem+'.private.disasm.txt')).write_bytes(dump.stdout+dump.stderr)
                        cell['disassembly_sha256']=sha(dump.stdout+dump.stderr)
                except subprocess.TimeoutExpired as error:cell.update(status='COMPILER_TIMEOUT',seconds=time.perf_counter()-start,reason=str(error))
                receipt['cells'].append(cell);save(output/'RESULT.json',receipt)
                print(build,opt,kind,cell['status'],cell.get('emitted_function_bytes'),flush=True)
    receipt['process_checks'].append(no_oracle())
    host_cc=shutil.which('cc');assert host_cc
    host_exe=output/'constructed_native_scalar_probe'
    host_argv=[host_cc,'-std=c99','-O2','-fno-fast-math','-ffp-contract=off','-DCONSTRUCTED_HOST_PROBE',str(ROOT/'normal_scale_probe.c'),'-lm','-o',str(host_exe)]
    run=subprocess.run(host_argv,capture_output=True,env=env,timeout=60)
    receipt['constructed_host_compile']={'argv':host_argv,'compiler':pin(Path(host_cc).resolve()),'exit_code':run.returncode,'stdout':run.stdout.decode(errors='replace'),'stderr':run.stderr.decode(errors='replace')}
    if run.returncode==0:
        test=subprocess.run([str(host_exe)],capture_output=True,env=env,timeout=30)
        receipt['constructed_host_execution']={'argv':[str(host_exe)],'binary_sha256':sha(host_exe.read_bytes()),'exit_code':test.returncode,'stdout':test.stdout.decode(errors='replace'),'stderr':test.stderr.decode(errors='replace'),'scope':'three finite exact scalar vectors only; not original function/block execution or equivalence'}
    receipt['status']='BOUNDED_ATTEMPT_COMPLETE'
    receipt['summary']={'whole_function_exact_matches':sum(c['scope']=='uploader' and c['status']=='BYTE_EXACT' for c in receipt['cells']),
                        'whole_function_attempts':6,'constructed_kernel_compile_attempts':6,
                        'counts_are_not_original_compiler_identity_or_native_admission':True}
    save(output/'RESULT.json',receipt)
    print(json.dumps(receipt['summary']),flush=True)
    return 0
if __name__=='__main__':raise SystemExit(main())
