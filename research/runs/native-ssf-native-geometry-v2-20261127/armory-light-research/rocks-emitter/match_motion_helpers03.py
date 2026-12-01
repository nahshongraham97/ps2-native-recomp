from pathlib import Path
import datetime,hashlib,importlib.util,json,os,shutil,struct,subprocess,time
R=Path('/mnt/d/Codex/work/mkar-armory-rocks-emitter-20261130')
P=Path('/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';T=Path('/opt/mkar-decomp/toolchain')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def no_oracle():
 a=['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command','Get-Process | Where-Object { $_.ProcessName -match "^(ps2run|pcsx2|pcsx2-qt|pcsx2-avx2)$" } | Select-Object ProcessName,Id,Path | ConvertTo-Json -Compress']
 q=subprocess.run(a,capture_output=True,timeout=30);assert q.returncode==0 and not q.stdout.strip(),'Live oracle detected; matching refused without modifying it'
 return dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),argv=a,exit_code=q.returncode,stdout=q.stdout.decode(errors='replace'))
def main():
 O=R/'motion-matching03';O.mkdir();tmp=O/'temp';tmp.mkdir();cache=O/'cache';cache.mkdir()
 assert shutil.disk_usage(R).free>=12*(1<<30)
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 env=dict(os.environ,TEMP=str(tmp),TMP=str(tmp),TMPDIR=str(tmp),XDG_CACHE_HOME=str(cache),PYTHONDONTWRITEBYTECODE='1',MAKEFLAGS='-j1')
 ef=P/'research/inputs/SLUS_214.10';b=ef.read_bytes();assert sha(ef)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
 phoff=struct.unpack_from('<I',b,28)[0];phsize,phnum=struct.unpack_from('<HH',b,42);loads=[];gp=None
 for i in range(phnum):
  typ,off,va,pa,filesz,memsz,flags,align=struct.unpack_from('<8I',b,phoff+i*phsize)
  if typ==1:loads.append(dict(offset=off,vaddr=va,filesz=filesz,memsz=memsz))
  if typ==0x70000000:gp=struct.unpack_from('<I',b,off+20)[0]
 from elftools.elf.elffile import ELFFile
 with ef.open('rb')as stream:
  info=ELFFile(stream).get_section_by_name('.reginfo');assert info is not None and info.data_size==24
  gp=struct.unpack_from('<I',info.data(),20)[0]
 assert gp==0x6540f0
 rows=[]
 for entry in ('00157f40','002927d0'):
  base=R/'motion01' if entry=='00157f40' else Path('/mnt/d/Codex/work/mkar-retail-light-producers-20261130/wall-visibility01/invocation/rocks-boundary');meta=base/('meta_'+entry+'.json');ins=base/('ins_'+entry+'.json');m=json.loads(meta.read_bytes());j=json.loads(ins.read_bytes())
  start=int(m['body_start'],16);end=int(m['body_end'],16)+1;assert not j['has_more']
  assert [int(x['address'],16)for x in j['items']]==list(range(start,end,4))
  seg=[x for x in loads if x['vaddr']<=start and end<=x['vaddr']+x['filesz']];assert len(seg)==1
  off=seg[0]['offset']+start-seg[0]['vaddr'];raw=b[off:off+end-start]
  assert raw==b''.join(bytes.fromhex(x['bytes'])for x in j['items'])
  rows.append(dict(address=entry,original_bytes=len(raw),original_sha256=hashlib.sha256(raw).hexdigest(),file_offset=off,original_le32=[f'{x[0]:08x}'for x in struct.iter_unpack('<I',raw)],raw_hex=raw.hex(),metadata=pin(meta),listing=pin(ins)))
 save(O/'ORIGINAL_WORDS.private.json',dict(elf=pin(ef),gp=gp,pt_loads=loads,functions=rows))
 ck=F/'tools/research/compiler_matching_linux.py';spec=importlib.util.spec_from_file_location('strict_matching',ck);checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
 src=R/'motion_helpers03.private.c';assert not any(x in src.read_bytes()for x in [b'__asm',b'INCLUDE_ASM',b'g_ram',b'c.r['])
 result=dict(status='RUNNING',originals=[{k:v for k,v in x.items()if k not in ('raw_hex','original_le32')}for x in rows],elf=pin(ef),checker=pin(ck),source=pin(src),driver=pin(__file__),A1_A8=pin(P/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json'),agents=pin(P/'AGENTS.md'),main_gp=gp,max_jobs=1,process_checks=[],cells=[],controls=[],native_credit_added=0,ownership_added=0,oracle_runs=0)
 addresses={'armory_task_reference':0x64eab0,'retail_task_data':0x12e930,'retail_matrix_translate':0x1a0b30,'retail_effect_lookup':0x2ff440}
 save(O/'RESULT.json',result)
 for build in ('3.0.1b198-051011','3.0.1b205-051227','3.0.1b210-060308'):
  compiler=T/'mwcps2'/build/'mwccps2.exe'
  for opt in ('-O3','-O4'):
   result['process_checks'].append(no_oracle());obj=O/(build+'_'+opt[1:]+'.o')
   argv=[str(T/'bin/wibo'),str(compiler),'-c','-nostdinc','-stderr',opt,'-sdatathreshold','8',str(src),'-o',str(obj)]
   t=time.monotonic();run=subprocess.run(argv,capture_output=True,env=env,timeout=60)
   cell=dict(build=build,flags=[opt,'-sdatathreshold','8'],argv=argv,compiler=pin(compiler),wrapper=pin(T/'bin/wibo'),exit_code=run.returncode,seconds=time.monotonic()-t,stdout=run.stdout.decode(errors='replace'),stderr=run.stderr.decode(errors='replace'),functions=[])
   if run.returncode==0:
    cell['object']=pin(obj)
    for row in rows:
     item=dict(address=row['address'],original_bytes=row['original_bytes'],original_sha256=row['original_sha256'])
     try:
      raw,relocs=checker.object_bytes(obj,'func_'+row['address'])
      linked=checker.relocate(raw,relocs,gp,int(row['address'],16));target=bytes.fromhex(row['raw_hex'])
      item.update(status='BYTE_EXACT'if linked==target else'MISMATCH',emitted_bytes=len(linked),emitted_sha256=hashlib.sha256(linked).hexdigest(),relocations=relocs,word_diff=[dict(offset=i,original=target[i:i+4].hex(),candidate=linked[i:i+4].hex())for i in range(0,max(len(target),len(linked)),4)if target[i:i+4]!=linked[i:i+4]])
     except Exception as error:item.update(status='REFUSED',reason=type(error).__name__+': '+str(error))
     cell['functions'].append(item)
   else:cell['status']='COMPILE_REFUSED'
   result['cells'].append(cell);save(O/'RESULT.json',result)
   print(build,opt,run.returncode,[(x['address'],x['status'])for x in cell['functions']],flush=True)
 result['status']='BOUNDED_MATRIX_COMPLETE'
 result['summary']={s:sum(y['status']==s for x in result['cells']for y in x['functions'])for s in ('BYTE_EXACT','MISMATCH','REFUSED')}
 result['scope']='Original full-body matching only. No native64-bit ownership/equivalence/credit. Private original words and source remain on D:. Failures retained.'
 save(O/'RESULT.json',result)
 print(result['status'],result['summary'],flush=True)
if __name__=='__main__':main()
