"""Original-word joins and bounded task-retirement/source reset contract."""
from pathlib import Path
import json,struct,hashlib
D=Path(__file__).resolve().parent;E=D.parents[1]
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
elf=F.parents[2]/'research/inputs/SLUS_214.10'
W=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\wall-visibility01\next-clock01')
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
b=elf.read_bytes();assert hashlib.sha256(b).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',b,28)[0];sz,n=struct.unpack_from('<HH',b,42)
loads=[struct.unpack_from('<8I',b,phoff+i*sz)for i in range(n)];loads=[x for x in loads if x[0]==1]
def at(v,n):
 hit=[s for s in loads if s[2]<=v and n<=s[4]-(v-s[2])];assert len(hit)==1
 off=hit[0][1]+v-hit[0][2];return off,b[off:off+n]
rows=[]
for directory,address in [(D,a)for a in ['00125d60','0012f030','001861b0','00122740','001225d0','0014f8c0','0012ee70']]+[(W,'0012e4e0'),(W,'0012e670')]:
 ip=directory/f'ins_{address}.json';mp=directory/f'meta_{address}.json'
 ins=json.loads(ip.read_text());ins=ins.get('structuredContent',ins)
 meta=json.loads(mp.read_text());meta=meta.get('structuredContent',meta)
 assert not ins['has_more'];words={}
 for item in ins['items']:
  pc=int(item['address'],16);word=bytes.fromhex(item['bytes']);assert len(word)==4 and at(pc,4)[1]==word
  assert pc not in words;words[pc]=word
 lo=int(meta['body_start'],16);hi=int(meta['body_end'],16)+1;off,body=at(lo,hi-lo)
 missing=[pc for pc in range(lo,hi,4)if pc not in words];assert all(at(pc,4)[1]==bytes(4)for pc in missing)
 rows.append(dict(entry=address,listing=pin(ip),metadata=pin(mp),body_begin=f'{lo:08x}',body_end_exclusive=f'{hi:08x}',
  body_bytes=len(body),body_sha256=hashlib.sha256(body).hexdigest(),file_offset=off,listed_words=len(words),omitted_zero_NOP_pcs=[f'{pc:08x}'for pc in missing]))
join=dict(schema='mkar.task-retirement-original-word-join.v1',elf=pin(elf),pt_load=[dict(offset=x[1],vaddr=x[2],filesz=x[4],memsz=x[5])for x in loads],
 functions=rows,total_functions=len(rows),new_functions=7,reused_functions=2,total_listed_words=sum(x['listed_words']for x in rows),controller=pin(Path(__file__)),
 limits=['Raw original instruction listings stay private D; body hashes/counts do not replace full evidence.','No original execution, compiler, oracle or game run.'])
(D/'WORD_JOIN_RECEIPT.json').write_text(json.dumps(join,indent=2)+'\n')
contract=dict(schema='mkar.task-current-retirement-source-contract.v1',status='BOUNDED_SOURCE_RESET_BOUNDARY_NOT_FULL_1861B0_ADMISSION',
 word_join=pin(D/'WORD_JOIN_RECEIPT.json'),source_points=[
 dict(source='125D60 [125D60,125D88)',claim='Only five scalar clears:59B560/64/68/6C and64DEB8. No task-root/current clear or resource destruction.'),
 dict(source='14F8C0 [14F8C0,14F9E4)',claim='Another125D60 caller writes four scene-record floats divided255, camera values and conditionally calls125D60/125D90. Therefore125D60 must not universally acquire task cancellation semantics.'),
 dict(source='1861B0:1861C4/1861CC/186328/186334',claim='Calls181A30 then125D60 early, many distinct owner effects, then12F030 at186328, then130350 at186334 (delay186338 stores phase2). These original phase boundaries cannot be conflated.'),
 dict(source='12F030:12F040/12F048/12F088..12F0B4',claim='First storezero64DF54 and64DF50(current) before walking64DF60. For generation-valid task clear objectD0bit2; stale link cachedcookie1 then12FA00; finish130AC0(first-root). Native existing Domain.cancel_first_root_from_12f030 implements this boundary.'),
 dict(source='12EE70 [12EE70,12EF08)',claim='Object virtual cleanup returns unless object != current64DF50 AND objectD0bit2 clear. Only when allowed does it invalidatecookie, freebody/data and cleanE8/EC. Native read-only release predicate may expose this guard before unlink as explicit safety divergence.'),
 dict(source='12E4E0/12E670',claim='Dispatcher clears selected64DF54/callbackdata64DF4C, not current64DF50 at normal pass end. Current remains the last selected task; ordinary host pass return is not task-current release authority.'),
 dict(source='122740:122950 and122A78',claim='Initial Main calls1861B0 before entering its repeated task-dispatch loop. Full original1861B0 has additional required owners/effects; a two-task fixture cannot claim the whole function.'),
 dict(source='1225D0:12261C',claim='Transition invokes previous actual owner virtual+18, calls1861B0, clears priorowner pointer and publishes replacement task; proves reset-context caller, not arbitrary per-Scene cancel permission.')],
 native_boundary_plan=[
 'Read-only exact owned ACTIVE task retirement predicate: validate owner/link/lifetime, then test current identity and retentionbit2 without unlink/cookie/data/cleanup effects.',
 'Emitter direct close refuses before effectful E8 lookup/unlink if source current/retention guard blocks release. Document native-safety divergence: original caller may unlink before guarded virtualcleanup; native journal retains active task for explicit later source boundary instead of losing cleanup reachability.',
 'CPU/GPU positive component preclose must verify root contains only actual owned5001+A010 identities, invoke existing Domain12F030 BEFORE direct Registration/Scene125D60 cleanup, and record completed task progress. This is explicit selected186328 component boundary, not full1861B0 ordering/closure.',
 'Do not add universal cancel-all or arbitraryclear_current to125D60; production callers outside proved reset context remain required named producer. Do not create a fake higher-priority no-op task to displacecurrent.' ],
 preserved_failure=dict(source=pin(D/'test_retail_armory_rocks_emitter.failed02.cpp'),binary=pin(D/'failed-effects02-emitter.exe'),
  logs=[pin(E/'effects-connected02'/name)for name in ['BUILD.json','test_native_retail_armory_rocks_emitter.stdout.log','test_native_retail_armory_rocks_emitter.stderr.log']]),
 failed_process_limit='Prior failed02direct retirement already unlinkedA010 undercurrentguard into native retained ownership. Later12F030(active-root only) is not claimed to recover that process; preserve failure and use a fresh test process.',
 limits=['No cancellation of unknown unrelated tasks as a fixture convenience.','Full1861B0owner cleanup/reinitialization and mixed live-gate timing remain OPEN.',
 'Original12F030sole DIRECT caller in complete Ghidra xref result is1861B0; this is not a proof no indirect callers exist.',
 'No canonical code edits/build/runs by this source controller; source proof alone is not integration admission.'],controller=pin(Path(__file__)))
(D/'TASK_RETIREMENT_SOURCE_CONTRACT.json').write_text(json.dumps(contract,indent=2)+'\n')
print(json.dumps(dict(functions=len(rows),words=join['total_listed_words'],contract=pin(D/'TASK_RETIREMENT_SOURCE_CONTRACT.json')),indent=2))
