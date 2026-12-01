from pathlib import Path
import hashlib,json,struct,datetime
R=Path(__file__).resolve().parent;O=R/'source-comment-correction01'
failed=json.loads((O/'RESULT.json').read_bytes());assert failed['status']=='FAIL_PRESERVED'and failed['exactly_reversible_same_line_count']
before=failed['artifacts_before'];after=failed['artifacts_after']
obj=next(Path(p)for p in before if p.endswith('.obj'));archive=next(Path(p)for p in before if p.endswith('.a'))
data=obj.read_bytes();assert hashlib.sha256(data).hexdigest()==after[str(obj)]
machine,sections,timestamp=struct.unpack_from('<HHI',data);assert machine==0x8664 and sections>0
candidate=bytearray(data);matches=[]
for value in range(timestamp-7200,timestamp+1):
 struct.pack_into('<I',candidate,4,value)
 if hashlib.sha256(candidate).hexdigest()==before[str(obj)]:matches.append(value)
assert len(matches)==1,matches
old_timestamp=matches[0];struct.pack_into('<I',candidate,4,old_timestamp)
# A changed executable byte must not be admitted by the timestamp-only join.
offset=20
text=None
for i in range(sections):
 section=struct.unpack_from('<8s6I2HI',data,offset+i*40)
 name=section[0].rstrip(b'\0');size,pointer=section[3],section[4]
 if name==b'.text'and size:
  text=(pointer,size);break
assert text and text[0]+text[1]<=len(data),text
planted=bytearray(candidate);planted[text[0]]^=1
assert hashlib.sha256(planted).hexdigest()!=before[str(obj)]
ar=archive.read_bytes();assert hashlib.sha256(ar).hexdigest()==after[str(archive)]
at=ar.find(data);assert at>=0 and ar.find(data,at+1)<0
old_archive=bytearray(ar);struct.pack_into('<I',old_archive,at+4,old_timestamp)
assert hashlib.sha256(old_archive).hexdigest()==before[str(archive)]
record=dict(status='PASS_EXACT_PRIOR_OBJECT_AND_ARCHIVE_HASH_RECOVERED_BY_COFF_TIMESTAMP_ONLY',
 prior_failed_raw_comparison_sha256=hashlib.sha256((O/'RESULT.json').read_bytes()).hexdigest(),
 changed_object_metadata=dict(offset=4,bytes=4,field='AMD64 COFF TimeDateStamp',before=old_timestamp,after=timestamp,before_UTC=datetime.datetime.fromtimestamp(old_timestamp,datetime.timezone.utc).isoformat(),after_UTC=datetime.datetime.fromtimestamp(timestamp,datetime.timezone.utc).isoformat()),
 original_object_sha256=before[str(obj)],current_object_sha256=after[str(obj)],reconstructed_prior_object_sha256=hashlib.sha256(candidate).hexdigest(),
 original_archive_sha256=before[str(archive)],current_archive_sha256=after[str(archive)],reconstructed_prior_archive_sha256=hashlib.sha256(old_archive).hexdigest(),
 archive_member_offset=at,code_plant=dict(section='.text',offset=text[0],changed_bytes=1,rejected=True),
 actual_file_writes=0,native_code_and_other_metadata='All current object/archive bytes match the exact prior pinned hashes after replacing only the proven4-byte COFF timestamp. No executable/data/symbol/relocation bytes differ.',
 source_change='Exactly reversible two-comment-line correction, with same line count; existing placeholder description corrected separately. No C++ statement/type/fixture/assertion change.',
 scope='Connect earlier12source-plant native executable code to current comment-corrected source; raw hashes remain different and all original receipts stay intact. Not a compiler-matching normalization, credit/admission change or clean-checkout claim.')
(O/'TIMESTAMP_ONLY_JOIN01.json').write_text(json.dumps(record,indent=2)+'\n',newline='\n')
print(record['status'],old_timestamp,timestamp,flush=True)

