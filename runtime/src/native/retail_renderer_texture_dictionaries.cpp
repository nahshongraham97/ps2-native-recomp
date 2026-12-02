#include "mka/retail_renderer_texture_dictionaries.hpp"
#include "mka/retail_game_session.hpp"
#include "retail_main_control.hpp"
#include <algorithm>
#include <cstring>
#include <new>

namespace mka::retail {

namespace {

template<class T, class Create>
std::shared_ptr<T> heap_object(
    const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,
    RetailRendererTextureDictionaryFailure& f,
    Create create) noexcept {
    static_assert(alignof(T) <= 16);
    auto allocation = heap->allocate(sizeof(T), f.allocator);
    if (!allocation) {
        f.kind = RetailRendererTextureDictionaryError::allocator;
        f.operation = "0408 dictionary actual typed Permanent allocation";
        return {};
    }
    try {
        auto* object = create(allocation->data());
        return std::shared_ptr<T>(object, [heap, alloc = std::move(*allocation)](T* p) mutable {
            p->~T();
            alloc = memory::NativeAllocation{};
        });
    } catch (const std::bad_alloc&) {
        f.kind = RetailRendererTextureDictionaryError::allocation;
        f.operation = "0408 dictionary actual native ownership";
    } catch (...) {
        f.kind = RetailRendererTextureDictionaryError::native_exception;
        f.operation = "0408 dictionary native construction";
    }
    return {};
}

} // namespace

struct NativeRetailTextureDictionaryRecord final {
    std::string name;
    std::vector<NativeRetailTextureHandle> textures;
    bool close_active{false};
    bool is_current{false};
    bool destroying{false};
    bool retired{false};

    NativeRetailTextureDictionaryRecord() = default;
};

NativeRetailRendererTextureDictionaries::NativeRetailRendererTextureDictionaries(
    std::weak_ptr<NativeRetailGameSession> session,
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator)
    : session_(std::move(session)),
      allocator_(std::move(allocator)) {}

NativeRetailRendererTextureDictionaries::~NativeRetailRendererTextureDictionaries() {
    retire();
}

bool NativeRetailRendererTextureDictionaries::access(RetailRendererTextureDictionaryFailure& f, bool allow_expired_session) const noexcept {
    f = {};
    if (std::this_thread::get_id() != thread_) {
        f.kind = RetailRendererTextureDictionaryError::wrong_thread;
        f.operation = "0408 dictionary thread affinity check";
        return false;
    }
    if (retired_) {
        f.kind = RetailRendererTextureDictionaryError::retired;
        f.operation = "0408 dictionary dictionary service retired";
        return false;
    }
    auto session=session_.lock();
    RetailGameSessionFailure sf;
    if (!allow_expired_session) {
        if (!session || !session->validate_current_thread(sf)) {
            f.kind = RetailRendererTextureDictionaryError::owner;
            f.operation = "0408 dictionary session lifetime expired";
            return false;
        }
    } else if (session && !session->validate_current_thread(sf)) {
        f.kind = RetailRendererTextureDictionaryError::owner;
        f.operation = "0408 dictionary session lifetime expired";
        return false;
    }
    return true;
}

std::shared_ptr<NativeRetailTextureDictionaryRecord> NativeRetailRendererTextureDictionaries::validate(
    NativeRetailTextureDictionaryHandle handle,
    RetailRendererTextureDictionaryFailure& f,
    bool allow_expired_session) const noexcept {
    if (!access(f, allow_expired_session)) return {};
    if (handle.empty()) {
        f.kind = RetailRendererTextureDictionaryError::invalid_handle;
        f.operation = "0408 dictionary empty dictionary handle";
        return {};
    }
    auto owner = handle.owner_.lock();
    if (!owner || owner.get() != this) {
        f.kind = RetailRendererTextureDictionaryError::foreign_owner;
        f.operation = "0408 dictionary foreign dictionary owner";
        return {};
    }
    auto rec = handle.record_.lock();
    if (!rec || rec->retired) {
        f.kind = RetailRendererTextureDictionaryError::retired_dictionary;
        f.operation = "0408 dictionary retired dictionary handle";
        return {};
    }
    return rec;
}

std::shared_ptr<NativeRetailRendererTextureDictionaries> NativeRetailRendererTextureDictionaries::create(
    NativeRetailRendererCore& core,
    RetailRendererTextureDictionaryFailure& f) noexcept {
    RetailRendererCoreFailure cf;
    if (!core.access(cf)) {
        f.kind = RetailRendererTextureDictionaryError::owner;
        f.operation = "0408 dictionary core access refusal";
        return {};
    }
    auto allocator = core.allocator_;
    if (!allocator) {
        f.kind = RetailRendererTextureDictionaryError::allocator;
        f.operation = "0408 dictionary allocator missing";
        return {};
    }
    const auto session=core.session_.lock();
    RetailGameSessionFailure sf;
    const auto retained_core=session?session->renderer_core(sf):nullptr;
    if(!retained_core||retained_core.get()!=&core){f.kind=RetailRendererTextureDictionaryError::owner;f.operation="0408 metadata requires actual Session-owned Core";return {};}
    auto instance=heap_object<NativeRetailRendererTextureDictionaries>(allocator,f,[&](void* p){
        return new(p) NativeRetailRendererTextureDictionaries(session,allocator);
    });
    if(!instance || !core.access(cf)) {
        if(instance) {f.kind=RetailRendererTextureDictionaryError::owner;f.operation="dictionary birth Core readmission";}
        return {};
    }
    return instance;
}

std::optional<NativeRetailTextureDictionaryHandle> NativeRetailRendererTextureDictionaries::create_dictionary(
    RetailRendererTextureDictionaryDescription desc,
    RetailRendererTextureDictionaryFailure& f) noexcept {
    if (!access(f)) return {};
    if (busy_) {
        f.kind = RetailRendererTextureDictionaryError::reentrant;
        f.operation = "0408 dictionary reentrant dictionary creation";
        return {};
    }
    const auto session=session_.lock();
    const auto self=shared_from_this();
    busy_=true;
    struct Guard {NativeRetailRendererTextureDictionaries& owner;
        ~Guard(){owner.busy_=false;if(owner.retire_pending_)owner.finish_retire();}} guard{*this};
    auto rec=heap_object<NativeRetailTextureDictionaryRecord>(allocator_,f,[&](void* ptr){
        return ::new(ptr) NativeRetailTextureDictionaryRecord();
    });
    if(!rec || !access(f)) return {};
    rec->name=std::move(desc.name);
    NativeRetailTextureDictionaryHandle handle(self,rec);
    try {records_.push_back(rec);} catch(...) {
        f.kind=RetailRendererTextureDictionaryError::allocation;
        f.operation="dictionary record publication";return {};
    }
    if(!access(f)) {auto it=std::find(records_.begin(),records_.end(),rec);if(it!=records_.end())records_.erase(it);return {};}

    return handle;
}

bool NativeRetailRendererTextureDictionaries::destroy_dictionary(
    NativeRetailTextureDictionaryHandle handle, RetailRendererTextureDictionaryFailure& f) {
    return destroy_dictionary_internal(std::move(handle), f, false);
}
bool NativeRetailRendererTextureDictionaries::destroy_dictionary_internal(
    NativeRetailTextureDictionaryHandle handle, RetailRendererTextureDictionaryFailure& f, bool allow_expired_session) {
    if(!access(f,allow_expired_session))return false;
    auto rec=validate(handle,f,allow_expired_session);if(!rec)return false;
    if(busy_ || rec->close_active) {f.kind=RetailRendererTextureDictionaryError::reentrant;f.operation="dictionary cleanup already active";return false;}
    const auto session=session_.lock();const auto self=shared_from_this();
    const auto textures=textures_.lock();
    if(!rec->textures.empty()&&!textures) {f.kind=RetailRendererTextureDictionaryError::context_required;f.operation="dictionary Texture owner required";return false;}
    rec->destroying=true;rec->close_active=true;
    struct Guard{bool& active;~Guard(){active=false;}} guard{rec->close_active};
    if(current_record_==rec) {rec->is_current=false;current_record_.reset();current_handle_={};}
    // One source release per member, newest first. Do not pop before a real
    // last-reference Raster callback succeeds; MainReentry preserves this row.
    while(!rec->textures.empty()) {
        const auto texture=rec->textures.back();
        if(!textures->destroy_texture_internal(texture,f.texture,allow_expired_session)) {f.kind=RetailRendererTextureDictionaryError::texture;f.operation=f.texture.operation;return false;}
        if(!access(f,allow_expired_session)||rec->retired)return false;
        // Final-reference Texture cleanup can already unlink this exact member.
        auto it=std::find_if(rec->textures.begin(),rec->textures.end(),[&](const auto& x){return x.same_identity(texture);});
        if(it!=rec->textures.end())rec->textures.erase(it);
    }
    rec->retired=true;
    auto it=std::find(records_.begin(),records_.end(),rec);if(it!=records_.end())records_.erase(it);
    if(default_record_==rec){default_record_.reset();default_handle_={};}
    return true;
}

bool NativeRetailRendererTextureDictionaries::set_current_dictionary(
    NativeRetailTextureDictionaryHandle handle,
    RetailRendererTextureDictionaryFailure& f) noexcept {
    if (!access(f)) return false;
    if(busy_) {f.kind=RetailRendererTextureDictionaryError::reentrant;f.operation="dictionary selection during allocation";return false;}
    if (handle.empty()) {
        if (current_record_) current_record_->is_current = false;
        current_record_.reset();
        current_handle_ = {};
        return true;
    }
    auto rec = validate(handle, f);
    if (!rec) return false;
    if(rec->destroying){f.kind=RetailRendererTextureDictionaryError::closing;f.operation="select closing dictionary";return false;}
    if (current_record_) current_record_->is_current = false;
    current_record_ = rec;
    current_record_->is_current = true;
    current_handle_ = handle;
    return true;
}

NativeRetailTextureDictionaryHandle NativeRetailRendererTextureDictionaries::current_dictionary() const noexcept {
    if (retired_ || !current_record_ || current_record_->retired) {
        return {};
    }
    return current_handle_;
}

std::optional<RetailRendererTextureDictionaryObservation> NativeRetailRendererTextureDictionaries::observe(
    NativeRetailTextureDictionaryHandle dict_handle,
    RetailRendererTextureDictionaryFailure& f) const noexcept {
    if (!access(f)) return {};
    auto rec = validate(dict_handle, f);
    if (!rec) return {};

    try {
        const auto session=session_.lock();const auto self=shared_from_this();
        RetailRendererTextureDictionaryObservation obs;
        obs.name=rec->name;obs.is_current=rec==current_record_;obs.destroying=rec->destroying;
        if(!access(f))return {};
        if(rec->retired){f.kind=RetailRendererTextureDictionaryError::retired_dictionary;f.operation="dictionary retired during observation allocation";return {};}
        return obs;
    } catch(...) {f.kind=RetailRendererTextureDictionaryError::allocation;f.operation="dictionary observation copy";return {};}

}

std::size_t NativeRetailRendererTextureDictionaries::active_count() const noexcept {
    return records_.size();
}

void NativeRetailRendererTextureDictionaries::retire() noexcept {
    retired_=true;
    if(busy_){retire_pending_=true;return;}
    finish_retire();
}
void NativeRetailRendererTextureDictionaries::finish_retire() noexcept {
    retire_pending_=false;retired_=true;
    current_record_.reset();current_handle_={};default_record_.reset();default_handle_={};
    for(auto& rec:records_) {rec->retired=true;rec->textures.clear();}
    records_.clear();
}

bool NativeRetailRendererTextureDictionaries::construct_default(
    const std::shared_ptr<NativeRetailRendererTextures>& textures,RetailRendererTextureDictionaryFailure& f) {
    if(!access(f))return false;
    if(auto prior=textures_.lock();prior&&prior!=textures){f.kind=RetailRendererTextureDictionaryError::foreign_owner;f.operation="dictionary context belongs to another Texture service";return false;}
    textures_=textures;
    if(!default_record_) {
        auto handle=create_dictionary({},f);if(!handle)return false;
        default_record_=handle->record_.lock();default_handle_=*handle;
    }
    return set_current_dictionary(default_handle_,f);
}
bool NativeRetailRendererTextureDictionaries::close_default(RetailRendererTextureDictionaryFailure& f) {
    return close_default_internal(f, false);
}
bool NativeRetailRendererTextureDictionaries::close_default_internal(RetailRendererTextureDictionaryFailure& f, bool allow_expired_session) {
    if(!access(f,allow_expired_session))return false;
    if(default_record_)return destroy_dictionary_internal(default_handle_,f,allow_expired_session);
    return true; // Only the retained metadata's known-unborn/already-completed stage.
}
NativeRetailTextureDictionaryHandle NativeRetailRendererTextureDictionaries::default_dictionary() const noexcept {
    return retired_?NativeRetailTextureDictionaryHandle{}:default_handle_;
}
void NativeRetailRendererTextureDictionaries::unlink_final_texture(NativeRetailTextureHandle texture) noexcept {
    for(auto& rec:records_) {
        auto& rows=rec->textures;
        rows.erase(std::remove_if(rows.begin(),rows.end(),[&](const auto& x){return x.same_identity(texture);}),rows.end());
    }
}
bool NativeRetailRendererTextureDictionaries::add_texture(NativeRetailTextureDictionaryHandle dictionary,
    NativeRetailTextureHandle texture,RetailRendererTextureDictionaryFailure& f) noexcept {
    if(!access(f))return false;auto rec=validate(dictionary,f);if(!rec)return false;
    auto textures=textures_.lock();
    if(!textures||!textures->validate(texture,f.texture)){f.kind=RetailRendererTextureDictionaryError::texture;f.operation="dictionary requires a live same-context Texture";return false;}
    if(busy_||rec->destroying){f.kind=RetailRendererTextureDictionaryError::reentrant;f.operation="dictionary membership during mutation/close";return false;}
    // A cleanup callback must not extract another member from the source
    // dictionary whose foreach/release cursor is currently retained.
    for(const auto& from:records_)if(from->destroying&&std::any_of(from->textures.begin(),from->textures.end(),
        [&](const auto& row){return row.same_identity(texture);})) {
        f.kind=RetailRendererTextureDictionaryError::closing;
        f.operation="move Texture from closing source dictionary";return false;
    }
    const auto self=shared_from_this();const auto session=session_.lock();busy_=true;
    struct Guard {NativeRetailRendererTextureDictionaries& o;~Guard(){o.busy_=false;if(o.retire_pending_)o.finish_retire();}} guard{*this};
    try {rec->textures.reserve(rec->textures.size()+1);}catch(...){f.kind=RetailRendererTextureDictionaryError::allocation;f.operation="dictionary membership allocation";return false;}
    if(!access(f)||rec->retired||!textures->validate(texture,f.texture)) {if(f.kind==RetailRendererTextureDictionaryError::none){f.kind=RetailRendererTextureDictionaryError::texture;f.operation="dictionary membership post-allocation admission";}return false;}
    // Reserve first; moving an existing member is allocation-free and adds no ref.
    unlink_final_texture(texture);rec->textures.push_back(texture);return true;
}
bool NativeRetailRendererTextureDictionaries::remove_texture(NativeRetailTextureHandle texture,
    RetailRendererTextureDictionaryFailure& f) noexcept {
    if(!access(f))return false;
    auto textures=textures_.lock();if(!textures||!textures->validate(texture,f.texture)){f.kind=RetailRendererTextureDictionaryError::texture;f.operation="remove foreign or retired Texture";return false;}
    if(busy_){f.kind=RetailRendererTextureDictionaryError::reentrant;f.operation="dictionary mutation active";return false;}
    for(const auto& rec:records_)if(rec->destroying&&std::any_of(rec->textures.begin(),rec->textures.end(),[&](const auto& x){return x.same_identity(texture);})){
        f.kind=RetailRendererTextureDictionaryError::closing;f.operation="remove member from closing dictionary";return false;}
    unlink_final_texture(texture);return true;
}
std::optional<NativeRetailTextureDictionaryHandle> NativeRetailRendererTextureDictionaries::dictionary_of(
    NativeRetailTextureHandle texture,RetailRendererTextureDictionaryFailure& f) const noexcept {
    if(!access(f))return {};
    auto textures=textures_.lock();if(!textures||!textures->validate(texture,f.texture)){f.kind=RetailRendererTextureDictionaryError::texture;f.operation="dictionary query requires live Texture";return {};}
    for(const auto& rec:records_)for(const auto& row:rec->textures)if(row.same_identity(texture))
        return NativeRetailTextureDictionaryHandle(const_cast<NativeRetailRendererTextureDictionaries*>(this)->shared_from_this(),rec);
    return {};
}
std::optional<NativeRetailTextureHandle> NativeRetailRendererTextureDictionaries::find_texture(
    NativeRetailTextureDictionaryHandle dictionary,std::string_view name,RetailRendererTextureDictionaryFailure& f) const noexcept {
    if(!access(f))return {};auto rec=validate(dictionary,f);if(!rec)return {};
    if(rec->destroying){f.kind=RetailRendererTextureDictionaryError::closing;f.operation="find in closing dictionary";return {};}
    auto textures=textures_.lock();if(!textures){f.kind=RetailRendererTextureDictionaryError::context_required;f.operation="dictionary Texture context expired";return {};}
    for(auto it=rec->textures.rbegin();it!=rec->textures.rend();++it) {
        if(textures->name_matches(*it,name,f.texture))return *it;
        if(f.texture.kind!=RetailRendererTextureError::none){f.kind=RetailRendererTextureDictionaryError::texture;f.operation=f.texture.operation;return {};}
    }
    return {};
}
std::optional<NativeRetailTextureHandle> NativeRetailRendererTextureDictionaries::find_current_or_all(
    std::string_view name,RetailRendererTextureDictionaryFailure& f) const noexcept {
    if(!access(f))return {};
    if(current_record_)return find_texture(current_handle_,name,f);
    for(auto it=records_.rbegin();it!=records_.rend();++it) {
        auto found=find_texture(NativeRetailTextureDictionaryHandle(const_cast<NativeRetailRendererTextureDictionaries*>(this)->shared_from_this(),*it),name,f);
        if(found||f.kind!=RetailRendererTextureDictionaryError::none)return found;
    }
    return {};
}

// Core getter/diagnostic alias callbacks are integrated by the Core owner.
} // namespace mka::retail
