// D-only implementation draft. Adopt only after registry fix publication.
#include "mka/retail_world_plugins.hpp"
#include "mka/retail_game_session.hpp"
#include <array>
#include <cstdio>
#include <exception>
#include <new>
#include <utility>

namespace mka::retail {
namespace {
bool fail(RetailRendererCoreFailure& f,RetailRendererCoreError k,const char* op)noexcept{f.kind=k;f.operation=op;return false;}
bool reject(RetailWorldPluginFailure& f,RetailWorldPluginError k,const char* op)noexcept{f.kind=k;f.operation=op;return false;}
struct Busy {bool& flag;explicit Busy(bool& b)noexcept:flag(b){flag=true;}~Busy(){flag=false;}};
struct CoreRow {RetailRendererPluginSpec spec;RetailRendererPluginCallbacks callbacks;};
using Kind=RetailWorldObjectKind;using Life=RetailWorldObjectLifecycle;using Stream=RetailWorldObjectStream;
constexpr std::array<RetailWorldObjectPluginSpec,17> objects{{
 {Kind::camera,0x509,28,Life::camera_world,Stream::none,false},
 {Kind::atomic,0x509,8,Life::atomic_world,Stream::none,false},
 {Kind::clump,0x509,8,Life::clump_world,Stream::none,false},
 {Kind::light,0x509,8,Life::light_world,Stream::none,false},
 {Kind::geometry,0x50e,0,Life::none,Stream::geometry_mesh,false},
 {Kind::world_leaf_sector,0x50e,0,Life::none,Stream::none,false},
 {Kind::geometry,0x510,0,Life::none,Stream::geometry_native,false},
 {Kind::world_leaf_sector,0x510,0,Life::none,Stream::none,false},
 {Kind::atomic,0x1f,0,Life::none,Stream::atomic_pipeline,false},
 {Kind::world,0x1f,0,Life::none,Stream::none,false},
 {Kind::world_leaf_sector,0x1f,0,Life::none,Stream::none,false},
 {Kind::material,0x1f,0,Life::none,Stream::material_pipeline,false},
 {Kind::camera,0x10,12,Life::clump_membership,Stream::none,false},
 {Kind::light,0x10,12,Life::clump_membership,Stream::none,false},
 {Kind::geometry,0x50f,4,Life::geometry_cache,Stream::none,false},
 {Kind::atomic,0x50f,4,Life::atomic_cache,Stream::none,true},
 {Kind::world_leaf_sector,0x50f,4,Life::sector_cache,Stream::none,false}}};
const std::array<CoreRow,9> core_rows{{
 {{0x501,4},{renderer_required::construct_world_plugin_0501,renderer_required::destroy_world_plugin_0501}},
 {{0x502,48},{renderer_required::construct_world_plugin_0502,renderer_required::destroy_world_plugin_0502}},
 {{0x503,4},{renderer_required::construct_world_plugin_0503,renderer_required::destroy_world_plugin_0503}},
 {{0x504,8},{renderer_required::construct_world_plugin_0504,renderer_required::destroy_world_plugin_0504}},
 {{0x505,4},{renderer_required::construct_world_plugin_0505,renderer_required::destroy_world_plugin_0505}},
 {{0x50a,0},{renderer_required::construct_world_plugin_050a,renderer_required::destroy_world_plugin_050a}},
 {{0x507,12},{renderer_required::construct_world_plugin_0507,renderer_required::destroy_world_plugin_0507}},
 {{0x50b,0},{renderer_required::construct_world_plugin_050b,renderer_required::destroy_world_plugin_050b}},
 {{0x509,12},{renderer_required::construct_world_plugin_0509,renderer_required::destroy_world_plugin_0509}}}};
bool known(Kind kind)noexcept{
 switch(kind){case Kind::camera:case Kind::atomic:case Kind::clump:case Kind::light:case Kind::geometry:case Kind::world_leaf_sector:case Kind::world:case Kind::material:return true;}
 return false;
}
const char* birth_effect(Kind kind)noexcept{
 switch(kind){
 case Kind::camera:return "509 Camera world hooks and10 Clump membership birth are unbound";
 case Kind::atomic:return "509 Atomic world links and50F resource-cache birth are unbound";
 case Kind::clump:return "509 Clump world links are unbound";
 case Kind::light:return "509 Light world links and10 Clump membership birth are unbound";
 case Kind::geometry:return "50F Geometry resource-cache birth is unbound";
 case Kind::world_leaf_sector:return "50F World leaf-sector resource-cache birth is unbound";
 default:return "native World object birth is unbound";
 }
}
} // namespace

bool NativeRetailRendererCore::initialize_world_plugins(RetailRendererCoreFailure& f)noexcept{
 if(!access(f))return false;
 const auto session=session_.lock();RetailGameSessionFailure sf;
 if(!session||session->renderer_core(sf).get()!=this)return fail(f,RetailRendererCoreError::owner,"1CDBE0 actual Session Core required");
 if(busy_||initializing_||diagnostic_factory_active_||world_factory_active_)return fail(f,RetailRendererCoreError::reentrant,"1CDBE0 registration already active");
 if(sealed_)return fail(f,RetailRendererCoreError::registration_closed,"1CDBE0 registration after Core construction");
 if(construction_profile_==ConstructionProfile::diagnostic)return fail(f,RetailRendererCoreError::registration_closed,"1CDBE0 cannot mix retail World definitions with diagnostic services");
 if(!initialized_)return fail(f,RetailRendererCoreError::owner,"1CDBE0 requires actual initialized Core registry");
 if(world_plugins_)return true;
 Busy guard(busy_);
 try{
  // Native safety divergence: stage immutable definitions as a single native
  // owner journal. A failed allocation publishes neither a partial table nor
  // guessed callbacks. Original1CDBE0 attempts all eight Core registrations
  // before testing their signed combined result; successful order is retained.
  auto next=entries_;next.reserve(next.size()+core_rows.size());
  auto world=std::shared_ptr<NativeRetailWorldPlugins>(new NativeRetailWorldPlugins(session,session->renderer_core(sf)));
  world->objects_.assign(objects.begin(),objects.end());
  for(const auto& row:core_rows){
   const NativeRetailRendererPluginRegistration* previous=nullptr;
   for(const auto& entry:next)if(entry->spec_.id==row.spec.id){previous=entry.get();break;}
   if(previous){
    if(previous->spec_!=row.spec||previous->callbacks_.construct!=row.callbacks.construct||previous->callbacks_.destroy!=row.callbacks.destroy)
     return fail(f,RetailRendererCoreError::registration_closed,"1CDBE0 conflicting native callback definition");
    continue;
   }
   auto allocation=allocator_->allocate(sizeof(NativeRetailRendererPluginRegistration),f.allocator);
   if(!allocation)return fail(f,RetailRendererCoreError::allocator,"1CDBE0 native registration allocation");
   auto* raw=new(allocation->data())NativeRetailRendererPluginRegistration(row.spec,row.callbacks);
   auto entry=std::shared_ptr<NativeRetailRendererPluginRegistration>(raw,[heap=allocator_,allocation=std::move(*allocation)](auto* p)mutable{p->~NativeRetailRendererPluginRegistration();});
   if(!access(f))return false;
   next.push_back(std::move(entry));
  }
  if(!access(f))return false;
  entries_.swap(next);world_plugins_=std::move(world);return true;
 }catch(const std::bad_alloc&){return fail(f,RetailRendererCoreError::allocation,"1CDBE0 native registration journal");}
 catch(...){return fail(f,RetailRendererCoreError::native_exception,"1CDBE0 native registration preparation");}
}

std::shared_ptr<NativeRetailWorldPlugins> NativeRetailRendererCore::world_plugins(RetailRendererCoreFailure& f)const noexcept{
 if(!access(f))return {};
 if(!world_plugins_)fail(f,RetailRendererCoreError::owner,"1CDBE0 world definitions not registered");
 return world_plugins_;
}
std::optional<std::size_t> NativeRetailRendererCore::module_0501_count(RetailRendererCoreFailure& f)const noexcept{if(!access(f))return {};return module_0501_count_.load(std::memory_order_relaxed);}
std::optional<std::size_t> NativeRetailRendererCore::module_0503_count(RetailRendererCoreFailure& f)const noexcept{if(!access(f))return {};return module_0503_count_.load(std::memory_order_relaxed);}
std::optional<std::size_t> NativeRetailRendererCore::module_050a_count(RetailRendererCoreFailure& f)const noexcept{if(!access(f))return {};return module_050a_count_.load(std::memory_order_relaxed);}
std::optional<std::size_t> NativeRetailRendererCore::module_050b_count(RetailRendererCoreFailure& f)const noexcept{if(!access(f))return {};return module_050b_count_.load(std::memory_order_relaxed);}
std::shared_ptr<NativeRetailGameSession> NativeRetailWorldPlugins::admit(RetailWorldPluginFailure& f)const noexcept{
 f={};if(std::this_thread::get_id()!=thread_){reject(f,RetailWorldPluginError::wrong_thread,"World definitions owner thread");return {};}
 if(!active_.load(std::memory_order_acquire)){reject(f,RetailWorldPluginError::retired,"World definitions retired");return {};}
 const auto session=session_.lock();const auto core=core_.lock();RetailGameSessionFailure sf;
 if(!session||!core||!session->validate_current_thread(sf)||session->renderer_core(sf)!=core||core->world_plugins_.get()!=this){reject(f,RetailWorldPluginError::owner,"World definitions actual Session/Core lifetime");return {};}
 return session;
}
std::optional<RetailWorldPluginObservation> NativeRetailWorldPlugins::observe(RetailWorldPluginFailure& f)const noexcept{
 const auto keep=admit(f);if(!keep)return {};
 try{
  RetailWorldPluginObservation result;result.core_profiles.reserve(core_rows.size());
  for(const auto& row:core_rows)result.core_profiles.push_back(row.spec);
  result.object_profiles=objects_;result.source_registration_operations=35;result.source_no_effect_stream_setters=4;
  if(!admit(f))return {};return result;
 }catch(const std::bad_alloc&){reject(f,RetailWorldPluginError::allocation,"World definition observation allocation");}
 catch(...){reject(f,RetailWorldPluginError::native_exception,"World definition observation");}
 return {};
}
bool NativeRetailWorldPlugins::require_birth(Kind kind,RetailWorldPluginFailure& f)const noexcept{
 const auto keep=admit(f);if(!keep)return false;
 if(!known(kind))return reject(f,RetailWorldPluginError::unknown_object,"Unknown World object kind");
 for(const auto& row:objects_)if(row.object==kind&&row.lifecycle!=Life::none)return reject(f,RetailWorldPluginError::unbound_effect,birth_effect(kind));
 return true; // Material/World registered1F has no lifecycle callbacks.
}
bool NativeRetailWorldPlugins::require_copy(Kind kind,RetailWorldPluginFailure& f)const noexcept{
 const auto keep=admit(f);if(!keep)return false;
 if(!known(kind))return reject(f,RetailWorldPluginError::unknown_object,"Unknown World copy kind");
 for(const auto& row:objects_)if(row.object==kind&&row.lifecycle!=Life::none)return reject(f,RetailWorldPluginError::unbound_effect,"World object copy/lifetime binding is unbound");
 return true;
}
bool NativeRetailWorldPlugins::require_stream(Kind kind,std::uint32_t id,RetailWorldPluginFailure& f)const noexcept{
 const auto keep=admit(f);if(!keep)return false;
 if(!known(kind))return reject(f,RetailWorldPluginError::unknown_object,"Unknown World stream kind");
 for(const auto& row:objects_)if(row.object==kind&&row.id==id){
  if(row.stream!=Stream::none)return reject(f,RetailWorldPluginError::unbound_effect,"Required World plugin stream consumer is unbound");
  if(row.post_stream_always)return reject(f,RetailWorldPluginError::unbound_effect,"Atomic50F post-stream cache preparation is unbound");
  // The four source no-effect setters install no handler. Metadata existing
  // for an ID is not permission to accept an arbitrary payload for that ID.
  return reject(f,RetailWorldPluginError::unbound_effect,"World plugin has no source-installed stream handler");
 }
 return reject(f,RetailWorldPluginError::unbound_effect,"Unknown World stream plugin is unbound");
}

bool NativeRetailWorldPlugins::require_post_stream(Kind kind,RetailWorldPluginFailure& f)const noexcept{
 const auto keep=admit(f);if(!keep)return false;
 if(!known(kind))return reject(f,RetailWorldPluginError::unknown_object,"Unknown World post-stream kind");
 for(const auto& row:objects_)if(row.object==kind&&row.post_stream_always)
  return reject(f,RetailWorldPluginError::unbound_effect,"Atomic50F unconditional post-stream cache preparation is unbound");
 return true; // No ALWAYS callback in this catalog for this class; no wholeobject admission.
}

NativeRetailRendererCore::SourceWorldServiceLease::SourceWorldServiceLease(SourceWorldServiceLease&& other)noexcept:core_(std::exchange(other.core_,nullptr)),session_(std::move(other.session_)){}
NativeRetailRendererCore::SourceWorldServiceLease::~SourceWorldServiceLease(){if(core_)core_->world_factory_active_=false;}
std::optional<NativeRetailRendererCore::SourceWorldServiceLease> NativeRetailRendererCore::begin_world_service(std::uint32_t id,RetailRendererCoreFailure& f)noexcept{
 if(!access(f))return {};
 const auto session=session_.lock();RetailGameSessionFailure sf;
 if(!session||session->renderer_core(sf).get()!=this){fail(f,RetailRendererCoreError::owner,"World service requires actual Session Core");return {};}
 if(construction_profile_!=ConstructionProfile::retail||!busy_||active_constructor_id_!=id||world_factory_active_){fail(f,RetailRendererCoreError::reentrant,"World service requires its active retail constructor");return {};}
 world_factory_active_=true;return SourceWorldServiceLease(this,session);
}
namespace renderer_required {
bool construct_world_plugin_050a(NativeRetailRendererCore& c,RetailRendererCoreFailure& f){auto op=c.begin_world_service(0x50a,f);if(!op)return false;c.module_050a_count_.fetch_add(1,std::memory_order_relaxed);return true;}
void destroy_world_plugin_050a(NativeRetailRendererCore& c)noexcept{if(c.module_050a_count_.load(std::memory_order_relaxed))c.module_050a_count_.fetch_sub(1,std::memory_order_relaxed);}
bool construct_world_plugin_050b(NativeRetailRendererCore& c,RetailRendererCoreFailure& f){auto op=c.begin_world_service(0x50b,f);if(!op)return false;c.module_050b_count_.fetch_add(1,std::memory_order_relaxed);return true;}
void destroy_world_plugin_050b(NativeRetailRendererCore& c)noexcept{if(c.module_050b_count_.load(std::memory_order_relaxed))c.module_050b_count_.fetch_sub(1,std::memory_order_relaxed);}
} // namespace renderer_required
} // namespace mka::retail
