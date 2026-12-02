#pragma once
#include "mka/retail_ssf_objects.hpp"

namespace mka::retail {
struct NativeRetailSsfObjectEngineLifetime;
enum class RetailSsfObjectStoreError {none,owner,wrong_thread,retired,reentrant,engine_required,allocation,allocator,native_exception,pending_cleanup};
struct RetailSsfObjectStoreFailure {
    RetailSsfObjectStoreError kind{};const char* operation{""};
    RetailRendererCoreFailure core{};
    RetailRendererAllocatorFailure allocator{};
    RetailSsfObjectFailure cleanup{};
};
struct RetailSsfObjectStoreObservation {
    bool engine_constructed{},closing{},pending_cleanup{};
    std::size_t live_atomics{},live_clumps{};
    RetailSsfObjectFailure last_cleanup_failure{};
};
// Actual Core0504 Atomic/Clump owner. Two typed native arenas have host
// capacity; source freelist sizes, pointers, flags and extension offsets are
// not runtime layouts. Every published SSF object belongs to this lifetime.
class NativeRetailSsfObjects final:public std::enable_shared_from_this<NativeRetailSsfObjects> {
public:
    ~NativeRetailSsfObjects();
    std::optional<RetailSsfObjectStoreObservation> observe(RetailSsfObjectStoreFailure&)const noexcept;
private:
    friend class NativeRetailRendererCore;
    friend class NativeRetailSsfAtomic;
    friend class NativeRetailSsfClump;
    friend bool renderer_required::construct_world_plugin_0504(NativeRetailRendererCore&,RetailRendererCoreFailure&);
    friend void renderer_required::destroy_world_plugin_0504(NativeRetailRendererCore&)noexcept;
    struct Engine;
    class Birth final {
    public:
        Birth(Birth&&)noexcept;
        ~Birth();
        Birth(const Birth&)=delete;
        bool publish(const std::shared_ptr<NativeRetailSsfAtomic>&,RetailSsfObjectStoreFailure&)noexcept;
        bool publish(const std::shared_ptr<NativeRetailSsfClump>&,RetailSsfObjectStoreFailure&)noexcept;
    private:
        friend class NativeRetailSsfObjects;
        Birth(std::shared_ptr<NativeRetailGameSession>,std::shared_ptr<NativeRetailRendererCore>,std::shared_ptr<NativeRetailSsfObjects>,bool)noexcept;
        std::shared_ptr<NativeRetailGameSession> session_;
        std::shared_ptr<NativeRetailRendererCore> core_;
        std::shared_ptr<NativeRetailSsfObjects> owner_;
        bool atomic_{},armed_{true},published_{};
    };
    NativeRetailSsfObjects(std::weak_ptr<NativeRetailGameSession>,std::weak_ptr<NativeRetailRendererCore>,
        std::shared_ptr<NativeRetailRendererAllocatorService>)noexcept;
    static std::shared_ptr<NativeRetailSsfObjects> create(const std::shared_ptr<NativeRetailGameSession>&,
        const std::shared_ptr<NativeRetailRendererCore>&,const std::shared_ptr<NativeRetailRendererAllocatorService>&,
        RetailSsfObjectStoreFailure&)noexcept;
    bool construct_engine(RetailSsfObjectStoreFailure&)noexcept;
    bool destroy_engine(RetailSsfObjectStoreFailure&)noexcept;
    bool retire(RetailSsfObjectStoreFailure&)noexcept;
    bool admit(RetailSsfObjectStoreFailure&,bool own_birth=false,bool constructor=false)const noexcept;
    std::optional<Birth> begin_birth(bool atomic,RetailSsfObjectStoreFailure&)noexcept;
    bool allow_retire(RetailSsfObjectStoreFailure&)const noexcept;
    void forget(NativeRetailSsfAtomic*)noexcept;
    void forget(NativeRetailSsfClump*)noexcept;
    std::weak_ptr<NativeRetailGameSession> session_;
    std::weak_ptr<NativeRetailRendererCore> core_;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator_;
    std::unique_ptr<Engine> engine_;
    std::shared_ptr<NativeRetailSsfObjectEngineLifetime> lifetime_;
    RetailSsfObjectFailure pending_failure_{};
    bool active_{true},busy_{},closing_{},pending_cleanup_{};
    const std::thread::id thread_{std::this_thread::get_id()};
};
} // namespace mka::retail
