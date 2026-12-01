#include "mka/retail_armory_rocks_render.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdio>
#include <limits>
#include <new>

namespace mka::retail {
namespace {
bool fail(RetailArmoryRockRenderFailure& f,RetailArmoryRockRenderError kind,const char* operation) noexcept {
    f.kind=kind;f.operation=operation;return false;
}
struct Busy {bool& value;explicit Busy(bool& v):value(v){value=true;}~Busy(){value=false;}};
RetailRendererMatrixValue identity() noexcept {return {{{1,0,0},{0,1,0},{0,0,1},{0,0,0}},0x20003u};}
bool source_geometry(const RetailSsfGeometryData& g,std::size_t i) noexcept {
    constexpr std::array<std::uint32_t,6> selectors{0x20000001u,2u,0x20000003u,0x20000004u,0x20000005u,0x20000006u};
    if(i>=selectors.size()||g.atomic_index!=i||g.geometry_index!=i||g.frame_index!=i+2||
       g.frames.size()!=8||!g.is_native_ps2_vif||g.skin||g.geometry_flags!=0x0101003fu||
       g.atomic_flags!=5u||g.atomic_plugin_words!=std::array<std::uint32_t,4>{3u,selectors[i],0u,0x83u}||
       g.materials.size()!=1||g.vertices.empty()||g.triangles.empty())return false;
    const auto base=identity().affine;
    for(std::size_t fi=0;fi<g.frames.size();++fi)
        if(g.frames[fi].modelling!=base||g.frames[fi].parent!=(fi==0?-1:fi==1?0:1))return false;
    const auto& m=g.materials[0];const auto& e=m.source_extension;
    return m.textured&&m.texture_name=="A_rocks"&&m.stored_color==std::array<std::uint8_t,4>{255,255,255,255}&&
        m.surface==std::array<float,3>{1,1,1}&&m.filter_addressing==0x19902u&&
        e.version==5&&e.storage_flags==0&&e.control_bits==0&&e.scalar_04==0&&
        e.color_word==0xffffffffu&&e.scalar_0c==5&&e.scalar_10==0&&e.tail_word==0x85u&&
        e.indices.empty()&&!e.vector_14;
}
}

std::shared_ptr<NativeRetailArmoryRockRenderOwner> NativeRetailArmoryRockRenderOwner::create(
    const content::NativeContentVolume& content,RetailArmoryRockRenderPolicy policy,
    RetailArmoryRockRenderCapacities capacities,std::uint64_t base,
    std::shared_ptr<NativeRetailRendererRasters> rasters,std::shared_ptr<NativeRetailRendererTextures> textures,
    std::shared_ptr<NativeRetailRendererMaterials> materials,std::shared_ptr<NativeRetailRendererFrames> frames,
    std::shared_ptr<NativeRetailWorld> world,std::shared_ptr<NativeRetailArmoryRockRenderOwner>& failed_cleanup_owner,
    RetailArmoryRockRenderFailure& f) noexcept {
    f={};
    if(failed_cleanup_owner){fail(f,RetailArmoryRockRenderError::cleanup,"rock render pending creation cleanup must be retired first");return {};}
    if(policy!=RetailArmoryRockRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8){fail(f,RetailArmoryRockRenderError::unbound_policy,"rock render retail83 shader policy is unbound");return {};}
    // Exact supported game-authored birth, not a renderer capacity ceiling.
    if(capacities.primary_per_atomic!=7||capacities.secondary!=85){fail(f,RetailArmoryRockRenderError::invalid_capacity,"rock render source Armory7/85 birth required");return {};}
    constexpr std::size_t count=6*7+85;
    if(!base||base>std::numeric_limits<std::uint64_t>::max()-(count-1)){fail(f,RetailArmoryRockRenderError::invalid_update,"rock render reserved native object ID range invalid");return {};}
    if(!rasters||!textures||!materials||!frames||!world){fail(f,RetailArmoryRockRenderError::owner,"rock render actual resource and World owners required");return {};}
    if(!world->admit_render_modules(materials.get(),textures.get(),rasters.get(),f.world,frames.get())||
       !world->set_scene_object_frames_and_submission(*frames,{}, {},f.world)){
        fail(f,RetailArmoryRockRenderError::world,f.world.operation);return {};
    }
    std::shared_ptr<NativeRetailArmoryRockRenderOwner> owner;
    const auto rollback=[&]() noexcept -> std::shared_ptr<NativeRetailArmoryRockRenderOwner> {
        if(owner){RetailArmoryRockRenderFailure cleanup;
            if(!owner->retire(cleanup)){failed_cleanup_owner=owner;f.kind=RetailArmoryRockRenderError::cleanup;
                f.operation="rock render creation rollback retained for explicit retry";f.world=cleanup.world;f.frame=cleanup.frame;}}
        return {};
    };
    try {
        owner=std::shared_ptr<NativeRetailArmoryRockRenderOwner>(new NativeRetailArmoryRockRenderOwner);
        owner->rasters_=std::move(rasters);owner->textures_=std::move(textures);owner->materials_=std::move(materials);
        owner->frames_=std::move(frames);owner->world_=std::move(world);owner->capacities_=capacities;
        owner->resources_=std::make_unique<RetailSceneResources>(owner->rasters_,owner->textures_,owner->materials_,owner->frames_,owner->world_);
        RetailSsfSceneSelection selection;selection.archive_resource_key="mkda.pak";selection.member.index=0;
        selection.section_index=0;selection.clump_resource.name="ARMORY_ROCKS";selection.atomic_index=0;
        selection.extra_atomic_indices={1,2,3,4,5};selection.texture_resource_indices={73};
        selection.render_policy=RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;
        selection.diagnostic_initial_visibility=false; // Source active counts0; explicit diagnostic staging.
        auto decoded=load_retail_ssf_scene_from_archive(content,selection,base,*owner->rasters_,*owner->textures_,
            *owner->materials_,*owner->frames_,*owner->world_,{},f.archive,*owner->resources_);
        if(!decoded){fail(f,RetailArmoryRockRenderError::content,f.archive.operation);return rollback();}
        if(decoded->extra_geometries.size()!=5||decoded->textures.size()!=1||decoded->textures[0].name!="A_rocks"||
           !source_geometry(decoded->geometry,0)){
            fail(f,RetailArmoryRockRenderError::invalid_asset,"rock render exact authentic source asset profile required");return rollback();
        }
        for(std::size_t i=0;i<5;++i)if(!source_geometry(decoded->extra_geometries[i],i+1)){
            fail(f,RetailArmoryRockRenderError::invalid_asset,"rock render primary atomic order/profile mismatch");return rollback();
        }
        // Reuse loader materials/textures and immutable real triangle data.
        // Template ancestry is identity asset metadata, not instance storage.
        std::vector<RetailWorldSceneObject> templates;templates.reserve(6);
        for(const auto& row:owner->resources_->scene_objects){
            const auto& all=owner->world_->scene_objects();const auto found=std::find_if(all.begin(),all.end(),[&](const auto& o){return o.identity.same_identity(row.identity);});
            if(found==all.end()){fail(f,RetailArmoryRockRenderError::world,"rock render loaded template identity disappeared");return rollback();}
            templates.push_back(*found);
        }
        if(templates.size()!=6){fail(f,RetailArmoryRockRenderError::invalid_asset,"rock render six complete source geometry templates required");return rollback();}
        while(!owner->resources_->scene_objects.empty()){
            if(!owner->world_->remove_scene_object(owner->resources_->scene_objects.back().identity,f.world)){
                fail(f,RetailArmoryRockRenderError::world,f.world.operation);return rollback();}
            owner->resources_->scene_objects.pop_back();
        }
        owner->resources_->scene_objects.reserve(count);
        owner->resources_->frames.reserve(owner->resources_->frames.size()+count);
        owner->primary_.resize(6);for(auto& batch:owner->primary_)batch.reserve(capacities.primary_per_atomic);
        owner->secondary_.reserve(capacities.secondary);
        owner->frame_updates_.resize(count);owner->object_updates_.resize(count);
        std::uint64_t id=base;
        const auto make_slot=[&](std::size_t geometry,std::vector<Slot>& slots) {
            const auto frame=owner->frames_->create_base_frame(f.frame);
            if(!frame){fail(f,RetailArmoryRockRenderError::frame,f.frame.operation);return false;}
            owner->resources_->frames.push_back(*frame);
            auto object=templates[geometry];object.id=id;object.frame=*frame;object.visible=false;
            object.source_queue_key.reset(); // Explicit diagnostic draw, no guessed retail queue ingress.
            if(!owner->world_->add_scene_object(std::move(object),f.world)){
                fail(f,RetailArmoryRockRenderError::world,f.world.operation);return false;}
            owner->resources_->scene_objects.emplace_back(id++,owner->world_->scene_objects().back().identity);
            slots.push_back({owner->world_->scene_objects().back().identity,*frame,identity()});return true;
        };
        for(std::size_t i=0;i<6;++i)for(std::size_t n=0;n<capacities.primary_per_atomic;++n)
            if(!make_slot(i,owner->primary_[i]))return rollback();
        for(std::size_t n=0;n<capacities.secondary;++n)if(!make_slot(0,owner->secondary_))return rollback();
        return owner;
    } catch(const std::bad_alloc&) {fail(f,RetailArmoryRockRenderError::allocation,"rock render native resource/instance staging allocation");}
      catch(...) {fail(f,RetailArmoryRockRenderError::allocation,"rock render native resource staging exception");}
    return rollback();
}

bool NativeRetailArmoryRockRenderOwner::publish(std::span<const RetailArmoryRockRenderBatch> primary,
    RetailArmoryRockRenderBatch secondary,RetailArmoryRockRenderFailure& f) noexcept {
    f={};
    if(std::this_thread::get_id()!=thread_)return fail(f,RetailArmoryRockRenderError::wrong_thread,"rock render owner thread required");
    if(retirement_started_||retired_)return fail(f,RetailArmoryRockRenderError::retired,"rock render owner retirement started");
    if(busy_)return fail(f,RetailArmoryRockRenderError::reentrant,"rock render publication already active");
    if(primary.size()!=primary_.size()||secondary.active.size()>secondary_.size())
        return fail(f,RetailArmoryRockRenderError::invalid_update,"rock render source batch counts exceed actual owned slots");
    for(std::size_t i=0;i<primary.size();++i)if(primary[i].active.size()>primary_[i].size())
        return fail(f,RetailArmoryRockRenderError::invalid_update,"rock render primary count exceeds actual owned slots");
    Busy guard(busy_);std::size_t row=0,active=0;
    const auto stage=[&](const auto& slots,std::span<const RetailArmoryRockRenderInstance> input) {
        for(std::size_t i=0;i<slots.size();++i){
            frame_updates_[row]={slots[i].frame,i<input.size()?input[i].modelling:slots[i].last_modelling};
            object_updates_[row]={slots[i].object,{i<input.size()&&input[i].draw_enabled,{}}};++row;
        }
    };
    for(std::size_t i=0;i<primary.size();++i){stage(primary_[i],primary[i].active);active+=primary[i].active.size();}
    stage(secondary_,secondary.active);
    if(!world_->set_scene_object_frames_and_submission(*frames_,frame_updates_,object_updates_,f.world))
        return fail(f,RetailArmoryRockRenderError::world,f.world.operation);
    row=0;for(auto& batch:primary_)for(auto& slot:batch)slot.last_modelling=frame_updates_[row++].modelling;
    for(auto& slot:secondary_)slot.last_modelling=frame_updates_[row++].modelling;
    primary_active_=active;secondary_active_=secondary.active.size();return true;
}

bool NativeRetailArmoryRockRenderOwner::retire(RetailArmoryRockRenderFailure& f) noexcept {
    f={};if(std::this_thread::get_id()!=thread_)return fail(f,RetailArmoryRockRenderError::wrong_thread,"rock render cleanup owner thread required");
    if(retired_)return true;
    if(busy_)return fail(f,RetailArmoryRockRenderError::reentrant,"rock render cleanup during publication");
    Busy guard(busy_);retirement_started_=true;
    if(resources_&&!resources_->cleanup(f.world))return fail(f,RetailArmoryRockRenderError::cleanup,f.world.operation);
    primary_.clear();secondary_.clear();frame_updates_.clear();object_updates_.clear();
    primary_active_=secondary_active_=0;retired_=true;return true;
}
std::optional<RetailArmoryRockRenderObservation> NativeRetailArmoryRockRenderOwner::observe(RetailArmoryRockRenderFailure& f)const noexcept {
    f={};if(std::this_thread::get_id()!=thread_){fail(f,RetailArmoryRockRenderError::wrong_thread,"rock render observation owner thread required");return {};}
    return RetailArmoryRockRenderObservation{primary_.size(),primary_active_,secondary_active_,resources_?resources_->scene_objects.size():0,retirement_started_,retired_};
}
NativeRetailArmoryRockRenderOwner::~NativeRetailArmoryRockRenderOwner(){
    RetailArmoryRockRenderFailure f;
    if(!retire(f)){
        std::fprintf(stderr,"rock render pending journal discarded by caller: %s\n",f.operation);
        // Contract misuse remains a named diagnostic, not successful cleanup.
        // Correct Scene ownership retains and retries before module teardown.
    }
}
} // namespace mka::retail
