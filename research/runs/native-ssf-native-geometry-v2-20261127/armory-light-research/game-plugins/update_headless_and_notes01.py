from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
p=F/'tests/test_native_headless_entry_run.cpp';t=p.read_text(encoding='utf-8');t=t.replace('#include "mka/retail_game_records_values.hpp"','#include "mka/retail_game_records_values.hpp"\n#include "mka/retail_render_definitions.hpp"')
t=t.replace('127260: native game-plugin setup 126420 and later engine effects are unbound','126420: native world-plugin setup 1CDBE0 and later engine effects are unbound')
t=t.replace('continue_first_scene_at_126420','continue_first_scene_at_1cdbe0')
t=t.replace('required126420','required1CDBE0').replace('exact126420','exact1CDBE0').replace('PASS_REQUIRED_126420_STOP','PASS_REQUIRED_1CDBE0_STOP')
old='    const bool actual_required_call = log.size() == 1'
new='''    // Actual126420 has now installed131 and copied all five pending source
    // definitions. No native pipeline factory or stream-rights assignment ran.
    mka::retail::RetailRendererCoreFailure core_failure;
    const auto core = session ? session->renderer_core(sf) : nullptr;
    const auto definitions = core ? core->game_render_definitions(core_failure) : nullptr;
    mka::retail::RetailRenderDefinitionsFailure definition_failure;
    const auto pending = definitions ? definitions->observe(definition_failure) :
        std::optional<mka::retail::RetailRenderDefinitionsObservation>{};
    using Kind=mka::retail::RetailRenderDefinitionKind;
    using Recipe=mka::retail::RetailRenderDefinitionTemplate;
    const std::vector<mka::retail::RetailPendingRenderDefinition> source_rows{
        {2,0,Kind::source_kind_two,Recipe::startup_a},
        {0x10026,0,Kind::source_kind_one,Recipe::startup_b},
        {0x10006,0,Kind::source_kind_one,Recipe::startup_c},
        {0x1001,0,Kind::source_kind_one,Recipe::startup_d},
        {1,0,Kind::source_kind_one,Recipe::startup_d}};
    const auto registrations = core ? core->registered(core_failure) :
        std::optional<std::vector<mka::retail::RetailRendererPluginSpec>>{};
    const bool actual_game_definitions = pending && pending->definitions==source_rows &&
        registrations && registrations->size()==15 && registrations->back()==mka::retail::RetailRendererPluginSpec{0x131,0} &&
        !core->native_plugins_constructed() && !core->diagnostic_services_constructed();
    const bool actual_required_call = log.size() == 1'''
assert t.count(old)==1;t=t.replace(old,new)
t=t.replace('!actual_first_scene_count || !actual_required_call)','!actual_first_scene_count || !actual_required_call || !actual_game_definitions)')
t=t.replace('registration/flag/count prefix; later reset not reached','registration/flag/count plus five pending definitions; later reset not reached')
p.write_text(t,encoding='utf-8',newline='\n')
for name in ('test_retail_renderer_materials.cpp','test_retail_renderer_geometry.cpp'):
 p=F/'tests'/name;t=p.read_text().replace('construct_registered(','construct_diagnostic_services(');p.write_text(t,encoding='utf-8',newline='\n')
# Withdraw inherited test-comment claims for the four disproved/unproved Core
# role mappings; keep original reference strings as explicitly unadmitted history.
for name in ('test_retail_renderer_texture_dictionaries.cpp','test_retail_renderer_materials.cpp','test_retail_renderer_geometry.cpp','test_retail_renderer_world.cpp'):
 p=F/'tests'/name;t=p.read_text()
 t=t.replace('[source-derived]','[component expectation; source admission OPEN]')
 t=t.replace('Directly verified against instructions in Xbox default.xbe or PS2 SLUS_214.10.','Historical reference assertions only; the Core0409/040A/040B/0412 callback correspondence is disproved or unproved and is not admitted.')
 t=t.replace('// Provenance:', '// Historical/unadmitted reference:').replace('// Source Provenance for', '// Historical/unadmitted references for')
 t=t.replace('Core Plugin 040a Construction','Diagnostic material-service construction').replace('Core Plugin 040b Construction','Diagnostic geometry-service construction').replace('Core Registration & Lifecycle of 0409','Diagnostic texture-dictionary service lifecycle').replace('Core Plugin 0412 Construction','Diagnostic World-service construction')
 p.write_text(t,encoding='utf-8',newline='\n')
for root in (P,F):
 p=root/'research/ledger/ported_function_evidence.json';d=json.loads(p.read_bytes());row=d['placeholders'][0];assert row['function']=='00127260'
 row['owning_symbol']='mka::retail::scene_bootstrap_required::continue_first_scene_at_1cdbe0'
 row['what_is_missing']='Remaining126420 after131 pending definitions: actual world-plugin attach1CDBE0 and subsequentgameplugins; remaining127260 EngineOpen/Start, unwinds and gameeffects'
 p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8',newline='\n')
 p=root/'research/runs/test_full_existence_validation.py';t=p.read_text();assert t.count('"mka::retail::scene_bootstrap_required::continue_first_scene_at_126420"')==1
 t=t.replace('"mka::retail::scene_bootstrap_required::continue_first_scene_at_126420"','"mka::retail::scene_bootstrap_required::continue_first_scene_at_1cdbe0"');p.write_text(t,encoding='utf-8',newline='\n')
print('SOURCE_ORDERED_NEW_HEADLESS_ASSERTIONS_AND_AFFECTED_COMMENTS_AUTHORED')
