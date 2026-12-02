"""Build the committed constructed width cases as disposable compiler inputs."""
from pathlib import Path
import hashlib,json,struct,sys
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
fixture=Path(__file__).with_name("width_cases.json");cases=json.loads(fixture.read_text())["cases"]
size=0x100+max(c["at"]+len(c["words"])*4 for c in cases)-0x1000
raw=bytearray(size);raw[:7]=b"\x7fELF\x01\x01\x01"
struct.pack_into("<HHIIIIIHHHHHH",raw,16,2,8,1,0x1000,52,0,0,52,32,1,0,0,0)
struct.pack_into("<IIIIIIII",raw,52,1,0x100,0x1000,0x1000,size-0x100,size-0x100,5,16)
for case in cases:
 for index,word in enumerate(case["words"]):struct.pack_into("<I",raw,0x100+case["at"]-0x1000+index*4,word)
(out/"width.elf").write_bytes(raw)
(out/"width.sha256").write_text(hashlib.sha256(raw).hexdigest()+"\n",newline="\n")
(out/"functions.txt").write_text("".join(f"{c['at']:x} {c['name']} {c['width']} {c['special']}\n"for c in cases),newline="\n")
