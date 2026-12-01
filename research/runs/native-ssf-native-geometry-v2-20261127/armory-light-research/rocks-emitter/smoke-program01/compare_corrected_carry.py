"""Bounded corrected-domain comparison; retain firstpass, no range repetition."""
from pathlib import Path
import hashlib,json,os,subprocess,ctypes,time,re
R=Path(__file__).resolve().parent;D=R/'corrected-comparison02'
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
CC=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 D.mkdir(exist_ok=True);assert not(D/'candidate.exe').exists()
 old=R/'candidate-domain-gap01/retail_armory_smoke_program.cpp';new=R/'proposal/runtime/src/native/retail_armory_smoke_program.cpp';o=old.read_text();n=new.read_text();anchor='std::optional<RetailArmorySmokeEmissionProgress> advance_retail_armory_smoke_emission('
 assert o.split(anchor)[0]==n.split(anchor)[0],'unchanged range,creation,behavior,reset bytes'
 originalsmall=json.loads((R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text());positive=json.loads((R/'positive-carry-reference02/POSITIVE_CARRY_REFERENCE.json').read_text());assert pin(originalsmall['raw']['path'])==originalsmall['raw'];assert pin(positive['raw']['path'])==positive['raw']
 combined=Path(originalsmall['raw']['path']).read_bytes()+Path(positive['raw']['path']).read_bytes();assert len(combined)==765*35*4;(D/'small-reference.private.bin').write_bytes(combined)
 names=['map_retail_armory_smoke_range','sample_retail_armory_smoke_range','make_retail_armory_smoke_particle','advance_retail_armory_smoke_particle','reset_retail_armory_smoke_emitter','advance_retail_armory_smoke_emission'];oldcall=o
 for name in names:oldcall=re.sub(r'\b'+name+r'\b','domain_gap_'+name,oldcall)
 (D/'old-domain-callable.private.cpp').write_text(oldcall)
 client=(R/'candidate-domain-gap01/candidate.private.cpp').read_text();client=client.replace('require(count==728,','require(count==765,').replace('ranges();','')
 decl='namespace mka::retail {std::optional<RetailArmorySmokeEmissionProgress> domain_gap_advance_retail_armory_smoke_emission(RetailArmorySmokeEmitterProgress,float,std::uint32_t,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;}\n'
 client=client.replace('using namespace mka::retail;',decl+'using namespace mka::retail;');begin=client.index('void controls(){');end=client.index('int main(){',begin)
 controls='''void controls(){RetailArmorySmokeProgramFailure failure;RetailArmorySmokeEmitterProgress p{0,0,v(0x34000000u),2,0,0,false,false};
 auto old=mka::retail::domain_gap_advance_retail_armory_smoke_emission(p,0,12,policy,failure);require(!old&&failure.kind==RetailArmorySmokeProgramError::unadmitted_domain,"old domain bug rejected source-produced positive carry");
 auto current=advance_retail_armory_smoke_emission(p,0,12,policy,failure);require(current&&w(current->emitter.emission_carry)==0x34000000u&&current->requested_particles==0,"corrected source positive carry retained");
 p.emission_carry=v(0x3727C5ACu);require(bool(advance_retail_armory_smoke_emission(p,0,12,policy,failure)),"epsilon boundary included");p.emission_carry=v(0x3727C5ADu);require(!advance_retail_armory_smoke_emission(p,0,12,policy,failure),"aboveepsilon refused");p.emission_carry=-1;require(!advance_retail_armory_smoke_emission(p,0,12,policy,failure),"minusone excluded");std::puts("PASS old-carry-domain plant rejected; epsilon boundaries retained");}
'''
 client=client[:begin]+controls+client[end:];(D/'client.private.cpp').write_text(client)
 pins=[pin(x)for x in [old,new,R/'proposal/runtime/include/mka/retail_armory_smoke_program.hpp',D/'old-domain-callable.private.cpp',D/'client.private.cpp',D/'small-reference.private.bin',CC,F/'runtime/src/native/retail_fx_random.cpp']]
 env=os.environ.copy();env.update(TEMP=str(R/'temp'),TMP=str(R/'temp'),TMPDIR=str(R/'temp'));env['PATH']=str(CC.parent)+os.pathsep+env.get('PATH','');commands=[]
 for name,args in [('compile',[CC,'-std=c++20','-O2','-ffp-contract=off','-frounding-math','-I'+str(R/'proposal/runtime/include'),'-I'+str(F/'runtime/include'),D/'client.private.cpp',D/'old-domain-callable.private.cpp',new,F/'runtime/src/native/retail_fx_random.cpp','-o',D/'candidate.exe']),('run',[D/'candidate.exe'])]:
  t=time.perf_counter();p=subprocess.Popen(list(map(str,args)),cwd=D,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert ctypes.windll.kernel32.SetProcessAffinityMask(int(p._handle),0x10);a,b=p.communicate(timeout=120);(D/(name+'.stdout.log')).write_bytes(a);(D/(name+'.stderr.log')).write_bytes(b);commands.append(dict(argv=list(map(str,args)),exit=p.returncode,seconds=time.perf_counter()-t,affinity='0x10',stdout=pin(D/(name+'.stdout.log')),stderr=pin(D/(name+'.stderr.log'))));
  if p.returncode:break
 assert all(pin(x['path'])==x for x in pins)
 result=dict(status='PASS'if len(commands)==2 and commands[-1]['exit']==0 else'FAILED_RETAINED_ATTEMPT',inputs=pins,source_references=[pin(R/'SMALL_REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),pin(R/'positive-carry-reference02/POSITIVE_CARRY_REFERENCE.json')],commands=commands,binary=pin(D/'candidate.exe')if(D/'candidate.exe').exists()else None,unchanged_prefix_sha256=hashlib.sha256(o.split(anchor)[0].encode()).hexdigest(),unchanged_prefix_scope='Range,creation,behavior,reset body textunchanged before emission function. No58,720,256range rerun.',old_variant='Old frozen fullCPP retained; onlypublicfunctionidentifiers renamed domain_gap_ forside-by-side private callable, no numeric/body changes.',scope='765original/literal projectioncases×3roundmodes +source-produced positivecarry continuity +oldrestriction rejection +exactepsilonboundaries. Parent firstadoption wasunbuilt and remains historical.',canonical_edits=0,controller=pin(__file__))
 (D/'CORRECTED_CARRY_COMPARISON.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],receipt=pin(D/'CORRECTED_CARRY_COMPARISON.json'))))
if __name__=='__main__':main()
