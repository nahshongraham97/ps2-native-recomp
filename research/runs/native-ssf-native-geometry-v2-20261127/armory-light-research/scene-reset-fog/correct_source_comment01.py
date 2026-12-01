from pathlib import Path
import hashlib,json,os,subprocess,time
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';B=R/'build';O=R/'source-comment-correction01';O.mkdir()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
path=F/'runtime/src/native/retail_initial_movie_path.cpp';old_bytes=path.read_bytes();old=old_bytes.decode()
before='// [unrecovered-placeholder] Recovered from PS2 0x00210570 and Xbox 0x0026a9c0:\n// Services frame input participants. Unrecovered remainder: hardware gamepad analog calibration and port polling.'
after='// [unrecovered-placeholder] Source210570 copies scene scalar6600B4 to PFX scalar500.\n// Historical name only: no input polling/calibration or Xbox role is established; the actual scalar effect is still required.'
assert old.count(before)==1 and before.count('\n')==after.count('\n')
obj=B/'CMakeFiles/mka_native_retail_startup.dir/runtime/src/native/retail_initial_movie_path.cpp.obj';archive=B/'libmka_native_retail_startup.a'
old_artifacts={str(p):sha(p)for p in [obj,archive]}
(O/'native_source_before.private.cpp').write_bytes(old_bytes)
path.write_text(old.replace(before,after),newline='\n')
assert path.read_text().replace(after,before)==old
ledger_name='research/ledger/ported_function_evidence.json'
assert(P/ledger_name).read_bytes()==(F/ledger_name).read_bytes()
for base in(P,F):
 q=base/ledger_name;raw=q.read_bytes();d=json.loads(raw)
 row=next(x for x in d['placeholders']if x['function']=='00210570')
 assert row['what_is_missing']=='Hardware gamepad analog calibration and port polling'
 row['what_is_missing']='Raw current-scene scalar6600B4 publication to native particle scalar500/787BF0; actual source scene-value producers and particle consumers remain required'
 (O/('evidence_before_'+('parent'if base==P else'fork')+'.json')).write_bytes(raw)
 q.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
env=dict(os.environ,TEMP=str(R/'temp'),TMP=str(R/'temp'),PYTHONDONTWRITEBYTECODE='1')
cmake=P.parent/'dependencies/cmake/cmake-4.4.5-windows-x86_64/bin/cmake.exe'
argv=[str(cmake),'--build',str(B),'--target','mka_native_retail_startup','-j3']
t=time.monotonic()
with(O/'build.log').open('wb')as log:x=subprocess.run(argv,cwd=F,env=env,stdout=log,stderr=subprocess.STDOUT)
new_artifacts={str(p):sha(p)for p in [obj,archive]}
result=dict(status='PASS_COMMENT_ONLY_CORRECTION_IDENTICAL_TESTED_NATIVE_OBJECT_AND_ARCHIVE'if x.returncode==0 and old_artifacts==new_artifacts else'FAIL_PRESERVED',
 source_before=dict(sha256=hashlib.sha256(old_bytes).hexdigest(),bytes=len(old_bytes)),source_after=pin(path),
 old_comment=before,new_comment=after,exactly_reversible_same_line_count=True,
 artifacts_before=old_artifacts,artifacts_after=new_artifacts,build=dict(argv=argv,exit_code=x.returncode,seconds=time.monotonic()-t,log=pin(O/'build.log')),
 source_proof=pin(R/'input-review/INPUT_PLACEHOLDER_SOURCE_CONTRACT01.json'),
 scope='Only two comment lines and one existing placeholder description corrected. All executable statements/assertions/expected values unchanged; exact compiled object/archive equality joins earlier12fog plants to current native code. The210570 body is still a placeholder; no new input/FX implementation or credit.',
 ledger_delta=0)
save(O/'RESULT.json',result);assert result['status'].startswith('PASS'),result
print(result['status'],flush=True)

