from pathlib import Path
import hashlib,json,subprocess,urllib.request
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
records=[]
for name,url in [('ps2sdk_gs_gp.h','https://raw.githubusercontent.com/ps2dev/ps2sdk/master/common/include/gs_gp.h'),('ps2sdk_libgs.h','https://raw.githubusercontent.com/ps2dev/ps2sdk/master/ee/libgs/include/libgs.h')]:
    p=R/name
    if not p.exists():p.write_bytes(urllib.request.urlopen(url,timeout=30).read())
    records.append(dict(url=url,path=str(p),bytes=p.stat().st_size,sha256=sha(p),scope='Independent primary header field packing/enum cross-check, not retail draw producer evidence.'))
elf='/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/research/inputs/SLUS_214.10'
objdump='/opt/mkar-decomp/toolchain/bin/mipsel-none-elf-objdump'
for start,end,label in [(0x1AFBC4,0x1AFCF8,'alpha-test-switch'),(0x1AF0E0,0x1AFDA8,'render-state-setter-span'),(0x213EE0,0x213FC0,'atomic-plugin-callback-span')]:
    p=R/(label+'.private.objdump.txt')
    argv=['wsl','-d','MKAR-Decomp','--',objdump,'-d',f'--start-address={start}',f'--stop-address={end}',elf]
    run=subprocess.run(argv,capture_output=True,timeout=60);assert run.returncode==0,run.stderr;p.write_bytes(run.stdout)
    records.append(dict(argv=argv,path=str(p),bytes=p.stat().st_size,sha256=sha(p),scope='Original instruction words, objdump orientation to supplement split Ghidra listing; manual original opcode semantics required.'))
(R/'REFERENCE_PINS.json').write_text(json.dumps(records,indent=2)+'\n')
print(json.dumps(records,indent=2))
