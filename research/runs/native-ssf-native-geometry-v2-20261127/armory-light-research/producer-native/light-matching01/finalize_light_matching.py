"""Summarize complete-body mismatches and source/native limits, not a score."""
from pathlib import Path
import hashlib,json
R=Path(__file__).parent;B=R.parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
result=json.loads((R/'matrix-01/RESULT.json').read_bytes())
assert result['status']=='BOUNDED_ATTEMPT_COMPLETE'
assert result['summary']==dict(compiler_cells=6,compile_successes=6,complete_function_comparisons=12,BYTE_EXACT=0,MISMATCH=12,REFUSED=0)
assert all(c['exit_code']==0 and len(c['functions'])==2 for c in result['cells'])
for c in result['cells']:
    assert all(x['status']=='MISMATCH' and x['word_diff'] for x in c['functions'])
    assert [x['emitted_bytes'] for x in c['functions']]==[60,100]
prior_path=Path(r'D:\Codex\work\mkar-material-light-20261130\matching\matrix-01\RESULT.json');prior=json.loads(prior_path.read_bytes())
color_prior=[]
for c in prior['cells']:
    for x in c.get('functions',[]):
        if x['address']=='001CB4D0':
            assert x['original_sha256']=='439c5912a9ec8071b79968c89f05b77c9f78454d25c46d18ebf8cf75c6b2593e'
            color_prior.append(dict(build=c['build'],flags=c['flags'],compile_exit=c['exit_code'],status=x['status'],emitted_bytes=x['bytes'],emitted_sha256=x['sha256']))
assert len(color_prior)==6
L=B/'light-source';frozen=json.loads((L/'MANIFEST.json').read_bytes())['files'];assert all(sha(L/n)==x['sha256'] for n,x in frozen.items())
native=[F/'runtime/include/mka/retail_renderer_world.hpp',F/'runtime/src/native/retail_renderer_world.cpp',F/'runtime/src/native/retail_scene_light_owners.cpp']
decision=P/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json'
summary=dict(status='BOUNDED_LIGHT_HELPER_MATCHING_COMPLETE_NO_EXACT_MATCH',result_sha256=sha(R/'matrix-01/RESULT.json'),
    selected_helpers=[
      dict(address='001CB490',range='001CB490..001CB4C7',bytes=56,words=14,body_sha256='53ce70f30650e47003d6eebb1082ede34d9ebb6b7ce270e21e0150294454ecd6',
        ABI='a0=light pointer;f12=radius;v0=same light pointer.Original4B LW frame+4 precedesradiusSWC1 in branchdelay;nonnullframe calls1A7510.',
        consumers='128140call128310withf12=record+1C anda0light in128314delay;1283E8same. Fullcaller words are frozen.',
        observed_mismatch='60B emitted against56B. Candidate moves/stores beforeframe load, usesBEQLreturn-in-delay, addsJALNOP andmovesreturn; fulluntrimmedR26relocatedbody differs.'),
      dict(address='001CB4D0',range='001CB4D0..001CB52B',bytes=92,words=23,body_sha256='439c5912a9ec8071b79968c89f05b77c9f78454d25c46d18ebf8cf75c6b2593e',
        ABI='a0=light;a1=RGBAfloatpointer;v0=same light.Loadall4floats thenstorelight+18..24. Byte+3=1iffstoredr==g andr==b,else0. BC1FLdelayclear andJRreturndelayarepartofbody.',
        consumers='128140 ambientcall1281B4 anddirectional1284FC useRGBA record+C inJALdelay. Otherfrozenpoint/spotcallers retained.',
        observed_mismatch='100B emitted against92B. Floatload/registerassignment andreturn/branchscheduling differ; flagvaluewrites/return placementpreventexactbytes.')],
    compiler_matrix=dict(versions=['MW3.0.1b198-051011','MW3.0.1b205-051227','MW3.0.1b210-060308'],optimizations=['O3','O4'],jobs=1,
        compile_successes=6,comparisons=12,exact=0,mismatches=12,refusals=0,compiler_failure_counted_as_match=False),
    prior_color_comparison=dict(path=str(prior_path),sha256=sha(prior_path),rows=color_prior,
        interpretation='Samecomplete92Boriginalidentity,older84Bcandidatealsomismatchedallsixcells. Reusedasevidence,notnewcredit.'),
    native_divergences=[
        dict(subject='layout and ABI',source='Private32bit Light offsets/framepointer/rawreturn',native='Native64bit world light id/type/RGB/direction/weakidentity; scene owner retainsRGBA anddefinitionkey. No privateCstructure/guestpointerorregisterABI isinstalled.'),
        dict(subject='color storage and errors',source='Copies4rawfloatwordsandwritesgrayscale-cachebyte3; no pointer/domain/lifetimevalidation inthisbody.',native='Sceneowners validateknown definition, finite nonnegativeRGBA, ownerthread/lifetime/reentry; publishRGBto existingworldownerinplace andretainRGBA inmetadata. Rejectunsupportedinputsbyname.'),
        dict(subject='grayscale cache',source='Byte+3 cache depends onordered COP1 equality; all4RGBA inputwordsareloadedbeforewrites, includingalias-sensitiveorder.',native='No sourcebyte3cacheor rawpointeraliasoperation is represented. ComponentrendersfromtypedRGB. Cacheomission/NaN/alias behaviorisnotclaimedwhole-functionequivalent; additionalconsumersoutsideadmittedcomponentremainunverified.'),
        dict(subject='radius and dirty frame',source='Unconditionallystoresradius+14;nonnullframe invokes1A7510 queue/dirtyeffects; preserveslightpointerreturn.',native='CurrentArmorysceneadmissioncontainsambient/directionalonly, no point/spotradiusowner. Suchkindsfailbyname. Typedrootframeproviderhasseparateexplicitboundednumericcontract;radiussetterisresearchonly,notinstalledorcredited.'),
        dict(subject='admission',source='Compileridentityexperimentretainsalloriginalbytes/delays/calleerelocation.',native='Zeroexactmatchesandnooriginalexecutionprovide no new nativeABI/ownership/equivalenceadmission. Existingcomponenttestsareseparatefromthismatchingattempt.')],
    A1_A8=dict(decision_path=str(decision),decision_sha256=sha(decision),
        A1='Dependencyamendment: unsupportedradius/generalmatching doesnotblockindependentprovedcomponentwork;perfunctionownership/ABI/behaviorgatesremainrequired.',
        A8='Existingtwo-additive-launcherinventory/protectionrequirementisnotreevaluatedbythiscompilerexperiment. Nooraclefiles/cards/saves/settings/launchersaremodified. GlobalA8completionisnotclaimedhere.'),
    source_native_review_pins={str(p):sha(p) for p in native},
    checker_control=result['controls'],private_artifacts_not_for_git=['light_helpers.private.c','matrix-01/ORIGINALS.private.json','matrix-01/*.o'],
    private_controller='match_light_helpers.py',controller_sha256=sha(R/'match_light_helpers.py'),finalizer_sha256=sha(Path(__file__)),
    frozen_source296files_unchanged=True,oracle_runs=0,model_calls=0,canonical_edits_this_attempt=0,native_credit_added=0,ownership_admissions=0,full_scope='OPEN',live_process_handles=[])
(R/'MATCHING_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
files={str(p.relative_to(R)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='MANIFEST.json'}
(R/'MANIFEST.json').write_text(json.dumps(dict(status='SEALED_PRIVATE_LIGHT_MATCHING',files=files),indent=2)+'\n')
print(json.dumps(dict(status=summary['status'],summary_sha256=sha(R/'MATCHING_SUMMARY.json'),manifest_sha256=sha(R/'MANIFEST.json'),private_files=len(files))))
