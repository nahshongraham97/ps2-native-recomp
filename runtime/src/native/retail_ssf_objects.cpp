#include "mka/retail_ssf_objects.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_ssf_object_store.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <new>

namespace mka::retail {
namespace {
bool fail(RetailSsfObjectFailure& f,RetailSsfObjectError kind,const char* op)noexcept{f.kind=kind;f.operation=op;return false;}
bool owner(const std::shared_ptr<NativeRetailGameSession>& session,const std::shared_ptr<NativeRetailRendererCore>& core,
    RetailSsfObjectFailure& f)noexcept{
    RetailGameSessionFailure sf;
    return (session&&core&&core->same_session(session)&&session->renderer_core(sf)==core)||
        fail(f,RetailSsfObjectError::owner,"SSF source objects require the actual live Session Core");
}
bool geom_failure(RetailSsfObjectFailure& f)noexcept{return fail(f,RetailSsfObjectError::geometry,f.geometry.operation);}
bool skin_failure(RetailSsfObjectFailure& f)noexcept{return fail(f,RetailSsfObjectError::skin,f.skin.operation);}
bool frame_failure(RetailSsfObjectFailure& f)noexcept{return fail(f,RetailSsfObjectError::frame,f.frame.operation);}
bool store_failure(RetailSsfObjectFailure& f,const RetailSsfObjectStoreFailure& detail)noexcept{
    const auto kind=detail.kind==RetailSsfObjectStoreError::allocation||detail.kind==RetailSsfObjectStoreError::allocator?
        RetailSsfObjectError::allocation:detail.kind==RetailSsfObjectStoreError::reentrant?RetailSsfObjectError::reentrant:
        detail.kind==RetailSsfObjectStoreError::retired?RetailSsfObjectError::retired:
        detail.kind==RetailSsfObjectStoreError::pending_cleanup?RetailSsfObjectError::pending_cleanup:RetailSsfObjectError::owner;
    return fail(f,kind,detail.operation);
}
template<class T,class Make,class Readmit>std::shared_ptr<T> object(const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,
    RetailSsfObjectFailure& f,Make make,Readmit readmit)noexcept{
    static_assert(alignof(T)<=16);
    auto allocation=heap->allocate(sizeof(T),f.allocator);
    if(!allocation){fail(f,RetailSsfObjectError::allocation,"0504 actual typed object Permanent allocation");return {};}
    if(!readmit())return {};
    try{
        auto* value=make(allocation->data());
        auto result=std::shared_ptr<T>(value,[heap,owned=std::move(*allocation)](T* p)mutable{p->~T();owned=memory::NativeAllocation{};});
        if(!readmit())return {};return result;
    }catch(const std::bad_alloc&){fail(f,RetailSsfObjectError::allocation,"0504 typed object native ownership");}
    catch(...){fail(f,RetailSsfObjectError::native_exception,"0504 typed object native construction");}return {};
}
std::optional<bool> world_profile(const std::shared_ptr<NativeRetailRendererCore>& core,RetailSsfObjectFailure& f)noexcept{
    const auto installed=core->world_plugins_if_registered(f.core);
    if(!installed){fail(f,RetailSsfObjectError::owner,f.core.operation);return {};}
    return bool(*installed);
}
}
NativeRetailSsfGeometry::NativeRetailSsfGeometry(std::weak_ptr<NativeRetailGameSession> session,
    std::weak_ptr<NativeRetailRendererCore> core,std::shared_ptr<NativeRetailRendererGeometry> store,RetailSsfGeometryData&& mesh)noexcept
    :session_(std::move(session)),core_(std::move(core)),store_(std::move(store)),mesh_(std::move(mesh)){}
NativeRetailSsfGeometry::~NativeRetailSsfGeometry(){RetailSsfObjectFailure f;if(!retire(f))std::fprintf(stderr,"SSF Geometry cleanup refused: %s\n",f.operation);}
bool NativeRetailSsfGeometry::validate(RetailSsfObjectFailure& f)const noexcept{
    if(retired_||!owns_reference_)return fail(f,RetailSsfObjectError::retired,"SSF Geometry creator reference retired");
    return validate_backing(f);
}
bool NativeRetailSsfGeometry::validate_backing(RetailSsfObjectFailure& f)const noexcept{
    if(thread_!=std::this_thread::get_id())return fail(f,RetailSsfObjectError::wrong_thread,"SSF Geometry requires its owner thread");
    const auto session=session_.lock();const auto core=core_.lock();if(!owner(session,core,f))return false;
    if(core->geometry(f.core)!=store_)return fail(f,RetailSsfObjectError::owner,"SSF Geometry store identity changed");
    if(!store_->observe(geometry_,f.geometry))return geom_failure(f);return true;
}
std::shared_ptr<NativeRetailSsfGeometry> NativeRetailSsfGeometry::create(
    const std::shared_ptr<NativeRetailGameSession>& session_arg,const std::shared_ptr<NativeRetailRendererCore>& core_arg,
    const RetailSsfGeometryData& mesh,std::shared_ptr<NativeRetailSsfGeometry>& pending,RetailSsfObjectFailure& f)noexcept{
    const auto session=session_arg;const auto core=core_arg;
    f={};if(pending){fail(f,RetailSsfObjectError::owner,"SSF Geometry failed-cleanup output must be empty");return {};}
    if(!owner(session,core,f))return {};
    const auto registered_world=world_profile(core,f);if(!registered_world)return {};
    auto store=core->geometry(f.core);if(!store){fail(f,RetailSsfObjectError::owner,f.core.operation);return {};}
    const std::size_t vertices=mesh.is_native_ps2_vif?mesh.native_declared_vertex_count:mesh.vertices.size();
    const std::size_t triangles=mesh.is_native_ps2_vif?mesh.native_declared_triangle_count:mesh.triangles.size();
    if(!vertices||vertices>std::size_t(std::numeric_limits<std::int32_t>::max())||triangles>std::size_t(std::numeric_limits<std::int32_t>::max())){
        fail(f,RetailSsfObjectError::geometry,"SSF Geometry source counts do not fit the native description");return {};
    }
    std::shared_ptr<NativeRetailSsfGeometry> result;
    try{
        RetailSsfGeometryData copied=mesh;
        result=std::shared_ptr<NativeRetailSsfGeometry>(new NativeRetailSsfGeometry(session,core,store,std::move(copied)));
        result->draw_groups_.resize(mesh.materials.size());
        for(const auto& triangle:mesh.triangles){
            if(triangle.material>=result->draw_groups_.size()){fail(f,RetailSsfObjectError::geometry,"SSF source material group is out of range");return {};}
            for(const auto index:triangle.vertices){
                if(index>=mesh.vertices.size()){fail(f,RetailSsfObjectError::geometry,"SSF source triangle vertex is out of range");return {};}
                const auto& input=mesh.vertices[index];RetailWorldTriangleVertex vertex;
                const auto finite=[](RetailRendererPoint3 p){return std::isfinite(p.x)&&std::isfinite(p.y)&&std::isfinite(p.z);};
                if(!finite(input.position)||!finite(input.normal)||!std::isfinite(input.uv[0])||!std::isfinite(input.uv[1])){fail(f,RetailSsfObjectError::geometry,"SSF native mesh requires finite vertex attributes");return {};}
                for(float weight:input.bone_weights)if(!std::isfinite(weight)||weight<0){fail(f,RetailSsfObjectError::geometry,"SSF native mesh requires finite nonnegative skin weights");return {};}
                vertex.position=input.position;vertex.normal=input.normal;vertex.u=input.uv[0];vertex.v=input.uv[1];
                vertex.bone_indices=input.bone_indices;vertex.bone_weights=input.bone_weights;vertex.quantized_normal=input.quantized_normal;
                if(mesh.has_colors)vertex.stored_color=input.stored_color;
                for(unsigned i=0;i<4;++i)vertex.color[i]=mesh.has_colors?input.stored_color[i]/255.0f:1.0f;
                result->draw_groups_[triangle.material].push_back(vertex);
            }
        }
        if(!owner(session,core,f)||core->geometry(f.core)!=store){if(f.kind==RetailSsfObjectError::none)fail(f,RetailSsfObjectError::owner,"SSF Geometry store changed during native allocation");return {};}
        auto base=store->create_geometry({mesh.geometry_flags,static_cast<std::int32_t>(triangles),static_cast<std::int32_t>(vertices)},f.geometry);
        if(!base){geom_failure(f);return {};}
        result->geometry_=*base;result->owns_reference_=true;
        if(!mesh.geometry_skin_stream.empty()){
            const auto consumed=store->read_skin(*base,mesh.geometry_skin_stream,false,f.geometry);
            if(!consumed||*consumed!=mesh.geometry_skin_stream.size()){
                if(!consumed)geom_failure(f);else fail(f,RetailSsfObjectError::skin,"21A060 Geometry Skin reader must consume its bounded callback payload");
                RetailSsfObjectFailure cleanup;if(!result->retire(cleanup))pending=result;return {};
            }
        }
        if(!mesh.compact_skin_stream.empty()){
            const auto consumed=store->read_skin(*base,mesh.compact_skin_stream,true,f.geometry);
            if(!consumed||*consumed!=mesh.compact_skin_stream.size()){
                if(!consumed)geom_failure(f);else fail(f,RetailSsfObjectError::skin,"22AEB0 compact Skin reader must consume its exact bounded payload");
                RetailSsfObjectFailure cleanup;if(!result->retire(cleanup))pending=result;return {};
            }
        }
        if(!result->validate(f)){RetailSsfObjectFailure cleanup;if(!result->retire(cleanup))pending=result;return {};}
        return result;
    }catch(const std::bad_alloc&){fail(f,RetailSsfObjectError::allocation,"SSF Geometry native mesh ownership allocation");}
    catch(...){fail(f,RetailSsfObjectError::native_exception,"SSF Geometry native construction");}
    if(result){RetailSsfObjectFailure cleanup;if(!result->retire(cleanup))pending=result;}return {};
}
bool NativeRetailSsfGeometry::retire(RetailSsfObjectFailure& f)noexcept{
    f={};if(retired_)return true;
    if(thread_!=std::this_thread::get_id())return fail(f,RetailSsfObjectError::wrong_thread,"SSF Geometry cleanup requires its owner thread");
    const auto session_lease=session_.lock();const auto core_lease=core_.lock();
    if(owns_reference_){
        // Exact owned handle only. An already-retired module has already drained
        // its objects; a different live record is never found by numeric ID.
        if(!store_->release(geometry_,f.geometry)&&f.geometry.kind!=RetailRendererGeometryError::retired&&
            f.geometry.kind!=RetailRendererGeometryError::retired_geometry)return geom_failure(f);
        owns_reference_=false;
    }
    instance_cache_.reset();
    retired_=true;return true;
}
NativeRetailSsfAtomic::NativeRetailSsfAtomic(std::weak_ptr<NativeRetailGameSession> session,std::weak_ptr<NativeRetailRendererCore> core,
    std::shared_ptr<NativeRetailRendererFrames> frames,std::shared_ptr<NativeRetailSsfGeometry> geometry,std::uint32_t flags)noexcept
    :session_(session),core_(std::move(core)),frames_(std::move(frames)),geometry_(std::move(geometry)),frame_link_(session),flags_(flags&0xffu){}
NativeRetailSsfAtomic::~NativeRetailSsfAtomic(){RetailSsfObjectFailure f;if(!retire(f))std::fprintf(stderr,"SSF Atomic cleanup refused: %s\n",f.operation);}
bool NativeRetailSsfAtomic::validate(RetailSsfObjectFailure& f,bool own_draw)const noexcept{
    if(thread_!=std::this_thread::get_id())return fail(f,RetailSsfObjectError::wrong_thread,"SSF Atomic requires its owner thread");
    if(retired_)return fail(f,RetailSsfObjectError::retired,"SSF Atomic owner retired");
    if(registered_&&engine_lifetime_.expired())return fail(f,RetailSsfObjectError::retired,"SSF Atomic0504 engine lifetime retired");
    if(busy_&&!own_draw)return fail(f,RetailSsfObjectError::reentrant,"SSF Atomic operation already in progress");
    const auto session=session_.lock();const auto core=core_.lock();if(!owner(session,core,f))return false;
    if(core->frames(f.core)!=frames_)return fail(f,RetailSsfObjectError::owner,"SSF Atomic Frame service identity changed");
    if(!geometry_||!geometry_->validate_backing(f))return false;
    if(world_context_&&!world_context_->validate(f.world_service))return fail(f,RetailSsfObjectError::owner,f.world_service.operation);
    if(source_world_assigned_)return fail(f,RetailSsfObjectError::owner,"SSF Atomic nonnull World/sector ties require their actual native BSP owner");
    if(clump_assigned_){const auto parent=clump_.lock();if(!parent||parent->closing_||parent->closed_)return fail(f,RetailSsfObjectError::retired,"SSF Atomic Clump owner is retiring");}
    if(!frame_link_.frame_.empty()&&!frames_->object_frame(frame_link_,f.frame))return frame_failure(f);
    if(!skin_.empty()&&!skin_owner_->observe_atomic(skin_,f.skin))return skin_failure(f);
    return true;
}
std::shared_ptr<NativeRetailSsfAtomic> NativeRetailSsfAtomic::create(
    const std::shared_ptr<NativeRetailGameSession>& session_arg,const std::shared_ptr<NativeRetailRendererCore>& core_arg,
    std::shared_ptr<NativeRetailSsfGeometry> geometry,NativeRetailRendererFrameHandle frame,std::uint32_t flags,
    std::span<const std::byte> legacy,std::optional<std::array<std::uint32_t,2>> rights,
    std::shared_ptr<NativeRetailSsfAtomic>& pending,RetailSsfObjectFailure& f)noexcept{
    const auto session=session_arg;const auto core=core_arg;
    f={};if(pending){fail(f,RetailSsfObjectError::owner,"SSF Atomic failed-cleanup output must be empty");return {};}
    //1A2D90 skips a truly unregistered ID. This owner cannot infer another
    // module's installed rights callback from the serialized number alone.
    if(rights&&(*rights)[0]!=0x116u){fail(f,RetailSsfObjectError::unsupported_rights,"SSF Atomic non-Skin rights require their actual registered native dispatcher");return {};}
    if(!owner(session,core,f))return {};
    const auto registered_world=world_profile(core,f);if(!registered_world)return {};
    std::shared_ptr<NativeRetailWorldObjectServices> world_service;
    if(*registered_world){world_service=core->world_object_services(f.core);if(!world_service){fail(f,RetailSsfObjectError::owner,f.core.operation);return {};}}
    if(!geometry){fail(f,RetailSsfObjectError::owner,"SSF Atomic requires an actual Geometry owner");return {};}
    if(!geometry->validate_backing(f))return {};
    if(geometry->mesh_.morph_count!=1||geometry->mesh_.source_morph_bounds.size()!=1){
        fail(f,RetailSsfObjectError::geometry,"SSF Atomic multi-morph/cache preparation requires its actual native morph controller");return {};
    }
    if(geometry->core_.lock()!=core){fail(f,RetailSsfObjectError::owner,"SSF Atomic and Geometry require the same actual Core");return {};}
    auto frames=core->frames(f.core);if(!frames){fail(f,RetailSsfObjectError::owner,f.core.operation);return {};}
    if(!frame.empty()&&!frames->observe(frame,f.frame)){frame_failure(f);return {};}
    auto object_store=core->ssf_objects(f.core);if(!object_store){fail(f,RetailSsfObjectError::owner,f.core.operation);return {};}
    RetailSsfObjectStoreFailure store_detail;auto birth=object_store->begin_birth(true,store_detail);
    if(!birth){store_failure(f,store_detail);return {};}
    std::shared_ptr<NativeRetailSsfAtomic> result;
    const auto rollback=[&]{if(result){RetailSsfObjectFailure cleanup;if(!result->retire(cleanup))pending=result;}};
    try{
        const auto readmit=[&]{if(!object_store->admit(store_detail,true))return store_failure(f,store_detail);return owner(session,core,f);};
        result=object<NativeRetailSsfAtomic>(object_store->allocator_,f,[&](void* p){return new(p)NativeRetailSsfAtomic(session,core,frames,geometry,flags);},readmit);
        if(!result)return {};
        result->frame_link_.self_=std::shared_ptr<NativeRetailRendererFrameObjectLink>(result,&result->frame_link_);
        result->frame_link_.synchronizer_=result;result->frame_link_.synchronizer_assigned_=true;
        if(world_service){
            result->world_context_=world_service->birth_context(f.world_service);
            if(!result->world_context_){fail(f,RetailSsfObjectError::owner,f.world_service.operation);rollback();return {};}
        }
        if(!owner(session,core,f)||!geometry->validate_backing(f)||core->frames(f.core)!=frames){if(f.kind==RetailSsfObjectError::none)fail(f,RetailSsfObjectError::owner,"SSF Atomic native owners changed during allocation");return {};}
        auto installed=core->skin_plugins_if_registered(f.core);if(!installed){fail(f,RetailSsfObjectError::owner,f.core.operation);rollback();return {};}
        if(*installed){
            result->skin_owner_=(*installed)->resources(f.skin);if(!result->skin_owner_){skin_failure(f);rollback();return {};}
            //1C9AC0 invokes the Skin constructor before22B7B0 assigns Frame
            // and Geometry. Its initial hierarchy and Geometry relation are null.
            auto atomic=result->skin_owner_->create_atomic_state({},f.skin);if(!atomic){skin_failure(f);rollback();return {};}
            result->skin_=*atomic;
        }else if(!legacy.empty()||(rights&&(*rights)[0]==0x116u)){
            fail(f,RetailSsfObjectError::skin,"actual0116 Atomic stream callback requires its constructed Core Skin service");rollback();return {};
        }
        if(!frames->set_object_frame(result->frame_link_,frame,f.frame)){frame_failure(f);rollback();return {};}
        //1C9BE0 adds the new Geometry reference before publishing the relation.
        if(!geometry->store_->add_ref(geometry->geometry_,f.geometry)){geom_failure(f);rollback();return {};}
        result->owns_geometry_reference_=true;
        if(result->skin_owner_){
            auto state=geometry->store_->skin_state(geometry->geometry_,f.geometry);if(!state||state->empty()){geom_failure(f);rollback();return {};}
            if(!result->skin_owner_->set_atomic_geometry(result->skin_,*state,f.skin)){skin_failure(f);rollback();return {};}
            if(!legacy.empty()){
                const auto consumed=result->skin_owner_->read_atomic(result->skin_,legacy,f.skin);
                if(!consumed||(*consumed!=legacy.size()&&*consumed!=4)){if(!consumed)skin_failure(f);else fail(f,RetailSsfObjectError::skin,"legacy Skin Atomic physical reader consumption differs");rollback();return {};}
            }
            // Generic reader invokes ALWAYS even when no Skin chunk occurred.
            if(!result->skin_owner_->post_stream(result->skin_,f.skin)){skin_failure(f);rollback();return {};}
            if(rights&&(*rights)[0]==0x116u&&!result->skin_owner_->rights(result->skin_,(*rights)[1],f.skin)){skin_failure(f);rollback();return {};}
        }
        //1D6330's actual ALWAYS branch: exactly one morph implies no per-Atomic
        // instancing cache, regardless of a nonnull decoded BINMESH header.
        result->instance_cache_.reset();
        if(!result->validate(f)){rollback();return {};}
        if(!birth->publish(result,store_detail)){store_failure(f,store_detail);rollback();return {};}
        return result;
    }catch(const std::bad_alloc&){fail(f,RetailSsfObjectError::allocation,"SSF Atomic native ownership allocation");}
    catch(...){fail(f,RetailSsfObjectError::native_exception,"SSF Atomic native construction");}
    rollback();return {};
}
std::optional<RetailSsfAtomicObservation> NativeRetailSsfAtomic::observe(RetailSsfObjectFailure& f)const noexcept{
    f={};const auto keep=weak_from_this().lock();if(!keep||!validate(f))return {};
    return RetailSsfAtomicObservation{geometry_->geometry_,frame_link_.frame_,skin_,flags_,local_center_,local_radius_,local_bounds_dirty_,frame_bounds_dirty_,
        world_context_?std::optional<std::uint16_t>(world_context_->atomic_stale_serial()):std::nullopt,bool(instance_cache_)};
}
bool NativeRetailSsfAtomic::synchronize_frame_object(RetailRendererFrameFailure& f)noexcept{
    //1A8CF0 invokes object+10 while the actual Frames synchronization guard
    // owns the hierarchy. This narrow one-morph handler never reenters Frames,
    // allocates, calls game code, invents a World association or builds ties.
    RetailSsfObjectFailure detail;const auto keep=weak_from_this().lock();
    const auto session=session_.lock();const auto core=core_.lock();
    const auto refuse=[&](const char* op){f.kind=RetailRendererFrameError::synchronization_required;f.operation=op;return false;};
    if(!keep||retired_||busy_||thread_!=std::this_thread::get_id())return refuse("SSF Atomic synchronization requires its live native owner");
    if(registered_&&engine_lifetime_.expired())return refuse("SSF Atomic0504 engine lifetime retired before synchronization");
    if(!owner(session,core,detail)||!geometry_->validate_backing(detail))return refuse(detail.operation);
    if(world_context_&&!world_context_->validate(detail.world_service))return refuse(detail.world_service.operation);
    if(source_world_assigned_)return refuse("SSF Atomic nonnull World/sector tie synchronization requires its actual BSP owner");
    const auto& mesh=geometry_->mesh_;
    if(mesh.morph_count!=1||mesh.source_morph_bounds.size()!=1)return refuse("SSF Atomic multi-morph synchronization requires its actual morph controller");
    //1C91C0 ->1C9370 equal source morph indices0/0 copies first sphere words;
    // no interpolation or floating arithmetic is performed in this branch.
    if(local_bounds_dirty_){local_center_=mesh.source_morph_bounds[0].center;local_radius_=mesh.source_morph_bounds[0].radius;local_bounds_dirty_=false;}
    frame_bounds_dirty_=true;return true;
}
bool NativeRetailSsfAtomic::set_hierarchy(NativeRetailSkinHierarchyHandle hierarchy,RetailSsfObjectFailure& f)noexcept{
    f={};const auto keep=weak_from_this().lock();if(!keep||!validate(f))return false;
    if(skin_.empty())return fail(f,RetailSsfObjectError::skin,"21A720 requires the actual installed Atomic Skin state");
    if(!skin_owner_->set_atomic_hierarchy(skin_,hierarchy,f.skin))return skin_failure(f);return true;
}
bool NativeRetailSsfAtomic::copy_skin_from(const NativeRetailSsfAtomic& source,RetailSsfObjectFailure& f)noexcept{
    f={};const auto keep=weak_from_this().lock();const auto other=source.weak_from_this().lock();
    if(!keep||!other||!validate(f)||!source.validate(f))return false;
    if(skin_owner_!=source.skin_owner_)return fail(f,RetailSsfObjectError::owner,"Atomic copy requires the same installed Skin service");
    if(skin_.empty()&&source.skin_.empty())return true;
    if(!skin_owner_->copy_atomic_state(skin_,source.skin_,f.skin))return skin_failure(f);return true;
}
bool NativeRetailSsfAtomic::set_frame(NativeRetailRendererFrameHandle frame,RetailSsfObjectFailure& f)noexcept{
    f={};const auto keep=weak_from_this().lock();if(!keep||!validate(f))return false;
    if(!frames_->set_object_frame(frame_link_,frame,f.frame))return frame_failure(f);
    frame_bounds_dirty_=true;return true;
}
NativeRetailSsfAtomic::Draw::Draw(std::shared_ptr<NativeRetailSsfAtomic> owner,std::shared_ptr<NativeRetailGameSession> session,
    std::shared_ptr<NativeRetailRendererCore> core,NativeRetailRendererFrameHandle frame,std::span<const RetailWorldTriangleVertex> vertices,bool requires_skin_pose)noexcept
    :owner_(std::move(owner)),session_(std::move(session)),core_(std::move(core)),frame_(frame),vertices_(vertices),requires_skin_pose_(requires_skin_pose){}
NativeRetailSsfAtomic::Draw::Draw(Draw&& other)noexcept:owner_(std::move(other.owner_)),session_(std::move(other.session_)),core_(std::move(other.core_)),
    frame_(other.frame_),vertices_(other.vertices_),requires_skin_pose_(other.requires_skin_pose_),armed_(std::exchange(other.armed_,false)){}
NativeRetailSsfAtomic::Draw::~Draw(){if(armed_)owner_->busy_=false;}
bool NativeRetailSsfAtomic::Draw::validate(RetailSsfObjectFailure& f)const noexcept{
    f={};if(!armed_||!owner_)return fail(f,RetailSsfObjectError::owner,"SSF draw lease has been moved or released");
    if(!owner_->validate(f,true))return false;
    const auto current=owner_->skin_pose_requirement(f);if(!current)return false;
    if(*current!=requires_skin_pose_)return fail(f,RetailSsfObjectError::skin,"SSF draw Skin binding requirement changed during CPU input borrow");
    return true;
}
std::optional<bool> NativeRetailSsfAtomic::skin_pose_requirement(RetailSsfObjectFailure& f)const noexcept{
    // The actual installed Atomic relation and Geometry binding are the only
    // authority. Decoded mesh.skin and diagnostic scene palettes are not.
    if(skin_.empty())return false;
    if(!skin_owner_){fail(f,RetailSsfObjectError::skin,"SSF Atomic Skin state requires its actual resource owner");return {};}
    const auto atomic=skin_owner_->observe_atomic(skin_,f.skin);
    if(!atomic){skin_failure(f);return {};}
    if(atomic->geometry.empty())return false;
    const auto geometry=skin_owner_->observe_geometry(atomic->geometry,f.skin);
    if(!geometry){skin_failure(f);return {};}
    return !geometry->binding.empty();
}
std::optional<NativeRetailSsfAtomic::Draw> NativeRetailSsfAtomic::begin_draw(std::size_t material,RetailSsfObjectFailure& f)noexcept{
    f={};const auto keep=weak_from_this().lock();const auto session=session_.lock();const auto core=core_.lock();
    if(!keep||!validate(f))return {};
    if(frame_link_.frame_.empty()){fail(f,RetailSsfObjectError::frame,"SSF Atomic draw requires its actual Frame");return {};}
    if(material>=geometry_->draw_groups_.size()){fail(f,RetailSsfObjectError::geometry,"SSF Atomic draw material group is out of range");return {};}
    const auto requires_pose=skin_pose_requirement(f);if(!requires_pose)return {};
    busy_=true;return Draw(keep,session,core,frame_link_.frame_,geometry_->draw_groups_[material],*requires_pose);
}
bool NativeRetailSsfAtomic::retire(RetailSsfObjectFailure& f)noexcept{
    f={};if(retired_)return true;
    const auto self=weak_from_this().lock();const auto object_store=object_store_.lock();
    if(thread_!=std::this_thread::get_id())return fail(f,RetailSsfObjectError::wrong_thread,"SSF Atomic cleanup requires its owner thread");
    if(busy_)return fail(f,RetailSsfObjectError::reentrant,"SSF Atomic cleanup already in progress");
    RetailSsfObjectStoreFailure store_detail;if(registered_&&object_store&&!object_store->allow_retire(store_detail))return store_failure(f,store_detail);
    if(clump_assigned_){const auto parent=clump_.lock();if(!parent||!parent->closing_)return fail(f,RetailSsfObjectError::owner,"1CA140 detach a live Clump member before independent Atomic destruction");}
    const auto session_lease=session_.lock();const auto core_lease=core_.lock();
    busy_=true;struct Reset{bool& b;~Reset(){b=false;}} reset{busy_};
    //1C9CB0: extension destructors first, Geometry reference second, generic
    // Frame membership last. Completed effects are journalled for exact retry.
    if(!skin_.empty()){
        if(!skin_owner_->destroy_atomic_state(skin_,f.skin)&&f.skin.kind!=RetailSkinPluginError::retired)return skin_failure(f);
        skin_={};
    }
    if(owns_geometry_reference_){
        if(!geometry_->store_->release(geometry_->geometry_,f.geometry)&&f.geometry.kind!=RetailRendererGeometryError::retired&&
            f.geometry.kind!=RetailRendererGeometryError::retired_geometry)return geom_failure(f);
        owns_geometry_reference_=false;
    }
    instance_cache_.reset();
    frames_->release_object_link(frame_link_);
    clump_.reset();clump_assigned_=false;
    retired_=true;registered_=false;if(object_store)object_store->forget(this);return true;
}
NativeRetailSsfClump::NativeRetailSsfClump(std::weak_ptr<NativeRetailGameSession> session,std::weak_ptr<NativeRetailRendererCore> core,
    std::shared_ptr<NativeRetailRendererFrames> frames)noexcept:session_(std::move(session)),core_(std::move(core)),frames_(std::move(frames)){}
NativeRetailSsfClump::~NativeRetailSsfClump(){RetailSsfObjectFailure f;if(!retire(f))std::fprintf(stderr,"SSF Clump cleanup refused: %s\n",f.operation);}
bool NativeRetailSsfClump::validate(RetailSsfObjectFailure& f)const noexcept{
    if(thread_!=std::this_thread::get_id())return fail(f,RetailSsfObjectError::wrong_thread,"SSF Clump requires its owner thread");
    if(closing_||closed_)return fail(f,RetailSsfObjectError::retired,"SSF Clump retirement has begun");
    if(registered_&&engine_lifetime_.expired())return fail(f,RetailSsfObjectError::retired,"SSF Clump0504 engine lifetime retired");
    if(busy_)return fail(f,RetailSsfObjectError::reentrant,"SSF Clump operation already in progress");
    const auto session=session_.lock();const auto core=core_.lock();if(!owner(session,core,f))return false;
    if(core->frames(f.core)!=frames_)return fail(f,RetailSsfObjectError::owner,"SSF Clump Frame service identity changed");
    if(world_context_&&!world_context_->validate(f.world_service))return fail(f,RetailSsfObjectError::owner,f.world_service.operation);
    if(!root_.empty()&&!frames_->observe(root_,f.frame))return frame_failure(f);
    return true;
}
std::shared_ptr<NativeRetailSsfClump> NativeRetailSsfClump::create(
    const std::shared_ptr<NativeRetailGameSession>& session_arg,const std::shared_ptr<NativeRetailRendererCore>& core_arg,
    NativeRetailRendererFrameHandle root,std::vector<NativeRetailRendererFrameHandle>& journal,
    std::uint32_t lights,std::uint32_t cameras,RetailSsfObjectFailure& f)noexcept{
    f={};const auto session=session_arg;const auto core=core_arg;
    if(!owner(session,core,f))return {};
    if(lights||cameras){fail(f,RetailSsfObjectError::owner,"SSF Clump Light/Camera producers require their actual typed owners");return {};}
    auto frames=core->frames(f.core);if(!frames){fail(f,RetailSsfObjectError::owner,f.core.operation);return {};}
    if(root.empty()||journal.empty()){fail(f,RetailSsfObjectError::frame,"SSF Clump requires its actual owned source Frame graph");return {};}
    const auto registered=world_profile(core,f);if(!registered)return {};
    std::shared_ptr<NativeRetailWorldObjectServices> service;
    if(*registered){service=core->world_object_services(f.core);if(!service){fail(f,RetailSsfObjectError::owner,f.core.operation);return {};}}
    const auto preflight=[&]()->bool{
        if(!owner(session,core,f)||core->frames(f.core)!=frames)return fail(f,RetailSsfObjectError::owner,"SSF Clump Frame owner changed");
        bool found_root=false;
        for(std::size_t i=0;i<journal.size();++i){
            const auto observed=frames->observe(journal[i],f.frame);if(!observed)return frame_failure(f);
            found_root=found_root||journal[i].same_identity(root);
            for(std::size_t j=0;j<i;++j)if(journal[j].same_identity(journal[i]))return fail(f,RetailSsfObjectError::frame,"SSF Clump Frame ownership contains a duplicate");
            for(std::size_t j=i;j<journal.size();++j)if(observed->parent.same_identity(journal[j]))return fail(f,RetailSsfObjectError::frame,"SSF Clump Frame ownership must be parent-before-child");
        }
        return found_root||fail(f,RetailSsfObjectError::frame,"SSF Clump root is not in its actual ownership graph");
    };
    if(!preflight())return {};
    auto object_store=core->ssf_objects(f.core);if(!object_store){fail(f,RetailSsfObjectError::owner,f.core.operation);return {};}
    RetailSsfObjectStoreFailure store_detail;auto birth=object_store->begin_birth(false,store_detail);
    if(!birth){store_failure(f,store_detail);return {};}
    try{
        const auto readmit=[&]{if(!object_store->admit(store_detail,true))return store_failure(f,store_detail);return owner(session,core,f);};
        auto result=object<NativeRetailSsfClump>(object_store->allocator_,f,[&](void* p){return new(p)NativeRetailSsfClump(session,core,frames);},readmit);
        if(!result)return {};
        if(service){
            result->world_context_=service->birth_context(f.world_service);
            if(!result->world_context_){fail(f,RetailSsfObjectError::owner,f.world_service.operation);return {};}
            if(result->world_context_->captured_clump_context()!=RetailWorldClumpCapturedContext::source_null){fail(f,RetailSsfObjectError::owner,"SSF Clump nonnull captured context requires its actual producer/consumer");return {};}
        }
        if(!preflight()||!result->validate(f))return {};
        // No allocation or callout follows the ownership transfer.
        result->root_=root;result->frame_graph_.swap(journal);
        if(!birth->publish(result,store_detail)){result->frame_graph_.swap(journal);result->root_={};store_failure(f,store_detail);return {};}
        return result;
    }catch(const std::bad_alloc&){fail(f,RetailSsfObjectError::allocation,"SSF Clump native ownership allocation");}
    catch(...){fail(f,RetailSsfObjectError::native_exception,"SSF Clump native construction");}return {};
}
std::optional<RetailSsfClumpObservation> NativeRetailSsfClump::observe(RetailSsfObjectFailure& f)const noexcept{
    f={};const auto keep=weak_from_this().lock();if(!keep||!validate(f))return {};
    return RetailSsfClumpObservation{root_,atomics_.size(),frame_graph_.size(),
        world_context_?std::optional<RetailWorldClumpCapturedContext>(world_context_->captured_clump_context()):std::nullopt};
}
bool NativeRetailSsfClump::append_atomic(const std::shared_ptr<NativeRetailSsfAtomic>& atomic_arg,RetailSsfObjectFailure& f)noexcept{
    f={};const auto keep=weak_from_this().lock();const auto session=session_.lock();const auto core=core_.lock();
    const auto atomic=atomic_arg;
    if(!atomic)return fail(f,RetailSsfObjectError::owner,"SSF Clump append requires an actual Atomic owner");
    if(!keep||!validate(f)||!atomic->validate(f))return false;
    if(atomic->core_.lock()!=core||atomic->clump_assigned_)return fail(f,RetailSsfObjectError::owner,"1CA110 Atomic already belongs to a Clump or another Core");
    busy_=true;struct Reset{bool& flag;~Reset(){flag=false;}} reset{busy_};
    try{
        atomics_.reserve(atomics_.size()+1);
        if(closing_||!owner(session,core,f)||!atomic->validate(f)){if(f.kind==RetailSsfObjectError::none)fail(f,RetailSsfObjectError::retired,"SSF Clump retired during child allocation");return false;}
        if(world_context_&&!world_context_->validate(f.world_service))return fail(f,RetailSsfObjectError::owner,f.world_service.operation);
        atomics_.push_back(atomic);atomic->clump_=keep;atomic->clump_assigned_=true;return true;
    }catch(const std::bad_alloc&){return fail(f,RetailSsfObjectError::allocation,"SSF Clump native child ownership allocation");}
    catch(...){return fail(f,RetailSsfObjectError::native_exception,"SSF Clump native child ownership");}
}
bool NativeRetailSsfClump::detach_atomic(const std::shared_ptr<NativeRetailSsfAtomic>& atomic,RetailSsfObjectFailure& f)noexcept{
    f={};const auto keep=weak_from_this().lock();if(!keep||!validate(f))return false;
    if(!atomic||!atomic->clump_assigned_||atomic->clump_.lock().get()!=this)return fail(f,RetailSsfObjectError::owner,"1CA140 requires the exact Clump/Atomic membership");
    const auto found=std::find(atomics_.begin(),atomics_.end(),atomic);
    if(found==atomics_.end())return fail(f,RetailSsfObjectError::owner,"Clump child identity is absent from its actual owner");
    atomic->clump_.reset();atomic->clump_assigned_=false;atomics_.erase(found);return true;
}
bool NativeRetailSsfClump::retire(RetailSsfObjectFailure& f)noexcept{
    f={};if(closed_)return true;
    const auto self=weak_from_this().lock();const auto object_store=object_store_.lock();
    if(thread_!=std::this_thread::get_id())return fail(f,RetailSsfObjectError::wrong_thread,"SSF Clump cleanup requires its owner thread");
    closing_=true;
    if(busy_)return fail(f,RetailSsfObjectError::reentrant,"SSF Clump cleanup waits for active native publication");
    RetailSsfObjectStoreFailure store_detail;if(registered_&&object_store&&!object_store->allow_retire(store_detail))return store_failure(f,store_detail);
    const auto session=session_.lock();const auto core=core_.lock();busy_=true;struct Reset{bool& flag;~Reset(){flag=false;}} reset{busy_};
    //1CE660 is an actual identity dtor. Base1C9FC0 then destroys the head
    // Atomic repeatedly:1CA110 head insertion is reverse native vector order.
    while(!atomics_.empty()){if(!atomics_.back()->retire(f))return false;atomics_.pop_back();}
    // The decoder admits zero Light/Camera records, so these are genuinely
    // empty child groups. Owned Frame handles stay journalled on any refusal.
    while(!frame_graph_.empty()){
        if(!frames_->destroy_leaf(frame_graph_.back(),f.frame)&&f.frame.kind!=RetailRendererFrameError::retired&&
            f.frame.kind!=RetailRendererFrameError::retired_frame)return frame_failure(f);
        frame_graph_.pop_back();
    }
    root_={};world_context_.reset();closed_=true;registered_=false;if(object_store)object_store->forget(this);return true;
}
} // namespace mka::retail
