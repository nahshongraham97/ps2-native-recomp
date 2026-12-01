from pathlib import Path
import ast,gzip,hashlib,json,subprocess,sys,shutil
R=Path(r'D:\Codex\work\mkar-particle-scene-scalar-20261201');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';Q=R/'model-review/publication01';A=R/'publication-final03';A.mkdir();B='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/particle-scene-scalar';dest=F/B

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def read(p):return json.loads(p.read_bytes())
def save(p,d):p.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n',newline='\n')
idx=read(dest/'INDEX.json');priorindex=pin(dest/'INDEX.json');assert all(sha(F/x['path'])==x['sha256']for x in idx['files'])
source=R/'prepare_publication02.py';target=dest/'prepare_publication02.py';before=source.read_bytes();assert before==target.read_bytes()and before.count(b'\n \n')==1
shutil.copyfile(source,A/'prepare_publication02.before-whitespace.py');after=before.replace(b'\n \n',b'\n\n',1);assert ast.dump(ast.parse(before.decode('utf-8-sig')))==ast.dump(ast.parse(after.decode('utf-8-sig')))
source.write_bytes(after)
save(A/'WHITESPACE_CORRECTION01.json',dict(status='PUBLICATION_ONLY_ONE_BLANK_LINE_SPACE_REMOVED',prior_index=priorindex,source_before_sha256=hashlib.sha256(before).hexdigest(),source_after=pin(source),removed_bytes=1,AST_unchanged=True,native_test_or_runtime_edits=0,prior_staged_whitespace_rejection_retained=True))
late=read(R/'publication-final02/REVIEWED_ADDITIONS01.json');found=0
for row in late['rows']:
 if row['destination_suffix']=='prepare_publication02.py':assert row['source_pin']['sha256']==hashlib.sha256(before).hexdigest();row['source_pin']=pin(source);found+=1
assert found==1
for p,suffix in [(A/'WHITESPACE_CORRECTION01.json','publication/WHITESPACE_CORRECTION01.json'),(Path(__file__),'publication/repair_publication_whitespace01.py')]:late['rows'].append(dict(source_pin=pin(p),destination_suffix=suffix,reference_following_authorized=False,content_review='Root-reviewed authored one-character whitespace correction/AST equality and staged evidence repair; no nativecode or privatepayload.'))
manifest=A/'REVIEWED_ADDITIONS03.json';save(manifest,late)
args=[sys.executable,'-B',str(Q/'build_particle_scalar_package01.py'),'--allowlist',str(Q/'PUBLICATION_BASE_ALLOWLIST02.json'),'--allowlist-sha256',sha(Q/'PUBLICATION_BASE_ALLOWLIST02.json'),'--reviewed-additions',str(manifest)+'='+sha(manifest),'--stage-root',str(A/'stage')]
with(A/'stage.log').open('wb')as log:x=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT)
assert x.returncode==0,(A/'stage.log').read_text()[-2000:]
S=A/'stage/package';newindex=read(S/'INDEX.json');oldmap={r['path']:r for r in idx['files']};assert set(oldmap)<={r['path']for r in newindex['files']}
for row in newindex['files']:
 src=S/row['package_relative'];p=F/row['path'];assert sha(src)==row['sha256'];raw=gzip.decompress(src.read_bytes())if row['encoding']=='gzip'else src.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['uncompressed_sha256']
 if p.exists()and sha(p)!=row['sha256']:assert p==target and p.read_bytes()==before
 p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists()or sha(p)!=row['sha256']:shutil.copyfile(src,p)
assert sha(dest/'INDEX.json')==priorindex['sha256'];shutil.copyfile(S/'INDEX.json',dest/'INDEX.json')
q=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=read(q);phase=d['native_particle_scene_scalar_20261201'];phase['portable_evidence'].update(sha256=sha(dest/'INDEX.json'),authored_text_files=len(newindex['files']),stored_bytes=sum(r['bytes']for r in newindex['files']));phase['failed_attempts'].append('Staged whitespace check rejected one space on an empty line in an authored publication controller. Removed exactly1byte withASTidentity proved, retained priorstaged package/history, regenerated explicitinputmanifest/package; nativecode/tests unchanged.');save(q,d)
for role in ['fork','parent']:
 p=R/('APPROVED_'+role.upper()+'_PATHS.json');allowed=set(read(p))
 if role=='fork':allowed.update(r['path']for r in newindex['files'])
 save(p,sorted(allowed))
save(A/'RESULT.json',dict(status='PASS_PUBLICATION_ONLY_WHITESPACE_REPAIR',files=len(newindex['files']),index=pin(dest/'INDEX.json'),native_edits=0));print('REPAIRED_PUBLICATION_ONLY_WHITESPACE',len(newindex['files']))
