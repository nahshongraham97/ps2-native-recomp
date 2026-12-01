from pathlib import Path
import difflib,hashlib,json,re,subprocess
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
name='research/ledger/ported_function_evidence.json'
old=(P/name).read_bytes();assert old==(F/name).read_bytes()
(R/'EVIDENCE_LINES_BEFORE01.json').write_bytes(old)
data=json.loads(old)
assert [(k,type(v).__name__)for k,v in data.items()if not isinstance(v,str)]==[('_meta','dict'),('components','dict'),('placeholders','list')]
changed=set(subprocess.check_output(['git','diff','--name-only'],cwd=F,text=True).splitlines())
maps={};rows=[]
def relocate(match):
    file,line=match.group(1),int(match.group(2))
    if file not in changed:return match.group(0)
    if file not in maps:
        original=subprocess.check_output(['git','show','d9fc989d:'+file],cwd=F,text=True).splitlines()
        current=(F/file).read_text().splitlines()
        mapping={a+i:b+i for a,b,n in difflib.SequenceMatcher(a=[s.strip()for s in original],b=[s.strip()for s in current],autojunk=False).get_matching_blocks()for i in range(n)}
        maps[file]=(original,current,mapping)
    original,current,mapping=maps[file];index=line-1
    assert index in mapping,('Cannot refresh a changed/deleted evidence line',file,line)
    new=mapping[index]
    assert original[index].strip()==current[new].strip(),(file,line)
    if new!=index:rows.append(dict(address=address,path=file,old_line=line,new_line=new+1,preserved_line=original[index].strip()))
    return file+':'+str(new+1)
for address,value in list(data.items()):
    if re.fullmatch('[0-9a-f]{8}',address):
        assert isinstance(value,str)
        data[address]=re.sub(r'([\w/.-]+\.(?:cpp|hpp)):(\d+)',relocate,value)
expected={('0012e670','runtime/src/native/retail_task_registry.cpp'),('0012e930','runtime/src/native/retail_task_registry.cpp'),('0012efb0','tests/test_retail_task_registry.cpp'),('0012f260','runtime/src/native/retail_task_registry.cpp'),('0012f260','tests/test_retail_task_registry.cpp'),('0012f8d0','tests/test_retail_task_registry.cpp'),('0012ffe0','runtime/src/native/retail_task_registry.cpp'),('0012ffe0','tests/test_retail_task_registry.cpp'),('001861b0','tests/test_retail_scene_bootstrap_prefix.cpp'),('002168e0','runtime/src/native/retail_task_registry.cpp'),('002168e0','tests/test_retail_task_registry.cpp'),('0031bd10','runtime/src/native/material_maintenance.cpp')}
assert {(v['address'],v['path'])for v in rows}==expected and len(rows)==len(expected)
for root in(P,F):(root/name).write_text(json.dumps(data,indent=2)+'\n',newline='\n')
record=dict(status='PRESERVED_EXISTING_SOURCE_AND_ASSERTION_LINES_RELOCATED',rows=rows,
            before_sha256=hashlib.sha256(old).hexdigest(),after_sha256=hashlib.sha256((P/name).read_bytes()).hexdigest(),
            source='Equal normalized lines in an order-preserving diff from published d9fc989d to current code; no deleted/rewritten evidence accepted.',
            new_admission_or_credit=0,limits='Existing legacy component references only. Relocation does not add semantic, ownership or whole-function verification.')
(R/'EVIDENCE_LINE_RELOCATION01.json').write_text(json.dumps(record,indent=2)+'\n',newline='\n')
print(record['status'],len(rows),flush=True)
