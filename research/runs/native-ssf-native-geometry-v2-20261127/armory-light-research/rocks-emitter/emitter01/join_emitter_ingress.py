"""Bounded5001 -> actual Background descriptor position-consumer proof."""
import hashlib,json,re,struct
from pathlib import Path
D=Path(__file__).resolve().parent
R=Path(r"D:\Codex\work\mkar-retail-light-producers-20261130")
E=D.parent
ELF=Path(r"C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10")
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
b=ELF.read_bytes();assert sha(b)=="a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f"
phoff=struct.unpack_from("<I",b,28)[0];sz,num=struct.unpack_from("<HH",b,42);loads=[]
for i in range(num):
 t,o,v,p,fs,ms,flags,align=struct.unpack_from("<8I",b,phoff+i*sz)
 if t==1:loads.append(dict(offset=o,vaddr=v,filesz=fs,memsz=ms))
def at(v,n):
 found=[x for x in loads if v>=x["vaddr"] and n<=x["filesz"]-(v-x["vaddr"])]
 assert len(found)==1
 p=found[0];off=p["offset"]+v-p["vaddr"];return off,b[off:off+n]
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
rows=[]
inputs=[D/"source"/f"ins_{a}.json" for a in ("0013c180","00127120","0012f4e0","00130350","0013f490")]
inputs += [R/"light-source/ins_0013c540.json",R/"light-source/ins_00151dc0.json",
 R/"raster-producers02/ins_0013bd00.json",E/"render-owner01/ins_0013f6c0.json",
 E/"control-source01/ins_00130d00.json",R/"wall-visibility01/invocation/rocks-boundary/ins_0012de80.json"]
for p in inputs:
 j=read(p);assert not j["has_more"];m=read(p.with_name(p.name.replace("ins_","meta_")))
 pcs=set()
 for r in j["items"]:
  pc=int(r["address"],16);assert at(pc,4)[1]==bytes.fromhex(r["bytes"]);assert pc not in pcs;pcs.add(pc)
 lo=int(m["body_start"],16);hi=int(m["body_end"],16)+1;off,body=at(lo,hi-lo)
 missing=[pc for pc in range(lo,hi,4)if pc not in pcs]
 assert all(at(pc,4)[1]==bytes(4)for pc in missing),(p,missing)
 rows.append(dict(listing=pin(p),metadata=pin(p.with_name(p.name.replace("ins_","meta_"))),
  entry=m["address"],span_start=f"{lo:08X}",span_end_exclusive=f"{hi:08X}",bytes=hi-lo,
  sha256=sha(body),file_offset=off,listed_words=len(pcs),only_omitted_zero_nop_words=len(missing)))
raw=D/"source/13c220-body.private.objdump.txt"
words=[]
for line in raw.read_text(encoding="utf-8-sig").splitlines():
 match=re.match(r"\s*([0-9a-f]+):\s+([0-9a-f]{8})\s",line)
 if match:
  pc=int(match[1],16);word=int(match[2],16);assert at(pc,4)[1]==struct.pack("<I",word);words.append(pc)
assert words==list(range(0x13c220,0x13c264,4))
special=[]
for label,lo,hi in [("actual registered5001 body",0x13c220,0x13c264),("descriptor position callback tail",0x13b4f0,0x13b4f8),
 ("descriptor5slot vtable",0x59fd30,0x59fd44),("Background4slot resource vtable",0x59fd50,0x59fd60)]:
 off,data=at(lo,hi-lo);special.append(dict(label=label,start=f"{lo:08X}",end_exclusive=f"{hi:08X}",bytes=hi-lo,sha256=sha(data),file_offset=off,
  raw_disassembly=pin(raw)if lo==0x13c220 else None))
assert struct.unpack("<2I",at(0x13b4f0,8)[1])==(0x0804ec60,0)
result=dict(schema="mkar.armory-rocks.5001-ingress-wordjoin.v1",status="ALL_LISTED_WORDS_JOINED_PLUS_COMPLETE_REGISTERED_ENTRY_SPAN",
 elf=pin(ELF),pt_load=loads,bodies=rows,selected_spans=special,total_bodies=len(rows),
 total_listed_words=sum(x["listed_words"]for x in rows),additional_decoded5001_words=len(words),
 controller=pin(Path(__file__)),limits=["Original bytes/listings remain private; authored summary does not replace full-word evidence.","13C220/13B4F0 have original entry/call/return span proof; shared Ghidra has no declaredfunction at those entries, no mutation used to create one."])
(D/"BACKGROUND_5001_WORD_JOIN.json").write_text(json.dumps(result,indent=2)+"\n")
contract=dict(schema="mkar.armory-rocks.background5001-contract.v1",word_join=pin(D/"BACKGROUND_5001_WORD_JOIN.json"),
 source_chain=[
 dict(entry="00130350",effect="After12DA70/12F0D0/228B90, calls13C180; existing native GameRecords path already performs the real typed constructors/publication."),
 dict(entry="0013C180",effect="Zeroes distinct global roots then12EC50(0),12F100(priority0F,kind5001,body13C220,data0)."),
 dict(entry="0013C220",effect="127120 first;12F4E0(callback13C540,global64E024) second;12F4E0(callback13C540,global64E020) third; returns f0=1."),
 dict(entry="00151DC0",effect="301700 loads actual BACKGROUND then successful branch calls13F6C0(actual Background owner). Correction:registration is here, not inside301700."),
 dict(entry="0013F6C0",effect="Tail12FEE0(actual resource,global64E024)."),
 dict(entry="0013F490",effect="Actual resource constructor allocates0x120,sets4slot vtable59FD50,130A50 cookie,sourceframe+24/model+28; this owner has no update slot after+0C.5001 explicitly invokes13C540, not a guessed owner virtual+10."),
 dict(entry="0013C540",effect="Null/ownerbyte10 bit1 guard;13C580..13C58C invokes12F4E0(13B4F0,owner+94) BEFORE generic owner parent/model updates."),
 dict(entry="0013B4F0",effect="Tail J13B180,delayNOP. Descriptor13BD00 instead has5slot vtable59FD30 with virtual+10=13B180."),
 dict(entry="0013B180",effect="Previously sealed complete218word source: constructorbit0/positionbit1 orvelocitybit2 selects cachedXYZ->actualFrame modeltranslation, clearsbit0; any modelchange clearsidentity20000 thenmarks1A7510 dirty.")
 ],
 task_order="Source12F260 ascending signed priority15<32<30583: actual5001 runs before A010. A010 cache writes reach Frame on NEXT eligible5001 pass; do not flush in A010. FX7777 later can update a started resource samepass only under explicit component/globalgroup admission.",
 prelude=dict(entry="00127120",words=79,actual_actor_source="1817F0(0),generation compare",
  no_actor="Exact identity basis,zero position,flags OR20003; existing native InitialGameTasks implements this branch.",
  populated_actor="OrderedADD(sourceProducedEulerY,floatbits40490FDB);ifsum>floatbits40C90FDB subtract once, then157C10 withX/Z+0. No13C540 quantization here; no guessed normalized input/trig fallback.",
  named_limit="Existing native populated branch actor_branch_unbound stays required. DefaultSession/BSS no-actor component is not saved populated Armory/gameplay equivalence."),
 alias=pin(D/"BACKGROUND_SELECTOR10_FRAME_ALIAS.json"),alias_summary_correction=pin(D/"ALIAS_SUMMARY_CORRECTION01.json"),
 native_reuse=dict(session_roots="NativeRetailGameTaskLists e024/e020,actual NativeRetailInitialGameTasks camera_13c220; do not create localemptyheads/duplicate5001.",
  new_callback="Typed actual Background observed owner with realDomain sourcecookie + actuale024registration; unknownotherowner types refuse, neverignore.",
  frame="Opaque successful-load103/104sameclump witnesses,actual Frame14->16sharedgraph; cachedlocalXYZ separatefrommodel/LTM, preservebasis/otherfields,clearonly20000,actualFrames dirty consumer."),
 required_conditions=["Source ownerbyte10bit1 must notblock genericowner update.","Selected descriptor must have only admitted constructor/position flags; no unbound velocity,rotation,scale,billboard branches silently skipped.","Actual other e024/e020 sourceowners and their factories must be bound/refused explicitly; fresh native prefix context is not proof of their absence in populated original Armory.","GlobalFX groups still incomplete; per-resource smoke component is not full2FF060 body.","Existing live task gate provider remains unbound across arbitrary mixed callbacks; bounded stable-pass inputs only."],
 limits=["No original oracle/game runs, no builds.","This is narrow actualcaller/task ordering+position projection, not whole13C540/5001/globalFX equivalence or credit."])
(D/"BACKGROUND_5001_SOURCE_CONTRACT.json").write_text(json.dumps(contract,indent=2)+"\n")
print(json.dumps(dict(functions=result["total_bodies"],words=result["total_listed_words"],span_words=len(words),contract=pin(D/"BACKGROUND_5001_SOURCE_CONTRACT.json")),indent=2))

