"""Bounded single-core six-cell MW comparison of two complete light bodies.
All matching drafts, original body bytes and object files stay private on D:.
"""
from pathlib import Path
import datetime,hashlib,importlib.util,json,os,re,subprocess,sys,time
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;L=R.parent/'light-source';P=Path('/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp';T=Path('/opt/mkar-decomp/toolchain')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=Path(p).stat().st_size,sha256=sha(p))
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def no_oracle():
    args=['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command','Get-Process | Where-Object { $_.ProcessName -match "^(ps2run|pcsx2|pcsx2-qt|pcsx2-avx2)$" } | Select-Object ProcessName,Id,Path | ConvertTo-Json -Compress']
    r=subprocess.run(args,capture_output=True,text=True,timeout=30);assert r.returncode==0 and not r.stdout.strip(),'Live oracle; refuse without changing it'
    return dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),windows_processes=[],command=args)
def main():
    O=R/'matrix-01';assert not O.exists();O.mkdir();(O/'temp').mkdir();(O/'cache').mkdir()
    assert __import__('shutil').disk_usage('/mnt/d').free>=12*(1<<30)
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    env=dict(os.environ,TEMP=str(O/'temp'),TMP=str(O/'temp'),TMPDIR=str(O/'temp'),XDG_CACHE_HOME=str(O/'cache'),PYTHONDONTWRITEBYTECODE='1',MAKEFLAGS='-j1')
    from elftools.elf.elffile import ELFFile
    E=P/'research/inputs/SLUS_214.10';b=E.read_bytes();assert sha(E)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
    with E.open('rb') as stream:
        e=ELFFile(stream);gp=int.from_bytes(e.get_section_by_name('.reginfo').data()[20:24],'little')
        loads=[dict(vaddr=s['p_vaddr'],offset=s['p_offset'],filesz=s['p_filesz']) for s in e.iter_segments() if s['p_type']=='PT_LOAD']
    assert gp==0x6540f0
    frozen=json.loads((L/'SOURCE_WORD_JOINS.json').read_bytes());rows=[]
    for entry in ('001cb490','001cb4d0'):
        meta=L/('meta_'+entry+'.json');ins=L/('ins_'+entry+'.json');m=json.loads(meta.read_bytes());j=json.loads(ins.read_bytes())
        start=int(m['body_start'],16);end=int(m['body_end'],16)+1;assert not j['has_more']
        assert [int(x['address'],16) for x in j['items']]==list(range(start,end,4)),'no trimmed/split body admission'
        seg=[x for x in loads if x['vaddr']<=start and end<=x['vaddr']+x['filesz']];assert len(seg)==1
        off=seg[0]['offset']+start-seg[0]['vaddr'];body=b[off:off+end-start]
        assert b''.join(bytes.fromhex(x['bytes']) for x in j['items'])==body
        old=next(x for x in frozen['bodies'] if x['entry']==entry);assert hashlib.sha256(body).hexdigest()==old['span_sha256']
        rows.append(dict(address=entry.upper(),file_offset=off,bytes=len(body),sha256=hashlib.sha256(body).hexdigest(),raw_hex=body.hex(),metadata=pin(meta),listing=pin(ins)))
    originals=dict(elf_sha256=sha(E),main_gp=gp,pt_loads=loads,functions=rows);save(O/'ORIGINALS.private.json',originals)
    checker_path=F/'tools/research/compiler_matching_linux.py';assert sha(checker_path)=='296f99c094fa972b24ae9fed1fa23a605507c944ba44bd5c3133c17d6eb17e6e'
    spec=importlib.util.spec_from_file_location('strict_matching',checker_path);checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
    candidate=R/'light_helpers.private.c';source=candidate.read_bytes();assert not any(x in source for x in (b'__asm',b'INCLUDE_ASM',b'g_ram',b'c.r['))
    prior=Path('/mnt/d/Codex/work/mkar-material-light-20261130/matching/matrix-01/RESULT.json');previous=json.loads(prior.read_bytes())
    decision=P/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json';agents=P/'AGENTS.md'
    receipt=dict(status='RUNNING',schema='mkar.retail-light.small-helper-matching.v1',elf=pin(E),main_gp=gp,
        source_checkpoint=pin(L/'SOURCE_WORD_JOINS.json'),originals=[{k:v for k,v in x.items() if k!='raw_hex'} for x in rows],
        candidate=pin(candidate),controller=pin(__file__),checker=pin(checker_path),prior_color_matching=pin(prior),
        parent_A1_A8_decision=pin(decision),parent_agents=pin(agents),jobs=1,cpu_affinity=sorted(os.sched_getaffinity(0)),
        process_checks=[],cells=[],controls=[],canonical_edits=0,oracle_runs=0,model_calls=0,native_credit_added=0,ownership_admissions=0)
    save(O/'RESULT.json',receipt)
    for build in ('3.0.1b198-051011','3.0.1b205-051227','3.0.1b210-060308'):
        compiler=T/'mwcps2'/build/'mwccps2.exe'
        assert sha(compiler)==next(x['compiler_sha256'] for x in previous['cells'] if x['build']==build)
        for opt in ('-O3','-O4'):
            receipt['process_checks'].append(no_oracle());obj=O/(build+'_'+opt[1:]+'.o')
            argv=[str(T/'bin/wibo'),str(compiler),'-c','-nostdinc','-stderr',opt,'-sdatathreshold','8',str(candidate),'-o',str(obj)]
            start=time.perf_counter()
            try:
                run=subprocess.run(argv,capture_output=True,timeout=60,env=env)
                cell=dict(build=build,flags=[opt,'-sdatathreshold','8'],argv=argv,compiler=pin(compiler),wrapper=pin(T/'bin/wibo'),exit_code=run.returncode,
                          seconds=time.perf_counter()-start,stdout=run.stdout.decode(errors='replace'),stderr=run.stderr.decode(errors='replace'),functions=[])
                if run.returncode==0:
                    cell['object_sha256']=sha(obj)
                    for row in rows:
                        item=dict(address=row['address'],original_sha256=row['sha256'],original_bytes=row['bytes'])
                        try:
                            raw,relocs=checker.object_bytes(obj,'func_'+row['address']);linked=checker.relocate(raw,relocs,gp,int(row['address'],16));target=bytes.fromhex(row['raw_hex'])
                            item.update(status='BYTE_EXACT' if linked==target else 'MISMATCH',emitted_bytes=len(linked),emitted_sha256=hashlib.sha256(linked).hexdigest(),relocations=relocs,
                                word_diff=[dict(offset=i,original=target[i:i+4].hex(),candidate=linked[i:i+4].hex()) for i in range(0,max(len(target),len(linked)),4) if target[i:i+4]!=linked[i:i+4]])
                        except ValueError as error:item.update(status='REFUSED',reason=str(error))
                        cell['functions'].append(item)
                else:cell['status']='COMPILE_REFUSED'
            except subprocess.TimeoutExpired as error:cell=dict(build=build,flags=[opt],argv=argv,status='COMPILER_TIMEOUT',reason=str(error),functions=[])
            receipt['cells'].append(cell);save(O/'RESULT.json',receipt)
            print(build,opt,cell.get('exit_code'),[(x['address'],x['status'],x.get('emitted_bytes')) for x in cell['functions']],flush=True)
    first=O/'3.0.1b198-051011_O3.o'
    if first.exists():
        bad=bytearray(first.read_bytes());bad[0]^=1;malformed=O/'malformed.private.o';malformed.write_bytes(bad)
        try:checker.object_bytes(malformed,'func_001CB490');raise AssertionError('malformed ELF accepted')
        except (ValueError,Exception) as error:
            if isinstance(error,AssertionError):raise
            receipt['controls'].append(dict(name='malformed_ELF_magic',status='REFUSED',reason=type(error).__name__+': '+str(error)))
    receipt['status']='BOUNDED_ATTEMPT_COMPLETE'
    receipt['summary']=dict(compiler_cells=len(receipt['cells']),compile_successes=sum(x.get('exit_code')==0 for x in receipt['cells']),
        complete_function_comparisons=sum(len(x['functions']) for x in receipt['cells']),
        **{s:sum(y['status']==s for x in receipt['cells'] for y in x['functions']) for s in ('BYTE_EXACT','MISMATCH','REFUSED')})
    receipt['claim_limit']='Complete untrimmed original-address byte matching only. No compilerfailure counts as match. Typednative64bit layouts/owners/callee behavior and whole-game equivalence are separate; no credit.'
    save(O/'RESULT.json',receipt);print(json.dumps(receipt['summary']),flush=True)
if __name__=='__main__':main()
