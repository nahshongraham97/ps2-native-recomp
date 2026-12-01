"""Bounded original-word joins:7 Ghidra bodies +3 unanalysed original complete bodies, no execution."""
from pathlib import Path
import hashlib,json,re,struct,subprocess
D=Path(__file__).parent;R=D.parents[1];P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp';E=P/'research/inputs/SLUS_214.10';elf=E.read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(elf)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',elf,28)[0];ents,num=struct.unpack_from('<HH',elf,42);loads=[p for i in range(num) if(p:=struct.unpack_from('<8I',elf,phoff+i*ents))[0]==1]
def raw(a,n):
 p=[p for p in loads if p[2]<=a and a+n<=p[2]+p[4]];assert len(p)==1;p=p[0]
 return elf[p[1]+a-p[2]:p[1]+a-p[2]+n]
def word(a):return struct.unpack('<I',raw(a,4))[0]
def delays(pcs):
 result=[]
 for pc in sorted(pcs):
  w=word(pc);op=w>>26
  if op in(1,2,3,4,5,6,7,20,21,22,23) or(op==0 and w&63 in(8,9)) or(op in(16,17,18) and(w>>21)&31==8):
   result.append(dict(pc=f'{pc:08x}',delay_pc=f'{pc+4:08x}',listed=pc+4 in pcs,original_hex=raw(pc+4,4).hex()))
 return result
bodies=[]
for p in sorted(D.glob('ins_*.json')):
 j=json.loads(p.read_bytes());assert not j.get('isError') and not j['has_more'] and j['offset']==0
 rows=j['items'];assert len(rows)==j['total'];pcs={int(x['address'],16)for x in rows};start=min(pcs);end=max(pcs)+4
 assert all(bytes.fromhex(x['bytes'])==raw(int(x['address'],16),4)for x in rows)
 m=D/('meta_'+p.stem[4:]+'.json');assert int(json.loads(m.read_bytes())['address'],16)==start
 gaps=[dict(pc=f'{a:08x}',original_hex=raw(a,4).hex())for a in range(start,end,4)if a not in pcs]
 (D/f'{start:08x}.joined.txt').write_text('\n'.join(x['address']+' '+x['bytes']+' '+x['instruction']for x in rows)+'\n')
 bodies.append(dict(entry=f'{start:08x}',start=f'{start:08x}',end_exclusive=f'{end:08x}',listed_words=len(rows),span_sha256=sha(raw(start,end-start)),
  listing=dict(path=str(p),sha256=sha(p.read_bytes())),gaps=gaps,delays=delays(pcs),source_kind='complete Ghidra body + explicit original omitted spanwords'))
# Exactly3 additional relevant complete source bodies; FUNCTION_NOT_FOUND refusals are preserved.
for label,start,end in [('plain-task-execution',0x12dff0,0x12e084),('step-factor-setter',0x122b90,0x122bdc),('zero-step-writer',0x17a9a0,0x17a9a8)]:
 r=subprocess.run(['wsl.exe','-e','mipsel-linux-gnu-objdump','-D','-z','-m','mips:5900',f'--start-address={start:#x}',f'--stop-address={end:#x}',
  '/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/research/inputs/SLUS_214.10'],capture_output=True,timeout=30);assert r.returncode==0
 path=D/(label+'.private.objdump.txt');path.write_bytes(r.stdout)
 rows=re.findall(rb'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.+)$',r.stdout,re.M);pcs={int(a,16)for a,_,_ in rows}
 assert pcs==set(range(start,end,4)) and all(word(int(a,16))==int(w,16)for a,w,_ in rows)
 bodies.append(dict(entry=f'{start:08x}',start=f'{start:08x}',end_exclusive=f'{end:08x}',listed_words=len(rows),span_sha256=sha(raw(start,end-start)),
  listing=dict(path=str(path),sha256=sha(path.read_bytes())),gaps=[],delays=delays(pcs),
  source_kind='Complete original body bounded through JR RA+delay, unanalysed inGhidra; rawobjdump may render SQRT.S generically'))
assert len(bodies)==10
assert word(0x122bb8)==0x460c0004 #SQRT.S f0,f12, not generic unknown math.
assert struct.unpack('<I',raw(0x59fc80,4))[0]==0x12dff0
refs=json.loads((D/'DIRECT_STEP_REFERENCES.json').read_bytes())
writers=[x for x in refs['rows']if x['operation']in('SW','SWC1')]
assert len(writers)==8
constants=dict(task_vtable=dict(start='0059fc70',bytes=20,sha256=sha(raw(0x59fc70,20)),virtual10='0012dff0'),
 step_initializer='3f99999a or3f800000',reciprocal_zero_sentinel='4e6e6b28',
 exact_producer_pcs=[x['pc']for x in writers])
result=dict(status='BOUNDED_CLOCK_AND_A010_ORIGINAL_WORDS_JOINED',elf=dict(path=str(E),sha256=sha(elf)),
 file_backed_PT_LOAD=[dict(offset=p[1],vma=p[2],file_bytes=p[4])for p in loads],bodies=bodies,
 complete_body_count=len(bodies),listed_words=sum(x['listed_words']for x in bodies),omitted_words=sum(len(x['gaps'])for x in bodies),
 missing_delay_slots=sum(not x['listed']for b in bodies for x in b['delays']),constants=constants,
 reused_required_source_pins={str(p):sha(p.read_bytes())for p in [D.parent/'invocation/rocks-boundary/WORD_JOINS.json',D.parent/'invocation/rocks-boundary/ROCKS_BOUNDARY_CONTRACT.json']},
 count_scope='7 complete Ghidra bodies +3 complete unanalysed original bodies. Exploratory selected objdump ranges included neighboring padding/tails; no additional body proof claimed. Existing sealed factory/getter/rock callback reused by pinned references.',
 original_executions=0,canonical_edits=0)
assert result['missing_delay_slots']==0
(D/'WORD_JOIN_RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(bodies=len(bodies),words=result['listed_words'],gaps=result['omitted_words'],delays_missing=result['missing_delay_slots'],writers=writers)))

