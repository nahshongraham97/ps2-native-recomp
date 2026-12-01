import pathlib,json,hashlib,ast,difflib
E=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');O=E/'connected-source-plants01';F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
base_driver=F/'tools/research/verify_native_ssf_animation.py';base=base_driver.read_text();(O/'verify_native_ssf_animation.before.py').write_bytes(base_driver.read_bytes());s=base
needle="            'test_native_retail_armory_rocks_gpu': ('tests/test_retail_armory_rocks_gpu.cpp', [['{original_volume}', '{output}']]),"
assert s.count(needle)==1;s=s.replace(needle,needle+"\n            'test_native_retail_armory_rocks_emitter': ('tests/test_retail_armory_rocks_emitter.cpp', [['{original_volume}']]),\n            'test_native_retail_armory_background_topology': ('tests/test_retail_armory_background_topology.cpp', [['{original_volume}']]),")
needle="                'test_native_retail_armory_rocks_gpu'}:";assert s.count(needle)==1;s=s.replace(needle,"                'test_native_retail_armory_rocks_gpu',\n                'test_native_retail_armory_rocks_emitter',\n                'test_native_retail_armory_background_topology'}:")
needle="                'test_native_retail_armory_rocks_gpu': ('NATIVE_ARMORY_ROCK_EFFECTS_GPU_READY', 'PASS_NATIVE_ARMORY_ROCK_EFFECTS_GPU'),";assert s.count(needle)==1;s=s.replace(needle,needle+"\n                'test_native_retail_armory_rocks_emitter': ('NATIVE_ARMORY_ROCKS_EMITTER_READY', 'PASS actual Armory emitter component'),\n                'test_native_retail_armory_background_topology': ('NATIVE_ARMORY_BACKGROUND_TOPOLOGY_READY', 'PASS_NATIVE_ARMORY_BACKGROUND_TOPOLOGY'),")
needle='    original_volume = args.original_volume.resolve()';assert s.count(needle)==1;s=s.replace(needle,'''    connected_targets = {"test_native_retail_armory_rocks_emitter",
                         "test_native_retail_armory_background_topology"}
    if "frozen_source_pins" in plan or any(
            family["target"] in connected_targets for family in families.values()):
        frozen = checked_pin_map(plan.get("frozen_source_pins"), "frozen_source_pins", root)
        expected = {str(repo_file(root, family["fixture"])) for family in families.values()}
        expected |= {str(repo_file(root, plant["source"])) for plant in plants}
        need(set(frozen) == expected, "connected plan pins exactly every fixture and planted runtime source")
        need(all(source_pins.get(path) == digest for path, digest in frozen.items()),
             "connected immutable plan pins join the passing focused build")
''' + needle)
needle='''    for case in cases:
        name, family_name = case["name"], case["family"]''';assert s.count(needle)==1;s=s.replace(needle,'''    for case in cases:
        # No mutation is compiled or executed until ALL byte-identical positive
        # fixture clones have passed their exact runtime/marker assertions.
        if "source" in case and (len(rows) < len(families) or any(
                row["status"] != "PASS_EXPECTED_ASSERTION" for row in rows[:len(families)])):
            changes = [path for path, digest in locked.items()
                       if not Path(path).is_file() or sha(path) != digest]
            save(out / "RESULT.json", {"schema": SCHEMA,
                 "status": "BLOCKED_POSITIVE_FIXTURE_FAILURE_NO_SOURCE_PLANTS",
                 "cases": rows, "positive_count": len(families),
                 "planned_source_plant_count": len(plants), "source_plant_count": 0,
                 "source_changes": changes, "commands": commands,
                 "fixture_mutations": 0, "oracle_runs": 0, "native_credit_added": 0})
            print("BLOCKED_POSITIVE_FIXTURE_FAILURE_NO_SOURCE_PLANTS", flush=True)
            return 1
        name, family_name = case["name"], case["family"]''')
new_driver=O/'verify_native_ssf_animation.py';new_driver.write_text(s,newline='\n');ast.parse(s)
def assigned_dict(text,name):
 for n in ast.walk(ast.parse(text)):
  if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id==name for t in n.targets):return ast.literal_eval(n.value)
 raise AssertionError(name)
new_targets={'test_native_retail_armory_rocks_emitter','test_native_retail_armory_background_topology'}
for key in ['allowed','expected_markers']:
 old=assigned_dict(base,key);new=assigned_dict(s,key);assert set(new)-set(old)==new_targets;assert all(new[k]==v for k,v in old.items())
(O/'DRIVER_EXTENSION.patch').write_text(''.join(difflib.unified_diff(base.splitlines(True),s.splitlines(True),fromfile='a/tools/research/verify_native_ssf_animation.py',tofile='b/tools/research/verify_native_ssf_animation.py')),newline='\n')
families={
 'emitter':{'target':'test_native_retail_armory_rocks_emitter','fixture':'tests/test_retail_armory_rocks_emitter.cpp','argv':['{original_volume}'],'ready_marker':'NATIVE_ARMORY_ROCKS_EMITTER_READY','positive_assertion':'PASS actual Armory emitter component'},
 'background_topology':{'target':'test_native_retail_armory_background_topology','fixture':'tests/test_retail_armory_background_topology.cpp','argv':['{original_volume}'],'ready_marker':'NATIVE_ARMORY_BACKGROUND_TOPOLOGY_READY','positive_assertion':'PASS_NATIVE_ARMORY_BACKGROUND_TOPOLOGY'},
 'effects_gpu':{'target':'test_native_retail_armory_rocks_gpu','fixture':'tests/test_retail_armory_rocks_gpu.cpp','argv':['{original_volume}','{output}'],'ready_marker':'NATIVE_ARMORY_ROCK_EFFECTS_GPU_READY','positive_assertion':'PASS_NATIVE_ARMORY_ROCK_EFFECTS_GPU'}}
plants=[]
def add(name,family,source,before,after,assertion,rationale):
 text=(F/source).read_text();assert text.count(before)==1,(name,'site count',text.count(before));assert before!=after
 fixture=(F/families[family]['fixture']).read_text();assert assertion in fixture,(name,'fixture assertion absent')
 plants.append(dict(name=name,family=family,source=source,before=before,after=after,expected_exit=1,expected_assertion=assertion,proof_rationale=rationale))
emitter='runtime/src/native/retail_armory_rocks_emitter.cpp';topology='runtime/src/native/retail_ssf_geometry.cpp'
add('emitter_wrong_selected_step','emitter',emitter,'value(snapshot->material.value.bits),scene->policy_,f.motion);','value(0x40000000u),scene->policy_,f.motion);','emitter subtracts Session step before suppression','Actual unit Session step must decrement constructed timer2 to1 while suppressed; constant2 decrements to0. Initial zero-timer birth remains reachable.')
add('emitter_dropped_timer_store','emitter',emitter,'data.remaining_interval_=timer->remaining; // Before suppression.','data.remaining_interval_=data.remaining_interval_; // planted lost source timer store','emitter subtracts Session step before suppression','The exact source store precedes suppression; dropping it leaves timer2 rather than expected1.')
add('emitter_callback31_inverted_polarity','emitter',emitter,'data->suppressed_=!argument;return true;','data->suppressed_=argument;return true;','emitter callback31 zero suppresses only new primary emission','Existing actual callback31(false) assertion requires suppressedtrue; no body/guard or fixture change.')
add('emitter_full_batch_advances_index','emitter',emitter,'  } // FULL selected batch skips append/index/reset ENTIRELY.','  } else { data.next_primary_=(data.next_primary_+1)%state->primary.size(); } // planted full-batch advance','emitter full selected batch skips append round-robin and interval reset','Constructed selected batch2 is exactly full7, with timer0/unitstep; source must preserve next2 and store timer-1.')
add('emitter_swap_rechecks_moved_particle','emitter',emitter,'    --batch.active; // Normal for increment SKIPS the swapped-in particle.','    --batch.active; --index; // planted combined-last recheck instead of source skip','emitter swap-last removal skips moved rock until next callback','Existing actual two-rock removal vector expects remaining moved Z bitsC1AC0000 unchanged until following callback; unsigned index wraps/reincrements and erroneously processes it now.')
add('emitter_skips_new_fragment_update','emitter',emitter,' if(!advance(state->secondary,false))return false; // Includes new fragments.',' if(false && !advance(state->secondary,false))return false; // planted dropped same-callback update','emitter genuine smoke exhaustion still spawns seven fragments and updates them same callback','Existing impact creates7fragments even actual smoke pool full, then requires scaled_euler pose_stage from SAME callback update. Skipping leaves placement_reset.')
add('emitter_flushes_background_early','emitter',emitter,'scene->cached_position_.y=*y;scene->position_sync_requested_=true;','scene->cached_position_.y=*y;scene->position_sync_requested_=true; if(!scene->consume_background_position_from_13b180(f))return false;','emitter A010 caches localY without prematurely flushing actual Frame','Existing selected seeded impact has measurable cachedY change but requires actual model unchanged until following5001. This wrong same-A010 consume writes it immediately.')
needle='result.triangles.push_back({{(i&1u)?b:a,(i&1u)?a:b,c},mesh_materials[mi]});'
add('background_swapped_winding','background_topology',topology,needle,'result.triangles.push_back({{(i&1u)?a:b,(i&1u)?b:a,c},mesh_materials[mi]});','independent triangle16 index material SHA256 and FNV64','Counts/attributes unchanged, but each enabled ordered index tuple has its two distinct first indices reversed, contradicting frozen original reference triangle16 stream.')
add('background_material_collapsed','background_topology',topology,needle,'result.triangles.push_back({{(i&1u)?b:a,(i&1u)?a:b,c},mesh_materials[0]});','independent triangle16 index material SHA256 and FNV64','BG103 has4 actual packets/materials; collapsing all tuple materials to first leaves counts/attributes but changes frozen original combined triangle16 stream.')
add('background_origin_bound_excluded','background_topology',topology,'r.need(slot>=origin&&(slot-origin)%3==0&&(slot-origin)/3<count,','r.need(slot>origin&&(slot-origin)%3==0&&(slot-origin)/3<count,','authentic explicitly selected optimized BG geometry decoded','Complete output interval necessarily contains ordinal0 at tokenorigin. Incorrect strict lower bound rejects valid actual first-batch endpoint; test readiness precedes decode.')
add('effects_gpu_dropped_smoke_publication','effects_gpu','runtime/src/native/retail_armory_rocks_smoke.cpp','update.submission={i<live_particles_,52};','update.submission={false,52};','effects actual smoke GPU color contribution','Only real smoke quad publication is hidden. Live particles/source entropy remain, diagnostic masks preserve producedfalse, so isolated smoke RGB equals blank while rockdepth/control remain.')
add('effects_gpu_dropped_rock_publication','effects_gpu','runtime/src/native/retail_armory_rocks_render.cpp','object_updates_[row]={slots[i].object,{i<input.size()&&input[i].draw_enabled,{}}};','object_updates_[row]={slots[i].object,{false,{}}};','effects actual rock mesh GPU depth contribution','Only actual rock instances are hidden, while source activecounts/matrices and smoke remain. Exact masks never force hidden instances visible; isolated rockdepth remains clear.')
add('effects_gpu_skipped_texture_delete','effects_gpu','runtime/src/native/retail_renderer_world.cpp','const GLuint id=entry.gl_texture_id;glDeleteTextures(1,&id);','const GLuint id=entry.gl_texture_id;(void)id; // planted lost native GPU deletion','effects125D60 actual GL texture deletion','Positive fixture first proves nonzero actual GL texture ids alive; wrong-context refusal and reacquire remain. Dropped deletion clears bookkeeping without deleting real names, caught by post-reset glIsTexture.')
paths=sorted({x['fixture']for x in families.values()}|{x['source']for x in plants});frozen={n:pin(F/n)['sha256']for n in paths}
plan={'schema':'mkar.native-ssf-animation.source-plans.v1','families':families,'plants':plants,'frozen_source_pins':frozen,'authentic_retail_binding':'OPEN: actual source-derived retained-policy component control and explicit diagnostic GPU publication only; global FX/full1861B0/physicalEE/VU/raster/whole-game not claimed','status':'FROZEN_PLAN_ONLY_NO_PLANT_OR_POSITIVE_EXECUTION; REQUIRE_ROOT_POSITIVE_FIXTURES_PASS_BEFORE_RUN'}
(O/'CONNECTED_CONTROL_PLANT_PLAN01.json').write_text(json.dumps(plan,indent=2)+'\n')
for n in paths:
 p=O/'frozen-source'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((F/n).read_bytes())
hist=[E/'model01/verifier17/CPU_OWNER_PLANT_PLAN17.json',E/'model01/falsification19/RESULT.json',E/'model01/falsification19/PLAN_INPUT.json',E/'model01/falsification19/plants/DRIVER.py']
oldnames={p['name']for p in json.loads(hist[0].read_text())['plants']};assert len(plants)>=8 and not oldnames&{p['name']for p in plants}
r={'status':'D_ONLY_PLAN_AND_STRICT_DRIVER_EXTENSION_NOT_RUN','new_plant_count':len(plants),'family_count':len(families),'driver':pin(new_driver),'driver_base':pin(base_driver),'driver_patch':pin(O/'DRIVER_EXTENSION.patch'),'plan':pin(O/'CONNECTED_CONTROL_PLANT_PLAN01.json'),'history_untouched':[pin(p)for p in hist],
 'static_validation':['Python AST parses; no driver main/preflight/build/test invoked.','Exactly two allowed target+fixture+argv and marker tuples added; every existing allowlist/marker tuple equal to canonical base.','Every runtime before site occurs exactly once and every exact expected assertion exists in its unchanged pinned fixture.','Every source/fixture snapshotted and SHA pinned; driver requires new connected plan pin map join current immutable focused receipt.','Positive-family clones must all PASS before ANY source plant compile/run; baseline failure produces blocked receipt with0plants. Existing strict recipe/dependency/object/fixture immutability and exact runtime rejection guards retained.','No names reuse historical21 plant ids; historical plan/driver/result hashes recorded without editing them.'],
 'coverage_gap':['Current immutable emitter fixture does not distinctly assert cached restoration timing immediately after the LAST primary removal, so no post-count restoration plant is offered as assured expected rejection.','No copy-ADC specific plant claimed without a frozen reachable-ADC witness; topology bounds and orientation/material assertions are source-concrete.','Expected plant assertions are source/fixture-derived predictions only; no rejection result, compile result or GPU output is claimed.'],
 'source_authority':[pin(E/'EMITTER_CONTROL_CONTRACT01.json'),pin(E/'emitter01/BACKGROUND_5001_SOURCE_CONTRACT.json'),pin(E/'emitter01/task-retirement-proposal01/PROPOSAL02.json'),pin(E/'emitter01/task-retirement-source01/TASK_RETIREMENT_SOURCE_CONTRACT.json')],
 'canonical_edits':0,'builds':0,'positive_runs':0,'plant_runs':0,'gpu_runs':0,'oracle_runs':0,'model_calls':0,'credit_change':0}
(O/'PLANT_DRIVER_REVIEW01.json').write_text(json.dumps(r,indent=2)+'\n')
for p in [new_driver,O/'CONNECTED_CONTROL_PLANT_PLAN01.json',O/'PLANT_DRIVER_REVIEW01.json']:print(json.dumps(pin(p)))
