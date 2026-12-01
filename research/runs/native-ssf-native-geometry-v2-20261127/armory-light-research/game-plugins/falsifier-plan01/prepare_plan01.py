from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
D='runtime/src/native/retail_render_definitions.cpp'
C='runtime/src/native/retail_renderer_core.cpp'
G='runtime/src/native/retail_renderer_game_definitions.cpp'
P='runtime/src/native/retail_renderer_diagnostic_services.cpp'
Q='runtime/src/native/retail_renderer_required_0409.cpp'
families={
 'definitions':dict(target='test_native_retail_render_definitions.exe',fixture='tests/test_retail_render_definitions.cpp',ready='NATIVE_RENDER_DEFINITIONS_READY',passed='PASS_NATIVE_RENDER_DEFINITIONS',fail_prefix='FAIL native render definitions: ',argv=['{volume}'],positive_source=D),
 'profiles':dict(target='test_native_retail_renderer_profiles.exe',fixture='tests/test_retail_renderer_profiles.cpp',ready='NATIVE_RENDERER_PROFILES_READY',passed='PASS_NATIVE_RENDERER_PROFILES',fail_prefix='FAIL native renderer profiles: ',argv=['{volume}'],positive_source=C)}
rows=[]
def add(name,family,source,old,new,label,why):
 rows.append(dict(name=name,family=family,source=source,edits=[dict(old=old,new=new)],expected_assertion=label,reason=why))
add('published_key_wrong','definitions',D,'staged.push_back(input);','auto published=input; if(published.key==0x10026u)published.key=0x10027u; staged.push_back(published);','source registration order and full pending fields preserved','Source pending key copied incorrectly at publication.')
add('shared_recipe_merged','definitions',D,'for(const auto& row:definitions_)if(row.key==input.key)','for(const auto& row:definitions_)if(row.recipe_template==input.recipe_template)','source-ordered independent startup definition append','Source distinguishes keys1001 and1 sharing one recipe.')
add('duplicate_reports_success','definitions',D,'return reject(failure,RetailRenderDefinitionsError::duplicate_key,"pending render definition key is already registered");','return true;','duplicate key refuses without definition reset','Typed inner insertion must reject duplicate key.')
add('append_commit_omitted','definitions',D,'definitions_.swap(staged);','(void)staged;','every append publishes one pending definition','Successful inactive insertion must publish the copied data.')
add('postallocation_phase_check_omitted','definitions',D,'staged.push_back(input);\n        if(!validate(*keep,failure))return false;\n        if(!phase_open())return false;','staged.push_back(input);\n        if(!validate(*keep,failure))return false;','allocation callout closing Core phase cannot publish stale pending insertion','Core phase must be rechecked after allocator callout.')
add('unbound_rights_accepted','definitions',D,'return reject(failure,RetailRenderDefinitionsError::unbound_rights,"required native Material render-rights assignment is unbound");','return true;','each actual registered rights profile remains named unbound','Pending registration does not implement rights assignments.')
add('core131_metadata_omitted','definitions',G,'entries_.push_back(std::move(entry));','(void)entry;','actual131 Core metadata follows fourteen base registrations','Core-owned owner publication requires its actual source131 lifecycle entry.')
add('required0409_success','profiles',Q,'failure={RetailRendererCoreError::unbound_factory,"0409: native pipeline allocation/context 1C4A80 is unbound"};\n    return false;','failure={};\n    return true;','direct source-required factory refuses its actual missing effect','The first direct required row must fail before an unbound dtor could be scheduled.')
add('diagnostic409_wrong_binding','profiles',P,'{0x409,{renderer_diagnostic::construct_texture_dictionaries,renderer_diagnostic::destroy_texture_dictionaries}}','{0x409,{renderer_required::construct_core_plugin_0409,renderer_required::destroy_core_plugin_0409}}','fresh Core may explicitly choose diagnostic profile after side-effect-free required refusals','Diagnostic service profile must select the actual host factory, not the required refusal.')
add('profile_mix_allowed','profiles',C,'if(construction_profile_!=ConstructionProfile::unselected && construction_profile_!=profile)','if(false)','failed retail profile cannot switch to diagnostic construction','Construction profile remains sticky after a real failed retail prefix.')
add('preparation_guard_late','profiles',C,'sealed_=true;construction_profile_=profile;Busy guard(busy_);','sealed_=true;construction_profile_=profile;','construction preparation rejects nested retail registration and direct service before any callback','Preparation must close reentrant entry before reserve, not after it.')
rows[-1]['edits'].append(dict(old='try{constructed_.reserve(entry_count);}catch(const std::bad_alloc&){return fail(f,RetailRendererCoreError::allocation,"1A3480 native construction retention");}',new='try{constructed_.reserve(entry_count);}catch(const std::bad_alloc&){return fail(f,RetailRendererCoreError::allocation,"1A3480 native construction retention");}\n Busy guard(busy_);'))
add('effective_material_dtor_omitted','profiles',C,'Busy guard(busy_);while(!constructed_.empty()){auto entry=constructed_.back();constructed_.pop_back();entry.effective_callbacks.destroy(*this);}','Busy guard(busy_);while(!constructed_.empty()){auto entry=constructed_.back();constructed_.pop_back();if(entry.definition->spec_.id!=0x40a)entry.effective_callbacks.destroy(*this);}','all actual module counters return to zero','Dropping a completed effective destructor leaves a live diagnostic module; never invoke a panic source destructor as a plant.')
add('diagnostic_slot_guard_omitted','profiles',P,'if(diagnostic_factory_active_ || (busy_ && active_constructor_id_!=identity)) {','if(diagnostic_factory_active_) {','construction preparation rejects nested retail registration and direct service before any callback','A retained direct-service lease still must enforce its actual constructor slot.')
add('game_definition_precheck_late','profiles',P,'if (!initialized_ || game_render_definitions_) {','if (!initialized_) {','actual game definitions block diagnostic override before construction effects','Refusal must precede any diagnostic construction when real game definitions exist.')
for row in rows:
 text=(F/row['source']).read_text()
 for edit in row['edits']:
  assert text.count(edit['old'])==1,(row['name'],edit['old'])
  text=text.replace(edit['old'],edit['new'],1)
 fixture=(F/families[row['family']]['fixture']).read_text()
 assert fixture.count('"'+row['expected_assertion']+'"')==1,row['name']
pins=set(r['source'] for r in rows)|{f['fixture'] for f in families.values()}|{'runtime/include/mka/retail_renderer_core.hpp','runtime/include/mka/retail_render_definitions.hpp'}
plan=dict(schema='mkar.render-definitions.source-plans.v1',source_root=str(F),families=families,plants=rows,
 frozen_source_pins={name:sha(F/name) for name in sorted(pins)},
 limits=['Prepared only: no compile/link/run.','Exact assertion+READY+exit1 required; crash/timeout is failure.','Two private positives must pass before any mutation.','No header or fixture mutation; no original/oracle/game/GPU or admission claim.'])
R.mkdir(parents=True,exist_ok=True)
with (R/'PLAN01.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(plan,f,indent=2);f.write('\n')
print('PLAN_PREPARED',len(rows),'plants',len(pins),'source pins',sha(R/'PLAN01.json'))
