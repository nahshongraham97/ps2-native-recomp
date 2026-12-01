from pathlib import Path
import json
R=Path(__file__).parent;W=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\wall-visibility01')
def listing_arrays(x,path='$'):
 out=[]
 if isinstance(x,dict):
  for k,v in x.items():
   if isinstance(v,list)and v and all(isinstance(z,dict)for z in v):
    keys=set().union(*(z.keys()for z in v))
    if keys.intersection({'instruction','disassembly','mnemonic'}):out.append(dict(path=path+'.'+k,rows=len(v),keys=sorted(keys)))
   out+=listing_arrays(v,path+'.'+k)
 elif isinstance(x,list):
  for i,v in enumerate(x):out+=listing_arrays(v,path+'['+str(i)+']')
 return out
for root in [R/'task-boundary01',W/'next-clock01',W/'next-random01',R/'random-numeric01',R/'model01']:
 rows=[]
 for p in sorted(root.iterdir()):
  if not p.is_file()or p.suffix not in('.json','.py'):continue
  if p.name.startswith(('dec_','ins_','meta_','locator_','refs_','PROGRAM_INFO')):continue
  j=json.loads(p.read_bytes())if p.suffix=='.json'else{}
  rows.append(dict(name=p.name,bytes=p.stat().st_size,keys=list(j)[:12],embedded_listing_arrays=listing_arrays(j)))
 print(json.dumps(dict(root=str(root),files=rows),indent=2))

