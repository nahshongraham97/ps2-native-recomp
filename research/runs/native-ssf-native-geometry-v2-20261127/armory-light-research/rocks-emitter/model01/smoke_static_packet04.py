from pathlib import Path
import hashlib,json,struct
O=Path(__file__).resolve().parent;V=Path(r'D:\Codex\work\mkar-material-light-20261130\vu-source')
E=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10')
e=E.read_bytes();assert hashlib.sha256(e).hexdigest()=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
row=next(x for x in json.loads((V/'STATIC_INPUTS.json').read_bytes())['rows'] if x['packet']=='00530900')
start=0x530900-0x100000+256;raw=e[start:start+row['packet_bytes']];assert hashlib.sha256(raw).hexdigest()==row['packet_sha256']
stream=raw[8:];cur=0;code=bytearray(16384);mask=bytearray(16384);uploads=[]
while cur<len(stream):
 w=struct.unpack_from('<I',stream,cur)[0];cur+=4
 if w==0:continue
 assert w>>24==0x4a
 n=(w>>16)&255;n=n or 256;at=(w&65535)*8;size=n*8
 assert cur+size<=len(stream) and at+size<=16384
 code[at:at+size]=stream[cur:cur+size];mask[at:at+size]=bytes([1])*size
 uploads.append(dict(original_vif_word=f'{w:08x}',micro_byte_offset=at,bytes=size,elf_payload_address=f'{0x530900+8+cur:08x}'))
 cur+=size
assert code==(V/'00530900.static-image.bin').read_bytes();assert hashlib.sha256(code).hexdigest()==row['image_sha256']
tool=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\forks\BT3-Recomp\ps2xRuntime\tools\vudis.py')
dis=O/'00530900.static-disassembly04.txt'
out=dict(status='AUTHENTIC_PARTICLE_PACKET_STATIC_DECODE_ONLY',packet=row,uploads=uploads,disassembler=dict(path=str(tool),sha256=hashlib.sha256(tool.read_bytes()).hexdigest(),command=['python',str(tool),str(V/'00530900.static-image.bin'),'0','820']),disassembly_sha256=hashlib.sha256(dis.read_bytes()).hexdigest(),micro_words=[dict(micro_byte_offset=f'{i:04x}',lower=f'{struct.unpack_from("<I",code,i)[0]:08x}',upper=f'{struct.unpack_from("<I",code,i+4)[0]:08x}') for i in range(0,2080,8)],limits=['Pure static VIF unpack and instruction text decoding. No VU, ISA, interpreter, JIT, AOT or oracle execution.','Native diagnostic billboard translation is permitted separately; retail numerical/raster equivalence remains open.'])
(O/'SMOKE_STATIC_PACKET04.json').write_text(json.dumps(out,indent=2)+'\n');print('STATIC_PACKET_AUTHENTICATED',len(uploads),sum(x['bytes'] for x in uploads))
