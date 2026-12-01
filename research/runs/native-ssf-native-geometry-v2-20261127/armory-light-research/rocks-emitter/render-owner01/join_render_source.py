"""Original ELF joins only; no compiler, game, emulator or renderer execution."""
import hashlib,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parent
P=Path(r"C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation")
ELF=P/"research/inputs/SLUS_214.10"
R=Path(r"D:\Codex\work\mkar-retail-light-producers-20261130")
S=Path(r"D:\Codex\work\mkar-material-light-20261130/source")
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=sha(b))
b=ELF.read_bytes()
assert sha(b)=="a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f"
phoff=struct.unpack_from("<I",b,28)[0];esz,num=struct.unpack_from("<HH",b,42)
loads=[]
for i in range(num):
 t,o,v,p,fs,ms,flags,align=struct.unpack_from("<8I",b,phoff+i*esz)
 if t==1:loads.append(dict(offset=o,vaddr=v,filesz=fs,memsz=ms,flags=flags,align=align))
def at(v,n):
 matches=[p for p in loads if v>=p["vaddr"] and n<=p["filesz"]-(v-p["vaddr"])]
 assert len(matches)==1,(hex(v),n)
 p=matches[0];off=p["offset"]+v-p["vaddr"]
 return off,b[off:off+n]
def obj(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def unwrap(x):
 if "structuredContent" in x:return x["structuredContent"]
 return x
new=list(ROOT.glob("ins_*.json"))
new.append(ROOT/"background-position/ins_0013b180.json")
reused=[
 R/"raster-producers02/ins_0013bb60.json",R/"raster-producers02/ins_0013bd00.json",
 R/"raster-producers02/ins_00301700.json",R/"raster-saved-context01/ins_0013f440.json",
 R/"wall-visibility01/visibility/ins_0012fee0.json",S/"ins_00333190.json",
 R/"frame-consumer03/ins_001a7510.json",
 R/"wall-visibility01/invocation/rocks-boundary/ins_00212c60.json",
 R/"wall-visibility01/invocation/rocks-boundary/ins_00212f50.json",
 R/"wall-visibility01/invocation/callback31/ins_00291c00.json",
 R/"wall-visibility01/invocation/callback31/ins_00292090.json",
 R/"wall-visibility01/invocation/rocks-boundary/ins_002923e0.json",
]
rows=[]
for path in new+reused:
 data=unwrap(obj(path));items=data["items"];assert not data["has_more"]
 metadata=path.with_name(path.name.replace("ins_","meta_"));m=unwrap(obj(metadata))
 listed={};canonical=[]
 for item in items:
  pc=int(item["address"],16);word=bytes.fromhex(item["bytes"]);assert len(word)==4
  off,original=at(pc,4);assert original==word,(path,hex(pc),word.hex(),original.hex())
  assert pc not in listed;listed[pc]=word;canonical.append(struct.pack("<I",pc)+word)
 lo=int(m["body_start"],16);hi=int(m["body_end"],16)+1
 off,body=at(lo,hi-lo);assert (hi-lo)%4==0
 missing=[pc for pc in range(lo,hi,4) if pc not in listed]
 nonzero=[f"{pc:08X}" for pc in missing if at(pc,4)[1]!=bytes(4)]
 rows.append(dict(entry=m["address"],scope="new" if path in new else "reused",listing=pin(path),metadata=pin(metadata),
  body_start=f"{lo:08X}",body_end_exclusive=f"{hi:08X}",body_bytes=hi-lo,body_sha256=sha(body),
  original_file_offset=off,listed_words=len(items),listed_address_word_sha256=sha(b"".join(canonical)),
  omitted_words=len(missing),omitted_nonzero_pcs=nonzero,
  completeness="all original words listed" if not missing else "listed plus only omitted zero NOP words" if not nonzero else "NONZERO GAPS: not complete control-flow evidence"))
# Explicit original data joins, without exporting original bytes.
datas=[]
for label,v,n in [("GameObject vtable entries0..4",0x59fd30,20),("selected atomic83 VU program pointer payload origin",0x587f40,16)]:
 off,body=at(v,n);datas.append(dict(label=label,vaddr=f"{v:08X}",bytes=n,file_offset=off,sha256=sha(body)))
result=dict(schema="mkar.armory-rock-render.original-word-join.v1",elf=pin(ELF),pt_load=loads,
 inputs=rows,data_ranges=datas,total_functions=len(rows),new_functions=len(new),reused_functions=len(reused),
 total_listed_words=sum(r["listed_words"] for r in rows),new_listed_words=sum(r["listed_words"] for r in rows if r["scope"]=="new"),
 limits=["Original bytes and listings stay private D; this summary does not replace full instruction evidence.",
 "No original program execution, no GPU run, no compilation or numerical pipeline83 equivalence.",
 "Ghidra body span and listed-word completeness are reported separately; nonzero gaps cannot be treated as complete."],
 controller=pin(Path(__file__)))
(ROOT/"WORD_JOIN_RECEIPT.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print(json.dumps({k:result[k] for k in ("total_functions","new_functions","reused_functions","total_listed_words","new_listed_words")}))
print(json.dumps([dict(entry=r["entry"],omitted=r["omitted_words"],nonzero=r["omitted_nonzero_pcs"]) for r in rows if r["omitted_words"]]))

