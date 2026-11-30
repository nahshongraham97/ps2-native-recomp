"""Original-word identity and delay-slot receipt for the selected MKO consumers."""
from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent
ELF=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
b=ELF.read_bytes()
def sha(x):return hashlib.sha256(x).hexdigest()
assert sha(b)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',b,28)[0];ents,num=struct.unpack_from('<HH',b,42)
loads=[]
for i in range(num):
 p=struct.unpack_from('<8I',b,phoff+i*ents)
 if p[0]==1:loads.append(dict(offset=p[1],vaddr=p[2],filesz=p[4],memsz=p[5]))
def at(va,n):
 hits=[p for p in loads if p['vaddr']<=va and va+n<=p['vaddr']+p['filesz']];assert len(hits)==1
 p=hits[0];return b[p['offset']+va-p['vaddr']:p['offset']+va-p['vaddr']+n]
rows=[]
for path in sorted(D.glob('ins_*.json')):
 j=json.loads(path.read_bytes());assert j['has_more'] is False and j['offset']==0
 words=j['items'];assert len(words)==j['total'] and words
 meta_path=D/('meta_'+path.stem[4:]+'.json');meta=json.loads(meta_path.read_bytes())
 for w in words:assert len(bytes.fromhex(w['bytes']))==4 and at(int(w['address'],16),4)==bytes.fromhex(w['bytes'])
 pcs={int(w['address'],16)for w in words};start=min(pcs);end=max(pcs)+4
 assert int(meta['address'],16)==start
 gaps=[dict(address=f'{pc:08x}',original_hex=at(pc,4).hex()) for pc in range(start,end,4) if pc not in pcs]
 delays=[]
 for w in words:
  pc=int(w['address'],16);raw=int.from_bytes(bytes.fromhex(w['bytes']),'little');op=raw>>26
  control=op in (1,2,3,4,5,6,7,20,21,22,23) or(op==0 and raw&63 in(8,9)) or(op in(16,17,18) and(raw>>21)&31==8)
  if control:delays.append(dict(pc=f'{pc:08x}',instruction=w['instruction'],delay_pc=f'{pc+4:08x}',delay_listed=pc+4 in pcs,delay_original_hex=at(pc+4,4).hex()))
 stem=f'{start:08x}';(D/(stem+'.joined.txt')).write_text('\n'.join(f"{w['address']} {w['bytes']} {w['instruction']}"for w in words)+'\n')
 rows.append(dict(entry=stem,listing=path.name,listing_sha256=sha(path.read_bytes()),metadata=meta_path.name,metadata_sha256=sha(meta_path.read_bytes()),
                  listed_words=len(words),start=f'{start:08x}',end_exclusive=f'{end:08x}',span_sha256=sha(at(start,end-start)),omitted_span_words=gaps,branch_delays=delays))
frozen=D.parent/'light-source/SOURCE_WORD_JOINS.json'
receipt=dict(status='ALL_SELECTED_MKO_CONSUMER_LISTED_WORDS_JOIN_ORIGINAL_ELF',elf_sha256=sha(b),pt_loads=loads,bodies=rows,
    unique_bodies=len(rows),listed_words=sum(r['listed_words']for r in rows),omitted_span_words=sum(len(r['omitted_span_words'])for r in rows),
    missing_listed_delays=sum(not s['delay_listed']for r in rows for s in r['branch_delays']),
    prior_frozen_light_source=dict(path=str(frozen),sha256=sha(frozen.read_bytes())),
    limits='Complete returnedbodylistings withspan gaps explicit. Identity+control/dataflow evidence, not runtimeexecution orhardware/numeric equivalence. Frozenpriorrootunchanged.',oracle_runs=0,native_credit_added=0)
(D/'MKO_CONSUMER_WORD_JOINS.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(receipt['status'],len(rows),receipt['listed_words'],'words',receipt['omitted_span_words'],'gaps',receipt['missing_listed_delays'],'missingdelays')
