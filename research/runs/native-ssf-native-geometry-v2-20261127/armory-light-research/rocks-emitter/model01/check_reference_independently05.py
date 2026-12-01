from pathlib import Path
import struct,json,hashlib
O=Path(__file__).resolve().parent;R=O/'reference05'
def pin(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
j=json.loads((R/'REFERENCE_RESULT.json').read_bytes());s=(R/'raw-stream.private.bin').read_bytes();assert len(s)==4096*12
state=0xabababab;examples=[]
for i in range(4096):
 a,m,out=struct.unpack_from('<III',s,12*i)
 state=(state*0x41c64e6d+0x3039)&0xffffffff
 assert a==state and m==(state>>6)&0x7fffff
 if i<8:examples.append(dict(index=i,state=f'{a:08x}',mantissa=f'{m:06x}',original_unit_output=f'{out:08x}'))
raw=R/'all-u23-range-outputs.private.bin';assert raw.stat().st_size==7*8388608*4
# Verify all reset results in chunks without using floating arithmetic.
with raw.open('rb') as f:
 for i in range(128):assert f.read(262144)==b'\0\0\0@'*65536
before=json.loads((R/'BEFORE_NUMERIC_CANDIDATE.json').read_bytes())
for x in before['source_pins']:assert pin(Path(x['path']))['sha256']==x['sha256']
saved=json.loads((O/'SMOKE_SAVED_RESOURCE_GRAPH03.json').read_bytes())['resources'][0]
em=saved['emitters'][0]['operators']
for idx,k in [(5,2),(6,4)]:assert [x.lower() for x in em[k][16:18]]==[j['pairs'][idx]['lower_bits'].lower(),j['pairs'][idx]['upper_bits'].lower()]
assert [j['pairs'][i]['lower_bits'].lower() for i in [1,2,3,4]]==[em[0][16],em[1][16],em[1][17],em[1][18]]
out=dict(status='PASS_INDEPENDENT_UINT32_STREAM_AND_RESET_WORD_CHECK',reference=pin(R/'REFERENCE_RESULT.json'),raw_stream=pin(R/'raw-stream.private.bin'),checked_stream_steps=4096,reset_draw_outputs_checked=8388608,all_output_file_bytes=raw.stat().st_size,all_protected_reference_inputs_unchanged=True,source_constructed_bounds_agree_with_saved_resource_observation=True,first_stream_steps=examples,correction='The protected retained-AOT original constructor graph reproduces observed low-bit constants. This supersedes an unexplained original-vs-saved discrepancy, while physical EE equivalence remains OPEN.',native_raw_owner_review='Literal uint32 recurrence/extraction in root-authored retail_fx_random.cpp agrees with independent4096-word original-generated stream; not compiled/tested here.',no_claim='No equality test of a future native floating mapping candidate was performed; the frozen vector predates that candidate, but follows the raw integer owner.')
(R/'INDEPENDENT_CHECK.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
