#include "mka/retail_renderer_textures.hpp"
#include "mka/retail_renderer_texture_dictionaries.hpp"
#include "mka/retail_game_session.hpp"
#include "retail_main_control.hpp"
#include <algorithm>

#include <cstring>
#include <new>
#include <limits>

namespace mka::retail {

namespace {

template<class T, class Create>
std::shared_ptr<T> heap_object(
    const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,
    RetailRendererTextureFailure& f,
    Create create) noexcept {
    static_assert(alignof(T) <= 16);
    auto allocation = heap->allocate(sizeof(T), f.allocator);
    if (!allocation) {
        f.kind = RetailRendererTextureError::allocator;
        f.operation = "0408 actual typed Permanent allocation";
        return {};
    }
    try {
        auto* object = create(allocation->data());
        return std::shared_ptr<T>(object, [heap, alloc = std::move(*allocation)](T* p) mutable {
            p->~T();
            alloc = memory::NativeAllocation{};
        });
    } catch (const std::bad_alloc&) {
        f.kind = RetailRendererTextureError::allocation;
        f.operation = "0408 actual native ownership";
    } catch (...) {
        f.kind = RetailRendererTextureError::native_exception;
        f.operation = "0408 native construction";
    }
    return {};
}

void dictionary_failure(RetailRendererTextureFailure& f,
    const RetailRendererTextureDictionaryFailure& detail) noexcept {
    f={};f.operation=detail.operation;f.source_code=detail.source_code;
    f.allocator=detail.allocator;
    using D=RetailRendererTextureDictionaryError;
    switch(detail.kind) {
    case D::texture:
        if(detail.texture.kind!=RetailRendererTextureError::none)f=detail.texture;
        else f.kind=RetailRendererTextureError::dictionary;
        if(detail.operation&&detail.operation[0])f.operation=detail.operation;
        break;
    case D::allocation:f.kind=RetailRendererTextureError::allocation;break;
    case D::allocator:f.kind=RetailRendererTextureError::allocator;break;
    case D::wrong_thread:f.kind=RetailRendererTextureError::wrong_thread;break;
    case D::retired:case D::retired_dictionary:f.kind=RetailRendererTextureError::retired;break;
    case D::foreign_owner:f.kind=RetailRendererTextureError::foreign_owner;break;
    case D::reentrant:case D::closing:f.kind=RetailRendererTextureError::reentrant;break;
    case D::owner:f.kind=RetailRendererTextureError::owner;break;
    case D::context_required:f.kind=RetailRendererTextureError::context_required;break;
    case D::after_effect_unknown:f.kind=RetailRendererTextureError::after_effect_unknown;break;
    case D::native_exception:f.kind=RetailRendererTextureError::native_exception;break;
    default:f.kind=RetailRendererTextureError::dictionary;break;
    }
}

bool iequals(std::string_view a, std::string_view b) noexcept {
    a=a.substr(0,a.find('\0'));b=b.substr(0,b.find('\0'));
    if (a.size() != b.size()) return false;
    for (std::size_t i = 0; i < a.size(); ++i) {
        const auto fold=[](unsigned char c){return c>='a'&&c<='z'?static_cast<unsigned char>(c-('a'-'A')):c;};
        if (fold(static_cast<unsigned char>(a[i])) != fold(static_cast<unsigned char>(b[i]))) {
            return false;
        }
    }
    return true;
}

} // namespace

struct NativeRetailTextureRecord final {
    std::string name;
    std::string mask;
    RetailRendererTextureFilter filter{RetailRendererTextureFilter::nearest};
    RetailRendererTextureAddress address_u{RetailRendererTextureAddress::wrap};
    RetailRendererTextureAddress address_v{RetailRendererTextureAddress::wrap};
    NativeRetailRasterHandle raster;
    std::size_t ref_count{1};
    bool is_default{false};
    bool destroying{false};
    bool retired{false};
    bool release_callout_active{false};
    bool release_after_effect_unknown{false};

    NativeRetailTextureRecord() = default;
};

NativeRetailRendererTextures::NativeRetailRendererTextures(
    std::weak_ptr<NativeRetailGameSession> session,
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator,
    std::shared_ptr<NativeRetailRendererRasters> rasters)
    : session_(std::move(session)),
      allocator_(std::move(allocator)),
      rasters_(std::move(rasters)) {}

NativeRetailRendererTextures::~NativeRetailRendererTextures() {
    retire();
}

bool NativeRetailRendererTextures::access(RetailRendererTextureFailure& f, bool allow_expired_session) const noexcept {
    f = {};
    if (std::this_thread::get_id() != thread_) {
        f.kind = RetailRendererTextureError::wrong_thread;
        f.operation = "0408 thread affinity check";
        return false;
    }
    if (retired_) {
        f.kind = RetailRendererTextureError::retired;
        f.operation = "0408 manager retired";
        return false;
    }
    auto session = session_.lock();
    RetailGameSessionFailure sf;
    if (!allow_expired_session) {
        if (!session || !session->validate_current_thread(sf)) {
            f.kind = RetailRendererTextureError::owner;
            f.operation = "0408 session lease invalid";
            return false;
        }
    } else if (session && !session->validate_current_thread(sf)) {
        f.kind = RetailRendererTextureError::owner;
        f.operation = "0408 session lease invalid";
        return false;
    }
    return true;
}

std::shared_ptr<NativeRetailTextureRecord> NativeRetailRendererTextures::validate(
    NativeRetailTextureHandle handle,
    RetailRendererTextureFailure& f,
    bool allow_expired_session) const noexcept {
    if (!access(f, allow_expired_session)) return {};
    if (handle.empty()) {
        f.kind = RetailRendererTextureError::invalid_handle;
        f.operation = "empty texture handle";
        return {};
    }
    auto owner = handle.owner_.lock();
    if (owner.get() != this) {
        f.kind = RetailRendererTextureError::foreign_owner;
        f.operation = "texture foreign owner";
        return {};
    }
    auto rec = handle.record_.lock();
    if (!rec || rec->retired) {
        f.kind = RetailRendererTextureError::retired_texture;
        f.operation = "texture record retired";
        return {};
    }
    return rec;
}

std::shared_ptr<NativeRetailRendererTextures> NativeRetailRendererTextures::create(
    NativeRetailRendererCore& core,
    RetailRendererTextureFailure& f) noexcept {
    RetailRendererCoreFailure cf;
    if (!core.access(cf)) {
        f.kind = RetailRendererTextureError::owner;
        f.operation = "0408 core access failure";
        return {};
    }
    auto rasters = core.rasters(cf);
    if (!rasters) {
        f.kind = RetailRendererTextureError::raster_required;
        f.operation = "0408 requires active 0407 rasters service";
        return {};
    }
    auto allocator = core.allocator_;
    if (!allocator) {
        f.kind = RetailRendererTextureError::allocator;
        f.operation = "0408 core allocator invalid";
        return {};
    }

    const auto retained_session=core.session_.lock();
    RetailGameSessionFailure sf;
    const auto retained_core=retained_session?retained_session->renderer_core(sf):nullptr;
    if(!retained_core||retained_core.get()!=&core){f.kind=RetailRendererTextureError::owner;f.operation="0408 metadata requires actual Session-owned Core";return {};}
    auto instance = heap_object<NativeRetailRendererTextures>(allocator, f, [&](void* p) {
        return new (p) NativeRetailRendererTextures(core.session_, allocator, rasters);
    });
    if (!instance) return {};

    // Metadata only: Core must retain this real owner before default-dictionary
    // birth. Original1A9E80 creates no default Texture (2B8500 was misidentified).
    if(!core.access(cf)) {f.kind=RetailRendererTextureError::owner;f.operation="0408 metadata birth Core readmission";return {};}
    return instance;
}

std::optional<NativeRetailTextureHandle> NativeRetailRendererTextures::create_texture(
    RetailRendererTextureDescription desc,
    NativeRetailRasterHandle raster,
    RetailRendererTextureFailure& f) noexcept {
    if (!access(f)) return {};
    if (busy_ || source_closing_) {
        f.kind = RetailRendererTextureError::reentrant;
        f.operation = "texture creation reentrant";
        return {};
    }
    const auto retained_self=shared_from_this();
    const auto retained_session=session_.lock();
    busy_=true;
    struct Mutation {
        NativeRetailRendererTextures& owner;
        ~Mutation(){owner.busy_=false;if(owner.retire_pending_)owner.finish_retire();}
    } mutation{*this};
    // Source1A9720 accepts a null current Raster. A nonnull Raster must be a
    // real same-service handle; no placeholder raster is manufactured.
    if(!raster.empty()) {
        RetailRendererRasterFailure rf;
        if(!rasters_->observe(raster,rf)) {
            f.kind=RetailRendererTextureError::invalid_raster;
            f.operation="Texture creation rejected invalid/retired Raster";f.raster=rf;return {};
        }
    }

    auto record = heap_object<NativeRetailTextureRecord>(allocator_, f, [&](void* p) {
        auto* rec = new (p) NativeRetailTextureRecord();
        rec->name = std::move(desc.name);
        rec->mask = std::move(desc.mask);
        rec->filter = desc.filter;
        rec->address_u = desc.address_u;
        rec->address_v = desc.address_v;
        rec->raster = raster;
        rec->ref_count = 1;
        rec->is_default = false;
        return rec;
    });
    if (!record) return {};
    // Allocation is a native callout. Never register/claim a raster after
    // reentrant Core/Texture retirement or Session invalidation.
    if(!access(f))return {};
    try {
        records_.push_back(record);
    } catch (const std::bad_alloc&) {
        f.kind = RetailRendererTextureError::allocation;
        f.operation = "texture registry growth";
        return {};
    } catch (...) {
        f.kind = RetailRendererTextureError::native_exception;
        f.operation = "texture registry growth";
        return {};
    }

    if(!access(f)) {
        const auto it=std::find(records_.begin(),records_.end(),record);
        if(it!=records_.end())records_.erase(it);
        return {};
    }
    if(!raster.empty()&&!rasters_->claim_texture_raster(raster,record,f.raster)) {
        records_.pop_back();
        f.kind=RetailRendererTextureError::raster_owner;
        f.operation=f.raster.operation;
        return {};
    }
    return NativeRetailTextureHandle(shared_from_this(), record);
}

bool NativeRetailRendererTextures::destroy_texture(
    NativeRetailTextureHandle handle,RetailRendererTextureFailure& f) {
    return destroy_texture_internal(std::move(handle), f, false);
}
bool NativeRetailRendererTextures::destroy_texture_internal(
    NativeRetailTextureHandle handle,RetailRendererTextureFailure& f, bool allow_expired_session) {
    auto rec=validate(handle,f,allow_expired_session);if(!rec)return false;
    if(dictionaries_&&dictionaries_->busy_){f.kind=RetailRendererTextureError::reentrant;f.operation="Texture release during dictionary allocation";return false;}
    const auto retained_self=shared_from_this();
    const auto retained_session=session_.lock();
    if(rec->release_after_effect_unknown) {
        f.kind=RetailRendererTextureError::after_effect_unknown;
        f.operation="texture raster release has an unresolved prior after-effect";return false;
    }
    if(rec->release_callout_active) {
        f.kind=RetailRendererTextureError::reentrant;
        f.operation="texture release during its raster callout";return false;
    }
    if(!rec->ref_count) {
        f.kind=RetailRendererTextureError::ref_count_underflow;
        f.operation="native texture reference underflow";return false;
    }
    if(rec->ref_count>1) {--rec->ref_count;return true;}
    // Original1A97E0 restores count1 around last-reference cleanup. Keep the
    // record and current raster until actual cleanup completes, including a
    // resumable NativeMainReentry through the raster's destruction cursor.
    rec->destroying=true;
    if(!rec->raster.empty()) {
        rec->release_callout_active=true;
        struct Callout {bool& active;~Callout(){active=false;}} guard{rec->release_callout_active};
        // Callbacks may retire this Texture manager and clear rec->raster.
        // Every raster extension/backend must still receive the same value.
        const auto raster_snapshot=rec->raster;
        if(!rasters_->destroy_texture_raster_internal(raster_snapshot,rec,f.raster,allow_expired_session)) {
            rec->release_after_effect_unknown=f.raster.kind==RetailRendererRasterError::after_effect_unknown;
            f.kind=rec->release_after_effect_unknown?RetailRendererTextureError::after_effect_unknown:RetailRendererTextureError::raster_owner;
            f.operation=f.raster.operation;return false;
        }
        if(!access(f,allow_expired_session)||rec->retired) {
            f.kind=RetailRendererTextureError::after_effect_unknown;
            f.operation="texture owner retired during actual raster release";return false;
        }
    }
    if(dictionaries_)dictionaries_->unlink_final_texture(handle);
    rec->raster={};rec->ref_count=0;rec->retired=true;
    const auto it=std::find(records_.begin(),records_.end(),rec);
    if(it!=records_.end())records_.erase(it);
    return true;
}

std::optional<std::size_t> NativeRetailRendererTextures::add_ref(
    NativeRetailTextureHandle handle,RetailRendererTextureFailure& f) noexcept {
    auto rec=validate(handle,f);if(!rec)return {};
    if(source_closing_){f.kind=RetailRendererTextureError::reentrant;f.operation="Texture reference acquisition during source close";return {};}
    if(rec->destroying) {f.kind=RetailRendererTextureError::reentrant;f.operation="texture reference acquisition during final release";return {};}
    if(rec->ref_count==std::numeric_limits<std::size_t>::max()) {
        f.kind=RetailRendererTextureError::reference_capacity;f.operation="native texture reference host capacity";return {};
    }
    return ++rec->ref_count;
}

std::optional<NativeRetailRasterHandle> NativeRetailRendererTextures::raster(
    NativeRetailTextureHandle handle,
    RetailRendererTextureFailure& f) const noexcept {
    auto rec = validate(handle, f);
    if (!rec) return {};
    return rec->raster;
}

bool NativeRetailRendererTextures::set_raster(
    NativeRetailTextureHandle handle,
    NativeRetailRasterHandle raster,
    RetailRendererTextureFailure& f) noexcept {
    auto rec = validate(handle, f);
    if (!rec) return false;
    if(rec->destroying||source_closing_) {
        f.kind=RetailRendererTextureError::reentrant;
        f.operation="texture raster exchange during final release/source close";return false;
    }
    if(!raster.empty()&&!rasters_->claim_texture_raster(raster,rec,f.raster)) {
        f.kind=RetailRendererTextureError::raster_owner;f.operation=f.raster.operation;return false;
    }
    if(!rec->raster.same_identity(raster))rasters_->release_texture_raster_claim(rec->raster,rec);
    rec->raster = raster;
    return true;
}

bool NativeRetailRendererTextures::set_filter_addressing(
    NativeRetailTextureHandle handle,
    RetailRendererTextureFilter filter,
    RetailRendererTextureAddress address_u,
    RetailRendererTextureAddress address_v,
    RetailRendererTextureFailure& f) noexcept {
    auto rec = validate(handle, f);
    if (!rec) return false;
    if(rec->destroying||source_closing_){f.kind=RetailRendererTextureError::reentrant;f.operation="Texture sampler mutation during source close";return false;}
    rec->filter = filter;
    rec->address_u = address_u;
    rec->address_v = address_v;
    return true;
}

std::optional<RetailRendererTextureObservation> NativeRetailRendererTextures::observe(
    NativeRetailTextureHandle handle,
    RetailRendererTextureFailure& f) const noexcept {
    auto rec = validate(handle, f);
    if (!rec) return {};
    const auto retained_session=session_.lock();const auto retained_self=shared_from_this();
    try {
        RetailRendererTextureObservation obs;
        obs.name=rec->name;obs.mask=rec->mask;obs.filter=rec->filter;
        obs.address_u=rec->address_u;obs.address_v=rec->address_v;
        obs.ref_count=rec->ref_count;obs.has_raster=!rec->raster.empty();
        obs.is_default=false;obs.destroying=rec->destroying;
        if(!access(f))return {};
        if(rec->retired){f.kind=RetailRendererTextureError::retired_texture;f.operation="Texture retired during observation allocation";return {};}
        return obs;
    }catch(...){f.kind=RetailRendererTextureError::allocation;f.operation="Texture observation copy";return {};}

}

std::optional<NativeRetailTextureHandle> NativeRetailRendererTextures::find_texture(
    std::string_view name,
    RetailRendererTextureFailure& f) const noexcept {
    if(!access(f))return {};
    // Explicit native diagnostic observation. Source consumers must use
    // resolve_texture/read_texture_stream and their dictionary-scoped find.
    for(const auto& rec:records_)if(!rec->retired&&iequals(rec->name,name))
        return NativeRetailTextureHandle(const_cast<NativeRetailRendererTextures*>(this)->shared_from_this(),rec);
    return {};
}

NativeRetailTextureHandle NativeRetailRendererTextures::default_texture() const noexcept {
    return {}; // Actual0408 has a default dictionary, not a default Texture.
}

std::size_t NativeRetailRendererTextures::active_count() const noexcept {
    return records_.size();
}

void NativeRetailRendererTextures::retire() noexcept {
    if(retired_&&!retire_pending_)return;
    retired_=true;
    // A host-allocation callout may request retirement while vector growth
    // is suspended. Publish refusal immediately; mutate the container only
    // after the creation operation regains a stable native stack.
    if(busy_){retire_pending_=true;return;}
    finish_retire();
}
void NativeRetailRendererTextures::finish_retire() noexcept {
    retired_=true;retire_pending_=false;
    for (auto& rec : records_) {
        if (rec) {
            rasters_->release_texture_raster_claim(rec->raster,rec);
            rec->retired = true;
            rec->raster = NativeRetailRasterHandle{};
        }
    }
    records_.clear();
    if(dictionaries_)dictionaries_->retire();
    source_constructed_=false;source_counted_=false;
}

bool NativeRetailRendererTextures::name_matches(NativeRetailTextureHandle handle,
    std::string_view name,RetailRendererTextureFailure& f) const noexcept {
    auto rec=validate(handle,f);return rec&&iequals(rec->name,name);
}
bool NativeRetailRendererTextures::construct_source_context(NativeRetailRendererCore& core,
    RetailRendererTextureFailure& f) {
    if(!access(f))return false;
    const auto session=session_.lock();const auto self=shared_from_this();
    RetailRendererCoreFailure cf;
    if(!core.access(cf)||core.session_.lock()!=session||core.textures_.get()!=this) {
        f.kind=RetailRendererTextureError::owner;f.operation="0408 context requires its actual Core-published owner";return false;
    }
    if(source_closing_||busy_||context_birth_active_){f.kind=RetailRendererTextureError::reentrant;f.operation="0408 context construction during close/birth";return false;}
    if(source_constructed_){f.kind=RetailRendererTextureError::reentrant;f.operation="0408 source context already constructed";return false;}
    context_birth_active_=true;
    struct BirthGuard{bool& active;~BirthGuard(){active=false;}} birth_guard{context_birth_active_};
    if(!dictionaries_) {
        RetailRendererTextureDictionaryFailure df;
        auto owner=NativeRetailRendererTextureDictionaries::create(core,df);
        if(!owner){dictionary_failure(f,df);return false;}
        if(!access(f)||!core.access(cf)) {if(f.kind==RetailRendererTextureError::none){f.kind=RetailRendererTextureError::owner;f.operation="0408 context post-allocation Core admission";}return false;}
        dictionaries_=std::move(owner); // Retained before any child birth/callout.
    }
    RetailRendererTextureDictionaryFailure df;
    source_counted_=true; // 1A9E80 increments before default Dictionary allocation.
    if(!dictionaries_->construct_default(self,df)){dictionary_failure(f,df);return false;}
    if(!access(f)||!core.access(cf)){if(f.kind==RetailRendererTextureError::none){f.kind=RetailRendererTextureError::owner;f.operation="0408 default-dictionary publication readmission";}return false;}
    mipmap_requests_={};source_constructed_=true;return true;
}
bool NativeRetailRendererTextures::close_source_context(RetailRendererTextureFailure& f) {
    return close_source_context_internal(f, false);
}
bool NativeRetailRendererTextures::close_source_context_internal(RetailRendererTextureFailure& f, bool allow_expired_session) {
    f={};
    if(std::this_thread::get_id()!=thread_){f.kind=RetailRendererTextureError::wrong_thread;f.operation="0408 checked close thread affinity";return false;}
    if(retired_&&!source_counted_&&!retire_pending_)return true; // Known completed stage only.
    if(!access(f,allow_expired_session))return false;
    if(busy_||source_close_active_||context_birth_active_){f.kind=RetailRendererTextureError::reentrant;f.operation="0408 close during active Texture operation";return false;}
    for(const auto& rec:records_)if(rec->release_callout_active){f.kind=RetailRendererTextureError::reentrant;f.operation="0408 close during actual Raster callback";return false;}
    const auto session=session_.lock();const auto self=shared_from_this();
    source_closing_=true;source_close_active_=true;
    struct Guard{bool& active;~Guard(){active=false;}} guard{source_close_active_};
    if(dictionaries_) {
        RetailRendererTextureDictionaryFailure df;
        if(!dictionaries_->close_default_internal(df,allow_expired_session)){dictionary_failure(f,df);return false;}
    }
    // 1A9CC0 frees the arenas after ONE release of each DEFAULT member. It
    // does not destroy other referenced/unattached Texture rasters. Revoke
    // remaining native handles and release claims, preserving those Raster
    // objects for their real Raster owner. Logical aliases alone cannot block.
    finish_retire();return true;
}
std::shared_ptr<NativeRetailRendererTextureDictionaries> NativeRetailRendererTextures::dictionaries(
    RetailRendererTextureFailure& f) const noexcept {
    if(!access(f))return {};
    if(!source_constructed_||source_closing_||!dictionaries_){f.kind=RetailRendererTextureError::context_required;f.operation="actual0408 source context required";return {};}
    return dictionaries_;
}
std::optional<NativeRetailTextureHandle> NativeRetailRendererTextures::resolve_texture(
    std::string_view name,std::string_view mask,RetailRendererTextureFailure& f) noexcept {
    (void)mask; // Original constructor-installed find1A93B0 ignores mask.
    if(!access(f))return {};
    if(!source_constructed_||source_closing_||!dictionaries_){f.kind=RetailRendererTextureError::context_required;f.operation="Texture resolve requires actual0408 context";return {};}
    RetailRendererTextureDictionaryFailure df;
    auto found=dictionaries_->find_current_or_all(name,df);
    if(df.kind!=RetailRendererTextureDictionaryError::none){dictionary_failure(f,df);return {};}
    if(!found){if(f.kind==RetailRendererTextureError::none){
        f.kind=RetailRendererTextureError::not_found;f.operation="0408 default read1A92C0 returns no Texture";}return {};}
    if(!add_ref(*found,f))return {};return found;
}
std::optional<NativeRetailRendererTextures::MipmapRequests> NativeRetailRendererTextures::mipmap_requests(
    RetailRendererTextureFailure& f) const noexcept {if(!access(f))return {};return mipmap_requests_;}
bool NativeRetailRendererTextures::set_mipmap_requests(MipmapRequests value,RetailRendererTextureFailure& f) noexcept {
    if(!access(f))return false;mipmap_requests_=value;return true;
}

std::optional<std::uint32_t> NativeRetailRendererTextures::stream_payload_size(
    NativeRetailTextureHandle handle,RetailRendererTextureFailure& f) const noexcept {
    auto rec=validate(handle,f);if(!rec)return {};
    if(!source_constructed_||source_closing_){f.kind=RetailRendererTextureError::context_required;f.operation="TextureStreamSize requires actual0408 profile";return {};}
    const auto name=std::string_view(rec->name).substr(0,rec->name.find('\0'));
    const auto mask=std::string_view(rec->mask).substr(0,rec->mask.find('\0'));
    constexpr auto maximum=std::numeric_limits<std::uint32_t>::max();
    if(name.size()>maximum-4u||mask.size()>maximum-4u){f.kind=RetailRendererTextureError::reference_capacity;f.operation="Texture name exceeds source serialized width";return {};}
    const auto padded=[](std::size_t size){return (static_cast<std::uint32_t>(size)+4u)&~3u;};
    // Actual native0408 has no registered Texture extension callbacks. Source
    // 1A2E10 contributes zero in that profile. All additions retain u32 width.
    return padded(name.size())+padded(mask.size())+std::uint32_t{52};
}

// Core getters and checked0408 callbacks are supplied by the Core integration
// patch. No old unchecked retire/reset callback is valid for this source owner.
} // namespace mka::retail
