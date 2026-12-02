"""Automatic dependency/alias obligations over existing typed_v2 CFG facts.

This is a monotone may-depend analysis, not a pointer-type guesser. Phi joins,
loops, stack spills, delay slots, FP bit projections, direct calls and returns
preserve dependency edges. Unsupported CFGs and escaping values remain named.
No absence of a pointer sink here proves absence of an unseen indirect alias.
"""
from __future__ import annotations
import argparse,collections,csv,json
from pathlib import Path
if __package__:
    from . import native_storage_contracts as n
else:
    import native_storage_contracts as n

ZERO=(frozenset(),0,None)
UNKNOWN=(frozenset(),None,None)
def val(tokens=(),constant=None,stack=None):return (frozenset(tokens),constant,stack)
def merge(a,b):return (a[0]|b[0],a[1] if a[1]==b[1]else None,a[2]if a[2]==b[2]else None)
def combine(*values):return val(set().union(*(v[0]for v in values)))
def clone(state):return (list(state[0]),list(state[1]),dict(state[2]),list(state[3]))
def join(a,b):
 if a is None:return clone(b),True
 out=([merge(x,y)for x,y in zip(a[0],b[0])],[merge(x,y)for x,y in zip(a[1],b[1])],{},[merge(x,y)for x,y in zip(a[3],b[3])])
 for k in a[2].keys()|b[2].keys():out[2][k]=merge(a[2].get(k,UNKNOWN),b[2].get(k,UNKNOWN))
 return out,out!=a


def analyze_cfg(row,addresses,typed_contracts):
 fn=row['address'];blocks={b['start']:b for b in row['blocks']}
 graph=set();sinks=set();accesses=set();calls=set();unresolved=set()
 def node(token):return token if token.startswith(('source:','address:')) else fn+':'+token
 def edge(tokens,target,kind):
  for t in tokens:graph.add((node(t),target,kind))
 def sink(v,kind,pc,detail=''):
  for t in v[0]:sinks.add((node(t),kind,pc,detail))
 def tokens(v):
  ts=set(v[0]);c=v[1]
  if c is not None:
   for a in addresses:
    if a<=c<a+4:ts.add('address:'+f'{a:08x}')
  return ts
 def step(i,state):
  regs,fprs,stack,hi=state;op=i['op'];rs,rt,rd=i['rs'],i['rt'],i['rd'];vs,vt=regs[rs],regs[rt]
  pc=i['pc'];dest=i['dst']
  def put(r,v):
   if r:regs[r]=v
  if i['load']or i['store']:
   offset=i['simm'];address=(vs[1]+offset)&0xffffffff if vs[1]is not None else None
   width=i['width'];is_fpu=op in {'Lwc1','Swc1'}
   source_val=fprs[rt]if is_fpu else vt
   if vs[0]:sink(vs,'address_dereference',pc,op)
   target=[a for a in addresses if address is not None and a<address+width and address<a+4]
   for a in target:
    accesses.add((f'{a:08x}',pc,width,'load'if i['load']else 'store','gp'if rs==28 else 'constant_or_derived'))
    if address!=a or width!=4:unresolved.add(('source_access_width_overlap',pc,f'{a:08x}'))
   stack_offset=vs[2]+offset if vs[2]is not None else None
   if i['load']:
    if target:
     loaded=val('source:'+f'{a:08x}'for a in target)
    elif stack_offset is not None:
     loaded=stack.get((stack_offset,width),UNKNOWN)
     if (stack_offset,width)not in stack:
      for (start,size),stored in stack.items():
       if start<stack_offset+width and stack_offset<start+size:loaded=merge(loaded,stored)
    else:loaded=val([f'unknown-load:{pc}'])
    if op in {'Lwl','Lwr','Ldl','Ldr'}:
     loaded=merge(loaded,vt);unresolved.add(('unaligned_merge_semantics',pc,op))
    if is_fpu:fprs[rt]=loaded
    else:put(rt,loaded)
   elif stack_offset is not None:
    # Exact typed stack slots preserve spills; overlapping slots retain may-depend tokens.
    for (start,size),old in list(stack.items()):
     if start<stack_offset+width and stack_offset<start+size and(start,size)!=(stack_offset,width):
      stack[(start,size)]=merge(old,source_val);unresolved.add(('stack_partial_overlap',pc,op))
    stack[(stack_offset,width)]=source_val
   elif target:
    for a in target:edge(tokens(source_val),'source:'+f'{a:08x}','stored_value_to_global')
    sink(source_val,'known_global_store',pc,','.join(f'{a:08x}'for a in target))
   else:
    sink(source_val,'unresolved_memory_store',pc,f'{address:08x}'if address is not None else 'dynamic')
    for t in tokens(source_val):
     if t.startswith('address:'):sinks.add((node(t),'source_address_escaped',pc,'memory_store'))
   return
  if op in {'Sync','Pref','Cache'}:return
  if op=='Lui':put(rt,val(constant=i['uimm']<<16));return
  if op in {'Addiu','Addi','Daddiu','Daddi'}:
   c=None if vs[1]is None else (vs[1]+i['simm'])&((1<<64)-1 if op.startswith('D')else 0xffffffff)
   put(rt,val(vs[0],c,None if vs[2]is None else vs[2]+i['simm']));return
  if op in {'Ori','Andi','Xori','Slti','Sltiu'}:
   c=None
   if vs[1]is not None:
    c={'Ori':lambda:vs[1]|i['uimm'],'Andi':lambda:vs[1]&i['uimm'],'Xori':lambda:vs[1]^i['uimm'],
       'Slti':lambda:int((vs[1]if vs[1]<2**31 else vs[1]-2**32)<i['simm']),'Sltiu':lambda:int(vs[1]<(i['simm']&0xffffffff))}[op]()
   put(rt,val(vs[0],c));sink(vs,'scalar_integer_operation',pc,op);return
  if op in {'Or','Addu','Daddu','Add','Dadd'}and(rt==0 or rs==0):put(rd,vs if rt==0 else vt);return
  if op in {'Sll','Srl','Sra','Dsll','Dsrl','Dsra','Dsll32','Dsrl32','Dsra32'}:
   c=None
   if vt[1]is not None:
    shift=i['sa']+(32 if op.endswith('32')else 0)
    c=(vt[1]<<shift)&0xffffffffffffffff if 'll'in op.lower()else vt[1]>>shift
   put(rd,val(vt[0],c));sink(vt,'scalar_shift',pc,op);return
  if op in {'Sllv','Srlv','Srav','Dsllv','Dsrlv','Dsrav','And','Or','Xor','Nor','Add','Addu','Sub','Subu','Dadd','Daddu','Dsub','Dsubu','Slt','Sltu'}:
   merged=combine(vs,vt);c=None
   if vs[1]is not None and vt[1]is not None:
    if op in {'Add','Addu','Dadd','Daddu'}:c=(vs[1]+vt[1])&0xffffffff
    elif op in {'Sub','Subu','Dsub','Dsubu'}:c=(vs[1]-vt[1])&0xffffffff
    elif op=='And':c=vs[1]&vt[1]
    elif op=='Or':c=vs[1]|vt[1]
    elif op=='Xor':c=vs[1]^vt[1]
   put(rd,val(merged[0],c));sink(merged,'scalar_integer_operation',pc,op);return
  if op in {'Movz','Movn'}:put(rd,combine(regs[rd],vs,vt));sink(vt,'scalar_condition',pc,op);return
  if op in {'Mult','Multu','Mult1','Multu1','Div','Divu','Div1','Divu1','Madd','Maddu','Madd1','Maddu1'}:
   v=combine(vs,vt,*hi);hi[0]=hi[1]=v
   if rd:put(rd,v)
   sink(v,'scalar_multiply_divide',pc,op);return
  if op in {'Mthi','Mtlo','Mthi1','Mtlo1'}:hi[0 if 'hi'in op else 1]=vs;return
  if op in {'Mfhi','Mflo','Mfhi1','Mflo1'}:put(rd,hi[0 if 'hi'in op else 1]);return
  if op=='Plzcw':put(rd,vs);sink(vs,'scalar_bit_count',pc,op);return
  if op in {'Mfc1','Cfc1'}:put(rt,fprs[rd]if op=='Mfc1'else hi[2]);return
  if op in {'Mtc1','Ctc1'}:
   if op=='Mtc1':fprs[rd]=vt
   else:hi[2]=vt
   return
  if op in {'AddS','SubS','MulS','DivS','SqrtS','AbsS','MovS','NegS','RsqrtS','AddaS','SubaS','MulaS','MaddS','MsubS','MaddaS','MsubaS','CvtWS','CvtSW','MaxS','MinS','CF','CEq','CLt','CLe'}:
   v=combine(fprs[rd],fprs[rt],hi[2])
   if op in {'CF','CEq','CLt','CLe'}:hi[2]=v
   elif op in {'AddaS','SubaS','MulaS','MaddaS','MsubaS'}:hi[2]=v
   else:fprs[i['sa']]=v
   sink(v,'scalar_floating_operation',pc,op);return
  # Conservative unsupported transfer never discharges a local obligation.
  v=combine(vs,vt,regs[dest]);put(dest,v);sink(v,'unsupported_semantic_transfer',pc,op);unresolved.add(('unsupported_semantic_transfer',pc,op))
 regs=[UNKNOWN for _ in range(32)];regs[0]=ZERO;regs[28]=val(constant=0x6540f0);regs[29]=val(stack=0)
 for r in range(4,12):regs[r]=val([f'parameter:{r}'])
 state0=(regs,[UNKNOWN for _ in range(32)],{},[UNKNOWN,UNKNOWN,UNKNOWN])
 states={fn:state0};work=collections.deque([fn]);queued={fn};iterations=0
 while work:
  key=work.popleft();queued.discard(key);state=clone(states[key]);block=blocks[key];iterations+=1
  for i in block['body']:step(i,state)
  term=block['term'];pre_delay=clone(state)
  if term and term['flow']==6:
   sink(state[0][term['rs']],'indirect_call',term['pc'],term['op'])
   unresolved.add(('indirect_call_target_unclosed',term['pc'],term['op']))
  if term and term['flow']in {1,2}:
   condition=combine(state[0][term['rs']],state[0][term['rt']])if not term['op'].startswith('Bc1')else state[3][2]
   sink(condition,'scalar_branch_condition',term['pc'],term['op'])
  if block['delay']:step(block['delay'],state)
  if block['calls']:
   target=block['callee'];pc=term['pc'];known=typed_contracts.get(target)
   parameters=known.get('params',[])if known else [{'register':r,'kind':None}for r in range(4,12)]
   for p in parameters:
    r=p['register'];v=state[0][r]if r<12 else state[1][r]
    for token in tokens(v):
     if target in typed_contracts:
      graph.add((node(token),target+f':parameter:{r}','typed_direct_call_argument'))
      if p.get('kind')in {3,4,5,6}:sinks.add((node(token),'typed_pointer_parameter',pc,target+f':arg{r}'))
     else:
      # Body summaries below may discharge this exact call edge; absence of a
      # strict typed contract remains visible rather than inventing a scalar ABI.
      graph.add((node(token),target+f':parameter:{r}','untyped_direct_call_argument'))
      sinks.add((node(token),'callee_abi_unproved',pc,target+f':arg{r}'))
    calls.add((pc,target,r,p.get('kind')))
   call_token=f'call_return:{pc}';graph.add((target+':return',node(call_token),'direct_call_return'))
   for r in [1,*range(2,16),24,25,31]:state[0][r]=UNKNOWN
   state[0][2]=val([call_token]);state[0][3]=val([call_token]);state[1][0]=val([call_token])
   if block['returns']:
    graph.add((node(call_token),fn+':return','tail_call_return'))
  elif block['returns']:
   contract=typed_contracts.get(fn);ret=contract.get('return_kind')if contract else None
   returns=[]if ret==0 else [state[1][0]]if ret==3 else [state[0][2]]if ret in {1,2,4,5}else[state[0][2],state[0][3],state[1][0]]
   for v in returns:edge(tokens(v),fn+':return','function_return')
   if contract is None:
    for v in returns:sink(v,'return_abi_unproved',term['pc'],'v0/v1/f0 may-return')
  if block['is_switch']:sink(pre_delay[0][term['rs']],'indirect_branch',term['pc'],'typed_v2 detected finite switch targets')
  successors=[(block['taken'],state),(block['fall'],pre_delay if term and term['flow']==2 else state)]
  successors += [(target,state)for target in block['switch_targets']]
  for successor,out_state in successors:
   if not successor:continue
   if successor not in blocks:unresolved.add(('missing_cfg_successor',successor,''));continue
   merged,changed=join(states.get(successor),out_state)
   if changed:
    states[successor]=merged
    if successor not in queued:work.append(successor);queued.add(successor)
 return dict(address=fn,graph=graph,sinks=sinks,accesses=accesses,calls=calls,unresolved=unresolved,iterations=iterations,
             blocks_analyzed=len(states),blocks_total=len(blocks))


def infer(registry,cfg_path,census_path,out):
 contracts={r['address']:r for line in Path(census_path).open()if(r:=json.loads(line)).get('status')=='emitted'}
 addresses={int(o['source']['address'],16)for o in registry['owners']}
 graph=collections.defaultdict(set);sinks=collections.defaultdict(set);accesses=collections.defaultdict(set)
 functions=[];refusals=[];all_nodes=set();edges=set();complete=set()
 for line in Path(cfg_path).open():
  row=json.loads(line)
  if row['status']=='refused':refusals.append({k:row[k]for k in ('address','kind','pc','detail')});continue
  result=analyze_cfg(row,addresses,contracts);complete.add(row['address'])
  for a,b,kind in result['graph']:graph[a].add(b);all_nodes.add(a);all_nodes.add(b);edges.add((a,b,kind))
  for token,kind,pc,detail in result['sinks']:sinks[token].add((kind,row['address'],pc,detail))
  for address,pc,width,operation,basis in result['accesses']:accesses[address].add((row['address'],pc,width,operation,basis))
  functions.append(dict(address=row['address'],blocks_analyzed=result['blocks_analyzed'],blocks_total=result['blocks_total'],
                        iterations=result['iterations'],unresolved=[list(x)for x in sorted(result['unresolved'])],
                        typed_v2_contract=row['address']in contracts))
 # Callee body availability and external returns are explicit graph sinks.
 for a,b,kind in edges:
  if kind in {'typed_direct_call_argument','untyped_direct_call_argument'}and b.split(':')[0]not in complete:
   sinks[a].add(('callee_cfg_unavailable',a.split(':')[0],'-',b.split(':')[0]))
 # No direct-caller census proves absence of address-taken/indirect callers.
 for node in all_nodes:
  if node.endswith(':return'):sinks[node].add(('external_or_indirect_return_callers_unclosed',node.split(':')[0],'-','direct known callers also followed'))
 fields=[]
 for owner in registry['owners']:
  address=owner['source']['address'];seen=set();work=collections.deque(['source:'+address,'address:'+address]);reached=set()
  while work:
   node=work.popleft()
   if node in seen:continue
   seen.add(node);reached.update(sinks.get(node,()))
   for target in graph.get(node,()):
    if target not in seen:work.append(target)
  sites=owner['bounded_access_evidence']['sites'];site_pcs={s['pc']for s in sites}
  rooted_pcs={a[1]for a in accesses[address]if a[4]=='gp'}
  counts=collections.Counter(x[0]for x in reached)
  direct_rows=[a for a in accesses[address]if a[4]=='gp']
  observed_overlap=[a for a in accesses[address]if a[2]!=4]
  open_sinks={kind for kind in counts if kind in {'address_dereference','typed_pointer_parameter','indirect_branch','indirect_call','source_address_escaped','unresolved_memory_store','callee_abi_unproved','return_abi_unproved','callee_cfg_unavailable','unsupported_semantic_transfer','external_or_indirect_return_callers_unclosed'}}
  fields.append(dict(address=address,owner_id=owner['id'],automatic_obligations={
   'native_concrete_mapping_discharged':owner['mapping']['proved'],
   'source_birth_discharged':owner['birth']['kind']in {'pt_load_zero_fill','file_backed'},
   'bounded_gp_width_discharged':all(s['width_bytes']==4 for s in sites),
   'bounded_gp_sites_rooted_in_complete_cfg':len(site_pcs&rooted_pcs),
   'bounded_gp_sites_total':len(site_pcs),'bounded_gp_all_sites_rooted':site_pcs<=rooted_pcs,
   'rooted_observed_widths_consistent':not observed_overlap,
   'covered_cfg_worklists_reached_fixed_point':bool(accesses[address]),
   'uncovered_bounded_gp_site_count':len(site_pcs-rooted_pcs),
   'whole_source_role_closed':False,'whole_source_alias_closed':False},
   rooted_accesses=[dict(function=a[0],pc=a[1],width=a[2],operation=a[3],basis=a[4])for a in sorted(accesses[address])],
   sink_counts=dict(sorted(counts.items())),sink_witnesses=[dict(kind=k,function=f,pc=pc,detail=d)for k,f,pc,d in sorted(reached)],
   remaining_obligations=sorted(open_sinks|{'absolute_or_indirect_accesses_outside_recovered_roots','unsupported_or_unrecovered_source_cfgs','overlay_cross_image_aliases'}),
   status='AUTOMATIC_BOUNDED_OBLIGATIONS_ONLY_NOT_EMISSION_AUTHORITY'))
 counts=dict(bindings=len(fields),cfg_rows=len(functions)+len(refusals),cfg_complete=len(functions),cfg_refused=len(refusals),
             strict_typed_contracts=len(contracts),dependency_edges=len(edges),
             concrete_mapping_discharged=sum(f['automatic_obligations']['native_concrete_mapping_discharged']for f in fields),
             birth_discharged=sum(f['automatic_obligations']['source_birth_discharged']for f in fields),
             bounded_width_discharged=sum(f['automatic_obligations']['bounded_gp_width_discharged']for f in fields),
             bounded_gp_sites=sum(f['automatic_obligations']['bounded_gp_sites_total']for f in fields),
             bounded_gp_sites_rooted=sum(f['automatic_obligations']['bounded_gp_sites_rooted_in_complete_cfg']for f in fields),
             bindings_all_bounded_gp_sites_rooted=sum(f['automatic_obligations']['bounded_gp_all_sites_rooted']for f in fields),
             fields_reaching_address_sinks=sum(bool(f['sink_counts'].get('address_dereference'))for f in fields),
             fields_reaching_pointer_parameter_sinks=sum(bool(f['sink_counts'].get('typed_pointer_parameter'))for f in fields),
             whole_source_role_closed=0,whole_source_alias_closed=0,native_credit_added=0)
 report=dict(schema='mkar.native-storage-automatic-role-inference/v1',inputs=[n.pin(__file__),n.pin(cfg_path),n.pin(census_path)],counts=counts,fields=fields,
             scope='Monotone may-depend graph over existing typed_v2 CFGs; direct known call/return edges followed. Pointer-like sink is a dependency witness, not an inferred pointer owner or runtime permission.',
             limitations=['Catalogue call shapes do not prove ABI semantics. Inferred strict scalar parameter kinds remain structural facts.','CFG refusal means all dependent role/alias obligations remain open.','No pointer-vs-scalar absence proof from bounded direct-GP or decoded code. Unknown absolute/indirect/overlay aliases remain explicit.'])
 n.write_json(out/'automatic_role_inference.json',report)
 n.write_json(out/'automatic_role_function_summaries.json',dict(schema='mkar.native-storage-function-summaries/v1',functions=functions,refused=refusals))
 edge_path=out/'automatic_role_edges.jsonl'
 with edge_path.open('w')as stream:
  for a,b,kind in sorted(edges):stream.write(json.dumps(dict(source=a,target=b,kind=kind))+'\n')
 return report


def main():
 p=argparse.ArgumentParser();p.add_argument('--registry',type=Path,required=True);p.add_argument('--cfg',type=Path,required=True);p.add_argument('--census',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 n.require(a.out.resolve().drive.lower()=='d:','output_not_on_D_drive');a.out.mkdir(parents=True,exist_ok=True)
 registry=json.loads(a.registry.read_text());validation=n.validate_registry(registry);n.require(validation['valid'],'registry_pin_or_structure_invalid')
 report=infer(registry,a.cfg,a.census,a.out);print(json.dumps(report['counts']))
if __name__=='__main__':main()
