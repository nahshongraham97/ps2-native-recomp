#include "mka/retail_renderer_geometry.hpp"
#include "mka/retail_skin_resources.hpp"
#include "mka/retail_game_session.hpp"
#include "retail_main_control.hpp"
#include <algorithm>
#include <cstring>
#include <new>
#include <limits>

namespace mka::retail {

namespace {

struct NativeRetailGeometryObject {
    RetailRendererGeometryDescription desc{};
    std::size_t ref_count{1};
};

template<class T, class Create, class Readmit>
std::shared_ptr<T> heap_object(
    const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,
    RetailRendererGeometryFailure& f,
    Create create, Readmit readmit) noexcept {
    static_assert(alignof(T) <= 16);
    auto allocation = heap->allocate(sizeof(T), f.allocator);
    if (!allocation) {
        f.kind = RetailRendererGeometryError::allocator;
        f.operation = "040b actual typed Permanent allocation";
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
        f.kind = RetailRendererGeometryError::allocation;
        f.operation = "040b actual native ownership";
    } catch (...) {
        f.kind = RetailRendererGeometryError::native_exception;
        f.operation = "040b native construction";
    }
    return {};
}

// Existing module creation retains its caller's Core admission contract.
template<class T, class Create>
std::shared_ptr<T> heap_object(
    const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,
    RetailRendererGeometryFailure& failure, Create create) noexcept {
    return heap_object<T>(heap, failure, std::move(create), [] { return true; });
}

// Same-thread resource birth owns the store until publication/rollback. A
// retirement callout tombstones immediately and drains only after vector work.
struct StoreCreationGuard {
    bool& active;
    bool& retired;
    std::shared_ptr<NativeRetailRendererGeometry> owner;
    StoreCreationGuard(bool& flag, bool& tombstone,
        std::shared_ptr<NativeRetailRendererGeometry> retained) noexcept
        : active(flag), retired(tombstone), owner(std::move(retained)) { active = true; }
    ~StoreCreationGuard() { active = false; if (retired) owner->retire(); }
};

} // namespace

struct NativeRetailGeometryRecord final {
    std::shared_ptr<NativeRetailGeometryObject> geometry;
    std::weak_ptr<NativeRetailSkinResources> skin_owner;
    NativeRetailSkinGeometryHandle skin;
    bool has_specular_extension{false};
    NativeRetailSpecularGeometryValues specular;
    bool destroying{false};
    bool retired{false};

    NativeRetailGeometryRecord() = default;
};

NativeRetailRendererGeometry::NativeRetailRendererGeometry(
    std::weak_ptr<NativeRetailGameSession> session,
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator)
    : session_(std::move(session)),
      allocator_(std::move(allocator)) {}

NativeRetailRendererGeometry::~NativeRetailRendererGeometry() {
    retire();
}

bool NativeRetailRendererGeometry::access_owner(RetailRendererGeometryFailure& f) const noexcept {
    f = {};
    if (std::this_thread::get_id() != thread_) {
        f.kind = RetailRendererGeometryError::wrong_thread;
        f.operation = "040b geometry thread affinity check";
        return false;
    }
    const auto owner = session_.lock();
    RetailGameSessionFailure sf;
    if (!owner || !owner->validate_current_thread(sf)) {
        f.kind = RetailRendererGeometryError::owner;
        f.operation = "040b game session lifetime";
        return false;
    }
    if (retired_) {
        f.kind = RetailRendererGeometryError::retired;
        f.operation = "040b geometry module retired";
        return false;
    }
    return true;
}


bool NativeRetailRendererGeometry::access(RetailRendererGeometryFailure& f) const noexcept {
    if (!access_owner(f)) return false;
    if (private_store_creation_) {
        f.kind = RetailRendererGeometryError::reentrant;
        f.operation = "native Geometry store birth active";
        return false;
    }
    return true;
}

std::shared_ptr<NativeRetailGeometryRecord> NativeRetailRendererGeometry::validate(
    NativeRetailGeometryHandle handle,
    RetailRendererGeometryFailure& f) const noexcept {
    if (!access(f)) return {};
    if (handle.empty()) {
        f.kind = RetailRendererGeometryError::invalid_handle;
        f.operation = "040b empty geometry handle";
        return {};
    }
    if (handle.owner_.lock().get() != this) {
        f.kind = RetailRendererGeometryError::foreign_owner;
        f.operation = "040b foreign geometry owner";
        return {};
    }
    auto rec = handle.record_.lock();
    if (!rec || rec->retired || !rec->geometry) {
        f.kind = RetailRendererGeometryError::retired_geometry;
        f.operation = "040b retired geometry handle";
        return {};
    }
    return rec;
}

std::shared_ptr<NativeRetailRendererGeometry> NativeRetailRendererGeometry::create(
    NativeRetailRendererCore& core,
    RetailRendererGeometryFailure& f) noexcept {
    RetailRendererCoreFailure cf;
    if (!core.access(cf)) {
        f.kind = RetailRendererGeometryError::owner;
        f.operation = "040b core access refusal";
        return {};
    }
    if (!core.allocator_) {
        f.kind = RetailRendererGeometryError::allocator;
        f.operation = "040b allocator missing";
        return {};
    }
    auto module = heap_object<NativeRetailRendererGeometry>(
        core.allocator_, f,
        [&](void* p) {
            return new (p) NativeRetailRendererGeometry(core.session_, core.allocator_);
        });
    if (!module) {
        f.operation = "040b geometry module allocation";
        return {};
    }
    return module;
}

std::optional<NativeRetailGeometryHandle> NativeRetailRendererGeometry::create_geometry(
    RetailRendererGeometryFailure& f) noexcept {
    return create_geometry(RetailRendererGeometryDescription{}, f);
}

std::optional<NativeRetailGeometryHandle> NativeRetailRendererGeometry::create_geometry(
    RetailRendererGeometryDescription desc,
    RetailRendererGeometryFailure& f) noexcept {
    if (!access(f)) return {};
    const auto session = session_.lock();
    std::shared_ptr<NativeRetailRendererGeometry> self;
    try { self = shared_from_this(); }
    catch (...) {
        f.kind = RetailRendererGeometryError::owner;
        f.operation = "native Geometry store lacks shared lifetime owner";
        return {};
    }
    if (!session) {
        f.kind = RetailRendererGeometryError::owner;
        f.operation = "native Geometry store Session expired";
        return {};
    }
    StoreCreationGuard birth(private_store_creation_, retired_, self);
    const auto readmit = [&]() noexcept { return access_owner(f); };

    auto object = heap_object<NativeRetailGeometryObject>(
        allocator_, f, [&](void* address) {
            auto* result = new (address) NativeRetailGeometryObject();
            result->desc = desc;
            result->ref_count = 1;
            return result;
        }, readmit);
    if (!object) return {};
    auto rec = heap_object<NativeRetailGeometryRecord>(
        allocator_, f, [&](void* address) {
            auto* result = new (address) NativeRetailGeometryRecord();
            result->geometry = std::move(object);
            return result;
        }, readmit);
    if (!rec) return {};

    try {
        const auto maximum = records_.max_size();
        if (records_.size() == maximum) {
            f.kind = RetailRendererGeometryError::allocation;
            f.operation = "native Geometry record host capacity";
            return {};
        }
        if (records_.size() == records_.capacity()) {
            const auto next = records_.empty() ? 1 :
                records_.size() <= maximum / 2 ? records_.size() * 2 : maximum;
            records_.reserve(next);
            if (!readmit()) return {};
        }
        if (!readmit()) return {};
        auto installed=skin_resources(f);if(!installed)return {};
        auto specular_reg=specular_registered(f);if(!specular_reg)return {};
        if(*specular_reg){
            rec->has_specular_extension=true;
            initialize_specular_geometry_2dfa80(rec->specular);
        }
        const NativeRetailGeometryHandle handle(self,rec);
        if(*installed){
            auto plan=(*installed)->prepare_geometry_birth(self,handle,desc,f.skin);
            if(!plan){f.kind=RetailRendererGeometryError::skin;f.operation=f.skin.operation;return {};}
            if(!readmit())return {};
            rec->skin_owner=*installed;rec->skin=plan->handle();
            // Both containers were reserved before this paired publication.
            records_.push_back(rec);
            if(!plan->commit(f.skin)){records_.pop_back();f.kind=RetailRendererGeometryError::skin;f.operation=f.skin.operation;return {};}
        }else records_.push_back(rec);
    } catch (const std::bad_alloc&) {
        f.kind = RetailRendererGeometryError::allocation;
        f.operation = "native Geometry record retention allocation";
        return {};
    } catch (...) {
        f.kind = RetailRendererGeometryError::native_exception;
        f.operation = "native Geometry record retention exception";
        return {};
    }
    return NativeRetailGeometryHandle(self, rec);
}

bool NativeRetailRendererGeometry::destroy_geometry(
    NativeRetailGeometryHandle handle,
    RetailRendererGeometryFailure& f) noexcept {
    auto rec = validate(handle, f);
    if (!rec) return false;

    rec->destroying = true;
    if(auto skin=rec->skin_owner.lock())skin->retire_geometry_exact(rec->skin);
    if(rec->has_specular_extension){
        destroy_specular_geometry_2dfab0(rec->specular);
        rec->has_specular_extension=false;
    }
    rec->retired = true;
    rec->geometry.reset();

    records_.erase(
        std::remove_if(records_.begin(), records_.end(),
            [&](const std::shared_ptr<NativeRetailGeometryRecord>& r) {
                return !r || r->retired;
            }),
        records_.end());

    return true;
}

std::optional<std::size_t> NativeRetailRendererGeometry::add_ref(
    NativeRetailGeometryHandle handle,
    RetailRendererGeometryFailure& f) noexcept {
    auto rec = validate(handle, f);
    if (!rec) return {};
    if(rec->geometry->ref_count==std::numeric_limits<std::size_t>::max()){f.kind=RetailRendererGeometryError::ref_count_underflow;f.operation="native Geometry reference overflow";return {};}
    rec->geometry->ref_count += 1;
    return rec->geometry->ref_count;
}

bool NativeRetailRendererGeometry::release(
    NativeRetailGeometryHandle handle,
    RetailRendererGeometryFailure& f) noexcept {
    auto rec = validate(handle, f);
    if (!rec) return false;
    if (rec->geometry->ref_count <= 0) {
        f.kind = RetailRendererGeometryError::ref_count_underflow;
        f.operation = "040b release ref_count underflow";
        return false;
    }
    rec->geometry->ref_count -= 1;
    if (rec->geometry->ref_count == 0) {
        return destroy_geometry(handle, f);
    }
    return true;
}

std::optional<RetailRendererGeometryObservation> NativeRetailRendererGeometry::observe(
    NativeRetailGeometryHandle handle,
    RetailRendererGeometryFailure& f) const noexcept {
    auto rec = validate(handle, f);
    if (!rec) return {};

    RetailRendererGeometryObservation obs;
    obs.flags = rec->geometry->desc.flags;
    obs.num_triangles = rec->geometry->desc.num_triangles;
    obs.num_vertices = rec->geometry->desc.num_vertices;
    obs.ref_count = rec->geometry->ref_count;
    obs.destroying = rec->destroying;
    return obs;
}

std::optional<std::shared_ptr<NativeRetailSkinResources>> NativeRetailRendererGeometry::skin_resources(RetailRendererGeometryFailure& f)const noexcept {
    auto session=session_.lock();RetailGameSessionFailure sf;
    auto core=session?session->renderer_core(sf):nullptr;
    if(!core){f.kind=RetailRendererGeometryError::owner;f.operation="Geometry requires actual Session Core";return {};}
    RetailRendererCoreFailure cf;auto installed=core->skin_plugins_if_registered(cf);
    if(!installed){f.kind=RetailRendererGeometryError::owner;f.operation=cf.operation;return {};}
    if(!*installed)return std::shared_ptr<NativeRetailSkinResources>{};
    auto resources=(*installed)->resources(f.skin);
    if(!resources){f.kind=RetailRendererGeometryError::skin;f.operation=f.skin.operation;return {};}
    return resources;
}
std::optional<NativeRetailSkinGeometryHandle> NativeRetailRendererGeometry::skin_state(NativeRetailGeometryHandle handle,RetailRendererGeometryFailure& f)const noexcept {
    auto row=validate(handle,f);if(!row)return {};
    auto installed=skin_resources(f);if(!installed)return {};
    if(!*installed){if(!row->skin.empty()){f.kind=RetailRendererGeometryError::skin;f.operation="Geometry Skin state outlived its installed owner";return {};}return NativeRetailSkinGeometryHandle{};}
    if(row->skin.empty()||row->skin_owner.lock()!=*installed){f.kind=RetailRendererGeometryError::skin;f.operation="Actual Geometry was not born under this Skin service";return {};}
    return row->skin;
}
std::optional<std::size_t> NativeRetailRendererGeometry::read_skin(NativeRetailGeometryHandle handle,std::span<const std::byte> payload,bool compact,RetailRendererGeometryFailure& f)noexcept {
    auto state=skin_state(handle,f);if(!state)return {};
    auto owner=skin_resources(f);if(!owner)return {};
    if(!*owner||state->empty()){f.kind=RetailRendererGeometryError::skin;f.operation="Actual Skin reader is not installed on Geometry";return {};}
    const auto result=compact?(*owner)->read_compact_geometry(*state,payload,f.skin):(*owner)->read_geometry(*state,payload,f.skin);
    if(!result){f.kind=RetailRendererGeometryError::skin;f.operation=f.skin.operation;return {};}return result;
}
bool NativeRetailRendererGeometry::copy_skin(NativeRetailGeometryHandle destination,NativeRetailGeometryHandle source,RetailRendererGeometryFailure& f)noexcept {
    const auto dst=skin_state(destination,f);if(!dst)return false;
    const auto src=skin_state(source,f);if(!src)return false;
    auto owner=skin_resources(f);if(!owner)return false;
    if(!*owner)return dst->empty()&&src->empty();
    if(!(*owner)->copy_geometry_state(*dst,*src,f.skin)){f.kind=RetailRendererGeometryError::skin;f.operation=f.skin.operation;return false;}return true;
}

std::optional<bool> NativeRetailRendererGeometry::specular_registered(RetailRendererGeometryFailure& f) const noexcept {
    auto session = session_.lock();
    RetailGameSessionFailure sf;
    auto core = session ? session->renderer_core(sf) : nullptr;
    if (!core) {
        f.kind = RetailRendererGeometryError::owner;
        f.operation = "Geometry requires actual Session Core";
        return {};
    }
    RetailRendererCoreFailure cf;
    auto reg = core->specular_geometry_registered(cf);
    if (!reg) {
        f.kind = RetailRendererGeometryError::owner;
        f.operation = cf.operation;
        return {};
    }
    return *reg;
}

std::optional<NativeRetailSpecularGeometryValues> NativeRetailRendererGeometry::specular_state(
    NativeRetailGeometryHandle handle,
    RetailRendererGeometryFailure& f) const noexcept {
    auto row = validate(handle, f);
    if (!row) return {};
    auto reg = specular_registered(f);
    if (!reg) return {};
    if (!*reg) {
        f.kind = RetailRendererGeometryError::specular;
        f.operation = row->has_specular_extension
            ? "Geometry Specular 0x01FF state outlived registered Core plugin"
            : "0x01FF Geometry Specular plugin is not registered";
        return {};
    }
    if (!row->has_specular_extension) {
        f.kind = RetailRendererGeometryError::specular;
        f.operation = "Actual Geometry was not born under 0x01FF Specular registration";
        return {};
    }
    return row->specular;
}

bool NativeRetailRendererGeometry::set_specular_material_index(
    NativeRetailGeometryHandle handle,
    std::int32_t material_index,
    RetailRendererGeometryFailure& f) noexcept {
    auto row = validate(handle, f);
    if (!row) return false;
    auto reg = specular_registered(f);
    if (!reg) return false;
    if (!*reg || !row->has_specular_extension) {
        f.kind = RetailRendererGeometryError::specular;
        f.operation = "Actual Geometry lacks 0x01FF Specular extension";
        return false;
    }
    row->specular.material_index = material_index;
    return true;
}

bool NativeRetailRendererGeometry::copy_specular(
    NativeRetailGeometryHandle destination,
    NativeRetailGeometryHandle source,
    RetailRendererGeometryFailure& f) noexcept {
    auto dst = validate(destination, f);
    if (!dst) return false;
    auto src = validate(source, f);
    if (!src) return false;
    auto reg = specular_registered(f);
    if (!reg) return false;
    if (!*reg) {
        if (!dst->has_specular_extension && !src->has_specular_extension) return true;
        f.kind = RetailRendererGeometryError::specular;
        f.operation = "Geometry Specular 0x01FF copy without active Core registration";
        return false;
    }
    if (!dst->has_specular_extension || !src->has_specular_extension) {
        f.kind = RetailRendererGeometryError::specular;
        f.operation = "Geometry Specular 0x01FF copy requires both objects born under 0x01FF";
        return false;
    }
    copy_specular_geometry_2dfb00(dst->specular, src->specular);
    return true;
}

std::size_t NativeRetailRendererGeometry::active_count() const noexcept {
    if (retired_) return 0;
    return std::count_if(records_.begin(), records_.end(),
        [](const std::shared_ptr<NativeRetailGeometryRecord>& r) {
            return r && !r->retired && r->geometry;
        });
}

void NativeRetailRendererGeometry::retire() noexcept {
    retired_ = true;
    if (private_store_creation_) return;
    for (auto& r : records_) {
        if (r) {
            if(auto skin=r->skin_owner.lock())skin->retire_geometry_exact(r->skin);
            if(r->has_specular_extension){
                destroy_specular_geometry_2dfab0(r->specular);
                r->has_specular_extension=false;
            }
            r->retired = true;
            r->geometry.reset();
        }
    }
    records_.clear();
}

// ---------------------------------------------------------------------------
// NativeRetailRendererCore Integration
// ---------------------------------------------------------------------------

std::shared_ptr<NativeRetailRendererGeometry> NativeRetailRendererCore::geometry(
    RetailRendererCoreFailure& f) const noexcept {
    if (!access(f)) return {};
    if (!geometry_) {
        f.kind = RetailRendererCoreError::owner;
        f.operation = "040b geometry module not constructed";
        return {};
    }
    return geometry_;
}

std::optional<std::uint32_t> NativeRetailRendererCore::module_040b_count(
    RetailRendererCoreFailure& f) const noexcept {
    if (!access(f)) return {};
    return module_040b_count_.load(std::memory_order_relaxed);
}

namespace renderer_diagnostic {

bool construct_geometry(NativeRetailRendererCore& core, RetailRendererCoreFailure& f) {
    auto operation=core.begin_diagnostic_service(0x40b,f);
    if (!operation) return false;
    if (core.geometry_) {
        f.kind = RetailRendererCoreError::reentrant;
        f.operation = "diagnostic geometry owner already constructed";
        return false;
    }
    RetailRendererGeometryFailure gf;
    auto module = NativeRetailRendererGeometry::create(core, gf);
    if (!module) {
        f.kind = RetailRendererCoreError::allocation;
        f.operation = gf.operation ? gf.operation : "diagnostic geometry construction failure";
        return false;
    }
    core.geometry_ = std::move(module);
    core.module_040b_count_.fetch_add(1, std::memory_order_relaxed);
    return true;
}

void destroy_geometry(NativeRetailRendererCore& core) noexcept {
    if (core.geometry_) {
        core.geometry_->retire();
        core.geometry_.reset();
        core.module_040b_count_.fetch_sub(1, std::memory_order_relaxed);
    }
}

} // namespace renderer_diagnostic

} // namespace mka::retail
