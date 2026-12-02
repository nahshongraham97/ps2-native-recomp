"""Bounded affine use/alias proofs over pinned typed_v2 CFGs.

The evidence unit is one recovered access or direct-call effect. Image-relative
indices, raw loaded-word bases, ambiguous sums, and unsupported transformations
are distinct. A pointer-base *use* is not proof of a complete native pointee.
All cross-image, unsupported-CFG and unseen-indirect obligations remain open.
"""
from __future__ import annotations
import argparse,collections,dataclasses,json
from pathlib import Path
if __package__:
    from . import native_storage_contracts as n
else:
    import native_storage_contracts as n

MOD=1<<32
MAX_ALTERNATIVES=8

@dataclasses.dataclass(frozen=True)
class Form:
    constant:int=0
    terms:tuple=()
    flags:frozenset=frozenset()

def form(c=0,terms=(),flags=()):
    merged=collections.Counter()
    for atom,coefficient in terms:merged[atom]+=coefficient
    normalized=[]
    for atom,k in sorted(merged.items()):
        k%=MOD
        if k>=MOD//2:k-=MOD
        if k:normalized.append((atom,k))
    return Form(c%MOD,tuple(normalized),frozenset(flags))

@dataclasses.dataclass(frozen=True)
class Value:
    alternatives:frozenset
    definitions:frozenset=frozenset()

def constant(c=0):return Value(frozenset([form(c)]))
def atom(name,flags=()):return Value(frozenset([form(terms=[(name,1)],flags=flags)]))
def atoms(value):return {a for f in value.alternatives for a,_ in f.terms}
def unknown(name='unknown',dependencies=(),flags=()):
    return Value(frozenset([form(terms=[(a,1)for a in set(dependencies)|{name}],flags=set(flags)|{'non_affine'})]))
def join_value(a,b):
    alternatives=a.alternatives|b.alternatives
    definitions=a.definitions|b.definitions
    if len(alternatives)>MAX_ALTERNATIVES or any('widened_affine_alternatives'in f.flags for f in alternatives):
        merged_atoms={x for f in alternatives for x,_ in f.terms}
        alternatives=frozenset([form(terms=[(x,1)for x in merged_atoms],flags={'widened_affine_alternatives','non_affine'})])
    return Value(alternatives,definitions)
def arithmetic(a,b,subtract=False,extra_flags=()):
    if any('widened_affine_alternatives'in f.flags for f in a.alternatives|b.alternatives):
        v=unknown('wide-arithmetic',atoms(a)|atoms(b),{'widened_affine_alternatives'})
        return Value(v.alternatives,a.definitions|b.definitions)
    alternatives=[]
    sign=-1 if subtract else 1
    for x in a.alternatives:
        for y in b.alternatives:
            alternatives.append(form(x.constant+sign*y.constant,(*x.terms,*((k,sign*v)for k,v in y.terms)),x.flags|y.flags|set(extra_flags)))
    result=Value(frozenset(alternatives),a.definitions|b.definitions)
    return join_value(result,result)if len(result.alternatives)<=MAX_ALTERNATIVES else unknown('wide-arithmetic',atoms(result),{'widened_affine_alternatives'})
def scale(a,k):return Value(frozenset(form(f.constant*k,((t,c*k)for t,c in f.terms),f.flags)for f in a.alternatives),a.definitions)
def global_atom(address,fn,pc,flags=()):return atom(f'G:{address:08x}:{fn}:{pc}',flags)
def source_field(a):return a.split(':')[1]if a.startswith('G:')else None
def exact_constants(v):return {f.constant for f in v.alternatives if not f.terms and not f.flags}
def singleton_constant(v):
    cs=exact_constants(v)
    return next(iter(cs))if len(cs)==len(v.alternatives)==1 else None
def branch_truth(instruction,state):
    if instruction is None or instruction['flow']not in {1,2}:return None
    op=instruction['op'];rs=instruction['rs'];rt=instruction['rt']
    if op in {'Beq','Beql','Bne','Bnel'}and rs==rt:return op in {'Beq','Beql'}
    left=singleton_constant(state[0][rs]);right=singleton_constant(state[0][rt])
    if op in {'Beq','Beql','Bne','Bnel'}and left is not None and right is not None:
        return(left==right)if op in {'Beq','Beql'}else(left!=right)
    if left is not None:
        signed=left if left<2**31 else left-MOD
        if op in {'Blez','Blezl'}:return signed<=0
        if op in {'Bgtz','Bgtzl'}:return signed>0
        if op in {'Bltz','Bltzl'}:return signed<0
        if op in {'Bgez','Bgezl'}:return signed>=0
    return None
def serialize_form(f):return dict(constant=f'{f.constant:08x}',terms=[dict(atom=a,coefficient=k)for a,k in f.terms],flags=sorted(f.flags))
def serialize_value(v):return dict(alternatives=[serialize_form(f)for f in sorted(v.alternatives,key=repr)],definitions=sorted(v.definitions))

def initial_state(fn):
    regs=[unknown(f'U:{fn}:r{r}')for r in range(32)];regs[0]=constant();regs[28]=constant(0x6540f0);regs[29]=atom(f'S:{fn}')
    for r in range(4,12):regs[r]=atom(f'P:{fn}:{r}')
    return (regs,[unknown(f'U:{fn}:f{r}')for r in range(32)],{},[unknown(f'U:{fn}:hi'),unknown(f'U:{fn}:lo'),unknown(f'U:{fn}:fcc')])
def clone(s):return(list(s[0]),list(s[1]),dict(s[2]),list(s[3]))
def join_state(a,b):
    if a is None:return clone(b),True
    result=([join_value(x,y)for x,y in zip(a[0],b[0])],[join_value(x,y)for x,y in zip(a[1],b[1])],{},[join_value(x,y)for x,y in zip(a[3],b[3])])
    for key in a[2].keys()|b[2].keys():
        # Only a must-reaching same-address definition permits forwarding.
        if key in a[2]and key in b[2]:result[2][key]=join_value(a[2][key],b[2][key])
    return result,result!=a

class SummaryBuilder:
    def __init__(self,addresses,contracts):
        self.addresses=addresses;self.contracts=contracts;self.definitions={};self.atom_records={};self.summaries={}
    def define(self,fn,i,value,inputs=()):
        key=fn+':'+i['pc'];old=self.definitions.get(key)
        deps=set().union(*(v.definitions for v in inputs))if inputs else set()
        if old:deps.update(old['inputs'])
        self.definitions[key]=dict(function=fn,pc=i['pc'],opcode=i['op'],inputs=sorted(deps))
        return Value(value.alternatives,frozenset([key]))
    def opaque(self,fn,i,inputs,kind='non_affine_numeric'):
        name='X:'+fn+':'+i['pc'];deps=set().union(*(atoms(v)for v in inputs))
        record=self.atom_records.setdefault(name,dict(kind=kind,function=fn,pc=i['pc'],dependencies=set()))
        record['dependencies'].update(deps)
        return atom(name)
    def build(self,row):
        fn=row['address'];blocks={b['start']:b for b in row['blocks']}
        # Kahn removal leaves cycles and their dependents. Marking this superset
        # prevents repeated dynamic loads at one PC becoming one invariant value.
        indegree={key:0 for key in blocks};successors={}
        for key,b in blocks.items():
            successors[key]=[x for x in [b['taken'],b['fall'],*b['switch_targets']]if x in blocks]
            for x in successors[key]:indegree[x]+=1
        acyclic=collections.deque(k for k,v in indegree.items()if not v);epoch_unclosed=set(blocks)
        while acyclic:
            key=acyclic.popleft();epoch_unclosed.discard(key)
            for x in successors[key]:
                indegree[x]-=1
                if not indegree[x]:acyclic.append(x)
        epoch_pcs={i['pc']for key in epoch_unclosed for i in [*blocks[key]['body'],*([blocks[key]['delay']]if blocks[key]['delay']else[])]}
        effects={};calls={};returns=None;register_returns={};unresolved=set();load_records={}
        def accumulate_return(name,value):
            register_returns[name]=value if name not in register_returns else join_value(register_returns[name],value)
        def effect(i,address,value,state):
            key=i['pc'];old=effects.get(key)
            if old:
                address=join_value(old['address'],address)
                if value is not None:value=join_value(old['value'],value)
            effects[key]=dict(function=fn,pc=i['pc'],opcode=i['op'],width=i['width'],operation='load'if i['load']else'store',address=address,value=value,
                              direct_gp=i['rs']==28)
        def step(i,state):
            regs,fprs,memory,hi=state;op=i['op'];rs,rt,rd=i['rs'],i['rt'],i['rd'];vs,vt=regs[rs],regs[rt]
            def put(r,v,inputs=()):
                if r:regs[r]=self.define(fn,i,v,inputs)
            def fp(r,v,inputs=()):fprs[r]=self.define(fn,i,v,inputs)
            if i['load']or i['store']:
                address=arithmetic(vs,constant(i['simm']));value=fprs[rt]if op in {'Lwc1','Swc1'}else vt
                is_stack=all(any(a==f'S:{fn}'for a,k in f.terms)and not any(a.startswith('G:')for a,k in f.terms)for f in address.alternatives)
                memkey=(address.alternatives,i['width'])
                effect(i,address,None if i['load']else value,state)
                if i['load']:
                    if memkey in memory:loaded=memory[memkey]
                    else:
                        name='L:'+fn+':'+i['pc'];old=load_records.get(name)
                        if old:old['address']=join_value(old['address'],address)
                        else:load_records[name]=dict(kind='memory_load',function=fn,pc=i['pc'],width=i['width'],address=address,epoch_unclosed=i['pc']in epoch_pcs)
                        cs=singleton_constant(address)
                        if cs in self.addresses and i['width']==4:loaded=global_atom(cs,fn,i['pc'],{'memory_value_epoch_unclosed'}if i['pc']in epoch_pcs else())
                        else:loaded=atom(name)
                    if op in {'Lwl','Lwr','Ldl','Ldr'}:
                        loaded=self.opaque(fn,i,[loaded,vt],'unaligned_load_merge');unresolved.add(('unaligned_load_merge',i['pc']))
                    if op=='Lwc1':fp(rt,loaded,[vs,loaded])
                    else:put(rt,loaded,[vs,loaded])
                else:
                    # Exact expression keys and same widths forward producers;
                    # every other memory write invalidates possible aliases.
                    for key in list(memory):
                        if key==memkey:continue
                        previous,width=key
                        proven_disjoint=all(x.terms==y.terms and not(x.flags or y.flags)and
                            x.constant+width<=MOD and y.constant+i['width']<=MOD and
                            (x.constant+width<=y.constant or y.constant+i['width']<=x.constant)
                            for x in previous for y in address.alternatives)
                        if not proven_disjoint:memory.pop(key)
                    memory[memkey]=value
                return
            if op in {'Sync','Pref','Cache'}:return
            if op=='Lui':put(rt,constant(i['uimm']<<16));return
            if op in {'Addiu','Daddiu','Addi','Daddi'}:
                flags={'trapping_arithmetic'}if op in {'Addi','Daddi'}else set()
                if op.startswith('D'):
                    c=singleton_constant(vs)
                    if c is None or not(0<=c<2**31 and 0<=c+i['simm']<2**31):flags.add('wide_address_arithmetic_unclosed')
                put(rt,arithmetic(vs,constant(i['simm']),extra_flags=flags),[vs]);return
            if op in {'Or','Addu','Daddu','Add','Dadd'}and(rs==0 or rt==0):put(rd,vs if rt==0 else vt,[vs if rt==0 else vt]);return
            if op in {'Addu','Daddu','Add','Dadd','Subu','Dsubu','Sub','Dsub'}:
                flags={'trapping_arithmetic'}if op in {'Add','Dadd','Sub','Dsub'}else set()
                if op.startswith('D'):flags.add('wide_address_arithmetic_unclosed')
                put(rd,arithmetic(vs,vt,op.startswith(('Sub','Dsub')),flags),[vs,vt]);return
            if op=='Ori'and singleton_constant(vs)is not None:put(rt,constant(singleton_constant(vs)|i['uimm']),[vs]);return
            if op in {'Sll','Dsll','Dsll32'}:
                k=1<<(i['sa']+(32 if op=='Dsll32'else 0));shifted=scale(vt,k)
                c=singleton_constant(vt)
                if op.startswith('D')and(c is None or c*k>=2**31):
                    shifted=Value(frozenset(form(f.constant,f.terms,f.flags|{'wide_address_arithmetic_unclosed'})for f in shifted.alternatives),shifted.definitions)
                put(rd,shifted,[vt]);return
            if op in {'Srl','Sra','Dsrl','Dsra','Dsrl32','Dsra32','Ori','Andi','Xori','Slti','Sltiu'}:
                source=vt if op in {'Srl','Sra','Dsrl','Dsra','Dsrl32','Dsra32'}else vs
                c=singleton_constant(source)
                if c is not None and op in {'Andi','Xori','Sltiu'}:
                    c=(c&i['uimm'])if op=='Andi'else(c^i['uimm'])if op=='Xori'else int(c<(i['simm']%MOD))
                    put(i['dst'],constant(c),[source])
                else:put(i['dst'],self.opaque(fn,i,[source]),[source])
                return
            if op in {'And','Or','Xor','Nor','Slt','Sltu','Sllv','Srlv','Srav','Dsllv','Dsrlv','Dsrav'}:
                put(rd,self.opaque(fn,i,[vs,vt]),[vs,vt]);return
            if op in {'Movz','Movn'}:put(rd,join_value(regs[rd],vs),[regs[rd],vs,vt]);return
            if op in {'Mfc1','Cfc1'}:put(rt,fprs[rd]if op=='Mfc1'else hi[2],[fprs[rd]if op=='Mfc1'else hi[2]]);return
            if op in {'Mtc1','Ctc1'}:
                if op=='Mtc1':fp(rd,vt,[vt])
                else:hi[2]=self.define(fn,i,vt,[vt])
                return
            if op in {'Mthi','Mtlo','Mthi1','Mtlo1'}:hi[0 if 'hi'in op else 1]=self.define(fn,i,vs,[vs]);return
            if op in {'Mfhi','Mflo','Mfhi1','Mflo1'}:put(rd,hi[0 if 'hi'in op else 1],[hi[0 if 'hi'in op else 1]]);return
            if op in {'Mult','Multu','Mult1','Multu1','Div','Divu','Div1','Divu1','Madd','Maddu','Madd1','Maddu1','Plzcw'}:
                v=self.opaque(fn,i,[vs,vt,*hi]);hi[0]=hi[1]=self.define(fn,i,v,[vs,vt,*hi]);put(rd,v,[vs,vt]);return
            if op in {'AddS','SubS','MulS','DivS','SqrtS','AbsS','MovS','NegS','RsqrtS','AddaS','SubaS','MulaS','MaddS','MsubS','MaddaS','MsubaS','CvtWS','CvtSW','MaxS','MinS','CF','CEq','CLt','CLe'}:
                v=self.opaque(fn,i,[fprs[rd],fprs[rt],hi[2]],'floating_numeric')
                if op in {'CF','CEq','CLt','CLe','AddaS','SubaS','MulaS','MaddaS','MsubaS'}:hi[2]=self.define(fn,i,v,[fprs[rd],fprs[rt],hi[2]])
                elif op=='MovS':fp(i['sa'],fprs[rd],[fprs[rd]])
                else:fp(i['sa'],v,[fprs[rd],fprs[rt],hi[2]])
                return
            put(i['dst'],unknown('unsupported:'+fn+':'+i['pc'],atoms(vs)|atoms(vt),{'unsupported_semantics'}),[vs,vt]);unresolved.add(('unsupported_semantics',i['pc']))
        states={fn:initial_state(fn)};work=collections.deque([fn]);queued={fn};iterations=0
        while work:
            key=work.popleft();queued.discard(key);state=clone(states[key]);b=blocks[key];iterations+=1
            for i in b['body']:step(i,state)
            term=b['term'];before=clone(state);truth=branch_truth(term,before)
            if b['delay']:step(b['delay'],state)
            if term and term['flow']==6:unresolved.add(('indirect_call',term['pc']))
            if b['calls']:
                pc=term['pc'];target=b['callee'];contract=self.contracts.get(target)
                params=contract.get('params',[])if contract else [dict(register=r,kind=None)for r in range(4,12)]
                args={p['register']:state[0][p['register']]if p['register']<12 else state[1][p['register']]for p in params}
                old=calls.get(pc)
                if old:
                    for r,v in args.items():old['arguments'][r]=join_value(old['arguments'].get(r,v),v)
                else:calls[pc]=dict(function=fn,pc=pc,target=target,arguments=args,typed_contract=contract is not None)
                result=atom('C:'+fn+':'+pc+':r2')
                for r in [1,*range(2,16),24,25,31]:state[0][r]=unknown(f'U:{fn}:aftercall:{pc}:r{r}')
                state[0][2]=result;state[0][3]=atom('C:'+fn+':'+pc+':r3');state[1][0]=atom('C:'+fn+':'+pc+':f0')
                # Unknown callee effects cannot preserve must-reaching globals.
                state[2].clear()
                if b['returns']:
                    returns=result if returns is None else join_value(returns,result)
                    accumulate_return('r2',state[0][2]);accumulate_return('r3',state[0][3]);accumulate_return('f0',state[1][0])
            elif b['returns']:
                accumulate_return('r2',state[0][2]);accumulate_return('r3',state[0][3]);accumulate_return('f0',state[1][0])
                ret=self.contracts.get(fn,{}).get('return_kind')
                values=[]if ret==0 else[state[1][0]]if ret==3 else[state[0][2]]if ret in {1,2,4,5}else[state[0][2],state[0][3],state[1][0]]
                for v in values:returns=v if returns is None else join_value(returns,v)
            nexts=([(b['taken'],state)]if truth is not False else[])+([(b['fall'],before if term and term['flow']==2 else state)]if truth is not True else[])+[(t,state)for t in b['switch_targets']]
            for successor,value in nexts:
                if not successor:continue
                if successor not in blocks:unresolved.add(('missing_successor',successor));continue
                merged,changed=join_state(states.get(successor),value)
                if changed:
                    states[successor]=merged
                    if successor not in queued:work.append(successor);queued.add(successor)
        self.atom_records.update(load_records)
        summary=dict(function=fn,effects=list(effects.values()),calls=calls,returns=returns if returns is not None else unknown('unbound-return:'+fn,flags={'return_value_unbound'}),register_returns=register_returns,unresolved=sorted(unresolved),iterations=iterations,
                     cfg_complete=True,blocks_total=len(blocks),blocks_analyzed=len(states))
        self.summaries[fn]=summary
        return summary

class Resolver:
    def __init__(self,builder,segments,max_depth=12):
        self.builder=builder;self.segments=segments;self.max_depth=max_depth;self.counts=collections.Counter();self.cache={};self.dynamic_atoms={};self.return_dependencies={};self.dependency_cache={}
        self.prepare_return_dependencies()
    def symbolic_dependencies(self,value,seen=frozenset()):
        result=set();work=[value];seen=set(seen)
        while work:
            value=work.pop()
            result.update('A:'+f'{address:08x}'for c in exact_constants(value)for address in self.builder.addresses if address<=c<address+4)
            for name in atoms(value):
                if name in seen:continue
                seen.add(name)
                if name.startswith('G:'):result.add('G:'+source_field(name));continue
                if name.startswith('P:'):result.add(name);continue
                record=self.dynamic_atoms.get(name,self.builder.atom_records.get(name))
                if record:
                    if record['kind']=='memory_load':work.append(record['address'])
                    else:work.extend(atom(dependency)for dependency in record.get('dependencies',()))
                if name.startswith('C:'):
                    _,fn,pc,register=name.split(':');call=self.builder.summaries[fn]['calls'][pc]
                    returned=self.return_dependencies.get((call['target'],register))
                    if returned is None:work.extend(call['arguments'].values())
                    else:
                        for dependency in returned:
                            if dependency.startswith('P:'+call['target']+':'):
                                argument=call['arguments'].get(int(dependency.split(':')[-1]))
                                if argument is not None:work.append(argument)
                            else:result.add(dependency)
        return result
    def prepare_return_dependencies(self):
        # Finite monotone signatures over field/address identities and each
        # function's formal parameters. These guide slicing, not admission.
        callers=collections.defaultdict(set)
        for fn,summary in self.builder.summaries.items():
            for register in summary['register_returns']:self.return_dependencies[(fn,register)]=set()
            for call in summary['calls'].values():callers[call['target']].add(fn)
        work=collections.deque(self.builder.summaries);queued=set(work);steps=0
        while work:
            fn=work.popleft();queued.discard(fn);changed=False;steps+=1
            for register,value in self.builder.summaries[fn]['register_returns'].items():
                dependencies=self.symbolic_dependencies(value);old=self.return_dependencies[(fn,register)]
                if not dependencies<=old:old.update(dependencies);changed=True
            if changed:
                for caller in callers[fn]:
                    if caller not in queued:work.append(caller);queued.add(caller)
        self.counts['return_dependency_fixed_point_steps']=steps
    def relevant(self,value,context=None,seen=frozenset(),depth=0):
        context={}if context is None else context
        if depth>self.max_depth:
            self.counts['relevance_depth_refusals']+=1;return False
        key=value.alternatives
        if key not in self.dependency_cache:
            self.dependency_cache[key]=self.symbolic_dependencies(value)
            if len(self.dependency_cache)>8192:self.dependency_cache.pop(next(iter(self.dependency_cache)))
        for dependency in self.dependency_cache[key]:
            if dependency.startswith(('G:','A:')):return True
            if dependency in context and dependency not in seen and self.relevant(context[dependency],context,seen|{dependency},depth+1):return True
        return False
    def dependencies(self,a,seen=None):
        seen=set()if seen is None else seen
        if a in seen:return set()
        seen.add(a)
        if a.startswith('G:'):return {source_field(a)}
        record=self.dynamic_atoms.get(a,self.builder.atom_records.get(a))
        if record and record['kind']not in {'memory_load'}:
            return set().union(*(self.dependencies(x,seen)for x in record.get('dependencies',())))
        return set()
    def unknown_return(self,fn,pc,args,reason):
        deps=set().union(*(atoms(v)for v in args.values()))if args else set()
        return unknown(f'UR:{fn}:{pc}',deps,{reason})
    def resolve(self,value,context=None,active=(),work=None):
        context={}if context is None else context
        work=[0]if work is None else work;work[0]+=1
        if work[0]>512:
            self.counts['resolution_work_budget_refusals']+=1
            return unknown('resolution-work',atoms(value),{'resolution_work_budget_unclosed'})
        key=(value.alternatives,tuple((name,v.alternatives)for name,v in sorted(context.items())),active)
        if key in self.cache:return self.cache[key]
        if len(active)>self.max_depth:
            self.counts['summary_depth_refusals']+=1
            return unknown('summary-depth',atoms(value),{'summary_depth_unclosed'})
        answer=None
        for f in value.alternatives:
            partial=Value(frozenset([form(f.constant,flags=f.flags)]),value.definitions)
            for a,k in f.terms:
                replacement=context.get(a)
                record=self.dynamic_atoms.get(a,self.builder.atom_records.get(a))
                if replacement is not None:replacement=self.resolve(replacement,{},active,work)
                elif a.startswith('C:'):
                    _,fn,pc,register=a.split(':');call=self.builder.summaries[fn]['calls'][pc]
                    if a in active:
                        replacement=self.unknown_return(fn,pc,call['arguments'],'recursive_call_argument_unclosed')
                        partial=arithmetic(partial,scale(replacement,k));continue
                    arguments={r:self.resolve(v,context,(*active,a),work)for r,v in call['arguments'].items()}
                    callee=self.builder.summaries.get(call['target'])
                    if callee is None:replacement=self.unknown_return(fn,pc,arguments,'callee_cfg_unavailable')
                    elif call['target']in active:replacement=self.unknown_return(fn,pc,arguments,'recursive_summary_unclosed')
                    else:
                        mapping={f'P:{call["target"]}:{r}':v for r,v in arguments.items()}
                        returned=callee['register_returns'].get(register,unknown('unbound-return:'+call['target'],flags={'return_value_unbound'}))
                        replacement=self.resolve(returned,mapping,(*active,call['target']),work)
                        self.counts['callee_return_substitutions']+=1
                elif record and record['kind']=='memory_load':
                    if a in active:
                        replacement=unknown(a,atoms(record['address']),{'recursive_memory_value_unclosed'})
                        partial=arithmetic(partial,scale(replacement,k));continue
                    address=self.resolve(record['address'],context,(*active,a),work)
                    target=singleton_constant(address)
                    if target in self.builder.addresses and record['width']==4:
                        replacement=global_atom(target,record['function'],record['pc'],{'memory_value_epoch_unclosed'}if record.get('epoch_unclosed')else());self.counts['contextual_field_loads_resolved']+=1
                    else:
                        address_flags=set().union(*(f.flags for f in address.alternatives))
                        replacement=atom(a,address_flags)
                        # Source partial-width loads retain their exact mismatch.
                        if target is not None and any(v<target+record['width']and target<v+4 for v in self.builder.addresses):
                            replacement=unknown(a,{f'G:{v:08x}:{record["function"]}:{record["pc"]}'for v in self.builder.addresses if v<target+record['width']and target<v+4},{'partial_width_source_load'})
                elif record and record['kind']!='memory_load'and context:
                    if a in active:
                        replacement=unknown(a,record.get('dependencies',()),{'recursive_numeric_summary_unclosed'})
                    else:
                        dependencies=set();flags=set()
                        for dependency in record.get('dependencies',()):
                            resolved=self.resolve(atom(dependency),context,(*active,a),work)
                            dependencies.update(atoms(resolved));flags.update(*(f.flags for f in resolved.alternatives))
                        name='D:'+a+':'+n.sha_bytes(repr(sorted(dependencies)).encode())[:16]
                        self.dynamic_atoms[name]=dict(kind=record['kind'],dependencies=dependencies)
                        replacement=atom(name,flags)
                else:replacement=atom(a)
                partial=arithmetic(partial,scale(replacement,k))
            answer=partial if answer is None else join_value(answer,partial)
        self.cache[key]=answer or constant()
        if len(self.cache)>4096:
            self.cache.pop(next(iter(self.cache)));self.counts['resolution_cache_evictions']+=1
        return self.cache[key]
    def segment_for(self,address):
        return next((i for i,s in enumerate(self.segments)if s['vaddr']<=address<s['vaddr']+s['memory_size']),None)
    def classify(self,f,fn):
        direct_globals={source_field(a):k for a,k in f.terms if a.startswith('G:')}
        derived_globals=set().union(*(self.dependencies(a)for a,k in f.terms))if f.terms else set()
        all_globals=set(direct_globals)|derived_globals
        if not all_globals:return []
        if f.flags:return [dict(field=a,role='unresolved_affine_or_summary',reason=sorted(f.flags))for a in sorted(all_globals)]
        image_base=self.segment_for(f.constant)
        pointer_parameters=[]
        for a,k in f.terms:
            if a.startswith('P:')and k==1:
                _,owner,r=a.split(':')
                if any(p['register']==int(r)and p['kind']in {3,4,5,6}for p in self.builder.contracts.get(owner,{}).get('params',[])):
                    pointer_parameters.append(a)
        if image_base is not None:
            return [dict(field=a,role='scalar_index_relative_to_image_base',base=f'{f.constant:08x}',segment_index=image_base,
                         coefficient=direct_globals.get(a),direct_source_word=a in direct_globals)for a in sorted(all_globals)]
        if len(pointer_parameters)==1:
            return [dict(field=a,role='scalar_index_relative_to_typed_parameter_base',base=pointer_parameters[0],
                         coefficient=direct_globals.get(a),direct_source_word=a in direct_globals)for a in sorted(all_globals)]
        signed_offset=f.constant if f.constant<2**31 else f.constant-MOD
        if len(f.terms)==1 and len(direct_globals)==1 and next(iter(direct_globals.values()))==1 and -32768<=signed_offset<=32767:
            return [dict(field=a,role='raw_loaded_word_pointer_base_use',offset_bytes=signed_offset,
                         scope='This original word, unchanged except the signed offset, is consumed as an address; pointee ownership/lifetime remain unproved.')for a in direct_globals]
        return [dict(field=a,role='ambiguous_base_or_index',coefficient=direct_globals.get(a))for a in sorted(all_globals)]

def build_and_analyze(registry,cfg_path,census_path,segments,established_path,out,baseline_path=None):
    contracts={r['address']:r for line in Path(census_path).open()if(r:=json.loads(line)).get('status')=='emitted'}
    addresses={int(o['source']['address'],16)for o in registry['owners']}
    builder=SummaryBuilder(addresses,contracts);refused=[]
    for index,line in enumerate(Path(cfg_path).open()):
        row=json.loads(line)
        if row['status']=='refused':refused.append({k:row[k]for k in ('address','pc','kind','detail')})
        else:builder.build(row)
        if index and index%1000==0:print(json.dumps(dict(phase='cfg_affine_summaries',rows=index,complete=len(builder.summaries))),flush=True)
    resolver=Resolver(builder,segments)
    accesses={};roles={};escapes={};calls_instantiated={};open_calls={};producer_links={};alias_returns={};context_visits=set()
    def remember(table,key,row):table.setdefault(key,row)
    def source_hits(address,width):return [a for a in addresses if a<address+width and address<a+4]
    def globals_in(value):return set().union(*(resolver.dependencies(a)for a in atoms(value)))if atoms(value)else set()
    def field_addresses(value):
        result=set()
        for c in exact_constants(value):
            for a in addresses:
                if a<=c<a+4:result.add((a,c-a))
        return result
    def visit(fn,context,chain=(),active=()):
        signature=(fn,tuple(sorted(context.items())))
        if signature in context_visits:return
        context_visits.add(signature)
        summary=builder.summaries[fn]
        for effect in summary['effects']:
            address_relevant=resolver.relevant(effect['address'],context)
            value_relevant=effect['value']is not None and resolver.relevant(effect['value'],context)
            if not address_relevant and not value_relevant:continue
            address=resolver.resolve(effect['address'],context,active)
            value=resolver.resolve(effect['value'],context,active)if effect['value']is not None else None
            for f in address.alternatives:
                for classification in resolver.classify(f,fn):
                    record=dict(function=fn,pc=effect['pc'],operation=effect['operation'],width=effect['width'],call_chain=list(chain),
                                affine_address=serialize_form(f),address_definitions=sorted(effect['address'].definitions),**classification)
                    remember(roles,(classification['field'],fn,effect['pc'],repr(f),repr(chain)),record)
                if not f.terms and not f.flags:
                    for a in source_hits(f.constant,effect['width']):
                        record=dict(field=f'{a:08x}',function=fn,pc=effect['pc'],operation=effect['operation'],width=effect['width'],
                                    access_address=f'{f.constant:08x}',byte_offset=f.constant-a,exact_word=f.constant==a and effect['width']==4,
                                    basis='known_callee_address_substitution'if chain else'direct_gp'if effect['direct_gp']else'absolute_affine_address',
                                    call_chain=list(chain),address_definitions=sorted(effect['address'].definitions),
                                    stored_value=serialize_value(value)if value is not None else None)
                        remember(accesses,(a,fn,effect['pc'],repr(chain)),record)
                        if value is not None:
                            for dep in globals_in(value):
                                remember(producer_links,(dep,a,fn,effect['pc'],repr(chain)),dict(producer_field=dep,consumer_storage_field=f'{a:08x}',
                                         function=fn,pc=effect['pc'],scope='Possible value flow joined by exact storage identity; no unproved must-reaching ordering.',call_chain=list(chain)))
            if value is not None:
                for a,offset in field_addresses(value):
                    remember(escapes,(a,fn,effect['pc'],'store',repr(chain)),dict(field=f'{a:08x}',kind='field_address_stored',function=fn,pc=effect['pc'],offset=offset,
                             destination=serialize_value(address),call_chain=list(chain)))
        returned=resolver.resolve(summary['returns'],context,active)if resolver.relevant(summary['returns'],context)else unknown('irrelevant-return')
        for a,offset in field_addresses(returned):
            remember(alias_returns,(a,fn,repr(chain)),dict(field=f'{a:08x}',function=fn,offset=offset,call_chain=list(chain),scope='Exact field address returned; caller obligations remain explicit.'))
        for call in summary['calls'].values():
            if not any(resolver.relevant(v,context)for v in call['arguments'].values()):continue
            arguments={r:resolver.resolve(v,context,active)for r,v in call['arguments'].items()}
            relevant={r:field_addresses(v)for r,v in arguments.items()if field_addresses(v)}
            # Field values passed to a callee need context-sensitive access/return
            # substitution too; pointer flags are not copied from another caller.
            field_values=any(globals_in(v)for v in arguments.values())
            if not relevant and not field_values:continue
            link=dict(function=fn,pc=call['pc'],target=call['target'],typed_contract=call['typed_contract'])
            callee=builder.summaries.get(call['target'])
            reason=None
            if callee is None:reason='callee_cfg_unavailable'
            elif call['target']in active:reason='recursive_callee_alias_unclosed'
            elif len(chain)>=resolver.max_depth:reason='callee_alias_depth_unclosed'
            if reason:
                for r,hits in relevant.items():
                    for a,offset in hits:remember(open_calls,(a,fn,call['pc'],r,repr(chain)),dict(field=f'{a:08x}',register=r,offset=offset,**link,reason=reason,call_chain=list(chain)))
                continue
            next_context={f'P:{call["target"]}:{r}':v for r,v in arguments.items()}
            visit(call['target'],next_context,(*chain,link),(*active,call['target']))
            for r,hits in relevant.items():
                for a,offset in hits:
                    # Scope is this concrete call's recovered effects, not source-wide escape absence.
                    remember(calls_instantiated,(a,fn,call['pc'],r,repr(chain)),dict(field=f'{a:08x}',register=r,offset=offset,**link,
                             observation='known_direct_callee_memory_effects_instantiated',callee_transfers_supported=not callee['unresolved'],call_chain=list(chain),
                             no_alias_absence_claim=True))
    for index,fn in enumerate(builder.summaries):
        visit(fn,{},active=(fn,))
        if index and index%1000==0:print(json.dumps(dict(phase='affine_call_contexts',roots=index,contexts=len(context_visits))),flush=True)
    old=json.loads(Path(baseline_path).read_text())if baseline_path else None
    established=json.loads(Path(established_path).read_text());prior={r['source']['address']:r for r in established['records']}
    field_rows=[]
    for owner in registry['owners']:
        field=owner['source']['address'];uses=[r for r in roles.values()if r['field']==field];alias=[r for r in accesses.values()if r['field']==field]
        counts=collections.Counter(r['role']for r in uses);existing=prior.get(field)
        before=next((r for r in old['fields']if r['address']==field),{})if old else{}
        specific=[]
        for r in uses:
            if r['role'].startswith('scalar_index_relative_to_')or r['role']=='raw_loaded_word_pointer_base_use':
                specific.append(dict(obligation='classify_one_recovered_address_use',discharged=True,witness=r))
        imported=[]
        if existing:
            imported=[dict(obligation='existing_native_concrete_storage_identity',discharged=existing['verified_concrete_current_owner'],evidence_refs=existing['evidence_refs']),
                      dict(obligation='existing_original_birth_identity',discharged=existing['verified_original_birth'],evidence_refs=existing['evidence_refs'])]
            if existing['exact_original_word_manifest']:imported.append(dict(obligation='selected_scalar_getset_instruction_identity',discharged=True,verified_original_words=existing['exact_original_word_manifest'],evidence_refs=existing['evidence_refs']))
        field_rows.append(dict(address=field,owner_id=owner['id'],before=dict(address_may_depend_sinks=before.get('sink_counts',{}).get('address_dereference',0),
                                whole_source_role_closed=False,whole_source_alias_closed=False),
                               after=dict(address_use_classifications=dict(counts),exact_alias_accesses=len(alias),
                                          partial_width_counterexamples=sum(not r['exact_word']for r in alias),
                                          specific_use_obligations_discharged=len(specific),imported_prior_obligations_discharged=sum(r['discharged']for r in imported),
                                          whole_source_role_closed=False,whole_source_alias_closed=False),
                               specific_obligations=specific,imported_prior_obligations=imported,
                               remaining=['unrecovered_or_unsupported_source_cfgs','unseen_indirect_and_cross_image_aliases','complete_pointee_owner_lifetime_and_caller_contracts']+
                                  (['field_relevance_depth_unclosed']if resolver.counts['relevance_depth_refusals']else[])+
                                  (['summary_resolution_work_unclosed']if resolver.counts['resolution_work_budget_refusals']else[])))
    counts=dict(bindings=len(field_rows),cfg_complete=len(builder.summaries),cfg_refused=len(refused),contexts_instantiated=len(context_visits),
                exact_alias_accesses=len(accesses),absolute_affine_accesses=sum(r['basis']=='absolute_affine_address'for r in accesses.values()),
                known_callee_alias_accesses=sum(r['basis']=='known_callee_address_substitution'for r in accesses.values()),
                partial_width_counterexamples=sum(not r['exact_word']for r in accesses.values()),field_addresses_returned=len(alias_returns),field_addresses_stored=len(escapes),
                concrete_call_effects_instantiated=len(calls_instantiated),concrete_call_alias_obligations_open=len(open_calls),
                specific_alias_access_obligations_discharged=sum(r['exact_word']for r in accesses.values()),
                scalar_index_use_obligations_discharged=sum(r['role'].startswith('scalar_index_relative_to_')for r in roles.values()),
                raw_word_pointer_base_use_counterexamples=sum(r['role']=='raw_loaded_word_pointer_base_use'for r in roles.values()),
                fields_with_raw_pointer_base_counterexample=len({r['field']for r in roles.values()if r['role']=='raw_loaded_word_pointer_base_use'}),
                ambiguous_address_uses=sum(r['role']=='ambiguous_base_or_index'for r in roles.values()),
                unresolved_affine_uses=sum(r['role']=='unresolved_affine_or_summary'for r in roles.values()),possible_global_producer_edges=len(producer_links),
                imported_prior_bindings=len(prior),whole_source_role_closed=0,whole_source_alias_closed=0,native_credit_added=0,**resolver.counts)
    result=dict(schema='mkar.native-storage-affine-obligations/v1',counts=counts,inputs=[n.pin(__file__),n.pin(cfg_path),n.pin(census_path),n.pin(established_path)],fields=field_rows,
                scope='Exact per-use affine and direct-call effect witnesses only. A raw source-word address use refutes a scalar-only local interpretation; complete native pointee/alias/lifetime is not inferred.',
                bounds=dict(affine_phi_alternatives=MAX_ALTERNATIVES,callee_substitution_depth=resolver.max_depth,resolve_steps_per_query=512,memo_entries=4096),
                no_absence_credit=True)
    n.write_json(out/'affine_obligations.json',result)
    n.write_json(out/'affine_witnesses.json',dict(schema='mkar.native-storage-affine-witnesses/v1',address_uses=list(roles.values()),source_alias_accesses=list(accesses.values()),
                  field_address_returns=list(alias_returns.values()),field_address_stores=list(escapes.values()),known_call_effects_instantiated=list(calls_instantiated.values()),open_call_aliases=list(open_calls.values()),producer_value_flow=list(producer_links.values())))
    n.write_json(out/'affine_cfg_refusals.json',dict(schema='mkar.native-storage-affine-cfg-refusals/v1',rows=refused))
    with(out/'affine_def_use.jsonl').open('w')as stream:
        for key,row in sorted(builder.definitions.items()):stream.write(json.dumps(dict(id=key,**row))+'\n')
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--registry',type=Path,required=True);p.add_argument('--cfg',type=Path,required=True);p.add_argument('--census',type=Path,required=True)
    p.add_argument('--elf',type=Path,required=True);p.add_argument('--established',type=Path,required=True);p.add_argument('--baseline',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    n.require(a.out.resolve().drive.lower()=='d:','output_not_on_D_drive');a.out.mkdir(parents=True,exist_ok=True)
    n.require(n.pin(a.elf)['sha256']==n.ELF_SHA,'retail_ELF_identity_mismatch')
    registry=json.loads(a.registry.read_text());n.require(n.validate_registry(registry)['valid'],'registry_invalid')
    result=build_and_analyze(registry,a.cfg,a.census,n.elf_segments(a.elf.read_bytes()),a.established,a.out,a.baseline);print(json.dumps(result['counts']))
if __name__=='__main__':main()
