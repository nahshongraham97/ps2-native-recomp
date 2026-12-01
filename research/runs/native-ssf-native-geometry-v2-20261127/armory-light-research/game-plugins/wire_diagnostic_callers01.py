from pathlib import Path
import json
R=Path(__file__).resolve().parent;F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def replace(rel,old,new,count=1):
 p=F/rel;t=p.read_text(encoding='utf-8');assert t.count(old)==count,(rel,t.count(old));p.write_text(t.replace(old,new),encoding='utf-8',newline='\n')
replace('runtime/src/native/retail_first_scene_continuations.cpp','!core->native_plugins_constructed() && !core->construct_registered(cf)','!core->diagnostic_services_constructed() && !core->construct_diagnostic_services(cf)')
# Full host-service consumers are component fixtures, not retail EngineStart.
# Narrow generic source-protocol fixtures (Core, frames, cameras, etc.) retain
# construct_registered and their explicit required-callback replacements.
files=['test_retail_archive_mode.cpp','test_retail_armory_rocks_gpu.cpp','test_retail_armory_rocks_emitter.cpp','test_retail_armory_rocks_render.cpp','test_retail_armory_rocks_smoke.cpp','test_retail_auxiliary_texture.cpp','test_retail_light_producers_gpu.cpp','test_retail_ssf_native_geometry.cpp','test_retail_ssf_scene.cpp']
changes=[]
for name in files:
 p=F/'tests'/name;t=p.read_text(encoding='utf-8');n=t.count('construct_registered(');assert n,name
 t=t.replace('construct_registered(','construct_diagnostic_services(').replace('native_plugins_constructed()','diagnostic_services_constructed()')
 p.write_text(t,encoding='utf-8',newline='\n');changes.append(dict(path=str(p.relative_to(F)),construction_calls=n))
# Explicit individual host-service calls remain explicitly diagnostic as well.
mapping={'0409':'texture_dictionaries','040a':'materials','040b':'geometry','0412':'world'}
for p in sorted((F/'tests').glob('*.cpp')):
 t=p.read_text(encoding='utf-8');old=t
 for identity,name in mapping.items():
  for verb in ('construct','destroy'):
   t=t.replace('renderer_required::'+verb+'_core_plugin_'+identity+'(', 'renderer_diagnostic::'+verb+'_'+name+'(')
 if t!=old:p.write_text(t,encoding='utf-8',newline='\n');changes.append(dict(path=str(p.relative_to(F)),direct_service_calls=True))
# A full registry prefix in dictionary/geometry/world fixtures is a service
# fixture. Its real registry callback protocol remains covered by Core tests.
for name in ('test_retail_renderer_texture_dictionaries.cpp','test_retail_renderer_world.cpp','test_retail_scene_light_owners.cpp'):
 p=F/'tests'/name;t=p.read_text(encoding='utf-8');n=t.count('construct_registered(')
 if n:t=t.replace('construct_registered(','construct_diagnostic_services(');p.write_text(t,encoding='utf-8',newline='\n');changes.append(dict(path=str(p.relative_to(F)),construction_calls=n))
replace('cmake/native_game.cmake','        runtime/src/native/retail_renderer_core.cpp','''        runtime/src/native/retail_renderer_core.cpp
        runtime/src/native/retail_render_definitions.cpp
        runtime/src/native/retail_renderer_game_definitions.cpp
        runtime/src/native/retail_renderer_diagnostic_services.cpp
        runtime/src/native/retail_renderer_required_0409.cpp
        runtime/src/native/retail_renderer_required_040a.cpp
        runtime/src/native/retail_renderer_required_040b.cpp
        runtime/src/native/retail_renderer_required_0412.cpp''')
replace('cmake/native_game.cmake','runtime/src/native/retail_first_scene_game_plugins_required.cpp runtime/src/native/retail_renderer_notifications.cpp','runtime/src/native/retail_first_scene_game_plugins_required.cpp runtime/src/native/retail_first_scene_world_plugins_required.cpp runtime/src/native/retail_renderer_notifications.cpp')
replace('cmake/native_game.cmake','target_link_libraries(test_native_retail_renderer_notifications PRIVATE mka_native_retail_startup)','''target_link_libraries(test_native_retail_renderer_notifications PRIVATE mka_native_retail_startup)
add_executable(test_native_retail_render_definitions EXCLUDE_FROM_ALL tests/test_retail_render_definitions.cpp)
target_link_libraries(test_native_retail_render_definitions PRIVATE mka_native_retail_startup)''')
(R/'DIAGNOSTIC_CALLER_WIRING01.json').write_text(json.dumps(dict(status='AUTHORED_UNBUILT',changes=changes,narrow_core_protocol_fixtures='retail construct_registered retained'),indent=2)+'\n',newline='\n')
print('DIAGNOSTIC_CALLERS_AND_CMAKE_WIRED',len(changes))
