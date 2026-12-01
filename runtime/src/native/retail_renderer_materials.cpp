#include "mka/retail_renderer_materials.hpp"
#include "mka/retail_game_session.hpp"
#include "retail_main_control.hpp"
#include <algorithm>
#include <cstring>
#include <new>

namespace mka::retail {

namespace {

template<class T, class Create, class Readmit>
std::shared_ptr<T> heap_object(
    const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,
    RetailRendererMaterialFailure& f,
    Create create, Readmit readmit) noexcept {
    static_assert(alignof(T) <= 16);
    auto allocation = heap->allocate(sizeof(T), f.allocator);
    if (!allocation) {
        f.kind = RetailRendererMaterialError::allocator;
        f.operation = "040a actual typed Permanent allocation";
        return {};
    }
    if (!readmit()) return {};
    try {
        auto* object = create(allocation->data());
        auto result = std::shared_ptr<T>(object, [heap, alloc = std::move(*allocation)](T* p) mutable {
            p->~T();
            alloc = memory::NativeAllocation{};
        });
        if (!readmit()) return {};
        return result;
    } catch (const std::bad_alloc&) {
        f.kind = RetailRendererMaterialError::allocation;
        f.operation = "040a actual native ownership";
    } catch (...) {
        f.kind = RetailRendererMaterialError::native_exception;
        f.operation = "040a native construction";
    }
    return {};
}

// Existing module creation retains its caller's Core admission contract.
template<class T, class Create>
std::shared_ptr<T> heap_object(
    const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,
    RetailRendererMaterialFailure& failure, Create create) noexcept {
    return heap_object<T>(heap, failure, std::move(create), [] { return true; });
}

// Same-thread resource birth owns the store until publication/rollback. A
// retirement callout tombstones immediately and drains only after vector work.
struct StoreCreationGuard {
    bool& active;
    bool& retired;
    std::shared_ptr<NativeRetailRendererMaterials> owner;
    StoreCreationGuard(bool& flag, bool& tombstone,
        std::shared_ptr<NativeRetailRendererMaterials> retained) noexcept
        : active(flag), retired(tombstone), owner(std::move(retained)) { active = true; }
    ~StoreCreationGuard() { active = false; if (retired) owner->retire(); }
};

} // namespace

struct NativeRetailMaterialRecord final {
    RetailRendererRgbaColor color{255, 255, 255, 255};
    RetailRendererSurfaceProperties surface{};
    NativeRetailTextureHandle texture{};
    std::int32_t ref_count{1};
    bool destroying{false};
    bool retired{false};

    NativeRetailMaterialRecord() = default;
};

NativeRetailRendererMaterials::NativeRetailRendererMaterials(
    std::weak_ptr<NativeRetailGameSession> session,
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator,
    std::shared_ptr<NativeRetailRendererTextures> textures)
    : session_(std::move(session)),
      allocator_(std::move(allocator)),
      textures_(std::move(textures)) {}

NativeRetailRendererMaterials::~NativeRetailRendererMaterials() {
    retire();
}

bool NativeRetailRendererMaterials::access_owner(RetailRendererMaterialFailure& f) const noexcept {
    f = {};
    if (std::this_thread::get_id() != thread_) {
        f.kind = RetailRendererMaterialError::wrong_thread;
        f.operation = "040a thread affinity check";
        return false;
    }
    if (retired_) {
        f.kind = RetailRendererMaterialError::retired;
        f.operation = "040a materials manager retired";
        return false;
    }
    auto session = session_.lock();
    RetailGameSessionFailure sf;
    if (!session || !session->validate_current_thread(sf)) {
        f.kind = RetailRendererMaterialError::owner;
        f.operation = "040a session lease invalid";
        return false;
    }
    return true;
}


bool NativeRetailRendererMaterials::access(RetailRendererMaterialFailure& f) const noexcept {
    if (!access_owner(f)) return false;
    if (private_store_creation_) {
        f.kind = RetailRendererMaterialError::reentrant;
        f.operation = "native Material store birth active";
        return false;
    }
    return true;
}

std::shared_ptr<NativeRetailMaterialRecord> NativeRetailRendererMaterials::validate(
    NativeRetailMaterialHandle handle,
    RetailRendererMaterialFailure& f) const noexcept {
    if (!access(f)) return {};
    if (handle.empty()) {
        f.kind = RetailRendererMaterialError::invalid_handle;
        f.operation = "040a empty material handle";
        return {};
    }
    auto owner = handle.owner_.lock();
    if (!owner || owner.get() != this) {
        f.kind = RetailRendererMaterialError::foreign_owner;
        f.operation = "040a foreign material owner";
        return {};
    }
    auto rec = handle.record_.lock();
    if (!rec || rec->retired) {
        f.kind = RetailRendererMaterialError::retired_material;
        f.operation = "040a retired material record";
        return {};
    }
    return rec;
}

std::shared_ptr<NativeRetailRendererMaterials> NativeRetailRendererMaterials::create(
    NativeRetailRendererCore& core,
    RetailRendererMaterialFailure& f) noexcept {
    f = {};
    RetailRendererCoreFailure core_failure;
    if (!core.access(core_failure)) {
        f.kind = core_failure.kind == RetailRendererCoreError::wrong_thread
            ? RetailRendererMaterialError::wrong_thread : RetailRendererMaterialError::owner;
        f.operation = "native Material manager requires actual Core access";
        return {};
    }
    const auto session = core.session_.lock();
    if (!session) {
        f.kind = RetailRendererMaterialError::owner;
        f.operation = "native Material manager Session expired";
        return {};
    }
    if (!core.allocator_) {
        f.kind = RetailRendererMaterialError::allocator;
        f.operation = "native Material manager allocator missing";
        return {};
    }
    // The real Permanent allocation and shared ownership control block both
    // participate in the existing failure-safe typed allocation helper.
    auto module = heap_object<NativeRetailRendererMaterials>(
        core.allocator_, f, [&](void* address) {
            return new (address) NativeRetailRendererMaterials(
                core.session_, core.allocator_, core.textures_);
        });
    if (!module) return {};
    if (!core.access(core_failure)) {
        module->retire();
        f.kind = RetailRendererMaterialError::owner;
        f.operation = "native Material manager Core changed during allocation";
        return {};
    }
    return module;
}

std::optional<NativeRetailMaterialHandle> NativeRetailRendererMaterials::create_material(
    RetailRendererMaterialFailure& f) noexcept {
    return create_material(RetailRendererMaterialDescription{}, f);
}

std::optional<NativeRetailMaterialHandle> NativeRetailRendererMaterials::create_material(
    RetailRendererMaterialDescription desc,
    RetailRendererMaterialFailure& f) noexcept {
    if (!access(f)) return {};
    const auto session = session_.lock();
    std::shared_ptr<NativeRetailRendererMaterials> self;
    try { self = shared_from_this(); }
    catch (...) {
        f.kind = RetailRendererMaterialError::owner;
        f.operation = "native Material store lacks shared lifetime owner";
        return {};
    }
    if (!session) {
        f.kind = RetailRendererMaterialError::owner;
        f.operation = "native Material store Session expired";
        return {};
    }
    StoreCreationGuard birth(private_store_creation_, retired_, self);
    const auto readmit = [&]() noexcept { return access_owner(f); };

    auto rec = heap_object<NativeRetailMaterialRecord>(
        allocator_, f, [](void* address) {
            return new (address) NativeRetailMaterialRecord();
        }, readmit);
    if (!rec) return {};
    rec->color = desc.color;
    rec->surface = desc.surface;
    rec->texture = desc.texture;
    rec->ref_count = 1;

    try {
        const auto maximum = records_.max_size();
        if (records_.size() == maximum) {
            f.kind = RetailRendererMaterialError::allocation;
            f.operation = "native Material record host capacity";
            return {};
        }
        if (records_.size() == records_.capacity()) {
            const auto next = records_.empty() ? 1 :
                records_.size() <= maximum / 2 ? records_.size() * 2 : maximum;
            records_.reserve(next);
            if (!readmit()) return {};
        }
        if (!readmit()) return {};
        // Reserved storage and shared_ptr copy do not allocate or call game code.
        records_.push_back(rec);
    } catch (const std::bad_alloc&) {
        f.kind = RetailRendererMaterialError::allocation;
        f.operation = "native Material record retention allocation";
        return {};
    } catch (...) {
        f.kind = RetailRendererMaterialError::native_exception;
        f.operation = "native Material record retention exception";
        return {};
    }
    return NativeRetailMaterialHandle(self, rec);
}

bool NativeRetailRendererMaterials::destroy_material(
    NativeRetailMaterialHandle handle,
    RetailRendererMaterialFailure& f) noexcept {
    if (!access(f)) return false;
    auto rec = validate(handle, f);
    if (!rec) return false;

    if (rec->destroying) return true;
    rec->destroying = true;

    auto it = std::find(records_.begin(), records_.end(), rec);
    if (it != records_.end()) {
        records_.erase(it);
    }

    rec->texture = NativeRetailTextureHandle{};
    rec->retired = true;
    return true;
}

std::optional<std::int32_t> NativeRetailRendererMaterials::add_ref(
    NativeRetailMaterialHandle handle,
    RetailRendererMaterialFailure& f) noexcept {
    if (!access(f)) return {};
    auto rec = validate(handle, f);
    if (!rec) return {};
    rec->ref_count++;
    return rec->ref_count;
}

bool NativeRetailRendererMaterials::release(
    NativeRetailMaterialHandle handle,
    RetailRendererMaterialFailure& f) noexcept {
    if (!access(f)) return false;
    auto rec = validate(handle, f);
    if (!rec) return false;
    if (rec->ref_count <= 0) {
        f.kind = RetailRendererMaterialError::ref_count_underflow;
        f.operation = "040a material ref count underflow";
        return false;
    }
    rec->ref_count--;
    if (rec->ref_count == 0) {
        return destroy_material(handle, f);
    }
    return true;
}

bool NativeRetailRendererMaterials::set_color(
    NativeRetailMaterialHandle handle,
    RetailRendererRgbaColor color,
    RetailRendererMaterialFailure& f) noexcept {
    if (!access(f)) return false;
    auto rec = validate(handle, f);
    if (!rec) return false;
    rec->color = color;
    return true;
}

std::optional<RetailRendererRgbaColor> NativeRetailRendererMaterials::get_color(
    NativeRetailMaterialHandle handle,
    RetailRendererMaterialFailure& f) const noexcept {
    if (!access(f)) return {};
    auto rec = validate(handle, f);
    if (!rec) return {};
    return rec->color;
}

bool NativeRetailRendererMaterials::set_surface_properties(
    NativeRetailMaterialHandle handle,
    RetailRendererSurfaceProperties surface,
    RetailRendererMaterialFailure& f) noexcept {
    if (!access(f)) return false;
    auto rec = validate(handle, f);
    if (!rec) return false;
    rec->surface = surface;
    return true;
}

std::optional<RetailRendererSurfaceProperties> NativeRetailRendererMaterials::get_surface_properties(
    NativeRetailMaterialHandle handle,
    RetailRendererMaterialFailure& f) const noexcept {
    if (!access(f)) return {};
    auto rec = validate(handle, f);
    if (!rec) return {};
    return rec->surface;
}

bool NativeRetailRendererMaterials::set_texture(
    NativeRetailMaterialHandle handle,
    NativeRetailTextureHandle texture,
    RetailRendererMaterialFailure& f) noexcept {
    if (!access(f)) return false;
    auto rec = validate(handle, f);
    if (!rec) return false;
    rec->texture = texture;
    return true;
}

std::optional<NativeRetailTextureHandle> NativeRetailRendererMaterials::get_texture(
    NativeRetailMaterialHandle handle,
    RetailRendererMaterialFailure& f) const noexcept {
    if (!access(f)) return {};
    auto rec = validate(handle, f);
    if (!rec) return {};
    return rec->texture;
}

std::optional<RetailRendererMaterialObservation> NativeRetailRendererMaterials::observe(
    NativeRetailMaterialHandle handle,
    RetailRendererMaterialFailure& f) const noexcept {
    if (!access(f)) return {};
    auto rec = validate(handle, f);
    if (!rec) return {};
    RetailRendererMaterialObservation obs;
    obs.color = rec->color;
    obs.surface = rec->surface;
    obs.ref_count = rec->ref_count;
    obs.has_texture = !rec->texture.empty();
    obs.destroying = rec->destroying;
    return obs;
}

std::size_t NativeRetailRendererMaterials::active_count() const noexcept {
    if (retired_) return 0;
    return records_.size();
}

void NativeRetailRendererMaterials::retire() noexcept {
    retired_ = true;
    if (private_store_creation_) return;
    for (auto& r : records_) {
        if (r) {
            r->retired = true;
            r->texture = NativeRetailTextureHandle{};
        }
    }
    records_.clear();
}

std::shared_ptr<NativeRetailRendererMaterials> NativeRetailRendererCore::materials(
    RetailRendererCoreFailure& f) const noexcept {
    if (!access(f)) return {};
    return materials_;
}

std::optional<std::uint32_t> NativeRetailRendererCore::module_040a_count(
    RetailRendererCoreFailure& f) const noexcept {
    if (!access(f)) return {};
    return module_040a_count_.load(std::memory_order_relaxed);
}

namespace renderer_diagnostic {

bool construct_materials(NativeRetailRendererCore& core, RetailRendererCoreFailure& f) {
    auto operation=core.begin_diagnostic_service(0x40a,f);
    if (!operation) return false;
    if (core.materials_) {
        f.kind = RetailRendererCoreError::reentrant;
        f.operation = "diagnostic material owner already constructed";
        return false;
    }
    RetailRendererMaterialFailure mf;
    auto owner = NativeRetailRendererMaterials::create(core, mf);
    if (!owner) {
        f.kind = RetailRendererCoreError::construction;
        f.operation = mf.operation ? mf.operation : "diagnostic material construction failure";
        return false;
    }
    core.materials_ = std::move(owner);
    core.module_040a_count_.fetch_add(1, std::memory_order_relaxed);
    return true;
}

void destroy_materials(NativeRetailRendererCore& core) noexcept {
    if (core.materials_) {
        core.materials_->retire();
        core.materials_.reset();
        core.module_040a_count_.fetch_sub(1, std::memory_order_relaxed);
    }
}

} // namespace renderer_diagnostic

} // namespace mka::retail
