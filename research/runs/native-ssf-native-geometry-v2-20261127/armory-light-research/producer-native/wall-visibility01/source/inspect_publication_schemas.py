from pathlib import Path
import json
R=Path(__file__).parent
def inspect(x,path='$'):
    out=[]
    if isinstance(x,dict):
        for k,v in x.items():
            if isinstance(v,list) and v and isinstance(v[0],dict):
                keys=set().union(*(z.keys() for z in v if isinstance(z,dict)))
                if keys.intersection({'instruction','instruction_text','disassembly','mnemonic'}):
                    out.append(dict(path=path+'.'+k,rows=len(v),row_keys=sorted(keys)))
            out.extend(inspect(v,path+'.'+k))
    elif isinstance(x,list):
        for i,v in enumerate(x):out.extend(inspect(v,path+'['+str(i)+']'))
    return out
for d in ['visibility','invocation','invocation/callback31','invocation/rocks-boundary','queue']:
    for p in sorted((R/d).glob('*.json')):
        if p.name.startswith(('dec_','ins_','meta_','refs_','PROGRAM_INFO')) or '.private.' in p.name:continue
        found=inspect(json.loads(p.read_bytes()))
        if found:print(json.dumps(dict(file=str(p.relative_to(R)),embedded_listings=found)))

