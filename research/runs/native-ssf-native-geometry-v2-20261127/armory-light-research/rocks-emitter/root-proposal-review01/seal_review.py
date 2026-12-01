import pathlib,json,hashlib
E=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');O=E/'root-proposal-review01';F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return {'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size}
base=json.loads((O/'SCENE_INTEGRATION_BASE.json').read_text())
assert all(sha(pathlib.Path(r['path']))==r['sha256'] for r in base['canonical_base'])
receipt=json.loads((O/'STATIC_COMPILE02.json').read_text());assert receipt['exit_code']==0 and receipt['before']==receipt['after']
files=[E/'root-proposal/tests/test_retail_armory_rocks_gpu.cpp',E/'root-proposal/runtime/include/mka/retail_scene_owners.hpp',E/'root-proposal/runtime/src/native/retail_first_scene_continuations.cpp']
for p in files:assert any(r['sha256']==sha(p) for r in receipt['after'])
# Preserve exact, hash-verifiable historical draft bytes. These reconstructions
# are labelled; they are not claimed to have been snapshotted before the failure.
failed=json.loads((O/'STATIC_COMPILE01.json').read_text()); reconstructed=[]
for r in failed['before']:
 p=pathlib.Path(r['path'])
 if not p.exists() or sha(p)==r['sha256']:continue
 s=p.read_text()
 if p.name=='test_retail_armory_rocks_gpu.cpp':
  s=s.replace('NativeRetailArchive::open(std::move(*file),ar):nullptr','NativeRetailArchive::open(std::move(*file),ar):std::nullopt').replace('effects selected caller GL state restoration','effects full caller GL state restoration').replace('effects125D60 restores Scene resource counts and empties cached GL ownership','effects125D60 zero remaining owner or GL leaks')
 elif p.name=='retail_armory_rocks_emitter.hpp':s=s.replace('bool update_from_292090(NativeRetailArmoryRocksEmitterData&','bool update_from_292090(RetailArmoryRocksEmitterData&')
 else:continue
 data=s.encode();assert hashlib.sha256(data).hexdigest()==r['sha256'],p
 out=O/(p.stem+'.static-compile01.reconstructed'+p.suffix);out.write_bytes(data);reconstructed.append({'original_compiled_pin':r,'reconstructed_matching_bytes':pin(out),'provenance':'Reconstructed from current authored draft by reversing the exact logged correction; SHA matches recorded precompile pin. Not an originally snapshotted file.'})
result={'status':'FROZEN_D_ONLY_STATIC_API_PROPOSAL_NOT_EXECUTED','files':[pin(p)for p in files],'scene_patch':pin(O/'SCENE_INTEGRATION.patch'),'scene_base':pin(O/'SCENE_INTEGRATION_BASE.json'),'static_failure':pin(O/'STATIC_COMPILE01.json'),'static_pass':pin(O/'STATIC_COMPILE02.json'),'historical_reconstructions':reconstructed,
 'changes':['Add explicit actual Smoke/Registration/Emitter Scene strong owners alongside existing render/shared Background journal fields.','125D60 retires registration FIRST, then any orphan emitter task and orphan smoke/render resources; preserves existing subsequent lights/GPU/sharedjournal/camera/World teardown. Refusal retains Main.scene.','Noexcept destructor follows same new-owner order, catches/logs registration/task cleanup exceptions and diagnoses smoke refusal; last-reference cleanup remains best effort only.','GPU fixture verifies actual current native context and device strings, camera readback pass end, selected GL state restoration including depth comparison, real uploaded texture witnesses before deletion, actual GPU display identity, borrow refusal and separate missing-context teardown/refusal/reacquire/retry.','GPU actual PASS marker occurs after final context release. Source-produced visible flags, matrices, vertices, textures and game data are not manufactured by isolation masks; masks restore exact snapshotted produced submission flags using opaque live handles.','Correct draft unique_ptr/nullopt API error and exact named content-boundary failure for first-allocation smoke refusal; assert unchanged actual service counts. Emitter-header typo was corrected in its owned D proposal by material agent.'],
 'limits':['GPU/Scene integration was only statically compiled, not linked or run. No GPU pixel result is claimed here.','Authenticated Background103/104 currently has an actual multiple-destination VIF source refusal being investigated by another owner; neither fixture nor Scene proposal bypasses that admission.','Full global FX2FF060/default groups and accepted-route scheduling remain OPEN; this draft installs no cadence, synthetic task groups or fallback.','Diagnostic camera placement and camera-facing/unlit rendering remain explicit component policy, not actual retail camera/VU/raster equivalence.','The emitter proposal is still owned by the material agent and pending its lifecycle corrections; static API pass does not establish final emitter behavior.','Explicit Scene retention/retry is required on cleanup refusal; dropping last Scene during borrow/wrong-context refusal is not claimed recoverable or zero-leak.'],
 'canonical_edits':0,'canonical_builds':0,'link_runs':0,'gpu_runs':0,'oracle_runs':0,'model_calls':0,'credit_change':0}
(O/'GPU_SCENE_REVIEW01.json').write_text(json.dumps(result,indent=2)+'\n')
for p in [*files,O/'GPU_SCENE_REVIEW01.json',O/'SCENE_INTEGRATION.patch']:
 print(json.dumps(pin(p)))
