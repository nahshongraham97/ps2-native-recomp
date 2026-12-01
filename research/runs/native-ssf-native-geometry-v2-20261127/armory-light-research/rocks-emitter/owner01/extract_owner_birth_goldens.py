import json,struct,pathlib,hashlib
b=pathlib.Path(__file__).resolve().parent
r=b.parent/'model01/reference05'; raw=(r/'raw-stream.private.bin').read_bytes()
rows=[]
with (r/'all-u23-range-outputs.private.bin').open('rb') as f:
 for start in (13,61):
  out=[]
  for draw,pair in zip(range(start,start+8),(1,1,1,2,3,4,5,6)):
   state,mantissa,unit=struct.unpack_from('<III',raw,(draw-1)*12)
   f.seek((pair*8388608+mantissa)*4); bits=struct.unpack('<I',f.read(4))[0]
   out.append({'draw_onebased':draw,'pair':pair,'mantissa':mantissa,'output_bits':f'{bits:08x}'})
  rows.append({'first_draw':start,'birth_fields':out})
receipt={'scope':'Original retained-AOT reference05 ranges selected before owner numerical checks. Origin zero; separate local-position+origin ADD is established by program reference. No owner execution/reference claim.','raw_stream_sha256':hashlib.sha256(raw).hexdigest(),'range_file_sha256':json.loads((r/'REFERENCE_RESULT.json').read_text())['all_outputs']['sha256'],'rows':rows}
(b/'OWNER_BIRTH_GOLDENS01.json').write_text(json.dumps(receipt,indent=2)+'\n')
for row in rows:print(row['first_draw'],','.join('0x'+x['output_bits']+'u' for x in row['birth_fields']))
