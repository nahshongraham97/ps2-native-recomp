from pathlib import Path
import hashlib,json
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
p=F/'tests/test_retail_armory_rocks_gpu.cpp';before=p.read_bytes();assert hashlib.sha256(before).hexdigest()=='1e841921bffb8afcdd3662e773601e5503f5aa66187a96ad3c73a7ccfcf7110f'
O=R/'gpu-task-boundary-fix01';O.mkdir();(O/'before.cpp').write_bytes(before);text=before.decode()
old=' const auto held_world=scene.world;auto held_frames=scene.frames;const auto old_frames=scene.stream_resources->frames;'
assert text.count(old)==1
new=''' // Explicit component task preclose at the source186328->12F030 service.
 // Original125D60 only clears five words; this fixture does not claim full
 //1861B0 ordering or install a universal cancel-all in that scalar helper.
 RetailTaskRegistryFailure preclosef;auto* registry=domain->registry(domainf);
 const auto before_tasks=registry?registry->observe(preclosef):std::nullopt;
 check(before_tasks&&before_tasks->ordered.size()==2&&before_tasks->ordered[0].kind==0x5001&&
  before_tasks->ordered[1].kind==0xa010&&!before_tasks->retained_links&&!before_tasks->pending_links&&!before_tasks->after_effect_unknown,
  "effects task preclose root contains only this fixture's actual5001 andA010");
 check(domain->cancel_first_root_from_12f030(domainf),"effects explicit source12F030 component task preclose");
 const auto after_tasks=registry->observe(preclosef);
 check(after_tasks&&after_tasks->ordered.empty()&&!after_tasks->retained_links&&!after_tasks->pending_links&&!after_tasks->after_effect_unknown,
  "effects actual12F030 releases both task payloads and links before resource reset");
 camera_task.reset(); // Actual source service completed, never retire a stale link again.
 check(scene.armory_rocks_emitter->retire_task(ef),"effects task preclose makes actualA010 retirement idempotent");
'''+old
text=text.replace(old,new)
old=' auto* registry=domain->registry(domainf);RetailTaskRegistryFailure registryf;\n check(registry&&registry->retire_link(camera_task,registryf),"effects independently owned5001 task retires after Scene");'
assert text.count(old)==1;text=text.replace(old,''' RetailGamePoolFailure poolf;const auto final_pool=x.startup.game_pool->observe(poolf);
 check(final_pool&&final_pool->active_records==0,"effects source task and observer link leases return to the actual shared pool");''')
text=text.replace('policy=diagnostic_unlit_raw_rgba8 global_fx_task=OPEN\\n','policy=diagnostic_unlit_raw_rgba8 task_preclose=explicit_12F030_component global_fx_task=OPEN\\n')
p.write_text(text,newline='\n')
(O/'FIX_RECEIPT.json').write_text(json.dumps({'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_contract':'emitter01/task-retirement-source01/TASK_RETIREMENT_SOURCE_CONTRACT.json','scope':'Explicit known-only-root component12F030 task preclose; not full1861B0/source125D60/globalFX integration. Production125D60 never gains universal cancellation. New source guard preflight pending adoption.'},indent=2)+'\n',newline='\n')
print('GPU fixture now uses source-proved explicit component task preclose; no universal125D60 cancel')

