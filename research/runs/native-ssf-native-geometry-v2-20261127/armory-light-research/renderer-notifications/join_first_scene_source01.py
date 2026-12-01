from pathlib import Path
import json,hashlib,struct,re
R=Path(r'D:\Codex\work\mkar-native-queue-completion-20261201');O=R/'source-intake';P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';E=P/'research/inputs/SLUS_214.10';elf=E.read_bytes();assert hashlib.sha256(elf).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f';loads=[struct.unpack_from('<8I',elf,struct.unpack_from('<I',elf,28)[0]+i*struct.unpack_from('<H',elf,42)[0])for i in range(struct.unpack_from('<H',elf,44)[0])];loads=[x for x in loads if x[0]==1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def raw(a,n):
 for _,off,v,_,fs,ms,fl,al in loads:
  if v<=a and a+n<=v+fs:return elf[off+a-v:off+a-v+n]
 raise ValueError(hex(a))
rows=[]
for p in sorted(O.glob('ins_*.private.json')):
 d=json.loads(p.read_bytes());assert not d['has_more']and d['total']==len(d['items']);items=d['items'];words=[]
 for x in items:
  a=int(x['address'],16);b=bytes.fromhex(x['bytes']);assert len(b)==4 and raw(a,4)==b;words.append(dict(address=x['address'],little_endian_word=f'{struct.unpack("<I",b)[0]:08x}',bytes=x['bytes'],instruction=x['instruction']))
 spans=[];start=prior=int(items[0]['address'],16)
 for x in items[1:]:
  a=int(x['address'],16)
  if a!=prior+4:spans.append((start,prior+4));start=a
  prior=a
 spans.append((start,prior+4));wp=O/(p.stem+'.words.private.json');wp.write_text(json.dumps(words,indent=2)+'\n',newline='\n');rows.append(dict(listing=str(p),sha256=sha(p),words=len(items),ranges=[dict(start=f'{a:08x}',end_exclusive=f'{b:08x}',bytes=b-a,sha256=hashlib.sha256(raw(a,b-a)).hexdigest())for a,b in spans],original_words_private=str(wp),original_words_sha256=sha(wp)))
birth=[]
for a in (0x64e0dc,0x64e4fc,0x64e500):
 s=next(x for x in loads if x[2]+x[4]<=a and a+4<=x[2]+x[5]);birth.append(dict(address=f'{a:08x}',origin='PT_LOAD zero-fill tail',initial_word='00000000',file_backed_end=f'{s[2]+s[4]:08x}',memory_end=f'{s[2]+s[5]:08x}'))
old=Path(r'D:\Codex\work\mkar-native-reset-resources-20261201\queue-source01');j=json.loads((old/'WORD_JOIN_RECEIPT01.json').read_bytes());cb=next(x for x in j['windows']if x['start']=='00225d50');assert hashlib.sha256(raw(0x225d50,56)).hexdigest()==cb['span_sha256'];assert sha(cb['listing']['path'])==cb['listing']['sha256']
selected={0x64e0dc:[]}
for _,off,v,_,fs,ms,fl,al in loads:
 for at in range(0,fs-3,4):
  w=struct.unpack_from('<I',elf,off+at)[0];op=w>>26;rs=(w>>21)&31;imm=w&65535;imm=imm-65536 if imm&32768 else imm
  if rs==28 and op in {0x20,0x21,0x23,0x24,0x25,0x27,0x28,0x29,0x2b,0x37,0x3f} and 0x6540f0+imm in selected:selected[0x6540f0+imm].append(dict(pc=f'{v+at:08x}',opcode=op,word=f'{w:08x}',candidate_only=True))
out=dict(status='PASS_ORIGINAL_WORDS_COMPLETE_SELECTED_FUNCTION_RANGES',elf=dict(path=str(E),sha256=sha(E)),listings=rows,listed_words=sum(x['words']for x in rows),birth=birth,known_callback_reused=cb,callback_policy='Incoming a0 busy/a1difference unused; LWword64E500==1 thenORI2/store3 thenNOP163CC0; otherwords unchanged. No GPUwait/enginebirth claimed.',consumer_candidates={f'{k:08x}':v for k,v in selected.items()},limits='Exactselectedwordjoins including split225D40/1AD1B0; GPscan is candidate-only over RWX bytes, no wholeprogram absence claim. Native queue/EngineOpen/Start/gameplugin126420 remains required.')
(O/'WORD_JOIN01.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n');print('PASS_SOURCE_WORDS',out['listed_words']);print('64E0DC_GP_CANDIDATES',selected[0x64e0dc])
