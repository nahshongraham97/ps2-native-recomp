"""Small portable evidence primitives; no fixed checkout or image identity."""
from __future__ import annotations
import hashlib,json,re,struct
from pathlib import Path

def require(ok,message):
    if not ok:raise ValueError(message)
def sha_bytes(data):return hashlib.sha256(data).hexdigest()
def pin(path):
    path=Path(path).resolve();return {"path":str(path),"sha256":sha_bytes(path.read_bytes())}
def mask_cpp(text):
    pattern=r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''
    return re.sub(pattern,lambda m:"".join("\n"if c=="\n"else" "for c in m[0]),text)
def balanced(text,start,left="{",right="}"):
    require(start<len(text)and text[start]==left,"balanced_start_missing");depth=0
    for index in range(start,len(text)):
        if text[index]==left:depth+=1
        elif text[index]==right:
            depth-=1
            if depth==0:return index+1
    raise ValueError("unbalanced_cpp")
def elf_segments(raw):
    require(raw[:7]==b"\x7fELF\x01\x01\x01","expected_ELF32LE")
    offset=struct.unpack_from("<I",raw,28)[0];entry_size,count=struct.unpack_from("<HH",raw,42)
    require(entry_size>=32 and offset+entry_size*count<=len(raw),"ELF_program_header_bounds")
    result=[]
    for index in range(count):
        kind,file_offset,address,_,file_size,memory_size,flags,alignment=struct.unpack_from("<8I",raw,offset+entry_size*index)
        if kind==1:
            require(file_offset+file_size<=len(raw)and file_size<=memory_size,"ELF_segment_bounds")
            result.append(dict(file_offset=file_offset,vaddr=address,file_size=file_size,memory_size=memory_size,flags=flags,alignment=alignment))
    return result
def write_json(path,obj):
    path=Path(path).resolve();require(path.drive.lower()=="d:","new_output_must_be_on_D");path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf-8")
