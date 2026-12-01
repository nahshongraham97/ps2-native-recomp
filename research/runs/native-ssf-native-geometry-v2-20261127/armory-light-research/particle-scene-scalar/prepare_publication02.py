from pathlib import Path
import json,hashlib,subprocess,sys,shutil,gzip,os
R=Path(r'D:\Codex\work\mkar-particle-scene-scalar-20261201');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';A=R/'publication-final02';A.mkdir()
Q=R/'model-review/publication01';DEST='research/runs/native-ssf-native-geometry-v2-20261127/armory-light-research/particle-scene-scalar'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
assert read(R/'final-gates01/RESULT.json')['status']=='PASS_NATIVE_PARTICLE_SCENE_SCALAR_COMPONENT_CLOSEOUT_GATES'
base=Q/'PUBLICATION_BASE_ALLOWLIST02.json';assert sha(base)=='2c4486dc4562a3f5ddfa9cd598796f5fc763e734677b32b28ba9dad5737854c6'
existing={r['destination_suffix']for r in read(base)['rows']}
# Explicit root-reviewed authored receipts, maps, drivers and text logs only.
names=['baseline-01/RESULT.json', 'baseline-01/BUILD.json', 'baseline-01/SOURCES_BEFORE.json', 'baseline-01/SOURCES_AFTER.json', 'baseline-01/run_baseline.py', 'baseline-driver01.log', 'all-01/RESULT.json', 'all-01/SOURCE_FILES.json', 'all-driver.log', 'headless-02/RESULT.json', 'headless-driver.log', 'negative-01/RESULT.json', 'negative-driver.log', 'POST_BASELINE_PROGRESS01.json', 'focused01/RESULT.json', 'focused01/scalar.stdout.log', 'focused01/headless-prior-pin.stdout.log', 'headless-prior-pin01/RESULT.json', 'HEADLESS_PIN_UPDATE01.json', 'focused02/RESULT.json', 'focused02/scalar.stdout.log', 'particle-falsification02/RESULT.json', 'particle-falsification02/FOCUSED_BUILD_RECEIPT.json', 'particle-falsification02/INDEPENDENT_RECHECK.json', 'particle-falsification02/plants/RESULT.json', 'particle-falsification02/SOURCES_BEFORE.json', 'particle-falsification02/SOURCES_AFTER_ALL.json', 'particle-falsification02/driver_falsification.stdout.log', 'falsification-prep01/PARTICLE_SOURCE_PLANT_PLAN02.json', 'run_particle_scalar13_falsification02.py', 'falsification-prep01/independent_recheck_particle_scalar13_02.py', 'DRIVER_ADOPTION01.json', 'ADOPTION01.json', 'reference-input-negatives01/RESULT.json', 'run_reference_input_negatives01.py', 'affected-armory-clients01/RESULT.json', 'test_native_retail_armory_rocks_emitter-driver.log', 'test_native_retail_armory_background_topology-driver.log', 'test_native_retail_armory_rocks_gpu-driver.log', 'validation-01/RESULT.json', 'validation-01/ADAPTER.json', 'validation-driver.log', 'prototype-refresh-01/VERIFICATION.json', 'prototype-refresh-01/native-audit.stdout.log', 'prototype-refresh-01/native-audit.stderr.log', 'prototype-refresh-01/renamed-accessor.stderr.log', 'prototype-refresh-01/native-object.stdout.log', 'final-source-audit02/AUDIT01.json', 'final-gates01/RESULT.json', 'final-gates01/PROTECTION.json', 'final-gates01/cpu-raster.log', 'final-gates01/acceptance-open.log', 'final-gates01/sync.log', 'ledger-generation-driver.log', 'evidence-lines01/RELOCATION_APPLIED01.json', 'refresh_prototypes01.py', 'update_prototype_measurement01.py', 'run_validation01.py', 'final_gates01.py', 'seal_source_audit02.py', 'closeout_records01.py', 'publish_checkpoint01.py', 'seal_source01.py', 'CURRENT_DOCUMENT_CLOSEOUT01.json', 'model-review/verify_git_index_batch01.py', 'prepare_publication01.py', 'prepare_publication02.py', 'PUBLICATION_PREP_FAILURE01.json']
rows=[]
for n in names:
 p=R/n;assert p.is_file(),n
 if n in existing:continue
 rows.append(dict(source_pin=pin(p),destination_suffix=n,reference_following_authorized=False,content_review='Root-reviewed authored component verification/status, explicit source hash maps and controllers; no original bytes/listings/vectors/binaries. No referenced input traversal.'))
late=A/'REVIEWED_ADDITIONS01.json';save(late,dict(schema='mkar.particle-scene-scalar.reviewed-publication-additions.v1',status='EXPLICIT_CONTENT_REVIEWED_ADDITIONS',destination_root_relative_to_fork=DEST,reference_following_authorized=False,rows=rows))
args=[sys.executable,'-B',str(Q/'build_particle_scalar_package01.py'),'--allowlist',str(base),'--allowlist-sha256',sha(base),'--reviewed-additions',str(late)+'='+sha(late)]
with(A/'build.log').open('wb')as log:x=subprocess.run([*args,'--stage-root',str(A/'stage')],stdout=log,stderr=subprocess.STDOUT)
assert x.returncode==0,(A/'build.log').read_text()[-3000:]
S=A/'stage/package';index=read(S/'INDEX.json');dest=F/DEST;assert sha(dest/'INDEX.json')=='2911338404008cf392c131ba72e7c8ce4b9bde0261164fe97dd0ed8a2e4e77b9';prior=read(dest/'INDEX.json');assert all(sha(F/r['path'])==r['sha256']for r in prior['files']);assert {r['path']for r in prior['files']} <= {r['path']for r in index['files']}
for row in index['files']:
 src=S/row['package_relative'];target=F/row['path'];assert target.resolve().is_relative_to(dest.resolve())and sha(src)==row['sha256']
 raw=gzip.decompress(src.read_bytes())if row['encoding']=='gzip'else src.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['uncompressed_sha256']

 if target.exists():assert sha(target)==row['sha256'],row['path']
 else:target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,target)
shutil.copyfile(S/'INDEX.json',dest/'INDEX.json')
q=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=read(q);d['native_particle_scene_scalar_20261201']['portable_evidence']=dict(index=DEST+'/INDEX.json',sha256=sha(dest/'INDEX.json'),authored_text_files=len(index['files']),stored_bytes=sum(r['bytes']for r in index['files']),scope='Authored text/receipts only; originalwords/listings/referencevectors/AOTreference/binaries/assets remain private. No admission.')
save(q,d)
docs={'AGENTS.md','HANDOFF.md','NATIVE_PORT_EXECUTION_CONTRACT.md','PORT_STATUS.md','README.md','REPO_LAYOUT.md','ROADMAP.md','TASK_BOARD.md'}
common=docs|{'progress.svg','research/ledger/ported_function_evidence.json','research/ledger/aot_coverage_inventory.json','tools/research/generate_ledgers.py'}
fork=common|{'cmake/native_game.cmake','runtime/include/mka/retail_game_session.hpp','runtime/src/native/retail_game_session.cpp','runtime/src/native/retail_initial_movie_path.cpp','tests/test_native_headless_entry_run.cpp','tests/test_retail_particle_scene_scalar.cpp','tools/research/verify_native_ssf_animation.py','research/runs/native-ssf-native-geometry-v2-20261127.json'}|{r['path']for r in index['files']}|{DEST+'/INDEX.json',DEST+'/SOURCE_PUBLICATION.json'}
for role,root,allowed in [('fork',F,fork),('parent',P,common)]:
 changes=set(subprocess.check_output(['git','diff','--name-only'],cwd=root,text=True).splitlines());assert changes<=allowed,changes-allowed
 save(R/('APPROVED_'+role.upper()+'_PATHS.json'),sorted(allowed))
save(A/'RESULT.json',dict(status='PASS_EXPLICIT_PUBLICATION_PACKAGE',index=pin(dest/'INDEX.json'),files=len(index['files']),stored_bytes=sum(r['bytes']for r in index['files']),no_private_payloads=True))
print('READY_EXACT_MAIN_PUBLICATION',len(index['files']),sum(r['bytes']for r in index['files']))
