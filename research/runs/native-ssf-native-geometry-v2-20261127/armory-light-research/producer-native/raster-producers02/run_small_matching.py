"""Six bounded1-core MW builds, three complete original bodies per build.
All matching C, objects and original body bytes remain private on D:.
"""
from pathlib import Path
import datetime,hashlib,importlib.util,json,os,re,subprocess,sys,time
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
OLD=R.parent/'raster-source'
P=Path('/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp';T=Path('/opt/mkar-decomp/toolchain')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):p=Path(p);return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def no_oracle():
    cmd=['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command','Get-Process | Where-Object { $_.ProcessName -match "^(ps2run|pcsx2|pcsx2-qt|pcsx2-avx2)$" } | Select-Object ProcessName,Id,Path | ConvertTo-Json -Compress']
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=30);assert p.returncode==0,p.stderr
    assert not p.stdout.strip(),'Live Windows oracle: stop without changing it'
    for node in Path('/proc').iterdir():
        if node.name.isdigit():
            try:assert not re.match(r'^(?:ps2run|pcsx2)(?:[.-].*)?$',(node/'comm').read_text().strip(),re.I),'Live WSL oracle'
            except (FileNotFoundError,PermissionError,ProcessLookupError):pass
    return dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),windows_command=cmd,windows=[],wsl=[])
def main():
    O=R/'matching-small-01';assert not O.exists(),'fresh output required';O.mkdir();(O/'temp').mkdir()
    available=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{available[0]})
    env=dict(os.environ,TMPDIR=str(O/'temp'),TEMP=str(O/'temp'),TMP=str(O/'temp'),PYTHONDONTWRITEBYTECODE='1',XDG_CACHE_HOME=str(O/'cache'),MAKEFLAGS='-j1')
    E=P/'research/inputs/SLUS_214.10';assert sha(E)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
    from elftools.elf.elffile import ELFFile
    with E.open('rb') as stream:
        elf=ELFFile(stream);reg=elf.get_section_by_name('.reginfo');gp=int.from_bytes(reg.data()[20:24],'little');assert gp==0x6540F0
        segments=[dict(offset=s['p_offset'],vaddr=s['p_vaddr'],filesz=s['p_filesz']) for s in elf.iter_segments() if s['p_type']=='PT_LOAD']
    b=E.read_bytes();rows=[]
    frozen=json.loads((OLD/'WORD_JOIN_RECEIPT.json').read_text())
    for address in ('00333C10','00333C80','00333D20'):
        row=next(x for x in frozen['body_rows'] if x['entry']==address);assert row['contiguous_span_fully_listed']
        body=b[row['span_file_offset']:row['span_file_offset']+row['span_bytes']]
        assert hashlib.sha256(body).hexdigest()==row['span_sha256']
        rows.append(dict(address=address,original_bytes=row['span_bytes'],original_sha256=row['span_sha256'],original_file_offset=row['span_file_offset'],body=body))
    checker_path=F/'tools/research/compiler_matching_linux.py'
    spec=importlib.util.spec_from_file_location('strict_matching',checker_path);checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
    candidate=R/'small_raster_candidates.private.c'
    assert not any(x in candidate.read_bytes() for x in (b'__asm',b'INCLUDE_ASM',b'g_ram',b'c.r['))
    decision=P/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json'
    agents=P/'AGENTS.md';pilot=next(p for p in re.split(r'\n\s*\n',agents.read_text()) if 'matching-source/native-data pilot' in p)
    (O/'matching_source_pilot.txt').write_text(pilot+'\n')
    receipt={'schema':'mkar.retail-raster.small-producer-matching.v1','status':'RUNNING','source_checkpoint':pin(OLD/'WORD_JOIN_RECEIPT.json'),
        'elf':pin(E),'main_gp':gp,'pt_load_segments':segments,'candidate':pin(candidate),'controller':pin(__file__),'checker':pin(checker_path),
        'originals':[{k:v for k,v in row.items() if k!='body'} for row in rows],
        'provenance':{'A1_A8_parent_decision':pin(decision),'parent_agents':pin(agents),'pilot_paragraph':pin(O/'matching_source_pilot.txt')},
        'cpu_affinity':sorted(os.sched_getaffinity(0)),'jobs':1,'process_checks':[],'cells':[],'controls':[],
        'matching_C_private':True,'native_credit_added':0,'ownership_admissions':0,'transformed_credit_added':0,'oracle_runs':0,'model_calls':0,'canonical_edits':0}
    save(O/'RESULT.json',receipt)
    for build in ('3.0.1b198-051011','3.0.1b205-051227','3.0.1b210-060308'):
        compiler=T/'mwcps2'/build/'mwccps2.exe'
        for opt in ('-O3','-O4'):
            receipt['process_checks'].append(no_oracle())
            obj=O/(build+'_'+opt[1:]+'.o')
            argv=[str(T/'bin/wibo'),str(compiler),'-c','-nostdinc','-stderr',opt,'-sdatathreshold','8',str(candidate),'-o',str(obj)]
            start=time.perf_counter();run=subprocess.run(argv,capture_output=True,timeout=60,env=env)
            cell=dict(build=build,optimization=opt,argv=argv,compiler=pin(compiler),wrapper=pin(T/'bin/wibo'),exit_code=run.returncode,
                seconds=time.perf_counter()-start,stdout=run.stdout.decode(errors='replace'),stderr=run.stderr.decode(errors='replace'),functions=[])
            if run.returncode==0:
                cell['object_sha256']=sha(obj)
                for row in rows:
                    item={k:v for k,v in row.items() if k!='body'}
                    try:
                        source,relocs=checker.object_bytes(obj,'func_'+row['address'])
                        linked=checker.relocate(source,relocs,gp,int(row['address'],16))
                        item.update(status='BYTE_EXACT' if linked==row['body'] else 'MISMATCH',emitted_bytes=len(linked),emitted_sha256=hashlib.sha256(linked).hexdigest(),
                            relocations=relocs,differing_words=sum(linked[i:i+4]!=row['body'][i:i+4] for i in range(0,max(len(linked),len(row['body'])),4)))
                    except ValueError as error:item.update(status='REFUSED',reason=str(error))
                    cell['functions'].append(item)
            else:cell['status']='COMPILE_REFUSED'
            receipt['cells'].append(cell);save(O/'RESULT.json',receipt)
            print(build,opt,run.returncode,[(x['address'],x['status'],x.get('emitted_bytes')) for x in cell['functions']],flush=True)
    # Independent malformed-object and planted-body controls on the first emitted object.
    first=O/'3.0.1b198-051011_O3.o'
    if first.exists():
        malformed=O/'malformed.private.o';bad=bytearray(first.read_bytes());bad[0]^=1;malformed.write_bytes(bad)
        try:checker.object_bytes(malformed,'func_00333C10');rejected=False;reason='unexpected acceptance'
        except Exception as error:rejected=True;reason=type(error).__name__+': '+str(error)
        assert rejected;receipt['controls'].append(dict(name='malformed_ELF_magic',rejected=True,reason=reason,object_sha256=sha(malformed)))
        with first.open('rb') as stream:
            e=ELFFile(stream);symbol=e.get_section_by_name('.symtab').get_symbol_by_name('func_00333C10')[0]
            file_offset=e.get_section(symbol['st_shndx'])['sh_offset']+symbol['st_value']
        bad=bytearray(first.read_bytes());bad[file_offset]^=1;planted=O/'planted_body.private.o';planted.write_bytes(bad)
        source,relocs=checker.object_bytes(planted,'func_00333C10');linked=checker.relocate(source,relocs,gp,0x333C10)
        assert linked!=rows[0]['body'];receipt['controls'].append(dict(name='one_changed_body_byte',rejected_by_original_comparison=True,object_sha256=sha(planted)))
    receipt['status']='BOUNDED_ATTEMPT_COMPLETE'
    receipt['summary']={'compiles':len(receipt['cells']),'complete_function_comparisons':sum(len(c['functions']) for c in receipt['cells']),
        'BYTE_EXACT':sum(f['status']=='BYTE_EXACT' for c in receipt['cells'] for f in c['functions']),
        'MISMATCH':sum(f['status']=='MISMATCH' for c in receipt['cells'] for f in c['functions']),
        'REFUSED':sum(f['status']=='REFUSED' for c in receipt['cells'] for f in c['functions'])}
    receipt['claim_limit']='Complete untrimmed original-address byte matching only; no recovered native64bit ABI, ownership, callees, production binding or equivalence admission. Historical12helper placement refusals and0/6uploader unchanged.'
    save(O/'RESULT.json',receipt);print(json.dumps(receipt['summary']),flush=True)
if __name__=='__main__':main()
