import pathlib,json,hashlib
E=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');R=E/'root-proposal-review01';review=json.loads((R/'GPU_SCENE_REVIEW01.json').read_text());maps=[]
for record in review['files']:
 p=pathlib.Path(record['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==record['sha256'];relative=p.relative_to(E/'root-proposal');out=R/'frozen-source'/relative;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(p.read_bytes());maps.append({'original_review01_pin':record,'preserved_copy':str(out)})
O=E/'root-proposal-review02';O.mkdir(exist_ok=False);(O/'REVIEW01_PRESERVED_SOURCE_MAP.json').write_text(json.dumps(maps,indent=2)+'\n')
p=E/'root-proposal/tests/test_retail_armory_rocks_gpu.cpp';s=p.read_text();needle=' selection.texture_resource_indices={66,67,68,69,70};selection.render_policy=RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;';assert needle in s;s=s.replace(needle,needle+'\n selection.native_topology=RetailSsfNativeTopologyProfile::armory_background_single_dual_copy;')
old=''' RetailArmoryRocksEmitterFailure ef;
 scene.armory_rocks_registration=NativeRetailArmoryRocksSceneBinding::create(x.startup.game_session,scene.armory_rocks_render,scene.frames,scene.world,scene.stream_resources,
  scene.ssf_data->loaded_atomic_bindings[0],scene.ssf_data->loaded_atomic_bindings[1],scene.armory_rocks_smoke,
  RetailArmoryRocksMotionPolicy::retained_aot_finite,RetailArmoryBackgroundPositionPolicy::source_constructor_position_only,ef);
 if(!scene.armory_rocks_registration)std::fprintf(stderr,"effects Background binding refusal: %s\\n",ef.operation);
 check(bool(scene.armory_rocks_registration),"effects actual Background/e024 source registration");'''
new=''' RetailArmoryRocksEmitterFailure ef;
 check(!scene.armory_rocks_registration,"effects new Scene registration owner initially empty");
 std::shared_ptr<NativeRetailArmoryRocksSceneRegistration> registration_pending;
 const auto registration=NativeRetailArmoryRocksSceneBinding::create(x.startup.game_session,scene.armory_rocks_render,scene.frames,scene.world,scene.stream_resources,
  scene.ssf_data->loaded_atomic_bindings[0],scene.ssf_data->loaded_atomic_bindings[1],scene.armory_rocks_smoke,
  RetailArmoryRocksMotionPolicy::retained_aot_finite,RetailArmoryBackgroundPositionPolicy::source_constructor_position_only,registration_pending,ef);
 // Keep a failed publication's actual journal in the Scene BEFORE reporting
 // failure. Do not assign a null return over the failed_registration outarg.
 scene.armory_rocks_registration=registration?registration:registration_pending;
 if(!registration)std::fprintf(stderr,"effects Background binding refusal: %s\\n",ef.operation);
 check(registration&&!registration_pending,"effects actual Background/e024 source registration without pending failed cleanup");'''
assert old in s;s=s.replace(old,new);p.write_text(s,newline='\n')
script=(R/'compile_gpu_api.py').read_text().replace("O=E/'root-proposal-review01'","O=E/'root-proposal-review02'").replace('static-compile02','static-compile01').replace('STATIC_COMPILE02','STATIC_COMPILE01');(O/'compile_gpu_api.py').write_text(script,newline='\n')
