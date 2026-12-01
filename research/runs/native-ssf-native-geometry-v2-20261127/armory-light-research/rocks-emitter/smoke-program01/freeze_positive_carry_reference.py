"""New boundary controls after domain-gap review, before corrected candidate.

Reuse the frozen immutable original reference binary: zero new compilation,
zero range-stream repetition. Keep prior728case freeze unchanged.
"""
from pathlib import Path
import hashlib,json,struct,os,subprocess,ctypes,time
R=Path(__file__).resolve().parent;D=R/'positive-carry-reference02'
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 D.mkdir(exist_ok=True);assert not(D/'POSITIVE_CARRY_REFERENCE.json').exists()
 freeze=json.loads((R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text());binary=Path(freeze['binary']['path']);assert pin(binary)==freeze['binary']
 old=R/'candidate-domain-gap01/retail_armory_smoke_program.cpp';assert pin(old)['sha256']=='57ab2069e9cb9c06b4fe1e05db2cf319a4017fc8a274bbe66d926063ff4cdea0'
 rows=[]
 for carry in [0,0x34000000,0x3727C5AB,0x3727C5AC]:
  for step in [0,0x80000000,0x3F800001,0x3F800002,0x3F800003,0x3727C5AB,0x3727C5AC,0x3727C5AD]:
   rows.append([2,0,0,0,carry,0x40000000,0,0,0,0,0,0,0,0,0,0,step])
 commands=[];cc=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64\bin\clang++.exe')
 env=os.environ.copy();env['PATH']=str(cc.parent)+os.pathsep+env.get('PATH','');env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'))
 def run(sub,inputs):
  folder=D/sub;folder.mkdir();(folder/'small-inputs.private.bin').write_bytes(b''.join(struct.pack('<17I',*x)for x in inputs))
  t=time.perf_counter();p=subprocess.Popen([str(binary)],cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0x10);a,b=p.communicate(timeout=30);(folder/'run.stdout.log').write_bytes(a);(folder/'run.stderr.log').write_bytes(b);assert p.returncode==0
  commands.append(dict(argv=[str(binary)],cwd=str(folder),exit=p.returncode,seconds=time.perf_counter()-t,affinity='0x10',input=pin(folder/'small-inputs.private.bin'),output=pin(folder/'small-reference.private.bin'),stdout=pin(folder/'run.stdout.log'),stderr=pin(folder/'run.stderr.log')))
  return list(struct.iter_unpack('<35I',(folder/'small-reference.private.bin').read_bytes()))
 first=run('independent-boundaries',rows)
 seed=next(x for x in first if x[4]==0 and x[16]==0x3F800002)
 assert seed[17+2]==0x34000000,seed
 continuation=[]
 for step in [0,0x80000000,0x3E800000,0x3F000000,0x3F800000]:
  fields=list(seed[17:25])+[0]*6;continuation.append([2,0]+fields+[step])
 second=run('source-produced-continuation',continuation)
 joined=first+second;(D/'combined-reference.private.bin').write_bytes(b''.join(struct.pack('<35I',*x)for x in joined))
 result=dict(status='FROZEN_POSITIVE_CARRY_BOUNDARY_SOURCE_REFERENCE_BEFORE_CORRECTION',cases=len(joined),boundary_cases=len(first),continuation_cases=len(second),source=pin(R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),binary=pin(binary),old_candidate_source=pin(old),source_produced_seed=dict(input_step='3F800002',result_elapsed=f'{seed[18]:08X}',result_carry=f'{seed[19]:08X}',requested_particles=seed[25]),raw=pin(D/'combined-reference.private.bin'),commands=commands,chronology='Prior728case reference remains unchanged; these source-only independent controls were added after first candidate domain-gap review and BEFORE correcting it. Expected output is original-AOT only.',compiler_runs=0,controller=pin(__file__))
 (D/'POSITIVE_CARRY_REFERENCE.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(cases=len(joined),receipt=pin(D/'POSITIVE_CARRY_REFERENCE.json'))))
if __name__=='__main__':main()
