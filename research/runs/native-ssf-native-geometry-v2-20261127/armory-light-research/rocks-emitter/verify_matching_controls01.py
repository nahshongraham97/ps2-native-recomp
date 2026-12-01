from pathlib import Path
import copy,hashlib,importlib.util,json
R=Path('/mnt/d/Codex/work/mkar-armory-rocks-emitter-20261130');F=Path('/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/external/forks/ps2-native-recomp')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
spec=importlib.util.spec_from_file_location('strict_matching',F/'tools/research/compiler_matching_linux.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
O=R/'matching-controls01';O.mkdir();receipt=json.loads((R/'matching03/RESULT.json').read_bytes());originals=json.loads((R/'matching03/ORIGINAL_WORDS.private.json').read_bytes());rows={x['address']:x for x in originals['functions']}
checks=[]
for cell in receipt['cells']:
 obj=Path(cell['object']['path']);assert sha(obj)==cell['object']['sha256']
 for addr in ('00158050','002f9380'):
  raw,relocs=c.object_bytes(obj,'func_'+addr);target=bytes.fromhex(rows[addr]['raw_hex']);linked=c.relocate(raw,relocs,receipt['main_gp'],int(addr,16));assert linked==target
  bad=bytearray(linked);bad[0]^=1;assert bytes(bad)!=target
  assert linked[:-4]!=target
  wrong=copy.deepcopy(relocs);wrong[0]['symbol']='func_00158050'if addr=='002f9380'else'func_002FF440'
  assert c.relocate(raw,wrong,receipt['main_gp'],int(addr,16))!=target
  checks.append(dict(build=cell['build'],flags=cell['flags'],address=addr,positive='BYTE_EXACT',planted_instruction='REJECTED',truncated_extent='REJECTED',wrong_tail_target='REJECTED'))
sample=Path(receipt['cells'][0]['object']['path']);raw,relocs=c.object_bytes(sample,'func_00292030');assert any(x['kind']==7 for x in relocs)
refusals=[]
for name,fn in [('unbound_gp',lambda:c.relocate(raw,relocs,None,0x292030)),('duplicate_relocation',lambda:c.relocate(raw,relocs+[relocs[0]],receipt['main_gp'],0x292030))]:
 try:fn();raise AssertionError(name+' accepted')
 except ValueError as e:refusals.append(dict(name=name,status='REJECTED',reason=str(e)))
bad=bytearray(sample.read_bytes());bad[0]^=1;p=O/'malformed.private.o';p.write_bytes(bad)
try:c.object_bytes(p,'func_00158050');raise AssertionError('malformed ELF accepted')
except AssertionError:raise
except Exception as e:refusals.append(dict(name='malformed_elf',status='REJECTED',reason=type(e).__name__+': '+str(e)))
result=dict(status='PASS_MATCHING_CHECKER_CONTROLS_ONLY',driver=pin(Path(__file__)),input_receipt=pin(R/'matching03/RESULT.json'),checker=pin(F/'tools/research/compiler_matching_linux.py'),positive_helper_cells=len(checks),per_cell=checks,refusals=refusals,credit_delta=0,scope='Only complete emitted/original byte identity and mechanical rejection controls. Neither 8-byte forwarding match proves callee implementation or native ownership/equivalence.')
(O/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(checks),'positive helper cells,',3*len(checks)+len(refusals),'negative controls')
