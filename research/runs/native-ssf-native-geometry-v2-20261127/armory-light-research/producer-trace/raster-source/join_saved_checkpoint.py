"""Checkpoint only: join listings already saved before the owner tracing freeze.

No Ghidra/network/model/oracle/compiler calls. Raw original bodies stay private
on D:. Hash/count receipts contain no body bytes or matching C drafts.
"""
from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
ELF=P/'research/inputs/SLUS_214.10'
OLD=Path(r'D:\Codex\work\mkar-material-light-20261130/source')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(p):p=Path(p);return dict(path=str(p),sha256=sha(p.read_bytes()),bytes=p.stat().st_size)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n',newline='\n')
def main():
    b=ELF.read_bytes();assert sha(b)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
    assert read(R/'PROGRAM_INFO.json')['sha256']==sha(b)
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',b);segments=[]
    for i in range(h[10]):
        p=struct.unpack_from('<8I',b,h[5]+i*h[9])
        if p[0]==1:segments.append(dict(offset=p[1],vaddr=p[2],filesz=p[4],memsz=p[5],flags=p[6]))
    def raw(start,size):
        s=next(s for s in segments if s['vaddr']<=start and start+size<=s['vaddr']+s['filesz'])
        off=s['offset']+start-s['vaddr'];return b[off:off+size],off,s
    def holes(start,end,addresses):
        spans=[];first=None
        for pc in range(start,end,4):
            if pc not in addresses:
                if first is None:first=pc
            elif first is not None:spans.append([f'{first:08X}',f'{pc:08X}']);first=None
        if first is not None:spans.append([f'{first:08X}',f'{end:08X}'])
        return spans
    rows=[];all_listed=0
    addresses=['00333b30','00333c10','00333c80','00333d20','00126fc0','00126940','0031aad0','0031b080','003182b0','001af0e0']
    instruction_index={}
    for a in addresses:
        if a=='001af0e0':
            source=OLD/('ins_'+a+'.json');v=read(source);meta=v['meta'];listing=v['listing']
            meta_pin={'embedded_in_listing':True,**pin(source)}
        else:
            source=R/('ins_'+a+'.json');listing=read(source);mp=R/('meta_'+a+'.json');meta=read(mp);meta_pin=pin(mp)
        assert not listing['has_more'];items=listing['items']
        start=int(meta['body_start'],16);end=int(meta['body_end'],16)+1
        seen=set();joined=bytearray()
        for item in items:
            pc=int(item['address'],16);word=bytes.fromhex(item['bytes'])
            assert len(word)==4 and pc%4==0 and start<=pc<end and pc not in seen
            expected,_,_=raw(pc,4);assert word==expected,('word mismatch',a,item)
            seen.add(pc);joined+=word;instruction_index[pc]=item
        assert len(joined)==meta['body_size'],('listed body size != metadata',a)
        body,off,segment=raw(start,end-start)
        (R/(a+'.span.private.bin')).write_bytes(body)
        (R/(a+'.listed.private.txt')).write_text('\n'.join(f'{i["address"]} {i["bytes"]} {i["instruction"]}' for i in items)+'\n')
        missing=holes(start,end,seen)
        rows.append(dict(entry=a.upper(),body_start=f'{start:08X}',body_end_exclusive=f'{end:08X}',metadata_body_bytes=meta['body_size'],
            span_bytes=end-start,span_sha256=sha(body),span_file_offset=off,pt_load=segment,
            listed_instructions=len(items),listed_bytes=len(joined),listed_sequence_sha256=sha(joined),
            listed_words_all_joined=True,contiguous_span_fully_listed=not missing,
            omitted_span_ranges_exclusive=missing,omitted_span_bytes=end-start-len(joined),
            omitted_words_semantics='OPEN' if missing else 'none',listing=pin(source),metadata=meta_pin,
            claim='Original word identity/extent only; semantic/caller/ownership/native admission separate.'))
        all_listed+=len(items)
    # Join direct-call refs already saved before freeze. This proves call target
    # identity, not the arguments or complete control-flow path at unlisted sites.
    calls=[]
    for name in ['refs_001af0e0.json','refs_00126fc0.json','refs_00126940.json','refs_0031db60.json','refs_0031d230.json','refs_0031d7b0.json','refs_00333b30.json']:
        v=read(R/name)
        target=int(name[5:13],16)
        for ref in v.get('items',[]):
            if ref['type']!='UNCONDITIONAL_CALL':continue
            pc=int(ref['from'],16);word,off,segment=raw(pc,4);w=struct.unpack('<I',word)[0]
            assert w>>26 in (2,3) and (((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2))==target
            calls.append(dict(pc=f'{pc:08X}',target=f'{target:08X}',caller=ref.get('from_function'),
                transfer_kind='JAL_LINKED_CALL' if w>>26==3 else 'J_UNLINKED_TRANSFER_REPORTED_CALL_BY_GHIDRA',
                word_sha256=sha(word),file_offset=off,source_ref=pin(R/name),
                arguments_and_path='Saved listing available separately' if pc in instruction_index else 'OPEN: direct target joined only; surrounding instruction/dataflow not joined at freeze'))
    data=[]
    for start,size,label in [(0x5A3FC0,144,'blend_table6x6'),(0x5E4BD0,44,'fast_blend_enum_map11'),
                            (0x5FCED0,36,'alpha_compare_dispatch9'),(0x5FCF00,36,'dstblend_dispatch9'),
                            (0x5FCF30,36,'srcblend_dispatch9'),(0x5A4140,4,'raw_setter_function_pointer')]:
        body,off,s=raw(start,size);data.append(dict(label=label,start=f'{start:08X}',bytes=size,file_offset=off,pt_load=s,sha256=sha(body),
            warning='Data identity only; dispatch targets omitted by split Ghidra body are not semantically proved by table pointers alone.'))
    # A negative word-identity control uses a private modified in-memory copy.
    test=bytes.fromhex(instruction_index[0x333C80]['bytes']);bad=bytes([test[0]^1])+test[1:]
    assert bad!=raw(0x333C80,4)[0]
    body_gaps={r['entry']:r['omitted_span_ranges_exclusive'] for r in rows if r['omitted_span_bytes']}
    receipt={'schema':'mkar.retail-raster.saved-source-checkpoint.v1','status':'SAVED_LISTINGS_ORIGINAL_WORD_IDENTITY_JOINED_TRACE_FROZEN',
        'elf':pin(ELF),'program':pin(R/'PROGRAM_INFO.json'),'segments':segments,
        'source_snapshot':{'fork_main':'4ef9f6c9493847e1d6a616d7e2a4247ec8b00e6d','parent_main':'5a95e6dc (root-provided checkpoint identity)'},
        'controller':pin(__file__),'listed_instruction_count':all_listed,'function_metadata_count':len(rows),
        'body_rows':rows,'direct_call_target_join_count':len(calls),'direct_call_target_joins':calls,'data_range_pins':data,
        'gap_summary':body_gaps,'negative_controls':{'in_memory_changed_original_word_detected':True,'split_body_coverage_is_not_contiguous_span':True},
        'tracing_freeze':'Owner requires checkpoint publication before further source/matching/implementation. No queries or tracing continued after root freeze; this controller consumes only already saved listings/refs plus pinned ELF for identity joins.',
        'pending_before_native_producer':['31D7B0 descriptor overrides,31CE60 queue and31DB60 scheduling have saved decompilation/xrefs only; complete surrounding words/dataflow/callee effects not joined.',
            '1AF0E0 split-body computed-switch targets are omitted; alpha compare/ref semantics and every conversion prerequisite are not fully proved.',
            'An admitted source pipeline/material ID does not itself select surrounding raster pass or prove absence of object descriptor overrides.',
            'Actual per-view inherited alpha compare/ref and Armory runtime object-descriptor binding remain required inputs.',
            'GS depth comparison/native projection equality and quantization mapping is a separate native binding gate; do not relabel existing TEST GL_LESS as proved retail behavior.',
            'Decompilation names/signatures are orientation; no complete source raster defaults or whole-function/native equivalence claimed.'],
        'current_limits':{'source_raster_defaults_proved':False,'original_VU_comparisons':0,'oracle_runs':0,'model_calls':0,'native_implementation_edits':0,'ownership_admissions':0,'transformed_credit_added':0,'native_credit_added':0},
        'live_process_handles_owned':[],
        'retained_preflight_failure':{'status':'INITIAL_DIRECT_TRANSFER_CLASS_ASSERTION_FAILED','reason':'First join draft assumed Ghidra UNCONDITIONAL_CALL always meant JAL. Existing refs include unlinked J tail transfer; corrected checker retains actual opcode distinction, no xref or original bytes changed.','compiler_or_oracle_runs':0}}
    save(R/'WORD_JOIN_RECEIPT.json',receipt)
    inventory=[pin(p) for p in sorted(R.glob('*.json')) if p.name!='INPUT_MANIFEST.json']
    save(R/'INPUT_MANIFEST.json',{'schema':'mkar.retail-raster.checkpoint-inputs.v1','files':inventory,'word_join_receipt':pin(R/'WORD_JOIN_RECEIPT.json'),
         'private_original_words_not_for_publication':True,'no_matching_drafts_or_binaries_published':True})
    print(json.dumps(dict(status=receipt['status'],functions=len(rows),listed_instructions=all_listed,call_targets=len(calls),body_gaps=body_gaps,
                         receipt_sha256=sha((R/'WORD_JOIN_RECEIPT.json').read_bytes()),manifest_sha256=sha((R/'INPUT_MANIFEST.json').read_bytes())),indent=2))
if __name__=='__main__':main()
