#pragma once
#include <memory>
#include <utility>
namespace mka::retail {
class NativeRetailRendererCore;
class NativeRetailHAnimHierarchy;
struct NativeRetailHAnimHierarchyLifetime;
class NativeRetailSkinResources;
struct NativeRetailSkinDataRecord;
struct NativeRetailSkinGeometryRecord;
struct NativeRetailSkinAtomicRecord;

// Borrowed HAnim identity. Only the actual hierarchy owner can mint a nonempty
// handle; the Skin plugin never manufactures a hierarchy or substitutes Frame*.
class NativeRetailSkinHierarchyHandle final {
public:
    NativeRetailSkinHierarchyHandle()noexcept=default;
    bool empty()const noexcept{return !assigned_;}
    bool same_identity(const NativeRetailSkinHierarchyHandle& x)const noexcept{
        return assigned_&&x.assigned_&&!lifetime_.owner_before(x.lifetime_)&&!x.lifetime_.owner_before(lifetime_);
    }
private:
    friend class NativeRetailHAnimHierarchy;
    friend class NativeRetailSkinResources;
    NativeRetailSkinHierarchyHandle(std::weak_ptr<const NativeRetailHAnimHierarchy> hierarchy,
        std::weak_ptr<NativeRetailHAnimHierarchyLifetime> lifetime,std::weak_ptr<NativeRetailRendererCore> core)noexcept
        :owner_(std::move(hierarchy)),lifetime_(std::move(lifetime)),core_(std::move(core)),assigned_(true){}
    std::weak_ptr<const NativeRetailHAnimHierarchy> owner_;
    std::weak_ptr<NativeRetailHAnimHierarchyLifetime> lifetime_;
    std::weak_ptr<NativeRetailRendererCore> core_;
    bool assigned_{};
};

#define MKA_SKIN_HANDLE(NAME, RECORD) \
class NAME final { \
public: \
    NAME()noexcept=default; \
    bool empty()const noexcept{return !assigned_;} \
    bool same_identity(const NAME& x)const noexcept{return assigned_&&x.assigned_&&!record_.owner_before(x.record_)&&!x.record_.owner_before(record_);} \
private: \
    friend class NativeRetailSkinResources; \
    NAME(std::weak_ptr<NativeRetailSkinResources> owner,std::weak_ptr<RECORD> record)noexcept:owner_(std::move(owner)),record_(std::move(record)),assigned_(true){} \
    std::weak_ptr<NativeRetailSkinResources> owner_; \
    std::weak_ptr<RECORD> record_; \
    bool assigned_{}; \
};
MKA_SKIN_HANDLE(NativeRetailSkinDataHandle,NativeRetailSkinDataRecord)
MKA_SKIN_HANDLE(NativeRetailSkinGeometryHandle,NativeRetailSkinGeometryRecord)
MKA_SKIN_HANDLE(NativeRetailSkinAtomicHandle,NativeRetailSkinAtomicRecord)
#undef MKA_SKIN_HANDLE

} // namespace mka::retail
