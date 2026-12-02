#include "mka/retail_renderer_core.hpp"
#include "mka/retail_skin_plugins.hpp"
#include "mka/retail_game_session.hpp"
#include <new>
#include <utility>

namespace mka::retail {
namespace {
bool refuse(RetailRendererCoreFailure& f,RetailRendererCoreError kind,const char* operation)noexcept{
    f.kind=kind;f.operation=operation;return false;
}
struct Busy {bool& flag;explicit Busy(bool& value):flag(value){flag=true;}~Busy(){flag=false;}};
}
bool NativeRetailRendererCore::initialize_skin_plugins(RetailRendererCoreFailure& f)noexcept{
    if(!access(f))return false;
    const auto session=session_.lock();RetailGameSessionFailure sf;
    const auto self=session?session->renderer_core(sf):nullptr;
    if(!self||self.get()!=this)return refuse(f,RetailRendererCoreError::owner,"21A630 requires actual Session Core");
    if(busy_||initializing_||diagnostic_factory_active_||world_factory_active_||skin_factory_active_)
        return refuse(f,RetailRendererCoreError::reentrant,"21A630 registration preparation active");
    if(sealed_||construction_profile_==ConstructionProfile::diagnostic)
        return refuse(f,RetailRendererCoreError::registration_closed,"21A630 registration cannot change a constructed/diagnostic Core");
    if(skin_plugins_)return true;
    Busy guard(busy_);
    try{
        //21A630 invokes registration only. Stage all native ownership before
        // publication, rather than reproduce its unchecked negative offsets.
        constexpr RetailRendererPluginSpec spec{0x116,0};
        constexpr RetailRendererPluginCallbacks callbacks{
            renderer_required::construct_skin_plugin_0116,renderer_required::destroy_skin_plugin_0116};
        const auto count=entries_.size();auto next=entries_;next.reserve(count+1);
        auto owner=std::shared_ptr<NativeRetailSkinPlugins>(new NativeRetailSkinPlugins(session,self,allocator_));
        bool found{};
        for(const auto& row:next)if(row->spec_.id==spec.id){
            if(row->spec_!=spec||row->callbacks_.construct!=callbacks.construct||row->callbacks_.destroy!=callbacks.destroy)
                return refuse(f,RetailRendererCoreError::registration_closed,"21A630 conflicting native Skin callback identity");
            found=true;break;
        }
        if(!found){
            auto allocation=allocator_->allocate(sizeof(NativeRetailRendererPluginRegistration),f.allocator);
            if(!allocation)return refuse(f,RetailRendererCoreError::allocator,"21A630 native Skin registration allocation");
            auto* raw=new(allocation->data())NativeRetailRendererPluginRegistration(spec,callbacks);
            auto row=std::shared_ptr<NativeRetailRendererPluginRegistration>(raw,
                [heap=allocator_,allocation=std::move(*allocation)](auto* p)mutable{p->~NativeRetailRendererPluginRegistration();});
            if(!access(f))return false;next.push_back(std::move(row));
        }
        if(!access(f))return false;
        if(session->renderer_core(sf)!=self)return refuse(f,RetailRendererCoreError::owner,"21A630 actual Core identity changed during allocation");
        if(entries_.size()!=count||skin_plugins_||sealed_)
            return refuse(f,RetailRendererCoreError::reentrant,"21A630 registration changed during native allocation");
        entries_.swap(next);skin_plugins_=std::move(owner);return true;
    }catch(const std::bad_alloc&){return refuse(f,RetailRendererCoreError::allocation,"21A630 Skin ownership journal allocation");}
    catch(...){return refuse(f,RetailRendererCoreError::native_exception,"21A630 native Skin registration");}
}
std::optional<std::shared_ptr<NativeRetailSkinPlugins>> NativeRetailRendererCore::skin_plugins_if_registered(RetailRendererCoreFailure& f)const noexcept{
    if(!access(f))return {};return skin_plugins_;
}
std::shared_ptr<NativeRetailSkinPlugins> NativeRetailRendererCore::skin_plugins(RetailRendererCoreFailure& f)const noexcept{
    if(!access(f))return {};
    if(!skin_plugins_)refuse(f,RetailRendererCoreError::owner,"21A630 Skin is not registered");
    return skin_plugins_;
}
NativeRetailRendererCore::SourceSkinServiceLease::SourceSkinServiceLease(SourceSkinServiceLease&& other)noexcept
    :core_(std::exchange(other.core_,nullptr)),session_(std::move(other.session_)),retained_(std::move(other.retained_)){}
NativeRetailRendererCore::SourceSkinServiceLease::~SourceSkinServiceLease(){if(core_)core_->skin_factory_active_=false;}
std::optional<NativeRetailRendererCore::SourceSkinServiceLease> NativeRetailRendererCore::begin_skin_service(std::uint32_t id,RetailRendererCoreFailure& f)noexcept{
    if(!access(f))return {};
    const auto session=session_.lock();RetailGameSessionFailure sf;const auto self=session?session->renderer_core(sf):nullptr;
    if(!self||self.get()!=this||!skin_plugins_){refuse(f,RetailRendererCoreError::owner,"0116 source service requires actual Core/Skin owner");return {};}
    if(id!=0x116||construction_profile_!=ConstructionProfile::retail||!busy_||active_constructor_id_!=id||skin_factory_active_){
        refuse(f,RetailRendererCoreError::reentrant,"0116 source service requires matching active retail constructor");return {};
    }
    skin_factory_active_=true;return SourceSkinServiceLease(this,session,self);
}
} // namespace mka::retail
