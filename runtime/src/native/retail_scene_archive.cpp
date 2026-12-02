#include "mka/retail_scene_archive.hpp"
#include "mka/retail_ssf_animation.hpp"
#include "mka/retail_scene_queue.hpp"
#include "mka/retail_game_session.hpp"
#include <array>
#include <algorithm>
#include <bit>
#include <cstdio>
#include <cstring>
#include <limits>
#include <new>

namespace mka::retail {
struct RetailLoadedSsfClumpBinding final {
    std::string archive_key;
    RetailArchiveMemberSelector member,clump_resource;
    std::size_t section{};
    std::vector<RetailSsfGeometryFrame> source_frames;
    std::vector<NativeRetailRendererFrameHandle> native_frames;
    NativeRetailRendererFrameHandle parent;
};
class RetailSsfSceneBindingBuilder final {
public:
    static std::pair<std::shared_ptr<NativeRetailGameSession>,std::shared_ptr<NativeRetailRendererCore>> context(NativeRetailWorld& world)noexcept {
        return {world.session_.lock(),world.core_.lock()};
    }
    static NativeRetailLoadedSsfAtomicBinding make(std::shared_ptr<const RetailLoadedSsfClumpBinding> clump,
        const RetailSsfGeometryData& source,std::vector<NativeRetailWorldSceneObjectHandle> objects) {
        return NativeRetailLoadedSsfAtomicBinding(std::move(clump),source.atomic_index,source.frame_index,
            source.atomic_plugin_words,std::move(objects));
    }
};
NativeRetailLoadedSsfAtomicBinding::NativeRetailLoadedSsfAtomicBinding(
    std::shared_ptr<const RetailLoadedSsfClumpBinding> clump,std::size_t atomic,std::size_t frame,
    std::array<std::uint32_t,4> words,std::vector<NativeRetailWorldSceneObjectHandle> objects)
    :clump_(std::move(clump)),atomic_(atomic),frame_(frame),words_(words),objects_(std::move(objects)) {}
NativeRetailRendererFrameHandle NativeRetailLoadedSsfAtomicBinding::frame() const noexcept {
    return clump_&&frame_<clump_->native_frames.size()?clump_->native_frames[frame_]:NativeRetailRendererFrameHandle{};
}
std::optional<NativeRetailRendererFrameHandle> NativeRetailLoadedSsfAtomicBinding::source_frame(std::size_t i) const noexcept {
    if(!clump_||i>=clump_->native_frames.size())return {};
    return clump_->native_frames[i];
}
bool NativeRetailLoadedSsfAtomicBinding::same_clump(const NativeRetailLoadedSsfAtomicBinding& other) const noexcept {
    return clump_&&other.clump_&&!clump_.owner_before(other.clump_)&&!other.clump_.owner_before(clump_);
}
bool NativeRetailLoadedSsfAtomicBinding::validate(NativeRetailWorld& world,NativeRetailRendererFrames& frames,
    RetailRendererWorldFailure& f) const noexcept {
    if(!world.admit_render_modules(nullptr,nullptr,nullptr,f,&frames))return false;
    const auto refuse=[&](const char* operation){f.kind=RetailRendererWorldError::invalid_handle;f.operation=operation;return false;};
    if(!clump_||clump_->native_frames.size()!=clump_->source_frames.size()||
       frame_>=clump_->native_frames.size()||objects_.empty())
        return refuse("SSF loaded atomic witness is empty or incomplete");
    for(std::size_t i=0;i<clump_->native_frames.size();++i){
        const auto observed=frames.observe(clump_->native_frames[i],f.frame);
        if(!observed)return refuse(f.frame.operation);
        const auto source_parent=clump_->source_frames[i].parent;
        const auto& expected=source_parent>=0?clump_->native_frames[std::size_t(source_parent)]:clump_->parent;
        if(!(expected.empty()?observed->parent.empty():observed->parent.same_identity(expected)))
            return refuse("SSF loaded source frame topology changed");
    }
    for(const auto& object:objects_){
        const auto found=std::find_if(world.scene_objects().begin(),world.scene_objects().end(),
            [&](const auto& candidate){return candidate.identity.same_identity(object);});
        if(found==world.scene_objects().end()||!found->frame.same_identity(frame()))
            return refuse("SSF loaded atomic World lifetime or frame changed");
        if(found->source_atomic){
            const auto owner=found->source_atomic->lock();RetailSsfObjectFailure sf;
            const auto observed=owner?owner->observe(sf):std::nullopt;
            if(!observed||!observed->frame.same_identity(frame()))return refuse(owner?sf.kind==RetailSsfObjectError::none?"SSF actual Atomic frame changed":sf.operation:"SSF actual Atomic lifetime expired");
        }
    }
    return true;
}

namespace {
bool same_source_frame(const RetailSsfGeometryFrame& a,const RetailSsfGeometryFrame& b) noexcept {
    const RetailRendererPoint3 left[]{a.modelling.right,a.modelling.up,a.modelling.at,a.modelling.translation};
    const RetailRendererPoint3 right[]{b.modelling.right,b.modelling.up,b.modelling.at,b.modelling.translation};
    for(unsigned i=0;i<4;++i)if(std::bit_cast<std::uint32_t>(left[i].x)!=std::bit_cast<std::uint32_t>(right[i].x)||
        std::bit_cast<std::uint32_t>(left[i].y)!=std::bit_cast<std::uint32_t>(right[i].y)||
        std::bit_cast<std::uint32_t>(left[i].z)!=std::bit_cast<std::uint32_t>(right[i].z))return false;
    return a.parent==b.parent&&a.flags==b.flags&&a.hanim_node_id==b.hanim_node_id&&a.hanim_flags==b.hanim_flags;
}
}
bool RetailSceneResources::empty() const noexcept {
    return rasters.empty() && textures.empty() && materials.empty() && frames.empty() &&
        scene_objects.empty() && source_atomics.empty() && source_clumps.empty() && source_geometries.empty() && !owns_bsp;
}
bool RetailSceneResources::matches(NativeRetailRendererRasters* r, NativeRetailRendererTextures* t,
    NativeRetailRendererMaterials* m, NativeRetailRendererFrames* f, NativeRetailWorld* w) const noexcept {
    return diagnostic_profile_admitted && thread == std::this_thread::get_id() &&
        (!r || raster_owner.get() == r) && (!t || texture_owner.get() == t) &&
        (!m || material_owner.get() == m) && (!f || frame_owner.get() == f) && (!w || world_owner.get() == w);
}
RetailSceneResources::~RetailSceneResources() {
    RetailRendererWorldFailure f;
    if (!cleanup(f)) std::fprintf(stderr, "native scene resource cleanup refused: %s\n", f.operation);
}
bool RetailSceneResources::cleanup(RetailRendererWorldFailure& failure) noexcept {
    failure = {};
    if (empty()) return true;
    if (thread != std::this_thread::get_id()) {
        failure.kind = RetailRendererWorldError::wrong_thread;
        failure.operation = "scene resource cleanup requires its owner thread"; return false;
    }
    const auto reject = [&](const char* operation) {
        failure.kind = RetailRendererWorldError::owner; failure.operation = operation; return false;
    };
    RetailRendererRasterFailure profile_failure;
    if(!diagnostic_profile_admitted||!raster_owner||!raster_owner->seal_diagnostic_no_game_callouts(profile_failure))
        return reject("diagnostic scene retirement with game callouts requires its unbound explicit continuation");
    try {
        while (!scene_objects.empty()) {
            if (!world_owner) return reject("scene resource cleanup missing world");
            if (!world_owner->remove_scene_object(scene_objects.back().identity, failure)) return false;
            scene_objects.pop_back();
        }
        if (owns_bsp) {
            if (!world_owner) return reject("scene BSP cleanup missing world");
            world_owner->clear_bsp_sectors(); owns_bsp = false;
        }
        while(!source_clumps.empty()){
            RetailSsfObjectFailure f;
            if(!source_clumps.back()->retire(f))return reject(f.operation);
            source_clumps.pop_back();
        }
        while(!source_atomics.empty()){
            RetailSsfObjectFailure f;
            if(!source_atomics.back()->retire(f))return reject(f.operation);
            source_atomics.pop_back();
        }
        while(!source_geometries.empty()){
            RetailSsfObjectFailure f;
            if(!source_geometries.back()->retire(f))return reject(f.operation);
            source_geometries.pop_back();
        }
        while (!frames.empty()) {
            RetailRendererFrameFailure f;
            if (!frame_owner) return reject("scene frame cleanup missing owner");
            if (!frame_owner->destroy_leaf(frames.back(), f)) return reject(f.operation);
            frames.pop_back();
        }
        while (!materials.empty()) {
            RetailRendererMaterialFailure f;
            if (!material_owner) return reject("scene material cleanup missing owner");
            if (!material_owner->destroy_material(materials.back(), f)) return reject(f.operation);
            materials.pop_back();
        }
        while (!textures.empty()) {
            RetailRendererTextureFailure f;
            if (!texture_owner) return reject("scene texture cleanup missing owner");
            if (!texture_owner->destroy_texture(textures.back(), f)) return reject(f.operation);
            textures.pop_back();
        }
        while (!rasters.empty()) {
            RetailRendererRasterFailure f;
            if (!raster_owner) return reject("scene raster cleanup missing owner");
            if (!raster_owner->destroy_raster(rasters.back(), f)) return reject(f.operation);
            rasters.pop_back();
        }
        return true;
    } catch (...) {
        failure.kind = RetailRendererWorldError::native_exception;
        failure.operation = "scene resource cleanup native exception"; return false;
    }
}

namespace {
std::uint32_t u32(const std::vector<std::uint8_t>& b, std::size_t i) {
    return std::uint32_t(b[i]) | (std::uint32_t(b[i+1]) << 8) |
        (std::uint32_t(b[i+2]) << 16) | (std::uint32_t(b[i+3]) << 24);
}
bool root(const std::vector<std::uint8_t>& b, unsigned role, RetailSceneArchiveFailure& f) {
    if (b.size() >= 4 && u32(b, 0) == 0x53454320) {
        f.kind = RetailSceneArchiveError::unsupported_sec;
        f.operation = "selected archive member is SEC; nested SEC selection is not proved"; return false;
    }
    if (b.size() < 12 || u32(b, 4) != b.size() - 12) {
        f.kind = RetailSceneArchiveError::invalid_rw_root;
        f.operation = "selected archive member requires one complete bounded RW root"; return false;
    }
    const auto id = u32(b, 0);
    if ((role == 0 && id == 0x16) || (role == 1 && id == 0xb) ||
        (role == 2 && (id == 0xf || id == 0x10))) return true;
    f.kind = RetailSceneArchiveError::invalid_rw_root;
    f.operation = "selected archive member RW root does not match its explicit role"; return false;
}
}

std::optional<RetailArchiveSceneLoadResult> load_retail_scene_streams_from_archive(
    const content::NativeContentVolume& volume, const RetailArchiveSceneStreams& config,
    std::uint64_t base_sector_id, std::uint64_t base_object_id,
    NativeRetailRendererRasters& rasters, NativeRetailRendererTextures& textures,
    NativeRetailRendererMaterials& materials, NativeRetailRendererFrames& frames, NativeRetailWorld& world,
    const NativeRetailRendererFrameHandle& parent_frame, RetailSceneArchiveFailure& failure,
    RetailSceneResources& resources) noexcept {
    failure = {};
    if (!resources.empty() || !resources.matches(&rasters, &textures, &materials, &frames, &world)) {
        failure.kind = RetailSceneArchiveError::resource_owner;
        failure.operation = "archive scene requires a fresh collector bound to these actual owners"; return {};
    }
    bool committed = false;
    struct Rollback {
        RetailSceneResources& resources; bool& committed;
        ~Rollback() { if (!committed) { RetailRendererWorldFailure ignored; (void)resources.cleanup(ignored); } }
    } rollback{resources, committed};
    try {
        if (config.archive_resource_key.empty() || (!config.txd && !config.world && !config.geometry) ||
            (config.world && !base_sector_id) || (config.geometry && !base_object_id)) {
            failure.kind = RetailSceneArchiveError::invalid_selection;
            failure.operation = "archive scene requires a resource, explicit members and nonzero selected base IDs"; return {};
        }
        if (!world.admit_render_modules(&materials, &textures, &rasters, failure.renderer)) {
            failure.kind = RetailSceneArchiveError::resource_owner; failure.operation = failure.renderer.operation; return {};
        }
        auto file = volume.open_resource(config.archive_resource_key, failure.content);
        if (!file) { failure.kind = RetailSceneArchiveError::content; failure.operation = "archive scene source file open"; return {}; }
        auto archive = NativeRetailArchive::open(std::move(*file), failure.archive);
        if (!archive) { failure.kind = RetailSceneArchiveError::archive; failure.operation = failure.archive.operation; return {}; }
        std::array<std::vector<std::uint8_t>, 3> bytes;
        const std::array<const std::optional<RetailArchiveMemberSelector>*, 3> selected{&config.txd, &config.world, &config.geometry};
        RetailArchiveSceneLoadResult result;
        for (unsigned role = 0; role < selected.size(); ++role) {
            if (!*selected[role]) continue;
            const auto& selector = **selected[role];
            if (selector.name.has_value() == selector.index.has_value()) {
                failure.kind = RetailSceneArchiveError::invalid_selection;
                failure.operation = "archive member selector requires exactly one full name or ordinal"; return {};
            }
            auto member = selector.name ? archive->find(*selector.name, failure.archive) : archive->at(*selector.index, failure.archive);
            if (!member) { failure.kind = RetailSceneArchiveError::archive; failure.operation = failure.archive.operation; return {}; }
            auto extracted = archive->extract(member->index, failure.archive);
            if (!extracted) { failure.kind = RetailSceneArchiveError::archive; failure.operation = failure.archive.operation; return {}; }
            bytes[role] = std::move(*extracted);
            if (!root(bytes[role], role, failure)) return {};
            if (bytes[role].size() > std::numeric_limits<std::size_t>::max() - result.bytes_read) {
                failure.kind = RetailSceneArchiveError::allocation; failure.operation = "archive scene aggregate byte count overflow"; return {};
            }
            result.bytes_read += bytes[role].size();
        }
        const auto span = [&](unsigned i) { return std::as_bytes(std::span(bytes[i])); };
        if (config.txd) {
            RetailRendererTextureFailure f;
            if (!ingest_rw_tex_dictionary_stream(span(0), rasters, textures, f, &resources)) {
                failure.kind = RetailSceneArchiveError::ingestion; failure.operation = f.operation; return {};
            }
            result.txd_ingested = true;
        }
        if (config.world) {
            if (!ingest_rw_world_bsp_stream(span(1), base_sector_id, materials, textures, world, failure.renderer, &resources)) {
                failure.kind = RetailSceneArchiveError::ingestion; failure.operation = failure.renderer.operation; return {};
            }
            result.world_ingested = true;
        }
        if (config.geometry) {
            if (!ingest_rw_geometry_stream(span(2), base_object_id, frames, materials, textures, world, parent_frame, failure.renderer, &resources)) {
                failure.kind = RetailSceneArchiveError::ingestion; failure.operation = failure.renderer.operation; return {};
            }
            result.geometry_ingested = true;
        }
        committed = true;
        return result;
    } catch (const std::bad_alloc&) {
        failure.kind = RetailSceneArchiveError::allocation; failure.operation = "archive scene allocation";
    } catch (...) {
        failure.kind = RetailSceneArchiveError::native_exception; failure.operation = "archive scene native exception";
    }
    return {};
}
std::optional<RetailDecodedSsfScene> decode_retail_ssf_scene_from_archive(
    const content::NativeContentVolume& volume, const RetailSsfSceneSelection& config,
    RetailSceneArchiveFailure& failure) noexcept {
    failure={};
    try {
        const auto selector_ok=[](const RetailArchiveMemberSelector& s){return s.name.has_value()!=s.index.has_value();};
        if(config.archive_resource_key.empty()||!selector_ok(config.member)||!selector_ok(config.clump_resource)) {
            failure.kind=RetailSceneArchiveError::invalid_selection;failure.operation="SSF scene requires explicit archive/member/clump selectors";return {};
        }
        auto source=volume.open_resource(config.archive_resource_key,failure.content);
        if(!source){failure.kind=RetailSceneArchiveError::content;failure.operation="SSF scene actual source open";return {};}
        auto archive=NativeRetailArchive::open(std::move(*source),failure.archive);
        if(!archive){failure.kind=RetailSceneArchiveError::archive;failure.operation=failure.archive.operation;return {};}
        auto bundle=config.member.name?NativeRetailSsfBundle::open(*archive,*config.member.name,failure.ssf):
            NativeRetailSsfBundle::open(*archive,*config.member.index,failure.ssf);
        if(!bundle){failure.kind=RetailSceneArchiveError::ssf_bundle;failure.operation=failure.ssf.operation;return {};}
        auto section=bundle->open_art_section(config.section_index,failure.ssf);
        if(!section){failure.kind=RetailSceneArchiveError::ssf_bundle;failure.operation=failure.ssf.operation;return {};}
        auto clump=config.clump_resource.name?section->clump(*config.clump_resource.name,failure.ssf):
            section->clump(*config.clump_resource.index,failure.ssf);
        if(!clump){failure.kind=RetailSceneArchiveError::ssf_bundle;failure.operation=failure.ssf.operation;return {};}
        auto geometry=decode_retail_ssf_geometry(clump->rw_bytes(),
            {config.atomic_index,config.morph_index,std::uint64_t(clump->resource().record().payload_offset)+8,config.native_topology},failure.geometry);
        if(!geometry){failure.kind=RetailSceneArchiveError::ssf_geometry;failure.operation=failure.geometry.operation;return {};}
        RetailDecodedSsfScene result;result.geometry=std::move(*geometry);result.serialized_resource_bytes=clump->resource().bytes().size();
        result.extra_geometries.reserve(config.extra_atomic_indices.size());
        for(const auto extra_idx:config.extra_atomic_indices) {
            auto extra_geom=decode_retail_ssf_geometry(clump->rw_bytes(),
                {extra_idx,config.morph_index,std::uint64_t(clump->resource().record().payload_offset)+8,config.native_topology},failure.geometry);
            if(!extra_geom){failure.kind=RetailSceneArchiveError::ssf_geometry;failure.operation=failure.geometry.operation;return {};}
            result.extra_geometries.push_back(std::move(*extra_geom));
        }
        result.textures.reserve(config.texture_resource_indices.size());
        for(std::size_t selected=0;selected<config.texture_resource_indices.size();++selected) {
            const auto ordinal=config.texture_resource_indices[selected];const auto allowed=clump->texture_records();
            if(std::find(allowed.begin(),allowed.end(),ordinal)==allowed.end()||
                std::find(config.texture_resource_indices.begin(),config.texture_resource_indices.begin()+selected,ordinal)!=config.texture_resource_indices.begin()+selected) {
                failure.kind=RetailSceneArchiveError::texture_binding;failure.operation="SSF texture ordinal outside source clump range or duplicated";return {};
            }
            auto resource=section->resource(ordinal,failure.ssf);
            if(!resource){failure.kind=RetailSceneArchiveError::ssf_bundle;failure.operation=failure.ssf.operation;return {};}
            const auto type=resource->record().raw_type&0x3fffffffu;
            if(type!=2&&type!=3){failure.kind=RetailSceneArchiveError::texture_binding;failure.operation="SSF selected texture record has wrong source type";return {};}
            auto texture=decode_retail_ssf_texture(resource->bytes(),resource->record().payload_offset,failure.texture);
            if(!texture){failure.kind=RetailSceneArchiveError::ssf_texture;failure.operation=failure.texture.operation;return {};}
            if(std::any_of(result.textures.begin(),result.textures.end(),[&](const auto& t){return t.name==texture->name;})) {
                failure.kind=RetailSceneArchiveError::texture_binding;failure.operation="SSF decoded texture body name is ambiguous";return {};
            }
            if(resource->bytes().size()>std::numeric_limits<std::size_t>::max()-result.serialized_resource_bytes) {
                failure.kind=RetailSceneArchiveError::allocation;failure.operation="SSF decoded byte count overflow";return {};
            }
            result.serialized_resource_bytes+=resource->bytes().size();result.textures.push_back(std::move(*texture));
        }
        auto check_geom_mats=[&](const RetailSsfGeometryData& g) {
            for(const auto& material:g.materials)if(material.textured) {
                if(std::none_of(result.textures.begin(),result.textures.end(),[&](const auto& t){return t.name==material.texture_name;})) {
                    failure.kind=RetailSceneArchiveError::texture_binding;failure.operation="SSF material requires exact decoded texture body name";return false;
                }
            }
            return true;
        };
        if(!check_geom_mats(result.geometry))return {};
        for(const auto& eg:result.extra_geometries)if(!check_geom_mats(eg))return {};
        auto is_tex_used=[&](const RetailSsfTextureData& tex) {
            auto used_in=[&](const RetailSsfGeometryData& g) {
                return std::any_of(g.materials.begin(),g.materials.end(),[&](const auto& m){return m.textured&&m.texture_name==tex.name;});
            };
            return used_in(result.geometry)||std::any_of(result.extra_geometries.begin(),result.extra_geometries.end(),used_in);
        };
        for(const auto& texture:result.textures) {
            if(!is_tex_used(texture)) {
                failure.kind=RetailSceneArchiveError::texture_binding;failure.operation="SSF explicit texture is not referenced by selected geometry";return {};
            }
        }
        if(config.skin_binding) {
            if(!result.geometry.skin||!result.extra_geometries.empty()) {
                failure.kind=RetailSceneArchiveError::invalid_selection;failure.operation="SSF explicit skin binding requires one skinned geometry";return {};
            }
            const auto& selection=*config.skin_binding;
            if(selection.module_section_index>=bundle->sections().size()||bundle->sections()[selection.module_section_index].raw_type!=2) {
                failure.kind=RetailSceneArchiveError::invalid_selection;failure.operation="SSF skin binding requires explicit type2 MKO section";return {};
            }
            auto member=config.member.name?archive->extract(*config.member.name,failure.archive):archive->extract(*config.member.index,failure.archive);
            if(!member){failure.kind=RetailSceneArchiveError::archive;failure.operation=failure.archive.operation;return {};}
            const auto& module=bundle->sections()[selection.module_section_index];
            if(module.offset>member->size()||module.size>member->size()-module.offset) {
                failure.kind=RetailSceneArchiveError::invalid_selection;failure.operation="SSF selected MKO section bounded";return {};
            }
            RetailSsfSkinBindingFailure binding_failure;
            auto keys=recover_retail_ssf_model_slot_keys(std::as_bytes(std::span(*member)).subspan(std::size_t(module.offset),std::size_t(module.size)),selection,binding_failure);
            if(!keys){failure.kind=RetailSceneArchiveError::ssf_geometry;failure.operation=binding_failure.operation;return {};}
            result.skin_binding=bind_retail_ssf_skin_rows(result.geometry,std::move(*keys),selection.policy,binding_failure);
            if(!result.skin_binding){failure.kind=RetailSceneArchiveError::ssf_geometry;failure.operation=binding_failure.operation;return {};}
        }
        return result;
    } catch(const std::bad_alloc&){failure.kind=RetailSceneArchiveError::allocation;failure.operation="SSF scene CPU ownership allocation";}
      catch(...){failure.kind=RetailSceneArchiveError::native_exception;failure.operation="SSF scene CPU native exception";}
    return {};
}

std::optional<RetailDecodedSsfScene> load_retail_ssf_scene_from_archive(
    const content::NativeContentVolume& volume, const RetailSsfSceneSelection& config, std::uint64_t base_object_id,
    NativeRetailRendererRasters& rasters, NativeRetailRendererTextures& textures, NativeRetailRendererMaterials& materials,
    NativeRetailRendererFrames& frames, NativeRetailWorld& world, const NativeRetailRendererFrameHandle& parent_frame,
    RetailSceneArchiveFailure& failure, RetailSceneResources& resources) noexcept {
    failure={};
    const bool armory_lit=config.render_policy==RetailSsfSceneRenderPolicy::retail_armory_unskinned;
    if(config.diagnostic_initial_visibility&&armory_lit){
        failure.kind=RetailSceneArchiveError::render_policy;
        failure.operation="SSF diagnostic initial visibility cannot override retail-lit source submission";return {};
    }
    if(config.render_policy!=RetailSsfSceneRenderPolicy::diagnostic_unlit_raw_rgba8 &&
       config.render_policy!=RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8&&!armory_lit) {
        failure.kind=RetailSceneArchiveError::render_policy;failure.operation="SSF retail rendering policy remains unbound; explicit diagnostic policy required";return {};
    }
    if(armory_lit&&(config.armory_raster.has_value()==config.armory_source_raster.has_value())) {
        failure.kind=RetailSceneArchiveError::render_policy;failure.operation="Armory lit requires exactly one explicit TEST or source raster binding";return {};
    }
    if(armory_lit&&config.armory_source_raster&&
       (!config.armory_object_light_mask || !*config.armory_object_light_mask)) {
        failure.kind=RetailSceneArchiveError::render_policy;
        failure.operation="Armory source object light-group selection is unbound";return {};
    }
    if(armory_lit&&config.armory_source_raster&&
       (!config.armory_source_submission||!config.armory_source_submission->source_queue_key)) {
        failure.kind=RetailSceneArchiveError::render_policy;
        failure.operation="Armory source visibility and queue producer state is unbound";return {};
    }
    if(config.armory_source_submission&&(!armory_lit||!config.armory_source_raster)) {
        failure.kind=RetailSceneArchiveError::render_policy;
        failure.operation="Armory source submission requires the explicit source raster policy";return {};
    }
    if(config.armory_source_submission&&config.armory_source_submission->source_queue_key&&
       !retail_scene_key_has_constant_depth(*config.armory_source_submission->source_queue_key)) {
        failure.kind=RetailSceneArchiveError::render_policy;
        failure.operation="source queue key45 depth producer remains unbound";return {};
    }
    if(armory_lit&&config.armory_raster&&
       config.armory_raster->blend!=RetailArmoryBlend::opaque&&config.armory_raster->blend!=RetailArmoryBlend::source_over) {
        failure.kind=RetailSceneArchiveError::render_policy;failure.operation="Armory lit unknown explicit raster blend binding";return {};
    }
    if(!resources.empty()||!resources.matches(&rasters,&textures,&materials,&frames,&world)||!base_object_id) {
        failure.kind=RetailSceneArchiveError::resource_owner;failure.operation="SSF scene requires fresh matching native owners and nonzero object ID";return {};
    }
    bool committed=false;
    struct Rollback {RetailSceneResources& owner;bool& committed;RetailSceneArchiveFailure& failure;
        ~Rollback(){if(!committed)(void)owner.cleanup(failure.cleanup);}} rollback{resources,committed,failure};
    try {
        if(!world.admit_render_modules(&materials,&textures,&rasters,failure.renderer,&frames)) {
            failure.kind=RetailSceneArchiveError::resource_owner;failure.operation=failure.renderer.operation;return {};
        }
        auto decoded=decode_retail_ssf_scene_from_archive(volume,config,failure);if(!decoded)return {};
        const auto [source_session,source_core]=RetailSsfSceneBindingBuilder::context(world);
        RetailGameSessionFailure source_session_failure;
        if(!source_session||!source_core||source_session->renderer_core(source_session_failure)!=source_core||!world.same_core(source_core.get())){
            failure.kind=RetailSceneArchiveError::resource_owner;failure.operation="SSF source owners require actual World/Session/Core identity";return {};
        }
        RetailRendererCoreFailure source_core_failure;
        const auto installed_skin=source_core->skin_plugins_if_registered(source_core_failure);
        if(!installed_skin){failure.kind=RetailSceneArchiveError::resource_owner;failure.operation=source_core_failure.operation;return {};}
        const bool source_skin_installed=bool(*installed_skin);
        const auto installed_world=source_core->world_plugins_if_registered(source_core_failure);
        if(!installed_world){failure.kind=RetailSceneArchiveError::resource_owner;failure.operation=source_core_failure.operation;return {};}
        const auto source_store=source_core->ssf_objects_if_registered(source_core_failure);
        if(!source_store){failure.kind=RetailSceneArchiveError::resource_owner;failure.operation=source_core_failure.operation;return {};}
        const bool source_owners_active=bool(*source_store);
        if((source_skin_installed||bool(*installed_world))&&!source_owners_active){
            failure.kind=RetailSceneArchiveError::resource_owner;failure.operation="SSF source profiles require the actual constructed0504 Atomic/Clump store";return {};
        }
        std::vector<const RetailSsfGeometryData*> all_geoms;
        all_geoms.reserve(1+decoded->extra_geometries.size());
        all_geoms.push_back(&decoded->geometry);
        for(const auto& eg:decoded->extra_geometries)all_geoms.push_back(&eg);
        const bool shared_unskinned=std::none_of(all_geoms.begin(),all_geoms.end(),[](const auto* g){return bool(g->skin);});
        if(source_owners_active&&!shared_unskinned){
            failure.kind=RetailSceneArchiveError::render_policy;
            failure.operation=source_skin_installed?
                "SSF source Skin requires its actual HAnim pose-to-render producer; diagnostic palette is not admitted":
                "SSF source Atomic/Clump profile requires actual0116 Skin for skinned Geometry";
            return {};
        }
        if(!shared_unskinned&&std::any_of(all_geoms.begin(),all_geoms.end(),[](const auto* g){return !g->skin;})){
            failure.kind=RetailSceneArchiveError::render_policy;
            failure.operation="SSF mixed skinned/unskinned clump frame ownership is unbound";return {};
        }
        const bool shared_source_frames=shared_unskinned||source_skin_installed;
        std::optional<std::vector<std::size_t>> shared_order;
        if(shared_source_frames){
            const auto& source=decoded->geometry.frames;
            for(const auto* g:all_geoms){
                if(g->frames.size()!=source.size()||g->frame_index>=source.size()){
                    failure.kind=RetailSceneArchiveError::ingestion;failure.operation="SSF selected atomics require the same complete source frame graph";return {};
                }
                for(std::size_t i=0;i<source.size();++i)if(!same_source_frame(source[i],g->frames[i])){
                    failure.kind=RetailSceneArchiveError::ingestion;failure.operation="SSF selected source frame metadata differs bitwise";return {};
                }
            }
            RetailSsfSkinBindingFailure order_failure;
            shared_order=retail_ssf_parent_first_frame_order(source,order_failure);
            if(!shared_order){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=order_failure.operation;return {};}
        }
        std::size_t total_materials=0,total_frames=0;
        for(const auto* gp:all_geoms) {
            const auto& data=*gp;
            if(armory_lit){RetailArmoryLightingFailure admission;
                if(!admit_retail_armory_geometry(data,admission)){
                    failure.kind=RetailSceneArchiveError::render_policy;failure.operation=admission.operation;return {};
                }
            }
            if(data.skin&&!decoded->skin_binding) {
                failure.kind=RetailSceneArchiveError::render_policy;failure.operation="SSF skinned rendering requires proved source-node binding and explicit diagnostic remap policy";return {};
            }
            if(data.materials.size()>std::numeric_limits<std::uint64_t>::max()-base_object_id-total_materials) {
                failure.kind=RetailSceneArchiveError::render_policy;failure.operation="SSF diagnostic object ID extent unsupported";return {};
            }
            total_materials+=data.materials.size();
            if(config.render_policy==RetailSsfSceneRenderPolicy::diagnostic_unlit_raw_rgba8) {
                if(data.atomic_flags!=5||data.atomic_plugin_words[2]||data.atomic_plugin_words[3]) {
                    failure.kind=RetailSceneArchiveError::render_policy;failure.operation="SSF diagnostic atomic policy or object ID extent unsupported";return {};
                }
                constexpr std::array<std::uint32_t,7> plain_material{5,0,0,0xffffffffu,0,0,0};
                for(const auto& m:data.materials)if(m.plugin_words!=plain_material||!m.mask_name.empty()||m.flags) {
                    failure.kind=RetailSceneArchiveError::render_policy;failure.operation="SSF diagnostic preview supports only plain version-5 material metadata and no mask";return {};
                }
            } else {
                if(!data.is_native_ps2_vif||data.atomic_flags!=5) {
                    failure.kind=RetailSceneArchiveError::render_policy;failure.operation="SSF native VIF diagnostic atomic policy or object ID extent unsupported";return {};
                }
                for(const auto& m:data.materials)if((m.plugin_words[0]&0xffffu)!=5u||!m.mask_name.empty()) {
                    failure.kind=RetailSceneArchiveError::render_policy;failure.operation="SSF native VIF diagnostic preview supports only version-5 material metadata and no mask";return {};
                }
            }
            for(std::size_t fi=0;fi<(data.skin&&!shared_source_frames?data.frames.size():std::size_t{0});++fi)++total_frames;
            if(data.skin)total_frames+=data.skin->bone_count;
        }
        if(shared_source_frames)total_frames+=decoded->geometry.frames.size();
        for(const auto& t:decoded->textures)if(t.sampler_metadata!=0x1102||!t.width||!t.height||
            t.width>std::uint32_t(std::numeric_limits<std::int32_t>::max())||t.height>std::uint32_t(std::numeric_limits<std::int32_t>::max())||
            std::uint64_t(t.width)*t.height*4!=t.rgba_raw_alpha.size()) {
            failure.kind=RetailSceneArchiveError::render_policy;failure.operation="SSF diagnostic texture extent or source sampler unsupported";return {};
        }
        resources.rasters.reserve(decoded->textures.size());resources.textures.reserve(decoded->textures.size());
        resources.materials.reserve(total_materials);resources.frames.reserve(total_frames);resources.scene_objects.reserve(total_materials);
        resources.source_atomics.reserve(all_geoms.size());resources.source_geometries.reserve(all_geoms.size());resources.source_clumps.reserve(1);
        decoded->source_atomics.reserve(all_geoms.size());
        std::vector<NativeRetailTextureHandle> texture_handles;texture_handles.reserve(decoded->textures.size());
        for(const auto& t:decoded->textures) {
            RetailRendererTextureDescription desc{t.name,"",RetailRendererTextureFilter::linear,RetailRendererTextureAddress::wrap,RetailRendererTextureAddress::wrap};
            RetailRendererRasterFailure rf;auto raster=rasters.create_raster({std::int32_t(t.width),std::int32_t(t.height),32,4,4,0x500},rf);
            if(!raster){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=rf.operation;return {};}
            resources.rasters.push_back(*raster);
            auto pixels=rasters.lock_pixels(*raster,rf);
            if(!pixels){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=rf.operation;return {};}
            if(pixels->size()!=t.rgba_raw_alpha.size()) {
                const bool unlocked=rasters.unlock_pixels(*raster,rf);
                failure.kind=RetailSceneArchiveError::ingestion;
                failure.operation=unlocked?"SSF actual raster storage extent":rf.operation;return {};
            }
            std::memcpy(pixels->data(),t.rgba_raw_alpha.data(),pixels->size());
            if(!rasters.unlock_pixels(*raster,rf)){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=rf.operation;return {};}
            RetailRendererTextureFailure tf;auto texture=textures.create_texture(std::move(desc),*raster,tf);
            if(!texture){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=tf.operation;return {};}
            resources.textures.push_back(*texture);
            resources.rasters.pop_back(); // Successful texture birth takes this current raster.
            texture_handles.push_back(*texture);
        }
        const RetailRendererAffine identity{{1,0,0},{0,1,0},{0,0,1},{0,0,0}};
        std::shared_ptr<RetailLoadedSsfClumpBinding> shared_clump;
        if(shared_source_frames){
            shared_clump=std::make_shared<RetailLoadedSsfClumpBinding>();
            shared_clump->archive_key=config.archive_resource_key;shared_clump->member=config.member;
            shared_clump->clump_resource=config.clump_resource;shared_clump->section=config.section_index;
            shared_clump->source_frames=decoded->geometry.frames;shared_clump->parent=parent_frame;
            shared_clump->native_frames.resize(total_frames);
            decoded->loaded_atomic_bindings.reserve(all_geoms.size());
            for(const auto i:*shared_order){
                RetailRendererFrameFailure ff;auto frame=frames.create_base_frame(ff);
                if(!frame){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=ff.operation;return {};}
                resources.frames.push_back(*frame);shared_clump->native_frames[i]=*frame;
                const auto& affine=shared_clump->source_frames[i].modelling;
                const auto properties=affine==identity?NativeRetailRendererMatrixDomain::identity_shortcut_mask:0u;
                if(!frames.set_modelling(*frame,{affine,properties},ff)){
                    failure.kind=RetailSceneArchiveError::ingestion;failure.operation=ff.operation;return {};
                }
                const auto p=shared_clump->source_frames[i].parent;
                const auto& parent=p>=0?shared_clump->native_frames[std::size_t(p)]:parent_frame;
                if(!parent.empty()&&!frames.add_child(parent,*frame,ff)){
                    failure.kind=RetailSceneArchiveError::ingestion;failure.operation=ff.operation;return {};
                }
            }
        }
        if(source_owners_active&&shared_source_frames){
            auto clump=NativeRetailSsfClump::create(source_session,source_core,shared_clump->native_frames[0],resources.frames,
                decoded->geometry.source_light_count,decoded->geometry.source_camera_count,failure.source_object);
            if(!clump){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=failure.source_object.operation;return {};}
            resources.source_clumps.push_back(clump);decoded->source_clump=std::move(clump);
        }
        std::uint64_t running_object_id=base_object_id;
        for(const auto* gp:all_geoms) {
            const auto& data=*gp;
            std::vector<std::vector<RetailWorldTriangleVertex>> groups(data.materials.size());
            for(const auto& triangle:data.triangles)for(const auto index:triangle.vertices) {
                const auto& source=data.vertices[index];RetailWorldTriangleVertex vertex;
                vertex.position=source.position;vertex.normal=source.normal;vertex.u=source.uv[0];vertex.v=source.uv[1];
                vertex.bone_indices=source.bone_indices;vertex.bone_weights=source.bone_weights;
                vertex.quantized_normal=source.quantized_normal;
                if(data.has_colors)vertex.stored_color=source.stored_color;
                for(unsigned c=0;c<4;++c)vertex.color[c]=data.has_colors?source.stored_color[c]/255.0f:1.0f;
                groups[triangle.material].push_back(vertex);
            }
            std::vector<NativeRetailMaterialHandle> material_handles;material_handles.reserve(data.materials.size());
            for(const auto& m:data.materials) {
                RetailRendererMaterialFailure mf;auto material=materials.create_material(mf);
                if(!material){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=mf.operation;return {};}
                resources.materials.push_back(*material);material_handles.push_back(*material);
                const auto& c=m.stored_color;
                if(!materials.set_color(*material,{c[0],c[1],c[2],c[3]},mf)||
                    !materials.set_surface_properties(*material,{m.surface[0],m.surface[1],m.surface[2]},mf)) {
                    failure.kind=RetailSceneArchiveError::ingestion;failure.operation=mf.operation;return {};
                }
                if(m.textured) {
                    const auto t=std::find_if(decoded->textures.begin(),decoded->textures.end(),[&](const auto& x){return x.name==m.texture_name;});
                    const auto index=std::size_t(t-decoded->textures.begin());
                    if(!materials.set_texture(*material,texture_handles[index],mf)){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=mf.operation;return {};}
                }
            }
            NativeRetailRendererFrameHandle selected_frame=parent_frame;
            std::vector<NativeRetailRendererFrameHandle> all_frames;
            std::vector<NativeRetailRendererFrameHandle> palette_frames;
            if(data.skin) {
                RetailSsfSkinBindingFailure order_failure;
                auto order=retail_ssf_parent_first_frame_order(data.frames,order_failure);
                if(!order){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=order_failure.operation;return {};}
                if(shared_source_frames)all_frames=shared_clump->native_frames;
                else {
                all_frames.resize(data.frames.size());
                for(const auto fi:*order) {
                    RetailRendererFrameFailure ff;auto frame=frames.create_base_frame(ff);
                    if(!frame){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=ff.operation;return {};}
                    resources.frames.push_back(*frame);all_frames[fi]=*frame;
                    const auto& affine=data.frames[fi].modelling;
                    const auto properties=affine==identity?NativeRetailRendererMatrixDomain::identity_shortcut_mask:0u;
                    if(!frames.set_modelling(*frame,{affine,properties},ff)) {
                        failure.kind=RetailSceneArchiveError::ingestion;failure.operation=ff.operation;return {};
                    }
                }
                for(std::size_t fi=0;fi<data.frames.size();++fi) {
                    RetailRendererFrameFailure ff;
                    const auto p_idx=data.frames[fi].parent;
                    const auto& pf=p_idx>=0?all_frames[std::size_t(p_idx)]:parent_frame;
                    if(!pf.empty()&&!frames.add_child(pf,all_frames[fi],ff)) {
                        failure.kind=RetailSceneArchiveError::ingestion;failure.operation=ff.operation;return {};
                    }
                }
                }
                selected_frame=all_frames[data.frame_index];
                RetailSsfAnimationFailure animation_failure;
                auto rest=evaluate_retail_ssf_bound_world({},*decoded->skin_binding,*data.skin,0.0f,animation_failure);
                if(!rest){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=animation_failure.operation;return {};}
                palette_frames.reserve(rest->size());
                for(const auto& matrix:*rest) {
                    RetailRendererFrameFailure ff;auto frame=frames.create_base_frame(ff);
                    if(!frame){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=ff.operation;return {};}
                    resources.frames.push_back(*frame);palette_frames.push_back(*frame);
                    if(!frames.set_modelling(*frame,{matrix,0u},ff)) {
                        failure.kind=RetailSceneArchiveError::ingestion;failure.operation=ff.operation;return {};
                    }
                }
            } else selected_frame=shared_clump->native_frames[data.frame_index];
            // Only a Core without any source object profile may use the
            // explicitly diagnostic skin palette above. Every source-owned
            // selection goes through its actual Atomic producer, including
            // named refusal for unimplemented multi-morph behavior.
            std::shared_ptr<NativeRetailSsfAtomic> loaded_source_atomic;
            if(source_owners_active){
                std::shared_ptr<NativeRetailSsfGeometry> source_geometry;
                for(const auto& existing:resources.source_geometries)if(existing->mesh().geometry_index==data.geometry_index){
                    if(existing->mesh().serialized_geometry!=data.serialized_geometry){failure.kind=RetailSceneArchiveError::ingestion;failure.operation="SSF shared Geometry index changed its serialized resource";return {};}
                    source_geometry=existing;break;
                }
                if(!source_geometry){
                    std::shared_ptr<NativeRetailSsfGeometry> pending;
                    source_geometry=NativeRetailSsfGeometry::create(source_session,source_core,data,pending,failure.source_object);
                    if(source_geometry)resources.source_geometries.push_back(source_geometry);
                    else {
                        if(pending)resources.source_geometries.push_back(std::move(pending));
                        failure.kind=RetailSceneArchiveError::ingestion;failure.operation=failure.source_object.operation;return {};
                    }
                }
                std::shared_ptr<NativeRetailSsfAtomic> pending;
                auto source_atomic=NativeRetailSsfAtomic::create(source_session,source_core,source_geometry,selected_frame,
                    data.atomic_flags,data.atomic_skin_stream,data.right_to_render,pending,failure.source_object);
                if(!source_atomic){
                    if(pending)resources.source_atomics.push_back(std::move(pending));
                    failure.kind=RetailSceneArchiveError::ingestion;failure.operation=failure.source_object.operation;return {};
                }
                if(decoded->source_clump&&!decoded->source_clump->append_atomic(source_atomic,failure.source_object)){
                    resources.source_atomics.push_back(source_atomic);failure.kind=RetailSceneArchiveError::ingestion;failure.operation=failure.source_object.operation;return {};
                }
                loaded_source_atomic=source_atomic;
                resources.source_atomics.push_back(source_atomic);decoded->source_atomics.push_back(std::move(source_atomic));
            }
            std::vector<NativeRetailWorldSceneObjectHandle> loaded_objects;
            if(shared_unskinned)loaded_objects.reserve(groups.size());
            for(std::size_t i=0;i<groups.size();++i)if(!groups[i].empty()) {
                RetailWorldSceneObject object;object.id=running_object_id+i;object.frame=selected_frame;
                if(loaded_source_atomic){object.source_atomic=loaded_source_atomic;object.source_material_group=i;}
                if(config.armory_source_submission){
                    object.visible=config.armory_source_submission->visible;
                    object.source_queue_key=config.armory_source_submission->source_queue_key;
                }
                if(config.diagnostic_initial_visibility)object.visible=*config.diagnostic_initial_visibility;
                object.local_center=data.bound_center;object.bounding_radius=data.bound_radius;object.material=material_handles[i];
                object.triangles=std::move(groups[i]);object.diagnostic_unlit_raw_rgba8=!armory_lit;
                if(armory_lit){const auto& m=data.materials[i];
                    auto source_raster=config.armory_source_raster;
                    RetailArmoryRasterState raster{};
                    if(source_raster){
                        const auto texture=std::find_if(decoded->textures.begin(),decoded->textures.end(),[&](const auto& t){return t.name==m.texture_name;});
                        if(texture==decoded->textures.end()){failure.kind=RetailSceneArchiveError::render_policy;failure.operation="Armory source raster actual texture classification is missing";return {};}
                        // Keep source format capability separate from the host RGBA8 raster.
                        source_raster->texture_alpha_class=texture->source_alpha_class;
                        if(source_raster->depth_bias!=0.0f||m.source_extension.scalar_10!=0.0f){
                            failure.kind=RetailSceneArchiveError::render_policy;failure.operation="Armory source raster nonzero or nonfinite material depth bias is unsupported";return {};
                        }
                        source_raster->depth_bias=m.source_extension.scalar_10;
                        RetailArmoryLightingFailure rf;
                        const auto bound=bind_retail_armory_source_raster(*source_raster,m.stored_color[3],rf);
                        if(!bound){failure.kind=RetailSceneArchiveError::render_policy;failure.operation=rf.operation;return {};}
                        raster=*bound;
                    }else raster=*config.armory_raster;
                    object.armory_lit=RetailArmoryLitDraw{
                        {m.stored_color,m.surface[0],m.surface[2],m.textured},raster,source_raster};
                    if(source_raster){
                        RetailRendererMaterialFailure mf;
                        const auto texture=materials.get_texture(material_handles[i],mf);
                        if(!texture||texture->empty()){failure.kind=RetailSceneArchiveError::render_policy;failure.operation="Armory source raster live source texture owner is missing";return {};}
                        object.armory_lit->source_texture=*texture;
                        object.armory_lit->source_light_mask=config.armory_object_light_mask;
                    }
                }
                if(data.skin) {
                    const auto& sk=*data.skin;
                    object.bone_frames.reserve(sk.bone_count);
                    object.inv_bind_matrices.reserve(sk.bone_count);
                    for(std::size_t bi=0;bi<sk.bone_count;++bi) {
                        // 15F370/15FD10/30EEA0 all index serialized HAnim rows.
                        // Independent palette frames hold source-node worlds,
                        // including33 structural aliases in Ashrah's125 rows.
                        object.bone_frames.push_back(palette_frames[bi]);
                        object.inv_bind_matrices.push_back({sk.inv_bind_matrices[bi],0u});
                    }
                }
                // Explicit opaque native preview; source effect/blend policy is not inferred.
                object.alpha_blended=false;
                if(!world.add_scene_object(std::move(object),failure.renderer)){failure.kind=RetailSceneArchiveError::ingestion;failure.operation=failure.renderer.operation;return {};}
                resources.scene_objects.emplace_back(running_object_id+i,world.scene_objects().back().identity);
                if(shared_unskinned)loaded_objects.push_back(world.scene_objects().back().identity);
            }
            if(shared_unskinned)decoded->loaded_atomic_bindings.push_back(
                RetailSsfSceneBindingBuilder::make(shared_clump,data,std::move(loaded_objects)));
            running_object_id+=groups.size();
        }
        //22B460 ->1C9270 drops the Geometry-list root references after all
        // Atomics have acquired their own refs. Their CPU mesh stays owned by
        // those Atomic lifetimes; creator retirement is not backing retirement.
        while(!resources.source_geometries.empty()){
            if(!resources.source_geometries.back()->retire(failure.source_object)){
                failure.kind=RetailSceneArchiveError::ingestion;failure.operation=failure.source_object.operation;return {};
            }
            resources.source_geometries.pop_back();
        }
        committed=true;return decoded;
    } catch(const std::bad_alloc&){failure.kind=RetailSceneArchiveError::allocation;failure.operation="SSF scene native owner allocation";}
      catch(...){failure.kind=RetailSceneArchiveError::native_exception;failure.operation="SSF scene native owner exception";}
    return {};
}
} // namespace mka::retail
