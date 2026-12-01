from pathlib import Path
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def edit(rel,old,new,count=1):
 p=F/rel;t=p.read_text(encoding='utf-8');assert t.count(old)==count,(rel,t.count(old));p.write_text(t.replace(old,new),encoding='utf-8',newline='\n')
h='runtime/include/mka/retail_renderer_core.hpp'
if '#include <span>' not in (F/h).read_text():edit(h,'#include <optional>','#include <optional>\n#include <span>')
edit(h,'\nclass NativeRetailRendererGeometry;\n','\nclass NativeRetailRendererGeometry;\nclass NativeRetailRenderDefinitions;\n')
decl='''namespace renderer_diagnostic {
bool construct_texture_dictionaries(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_texture_dictionaries(NativeRetailRendererCore&)noexcept;
bool construct_materials(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_materials(NativeRetailRendererCore&)noexcept;
bool construct_geometry(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_geometry(NativeRetailRendererCore&)noexcept;
bool construct_world(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world(NativeRetailRendererCore&)noexcept;
}
'''
edit(h,'class NativeRetailRendererCore final {\npublic:',decl+'''class NativeRetailRendererCore final {
 enum class ConstructionProfile { unselected,retail,diagnostic };
 struct ConstructionOverride {std::uint32_t id;RetailRendererPluginCallbacks callbacks;};
 struct ConstructedPlugin {
  std::shared_ptr<NativeRetailRendererPluginRegistration> definition;
  RetailRendererPluginCallbacks effective_callbacks;
 };
public:''')
edit(h,'return initialized_ && !entries_.empty() && constructed_.size()==entries_.size() && !after_effect_unknown_;','return construction_profile_==ConstructionProfile::retail && initialized_ && !entries_.empty() && constructed_.size()==entries_.size() && !after_effect_unknown_;')
edit(h,' ~NativeRetailRendererCore();',''' // Explicit authored component services; never a retail EngineStart result.
 bool diagnostic_services_constructed()const noexcept {
  return construction_profile_==ConstructionProfile::diagnostic && initialized_ && !entries_.empty() && constructed_.size()==entries_.size() && !after_effect_unknown_;
 }
 ~NativeRetailRendererCore();''')
edit(h,' bool construct_registered(RetailRendererCoreFailure&);',''' bool construct_registered(RetailRendererCoreFailure&);
 // Diagnostic scene/data tests only. This cannot follow a retail construction
 // attempt or a real game-definition registration on the same Core.
 bool construct_diagnostic_services(RetailRendererCoreFailure&);
 // Actual30E5B0 pending definitions belong to this Session's actual Core.
 std::shared_ptr<NativeRetailRenderDefinitions> initialize_game_render_definitions(RetailRendererCoreFailure&)noexcept;
 std::shared_ptr<NativeRetailRenderDefinitions> game_render_definitions(RetailRendererCoreFailure&)const noexcept;''')
edit(h,' bool access(RetailRendererCoreFailure&)const noexcept;',''' bool access(RetailRendererCoreFailure&)const noexcept;
 bool construct_with_profile(ConstructionProfile,std::span<const ConstructionOverride>,RetailRendererCoreFailure&);
 bool activate_game_render_definitions(RetailRendererCoreFailure&);
 void retire_game_render_definitions()noexcept;''')
edit(h,' std::vector<std::shared_ptr<NativeRetailRendererPluginRegistration>> constructed_;',''' std::vector<ConstructedPlugin> constructed_;
 ConstructionProfile construction_profile_{ConstructionProfile::unselected};
 std::shared_ptr<NativeRetailRenderDefinitions> game_render_definitions_;''')
friends='\n friend class NativeRetailRenderDefinitions;\n'
for name in ('texture_dictionaries','materials','geometry','world'):
 friends+=' friend bool renderer_diagnostic::construct_'+name+'(NativeRetailRendererCore&,RetailRendererCoreFailure&);\n'
 friends+=' friend void renderer_diagnostic::destroy_'+name+'(NativeRetailRendererCore&)noexcept;\n'
edit(h,' friend class NativeRetailRendererImages;',friends+' friend class NativeRetailRendererImages;')
cpp='runtime/src/native/retail_renderer_core.cpp'
edit(cpp,'bool NativeRetailRendererCore::construct_registered(RetailRendererCoreFailure& f){','''bool NativeRetailRendererCore::construct_registered(RetailRendererCoreFailure& f){
 return construct_with_profile(ConstructionProfile::retail,{},f);
}
bool NativeRetailRendererCore::construct_with_profile(ConstructionProfile profile,
 std::span<const ConstructionOverride> overrides,RetailRendererCoreFailure& f){''')
edit(cpp,' if(busy_||!constructed_.empty())return fail(f,RetailRendererCoreError::reentrant,"1A3480 native construction active");',''' if(busy_||!constructed_.empty())return fail(f,RetailRendererCoreError::reentrant,"1A3480 native construction active");
 if(construction_profile_!=ConstructionProfile::unselected && construction_profile_!=profile)
  return fail(f,RetailRendererCoreError::registration_closed,"retail and diagnostic Core construction profiles cannot mix");''')
edit(cpp,' sealed_=true;Busy guard(busy_);',' sealed_=true;construction_profile_=profile;Busy guard(busy_);')
edit(cpp,'  bool ok=false;\n  try{ok=entry->callbacks_.construct(*this,f);}','''  auto effective=entry->callbacks_;
  for(const auto& replacement:overrides)if(replacement.id==entry->spec_.id){effective=replacement.callbacks;break;}
  bool ok=false;
  try{ok=effective.construct(*this,f);}''')
edit(cpp,'previous->callbacks_.destroy(*this);','previous.effective_callbacks.destroy(*this);')
edit(cpp,'  constructed_.push_back(entry);','  constructed_.push_back({entry,effective});')
edit(cpp,'entry->callbacks_.destroy(*this);','entry.effective_callbacks.destroy(*this);',2)
edit(cpp,' discard_object_extensions();\n}\nstd::optional<content::NativeContentFile>',' retire_game_render_definitions();\n discard_object_extensions();\n}\nstd::optional<content::NativeContentFile>')
print('CORE_PROFILE_AND_CATALOGUE_DECLARATIONS_WIRED_UNBUILT')
