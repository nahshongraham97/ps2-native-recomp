"""Prepare, never execute, the bounded scene-fog falsifier proposal on D:."""
from pathlib import Path
import ast, difflib, hashlib, json

R=Path(r'D:\Codex\work\mkar-retail-scene-reset-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
O=R/'fog-source-plants01'
BASE=F/'tools/research/verify_native_ssf_animation.py'
BASE_SHA='b89900f5c81d37d55dcb1e459e4c0ec29564d57407389f8f978a272e6903355b'
REFERENCE=R/'fog-reference01/cases.private.tsv'
REFERENCE_SHA='0e22cf5056153d03d06167fcede982ae829cd1191d5fcf968c80b8261c5f36bc'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):p=Path(p).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)}
def fresh(p,b):
 with p.open('xb') as stream:stream.write(b)
def save(p,j):fresh(p,(json.dumps(j,indent=2)+'\n').encode())

assert sha(BASE)==BASE_SHA
assert sha(REFERENCE)==REFERENCE_SHA
source=BASE.read_text(encoding='utf-8')
original=source
def replace(before,after):
 global source
 assert source.count(before)==1,repr(before)
 source=source.replace(before,after,1)

replace('    parser.add_argument("--original-volume", type=Path, required=True)',
'''    parser.add_argument("--original-volume", type=Path, required=True)
    parser.add_argument("--reference-vectors", type=Path,
                        help="Explicit already-pinned D: TSV for the scene-fog target only")''')
replace('    locked = source_pins | artifact_pins',
'''    locked = source_pins | artifact_pins
    reference_vectors = None
    if args.reference_vectors is not None:
        reference_vectors = d_path(args.reference_vectors)
        need(reference_vectors.is_file() and str(reference_vectors) in artifact_pins,
             "explicit reference TSV must exist on D: and join the locked artifact map")''')
replace('            "test_native_retail_ssf_animation": (',
'''            "test_native_retail_scene_fog_reset": ("tests/test_retail_scene_fog_reset.cpp", [["{original_volume}", "{reference_vectors}"]]),
            "test_native_retail_first_scene_pipeline": ("tests/test_retail_first_scene_pipeline.cpp", [["{output}"]]),
            "test_native_retail_ssf_animation": (''')
replace('                "test_native_retail_scene_lighting",',
'''                "test_native_retail_scene_fog_reset",
                "test_native_retail_first_scene_pipeline",
                "test_native_retail_scene_lighting",''')
replace('                "test_native_retail_scene_lighting": (',
'''                "test_native_retail_scene_fog_reset": ("READY_SCENE_FOG_RESET", "PASS scene fog reset"),
                "test_native_retail_first_scene_pipeline": ("NATIVE_SCENE_FOG_GUARD_GPU_READY", "PASS: test_retail_first_scene_pipeline (headless, fail-closed, PS2 unswizzle, live GPU + teardown)"),
                "test_native_retail_scene_lighting": (''')
replace('    for plant in plants:\n        need(isinstance(plant, dict),',
'''    need((reference_vectors is not None) == any(
             family["target"] == "test_native_retail_scene_fog_reset" for family in families.values()),
         "reference_vectors is required only by the exact inspected scene-fog target/argv tuple")
    for plant in plants:
        need(isinstance(plant, dict),''')
replace('         "fixture_mutations": 0, "build_dir": str(binary), "source_root": str(root), "sequential_compilers": True})',
'''         "fixture_mutations": 0, "build_dir": str(binary), "source_root": str(root), "sequential_compilers": True,
         "reference_vectors": pin(reference_vectors) if reference_vectors is not None else None})''')
replace('            substitutions = {"original_volume": str(original_volume), "output": str(directory / "fixtures")}\n            run = command(',
'''            substitutions = {"original_volume": str(original_volume), "output": str(directory / "fixtures")}
            if reference_vectors is not None:
                need(sha(reference_vectors) == artifact_pins[str(reference_vectors)],
                     "locked original reference TSV unchanged before fixture execution")
                substitutions["reference_vectors"] = str(reference_vectors)
            run = command(''')
ast.parse(source)
fresh(O/'verify_native_ssf_animation.before.py',BASE.read_bytes())
fresh(O/'verify_native_ssf_animation.py',source.encode())
fresh(O/'STRICT_DRIVER.diff',''.join(difflib.unified_diff(original.splitlines(True),source.splitlines(True),fromfile='canonical/verify_native_ssf_animation.py',tofile='proposal/verify_native_ssf_animation.py')).encode())

families={
 'fog_reset':{'target':'test_native_retail_scene_fog_reset','fixture':'tests/test_retail_scene_fog_reset.cpp','argv':['{original_volume}','{reference_vectors}'],'ready_marker':'READY_SCENE_FOG_RESET','positive_assertion':'PASS scene fog reset'},
 'fog_guard_gpu':{'target':'test_native_retail_first_scene_pipeline','fixture':'tests/test_retail_first_scene_pipeline.cpp','argv':['{output}'],'ready_marker':'NATIVE_SCENE_FOG_GUARD_GPU_READY','positive_assertion':'PASS: test_retail_first_scene_pipeline (headless, fail-closed, PS2 unswizzle, live GPU + teardown)'}
}
plants=[]
def plant(name,family,src,before,after,assertion,rationale):
 assert (F/src).read_text().count(before)==1,(name,'unique site')
 assert assertion in (F/families[family]['fixture']).read_text(),(name,'immutable assertion')
 plants.append({'name':name,'family':family,'source':src,'before':before,'after':after,'expected_exit':1,'expected_assertion':assertion,'proof_rationale':rationale})

records='runtime/src/native/retail_game_records.cpp'
for field in ['red','green','enabled_word','blue','auxiliary_word']:
 before='    state->scene_fog.'+field+('=0.0f;' if field in ['red','green','blue'] else '=0;')
 plant('fog_drop_'+field,'fog_reset',records,before,'    // planted omitted source '+field+' store',
       '125D60 clears RGB auxiliary and enabled to exact positivezero words',
       'The immutable all-ones constructed input requires all five exact positive-zero words; auxiliary is the original return-delay store. No fixture or reference expectation is mutated.')

continuation='runtime/src/native/retail_scene_bootstrap_continuation.cpp'
block=''' RetailGameRecordsFailure rf;
 if(!reset_retail_scene_fog_125d60(*main.startup.game_session,rf)){
  f={StartupError::game_session,rf.operation};f.game=rf.session;return false;
 }
'''
plant('fog_missing_source_call','fog_reset',continuation,block,' // planted missing complete125D60 call\n',
      'actual125D60 five scalar clears precede required suffix provider',
      'The actual camera detach succeeds, but the immutable suffix observer sees uncleared seeded scalar state.')
detach=' if(!result(cameras->detach_cameras_from_181a30(cf),cf,f))return false;\n'
plant('fog_clear_before_detach','fog_reset',continuation,detach+block,block+detach,
      'unadmitted actual camera count blocks125D60 before clear or suffix',
      'With the real camera count still unadmitted, failed181A30 must leave fog untouched; clearing early violates that source ordering.')
plant('fog_clear_after_suffix','fog_reset',continuation,block+' return continue_scene_reset_at_125d60(main,f);',
      ' const bool suffix_okay=continue_scene_reset_at_125d60(main,f);\n'+block+' return suffix_okay;',
      'actual125D60 five scalar clears precede required suffix provider',
      'Moving scalar effects after the test-only required suffix is caught at entry to that immutable observer, including suffix error/transfer scope.')

session='runtime/src/native/retail_game_session.cpp'
getter='''RetailGameRecordsValues* NativeRetailGameSession::game_records_values(
    RetailGameSessionFailure& failure) noexcept {
    if (!validate_current_thread(failure)) return nullptr;
    return &game_records_values_;
}'''
plant('fog_bypass_foreign_thread_guard','fog_reset',session,getter,getter.replace('    if (!validate_current_thread(failure)) return nullptr;','    failure={}; // planted bypass of actual Session thread admission'),
      'foreign-thread125D60 refuses through actual Session admission',
      'A joined foreign worker calls the actual scalar helper; bypassing the live Session guard allows writes and lacks the required named wrong_thread refusal.')
birth='''        session->saved_profile_records_.reset(new NativeRetailSavedProfileRecords(*session));
        return session;'''
plant('fog_corrupt_file_backed_birth','fog_reset',session,birth,birth.replace('        return session;','        session->game_records_values_.scene_fog.red=0.0f; // planted wrong file-backed birth\n        return session;'),
      'actual Session fog birth is RGBones auxiliary3F800000 and BSSenabledzero',
      'The real Session native CPP factory publishes corrupted red instead of original file-backed1.0; readiness is after real Session creation and before the unchanged birth assertion.')

render='runtime/src/native/retail_initial_movie_path.cpp'
gpu_assert='active fog refuses before GPU frame publication for every nonzero flag'
plant('fog_gpu_drops_active_guard','fog_guard_gpu',render,'        if(values->scene_fog.enabled_word!=0){','        if(false && values->scene_fog.enabled_word!=0){',gpu_assert,
      'The actual hidden GL fixture has already completed one valid frame; bypassing the explicit unbound-fog barrier renders/publishes rather than refusing enabled1.')
plant('fog_gpu_checks_only_low_bit','fog_guard_gpu',render,'        if(values->scene_fog.enabled_word!=0){','        if((values->scene_fog.enabled_word&1u)!=0){',gpu_assert,
      'The immutable actual GL fixture tests1,80000000,FFFFFFFF; low-bit-only refusal improperly admits the second nonzero source flag.')

assert len(plants)==12
files={f['fixture'] for f in families.values()}|{p['source'] for p in plants}
plan={'schema':'mkar.native-ssf-animation.source-plans.v1','families':families,'plants':plants,
 'frozen_source_pins':{p:sha(F/p) for p in sorted(files)},
 'authentic_retail_binding':'Complete125D60 scalar source body and bounded181A30 ordering; test-only220900/legacy125D60 suffix delimiters. Active fog rendering explicitly unbound; GPU fixture diagnostic. Full1861B0/gameplay/admission OPEN.',
 'reference_vectors':pin(REFERENCE),
 'scope_limits':['No original state/capture or hardware-equivalence claim','No reference-vector discovery, generation, editing, fallback or copy into content assets','First-scene fixture consumes the explicit output token and independently bounds its new child below D:/Codex; runner cwd/temp/cache also remain private D paths','No canonical edits by preparation; no build/test/plant execution','Zero ownership/native credit']}
save(O/'FOG_SOURCE_PLANT_PLAN01.json',plan)
save(O/'PREPARATION01.json',{'schema':'MKA_SCENE_FOG_FALSIFIER_PREPARATION_V1','status':'PREPARED_NOT_EXECUTED','base_driver':pin(BASE),'proposed_driver':pin(O/'verify_native_ssf_animation.py'),'diff':pin(O/'STRICT_DRIVER.diff'),'plan':pin(O/'FOG_SOURCE_PLANT_PLAN01.json'),'controller':pin(Path(__file__)),'reference_vectors':pin(REFERENCE),'families':2,'plants':12,'all_before_sites_unique':True,'all_expected_assertions_in_immutable_fixtures':True,'python_AST_parse':'PASS_NO_IMPORT_OR_EXECUTION','max_jobs_later':3,'canonical_changes':0,'builds':0,'test_runs':0,'oracle_runs':0})
print(json.dumps({'driver':pin(O/'verify_native_ssf_animation.py'),'plan':pin(O/'FOG_SOURCE_PLANT_PLAN01.json'),'receipt':pin(O/'PREPARATION01.json')},indent=2))
