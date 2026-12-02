#include "mka/retail_skin_resources.hpp"
#include "mka/retail_game_session.hpp"
#include <algorithm>
#include <bit>
#include <limits>
#include <new>

namespace mka::retail {
static_assert(sizeof(float)==4&&std::numeric_limits<float>::is_iec559);
struct NativeRetailSkinDataRecord {
    RetailSkinBindingDescription binding;
    std::vector<RetailSkinPreparedVertex> prepared;
    std::weak_ptr<NativeRetailSkinGeometryRecord> parent;
    bool alive{true};
};
struct NativeRetailSkinGeometryRecord {
    NativeRetailGeometryHandle base;
    std::shared_ptr<NativeRetailSkinDataRecord> binding;
    std::size_t vertices{};
    bool native{},alive{true};
};
struct NativeRetailSkinAtomicRecord {
    NativeRetailSkinGeometryHandle geometry;
    NativeRetailSkinHierarchyHandle hierarchy;
    bool alive{true};
};
namespace {
bool fail(RetailSkinPluginFailure& f,RetailSkinPluginError kind,const char* operation,std::size_t offset=0)noexcept{
    f.kind=kind;f.operation=operation;f.offset=offset;return false;
}
template<class T,class Make,class Readmit>
std::shared_ptr<T> object(const std::shared_ptr<NativeRetailRendererAllocatorService>& heap,
    RetailSkinPluginFailure& f,Make make,Readmit readmit)noexcept{
    static_assert(alignof(T)<=16);
    auto allocation=heap->allocate(sizeof(T),f.allocator);
    if(!allocation){fail(f,RetailSkinPluginError::allocator,"Skin typed native allocation");return {};}
    if(!readmit())return {};
    try{
        auto* raw=make(allocation->data());
        auto result=std::shared_ptr<T>(raw,[heap,allocation=std::move(*allocation)](T* p)mutable{p->~T();});
        if(!readmit())return {};return result;
    }catch(const std::bad_alloc&){fail(f,RetailSkinPluginError::allocation,"Skin native ownership allocation");}
    catch(...){fail(f,RetailSkinPluginError::native_exception,"Skin native object construction");}
    return {};
}
template<class T>void erase(std::vector<std::shared_ptr<T>>& rows,const std::shared_ptr<T>& row)noexcept{
    rows.erase(std::remove(rows.begin(),rows.end(),row),rows.end());
}
bool add(std::size_t& value,std::size_t more)noexcept{
    if(more>std::numeric_limits<std::size_t>::max()-value)return false;value+=more;return true;
}
bool product(std::size_t a,std::size_t b,std::size_t& out)noexcept{
    if(a&&b>std::numeric_limits<std::size_t>::max()/a)return false;out=a*b;return true;
}
//2198F0 examines raw weight words, including -0. It scans only the suffix
// beginning at the largest prefix already seen in an earlier vertex.
void derive_metadata(RetailSkinBindingDescription& b){
    b.maximum_weights=1;
    for(const auto& vertex:b.vertices){
        while(b.maximum_weights<4&&std::bit_cast<std::uint32_t>(vertex.weights[b.maximum_weights])!=0)
            ++b.maximum_weights;
        if(b.maximum_weights==4)break;
    }
    b.used_bones.clear();
    for(const auto& vertex:b.vertices)for(std::size_t i=0;i<b.maximum_weights;++i){
        if(std::bit_cast<std::uint32_t>(vertex.weights[i])==0)continue;
        if(std::find(b.used_bones.begin(),b.used_bones.end(),vertex.bones[i])==b.used_bones.end())b.used_bones.push_back(vertex.bones[i]);
    }
}
bool valid(const RetailSkinBindingDescription& b,RetailSkinPluginFailure& f)noexcept{
    if((!b.native_geometry||!b.vertices.empty())&&(b.maximum_weights>4||b.vertices.size()!=b.vertex_count))
        return fail(f,RetailSkinPluginError::data,"Skin non-native vertex/influence extent");
    for(const auto bone:b.used_bones)if(bone>=b.inverse_bind_matrices.size())return fail(f,RetailSkinPluginError::data,"Skin used bone exceeds matrix extent");
    if(!b.split.mesh_entries.empty()){
        if(b.split.bone_remap.size()!=b.inverse_bind_matrices.size())return fail(f,RetailSkinPluginError::data,"Skin split remap extent");
    }else if(!b.split.bone_remap.empty()||!b.split.run_entries.empty())return fail(f,RetailSkinPluginError::data,"Skin split arrays have no mesh owner");
    for(const auto& vertex:b.vertices)for(std::size_t i=0;i<4;++i){
        // Source zero tests in21AA50 flush exponent-zero weights. Prefix/
        // used-bone derivation above deliberately uses a different raw test.
        const auto bits=std::bit_cast<std::uint32_t>(vertex.weights[i]);
        if((i==0||(bits&0x7f800000u)!=0)&&vertex.bones[i]>=b.inverse_bind_matrices.size())
            return fail(f,RetailSkinPluginError::data,"Skin vertex bone exceeds matrix extent");
    }
    return true;
}
void prepare(const RetailSkinBindingDescription& b,std::vector<RetailSkinPreparedVertex>& output,
    std::array<std::size_t,4>& counts){
    output.clear();counts={};if(b.native_geometry)return;
    output.resize(b.vertices.size());
    for(std::size_t v=0;v<b.vertices.size();++v){
        std::size_t secondary{};
        for(std::size_t i=0;i<4;++i){
            const auto& input=b.vertices[v];const auto bits=std::bit_cast<std::uint32_t>(input.weights[i]);
            const bool present=i==0||(bits&0x7f800000u)!=0;
            auto& target=output[v].influences[i];target.bone=input.bones[i];target.present=present;
            if(present){
                // Split bone refs and source weight quantization into native
                // semantic fields. No packed VU address is retained. The
                // byte-index255 carry into weight bit10 is source-observable.
                const auto palette=b.split.mesh_entries.empty()?input.bones[i]:std::size_t(b.split.bone_remap[input.bones[i]]);
                const auto carry=palette==255?0x400u:0u;
                target.weight=std::bit_cast<float>((bits&0xfffffc00u)|carry);
                if(i)++secondary;
            }else target.weight=0.0f;
        }
        ++counts[secondary];
    }
}
struct Rejected{};
struct Reader {
    std::span<const std::byte> bytes;RetailSkinPluginFailure& failure;std::size_t at{};
    void need(std::size_t size){if(at>bytes.size()||size>bytes.size()-at){fail(failure,RetailSkinPluginError::range,"Skin stream truncated",at);throw Rejected{};}}
    std::uint32_t word(){need(4);std::uint32_t value{};for(unsigned i=0;i<4;++i)value|=std::to_integer<std::uint32_t>(bytes[at+i])<<(8*i);at+=4;return value;}
    std::uint8_t byte(){need(1);return std::to_integer<std::uint8_t>(bytes[at++]);}
    void skip(std::size_t size){need(size);at+=size;}
    float scalar(){return std::bit_cast<float>(word());}
    void matrix(std::array<float,16>& matrix){for(auto& value:matrix)value=scalar();}
    void reject(RetailSkinPluginError kind,const char* operation){fail(failure,kind,operation,at);throw Rejected{};}
    void native_struct(){
        for(;;){
            const auto id=word(),size=word(),stamp=word();need(size);
            const auto version=(stamp&0xffff0000u)?((stamp>>14&0x3ff00u)+0x30000u)|(stamp>>16&0x3fu):stamp<<8;
            if(id==1){if(version<0x34000u||version>0x36003u)reject(RetailSkinPluginError::version,"Skin native struct version");bytes=bytes.first(at+size);return;}
            skip(size);
        }
    }
    void split(RetailSkinBindingDescription& b){
        const auto limit=word(),meshes=word(),runs=word();
        if(std::bit_cast<std::int32_t>(meshes)<=0)return; //219680 signed BLEZ: consume headers, preserve fresh zero state.
        b.split.bone_limit=limit;
        std::size_t required=b.inverse_bind_matrices.size(),pairs{};
        if(!product(meshes,2,pairs)||!add(required,pairs)||!product(runs,2,pairs)||!add(required,pairs))reject(RetailSkinPluginError::range,"Skin split extent overflow");
        need(required);b.split.bone_remap.resize(b.inverse_bind_matrices.size());
        for(auto& value:b.split.bone_remap)value=byte();
        b.split.mesh_entries.resize(meshes);b.split.run_entries.resize(runs);
        for(auto& pair:b.split.mesh_entries)for(auto& value:pair)value=byte();
        for(auto& pair:b.split.run_entries)for(auto& value:pair)value=byte();
    }
};
RetailSkinBindingDescription decode(Reader& r,bool native,std::size_t vertices,bool atomic,bool compact=false){
    RetailSkinBindingDescription b;b.native_geometry=native;b.vertex_count=vertices;
    std::size_t bones{};bool legacy=atomic;
    if(native){r.native_struct();if(r.word()!=4)r.reject(RetailSkinPluginError::data,"Skin native platform format");}
    const auto packed=r.word();
    if(atomic)bones=packed;
    else {bones=packed&255u;b.maximum_weights=packed>>16&255u;legacy=!native&&b.maximum_weights==0;}
    const auto used=legacy?std::size_t{0}:std::size_t(packed>>8&255u);
    std::size_t extent{};if(!product(bones,64,extent))r.reject(RetailSkinPluginError::range,"Skin matrix extent overflow");
    if(!add(extent,used))r.reject(RetailSkinPluginError::range,"Skin used-bone extent overflow");
    std::size_t vertex_bytes{};
    if(!native&&(!product(vertices,20,vertex_bytes)||!add(extent,vertex_bytes)))r.reject(RetailSkinPluginError::range,"Skin vertex extent overflow");
    if(legacy){std::size_t skips{};if(!product(bones,atomic?12:4,skips)||!add(extent,skips)||!add(extent,atomic?4:0))r.reject(RetailSkinPluginError::range,"Skin legacy extent overflow");}
    r.need(extent);
    if(!legacy){b.used_bones.resize(used);for(auto& bone:b.used_bones)bone=r.byte();}
    if(atomic)r.skip(4);
    if(!native){
        b.vertices.resize(vertices);
        for(auto& vertex:b.vertices){const auto indices=r.word();for(unsigned i=0;i<4;++i)vertex.bones[i]=indices>>(8*i)&255u;}
        for(auto& vertex:b.vertices)for(auto& weight:vertex.weights)weight=r.scalar();
    }
    b.inverse_bind_matrices.resize(bones);
    for(auto& matrix:b.inverse_bind_matrices){if(legacy)r.skip(atomic?12:4);r.matrix(matrix);}
    if(native)for(auto& count:b.vertices_by_secondary_influences)count=r.word();
    if(!legacy&&!compact)r.split(b);else if(legacy)derive_metadata(b);
    return b;
}
}

struct NativeRetailSkinResources::Operation {
    NativeRetailSkinResources& owner;
    explicit Operation(NativeRetailSkinResources& value):owner(value){owner.busy_=true;}
    ~Operation(){owner.busy_=false;if(!owner.active_)owner.retire();else owner.drain_retired();}
};
NativeRetailSkinResources::NativeRetailSkinResources(std::weak_ptr<NativeRetailSkinPlugins> owner,
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator)noexcept:owner_(std::move(owner)),allocator_(std::move(allocator)){}
NativeRetailSkinResources::~NativeRetailSkinResources(){retire();}
std::shared_ptr<NativeRetailSkinResources> NativeRetailSkinResources::create(const std::shared_ptr<NativeRetailSkinPlugins>& owner,
    const std::shared_ptr<NativeRetailRendererAllocatorService>& allocator,RetailSkinPluginFailure& f)noexcept{
    if(!owner||!allocator){fail(f,RetailSkinPluginError::owner,"Skin real allocator/owner required");return {};}
    return object<NativeRetailSkinResources>(allocator,f,[&](void* p){return new(p)NativeRetailSkinResources(owner,allocator);},[&]{
        if(!owner->admit(f))return false;
        return !owner->engine_cancelled_||fail(f,RetailSkinPluginError::retired,"Skin engine construction cancelled during allocation");
    });
}
std::optional<NativeRetailSkinResources::Lease> NativeRetailSkinResources::admit(RetailSkinPluginFailure& f,bool own_operation)const noexcept{
    f={};
    if(std::this_thread::get_id()!=thread_){fail(f,RetailSkinPluginError::wrong_thread,"Skin resource owner thread");return {};}
    // Ordered engine teardown retires Skin before closing source Atomics.
    // Their exact cleanup must recognize this tombstone even while Core
    // admission is closed for pending504 cleanup or its Session has expired.
    if(!active_){fail(f,RetailSkinPluginError::retired,"Skin data service retired");return {};}
    auto owner=owner_.lock();if(!owner){fail(f,RetailSkinPluginError::owner,"Skin service owner expired");return {};}
    const auto parent=owner->admit(f);if(!parent)return {};
    if(!active_||owner->resources_.get()!=this){fail(f,RetailSkinPluginError::retired,"Skin data service retired");return {};}
    if(busy_&&!own_operation){fail(f,RetailSkinPluginError::reentrant,"Skin data operation active");return {};}
    auto self=owner->resources_;return Lease{parent->session,parent->core,std::move(owner),std::move(self)};
}
std::shared_ptr<NativeRetailSkinDataRecord> NativeRetailSkinResources::data(NativeRetailSkinDataHandle handle,RetailSkinPluginFailure& f)const noexcept{
    if(handle.empty()||handle.owner_.lock().get()!=this){fail(f,RetailSkinPluginError::foreign_owner,"Skin data handle owner");return {};}
    auto result=handle.record_.lock();if(!result||!result->alive){fail(f,RetailSkinPluginError::invalid_handle,"Skin data lifetime expired");return {};}return result;
}
std::shared_ptr<NativeRetailSkinGeometryRecord> NativeRetailSkinResources::geometry(NativeRetailSkinGeometryHandle handle,RetailSkinPluginFailure& f,bool base)const noexcept{
    if(handle.empty()||handle.owner_.lock().get()!=this){fail(f,RetailSkinPluginError::foreign_owner,"Skin Geometry handle owner");return {};}
    auto result=handle.record_.lock();if(!result||!result->alive){fail(f,RetailSkinPluginError::invalid_handle,"Skin Geometry lifetime expired");return {};}
    if(base){
        auto owner=owner_.lock();auto core=owner?owner->core_.lock():nullptr;RetailRendererCoreFailure cf;
        auto store=core?core->geometry(cf):nullptr;RetailRendererGeometryFailure gf;
        if(!store||!store->observe(result->base,gf)){fail(f,RetailSkinPluginError::invalid_handle,"Skin actual base Geometry retired");return {};}
    }
    return result;
}
std::shared_ptr<NativeRetailSkinAtomicRecord> NativeRetailSkinResources::atomic(NativeRetailSkinAtomicHandle handle,RetailSkinPluginFailure& f)const noexcept{
    if(handle.empty()||handle.owner_.lock().get()!=this){fail(f,RetailSkinPluginError::foreign_owner,"Skin Atomic handle owner");return {};}
    auto result=handle.record_.lock();if(!result||!result->alive){fail(f,RetailSkinPluginError::invalid_handle,"Skin Atomic lifetime expired");return {};}return result;
}
std::optional<RetailSkinResourceObservation> NativeRetailSkinResources::observe(RetailSkinPluginFailure& f)const noexcept{
    const auto keep=admit(f);if(!keep)return {};return RetailSkinResourceObservation{data_.size(),geometries_.size(),atomics_.size()};
}
NativeRetailSkinResources::GeometryBirth::GeometryBirth(Lease lease,std::shared_ptr<NativeRetailSkinGeometryRecord> row)noexcept
    :lease_(std::move(lease)),row_(std::move(row)){}
NativeRetailSkinResources::GeometryBirth::GeometryBirth(GeometryBirth&& other)noexcept
    :lease_(std::move(other.lease_)),row_(std::move(other.row_)),armed_(std::exchange(other.armed_,false)),committed_(other.committed_){}
NativeRetailSkinResources::GeometryBirth::~GeometryBirth(){
    if(armed_){lease_.self->busy_=false;if(!lease_.self->active_)lease_.self->retire();else lease_.self->drain_retired();}
}
NativeRetailSkinGeometryHandle NativeRetailSkinResources::GeometryBirth::handle()const noexcept{
    return NativeRetailSkinGeometryHandle(lease_.self,row_);
}
bool NativeRetailSkinResources::GeometryBirth::commit(RetailSkinPluginFailure& f)noexcept{
    if(committed_)return fail(f,RetailSkinPluginError::reentrant,"Skin Geometry birth already committed");
    if(!lease_.self->admit(f,true))return false;
    lease_.self->geometries_.push_back(row_);committed_=true;return true;
}
std::optional<NativeRetailSkinResources::GeometryBirth> NativeRetailSkinResources::prepare_geometry_birth(
    const std::shared_ptr<NativeRetailRendererGeometry>& store,NativeRetailGeometryHandle base,
    RetailRendererGeometryDescription description,RetailSkinPluginFailure& f)noexcept{
    auto keep=admit(f);if(!keep)return {};
    RetailRendererCoreFailure cf;
    if(!store||keep->core->geometry(cf)!=store||base.empty()||description.num_vertices<0){
        fail(f,RetailSkinPluginError::foreign_owner,"Skin Geometry birth requires actual base owner/candidate");return {};
    }
    busy_=true;
    try{
        auto next=object<NativeRetailSkinGeometryRecord>(allocator_,f,[](void* p){return new(p)NativeRetailSkinGeometryRecord;},[&]{return bool(admit(f,true));});
        if(next){
            next->base=base;next->vertices=std::size_t(description.num_vertices);next->native=(description.flags&0x01000000u)!=0;
            geometries_.reserve(geometries_.size()+1);
            if(admit(f,true))return GeometryBirth(std::move(*keep),std::move(next));
        }
    }catch(const std::bad_alloc&){fail(f,RetailSkinPluginError::allocation,"Skin Geometry extension birth allocation");}
    catch(...){fail(f,RetailSkinPluginError::native_exception,"Skin Geometry extension birth");}
    busy_=false;if(!active_)retire();else drain_retired();return {};
}
void NativeRetailSkinResources::retire_geometry_exact(NativeRetailSkinGeometryHandle handle)noexcept{
    if(handle.empty()||handle.owner_.lock().get()!=this)return;
    auto row=handle.record_.lock();if(!row||!row->alive)return;
    row->alive=false;
    if(row->binding){row->binding->alive=false;row->binding->parent.reset();}
    if(!busy_)drain_retired();
}
void NativeRetailSkinResources::drain_retired()noexcept{
    for(auto& row:geometries_)if(!row->alive)row->binding.reset();
    std::erase_if(geometries_,[](const auto& row){return !row->alive;});
    std::erase_if(data_,[](const auto& row){return !row->alive;});
    std::erase_if(atomics_,[](const auto& row){return !row->alive;});
}
std::optional<NativeRetailSkinDataHandle> NativeRetailSkinResources::publish_binding(RetailSkinBindingDescription input,bool derive,RetailSkinPluginFailure& f)noexcept{
    try{
        if(derive&&(!input.native_geometry||!input.vertices.empty()))derive_metadata(input);
        if(!valid(input,f))return {};
        auto next=object<NativeRetailSkinDataRecord>(allocator_,f,[](void* p){return new(p)NativeRetailSkinDataRecord;},[&]{return bool(admit(f,true));});if(!next)return {};
        next->binding=std::move(input);data_.reserve(data_.size()+1);if(!admit(f,true))return {};
        data_.push_back(next);return NativeRetailSkinDataHandle(shared_from_this(),next);
    }catch(const std::bad_alloc&){fail(f,RetailSkinPluginError::allocation,"Skin binding data allocation");}
    catch(...){fail(f,RetailSkinPluginError::native_exception,"Skin binding data construction");}return {};
}
std::optional<NativeRetailSkinDataHandle> NativeRetailSkinResources::create_binding(const RetailSkinBindingDescription& input,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return {};Operation operation(*this);
    try{return publish_binding(input,true,f);}catch(...){fail(f,RetailSkinPluginError::allocation,"Skin input data copy");return {};}
}
bool NativeRetailSkinResources::destroy_binding(NativeRetailSkinDataHandle handle,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return false;auto row=data(handle,f);if(!row)return false;
    if(!row->parent.expired())return fail(f,RetailSkinPluginError::data,"Skin binding remains owned by Geometry");
    row->alive=false;erase(data_,row);return true;
}
std::optional<RetailSkinDataObservation> NativeRetailSkinResources::observe_binding(NativeRetailSkinDataHandle handle,RetailSkinPluginFailure& f)const noexcept{
    const auto keep=admit(f);if(!keep)return {};auto row=data(handle,f);if(!row)return {};
    Operation operation(*const_cast<NativeRetailSkinResources*>(this));
    try{RetailSkinDataObservation result{row->binding,row->prepared,!row->parent.expired()};if(!admit(f,true)||!row->alive)return {};return result;}
    catch(const std::bad_alloc&){fail(f,RetailSkinPluginError::allocation,"Skin binding observation allocation");}
    catch(...){fail(f,RetailSkinPluginError::native_exception,"Skin binding observation");}return {};
}
std::optional<NativeRetailSkinGeometryHandle> NativeRetailSkinResources::create_geometry_state(NativeRetailGeometryHandle base,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return {};Operation operation(*this);
    RetailRendererCoreFailure cf;auto store=keep->core->geometry(cf);RetailRendererGeometryFailure gf;auto observed=store?store->observe(base,gf):std::nullopt;
    if(!observed||observed->num_vertices<0){fail(f,RetailSkinPluginError::invalid_handle,"Skin actual Geometry owner/count required");return {};}
    for(const auto& row:geometries_)if(row->base.same_identity(base)){fail(f,RetailSkinPluginError::reentrant,"Geometry already owns Skin state");return {};}
    try{
        auto next=object<NativeRetailSkinGeometryRecord>(allocator_,f,[](void* p){return new(p)NativeRetailSkinGeometryRecord;},[&]{return bool(admit(f,true));});if(!next)return {};
        next->base=base;next->vertices=std::size_t(observed->num_vertices);next->native=(observed->flags&0x01000000u)!=0;
        geometries_.reserve(geometries_.size()+1);if(!admit(f,true)||!store->observe(base,gf)){if(f.kind==RetailSkinPluginError::none)fail(f,RetailSkinPluginError::invalid_handle,"Skin base Geometry retired during allocation");return {};}
        geometries_.push_back(next);return NativeRetailSkinGeometryHandle(keep->self,next);
    }catch(const std::bad_alloc&){fail(f,RetailSkinPluginError::allocation,"Skin Geometry state allocation");}
    catch(...){fail(f,RetailSkinPluginError::native_exception,"Skin Geometry state construction");}return {};
}
bool NativeRetailSkinResources::destroy_geometry_state(NativeRetailSkinGeometryHandle handle,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return false;auto row=geometry(handle,f,false);if(!row)return false;
    if(row->binding){auto owned=std::move(row->binding);owned->parent.reset();owned->alive=false;erase(data_,owned);}
    row->alive=false;erase(geometries_,row);return true;
}
bool NativeRetailSkinResources::copy_geometry_state(NativeRetailSkinGeometryHandle destination,NativeRetailSkinGeometryHandle source,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return false;return geometry(destination,f)&&geometry(source,f); //219E40 identity; no binding copy.
}
bool NativeRetailSkinResources::attach(const std::shared_ptr<NativeRetailSkinGeometryRecord>& target,const std::shared_ptr<NativeRetailSkinDataRecord>& binding,RetailSkinPluginFailure& f)noexcept{
    if(target->binding==binding)return true;
    if(binding){
        if(auto previous=binding->parent.lock();previous&&previous!=target)return fail(f,RetailSkinPluginError::data,"Skin data cannot have two owning Geometries");
        if(binding->binding.native_geometry!=target->native||binding->binding.vertex_count!=target->vertices)return fail(f,RetailSkinPluginError::data,"Skin binding and actual Geometry format/count differ");
    }
    try{
        std::vector<RetailSkinPreparedVertex> prepared;std::array<std::size_t,4> counts{};
        if(binding)prepare(binding->binding,prepared,counts);
        if(!admit(f,true)||!target->alive||(binding&&!binding->alive))return false;
        if(!geometry(NativeRetailSkinGeometryHandle(shared_from_this(),target),f))return false;
        if(target->binding)target->binding->parent.reset();
        if(binding){binding->prepared.swap(prepared);if(!binding->binding.native_geometry)binding->binding.vertices_by_secondary_influences=counts;binding->parent=target;}
        target->binding=binding;return true;
    }catch(const std::bad_alloc&){return fail(f,RetailSkinPluginError::allocation,"Skin native weight preparation");}
    catch(...){return fail(f,RetailSkinPluginError::native_exception,"Skin native binding preparation");}
}
bool NativeRetailSkinResources::set_geometry_binding(NativeRetailSkinGeometryHandle target,NativeRetailSkinDataHandle binding,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return false;auto g=geometry(target,f);if(!g)return false;
    std::shared_ptr<NativeRetailSkinDataRecord> d;if(!binding.empty()){d=data(binding,f);if(!d)return false;}
    Operation operation(*this);return attach(g,d,f);
}
std::optional<RetailSkinGeometryObservation> NativeRetailSkinResources::observe_geometry(NativeRetailSkinGeometryHandle handle,RetailSkinPluginFailure& f)const noexcept{
    const auto keep=admit(f);if(!keep)return {};auto row=geometry(handle,f);if(!row)return {};
    return RetailSkinGeometryObservation{row->base,row->binding?NativeRetailSkinDataHandle(keep->self,row->binding):NativeRetailSkinDataHandle{},row->vertices,row->native};
}
std::optional<NativeRetailSkinAtomicHandle> NativeRetailSkinResources::create_atomic_state(NativeRetailSkinGeometryHandle linked,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return {};if(!linked.empty()&&!geometry(linked,f))return {};Operation operation(*this);
    try{
        auto next=object<NativeRetailSkinAtomicRecord>(allocator_,f,[](void* p){return new(p)NativeRetailSkinAtomicRecord;},[&]{return bool(admit(f,true));});if(!next)return {};
        next->geometry=linked;atomics_.reserve(atomics_.size()+1);if(!admit(f,true))return {};
        if(!linked.empty()&&!geometry(linked,f))return {};atomics_.push_back(next);return NativeRetailSkinAtomicHandle(keep->self,next);
    }catch(const std::bad_alloc&){fail(f,RetailSkinPluginError::allocation,"Skin Atomic state allocation");}
    catch(...){fail(f,RetailSkinPluginError::native_exception,"Skin Atomic state construction");}return {};
}
bool NativeRetailSkinResources::destroy_atomic_state(NativeRetailSkinAtomicHandle handle,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return false;auto row=atomic(handle,f);if(!row)return false;
    row->hierarchy={};row->geometry={};row->alive=false;erase(atomics_,row);return true;
}
bool NativeRetailSkinResources::copy_atomic_state(NativeRetailSkinAtomicHandle destination,NativeRetailSkinAtomicHandle source,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return false;auto dst=atomic(destination,f),src=atomic(source,f);if(!dst||!src)return false;
    dst->hierarchy=src->hierarchy;return true; //219EC0 leaves base Geometry relation alone.
}
bool NativeRetailSkinResources::set_atomic_geometry(NativeRetailSkinAtomicHandle handle,NativeRetailSkinGeometryHandle linked,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return false;auto row=atomic(handle,f);if(!row)return false;if(!linked.empty()&&!geometry(linked,f))return false;row->geometry=linked;return true;
}
bool NativeRetailSkinResources::set_atomic_hierarchy(NativeRetailSkinAtomicHandle handle,NativeRetailSkinHierarchyHandle hierarchy,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return false;auto row=atomic(handle,f);if(!row)return false;
    if(!hierarchy.empty()&&(hierarchy.owner_.expired()||hierarchy.lifetime_.expired()||hierarchy.core_.lock()!=keep->core))return fail(f,RetailSkinPluginError::foreign_owner,"Skin actual HAnim hierarchy lifetime/Core required");
    row->hierarchy=hierarchy;return true;
}
std::optional<RetailSkinAtomicObservation> NativeRetailSkinResources::observe_atomic(NativeRetailSkinAtomicHandle handle,RetailSkinPluginFailure& f)const noexcept{
    const auto keep=admit(f);if(!keep)return {};auto row=atomic(handle,f);if(!row)return {};return RetailSkinAtomicObservation{row->geometry,row->hierarchy};
}
std::optional<std::size_t> NativeRetailSkinResources::read_geometry(NativeRetailSkinGeometryHandle handle,std::span<const std::byte> input,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return {};auto target=geometry(handle,f);if(!target)return {};Operation operation(*this);
    try{
        Reader reader{input,f};auto decoded=decode(reader,target->native,target->vertices,false);
        auto created=publish_binding(std::move(decoded),false,f);if(!created)return {};auto record=data(*created,f);
        if(!attach(target,record,f)){record->alive=false;erase(data_,record);return {};}return reader.at;
    }catch(const Rejected&){}
    catch(const std::bad_alloc&){fail(f,RetailSkinPluginError::allocation,"Skin Geometry stream data allocation");}
    catch(...){fail(f,RetailSkinPluginError::native_exception,"Skin Geometry stream reader");}return {};
}
std::optional<std::size_t> NativeRetailSkinResources::read_atomic(NativeRetailSkinAtomicHandle handle,std::span<const std::byte> input,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return {};auto state=atomic(handle,f);if(!state)return {};auto target=geometry(state->geometry,f);if(!target)return {};Operation operation(*this);
    try{
        Reader reader{input,f};if(target->binding){reader.skip(4);return reader.at;}
        auto decoded=decode(reader,false,target->vertices,true);decoded.native_geometry=target->native;
        auto created=publish_binding(std::move(decoded),false,f);if(!created)return {};auto record=data(*created,f);
        if(!attach(target,record,f)){record->alive=false;erase(data_,record);return {};}return reader.at;
    }catch(const Rejected&){}
    catch(const std::bad_alloc&){fail(f,RetailSkinPluginError::allocation,"Skin Atomic stream data allocation");}
    catch(...){fail(f,RetailSkinPluginError::native_exception,"Skin Atomic stream reader");}return {};
}
std::optional<std::size_t> NativeRetailSkinResources::read_compact_geometry(NativeRetailSkinGeometryHandle handle,std::span<const std::byte> input,RetailSkinPluginFailure& f)noexcept{
    const auto keep=admit(f);if(!keep)return {};auto target=geometry(handle,f);if(!target)return {};
    if(!target->native){fail(f,RetailSkinPluginError::data,"22AEB0 requires actual native Geometry");return {};}
    Operation operation(*this);
    try{
        Reader reader{input,f};auto decoded=decode(reader,true,target->vertices,false,true);
        auto created=publish_binding(std::move(decoded),false,f);if(!created)return {};auto record=data(*created,f);
        if(!attach(target,record,f)){record->alive=false;erase(data_,record);return {};}return reader.at;
    }catch(const Rejected&){}
    catch(const std::bad_alloc&){fail(f,RetailSkinPluginError::allocation,"Skin compact Geometry stream allocation");}
    catch(...){fail(f,RetailSkinPluginError::native_exception,"Skin compact Geometry stream reader");}return {};
}
std::optional<std::size_t> NativeRetailSkinResources::geometry_stream_size(NativeRetailSkinGeometryHandle handle,RetailSkinPluginFailure& f)const noexcept{
    const auto keep=admit(f);if(!keep)return {};auto target=geometry(handle,f);if(!target)return {};if(!target->binding)return std::size_t{0};
    const auto& b=target->binding->binding;std::size_t size=b.native_geometry?0x24:4,more{};
    if(!add(size,b.used_bones.size())||!product(b.inverse_bind_matrices.size(),64,more)||!add(size,more)||(!b.native_geometry&&(!product(target->vertices,20,more)||!add(size,more)))||!add(size,12)){
        fail(f,RetailSkinPluginError::range,"Skin stream size overflow");return {};
    }
    if(!b.split.mesh_entries.empty()&&(!add(size,b.inverse_bind_matrices.size())||!product(b.split.mesh_entries.size(),2,more)||!add(size,more)||!product(b.split.run_entries.size(),2,more)||!add(size,more))){fail(f,RetailSkinPluginError::range,"Skin split stream size overflow");return {};}
    return size;
}
std::optional<std::size_t> NativeRetailSkinResources::atomic_stream_size(NativeRetailSkinAtomicHandle handle,RetailSkinPluginFailure& f)const noexcept{
    const auto keep=admit(f);if(!keep||!atomic(handle,f))return {};return std::size_t{0};
}
bool NativeRetailSkinResources::post_stream(NativeRetailSkinAtomicHandle handle,RetailSkinPluginFailure& f)const noexcept{
    const auto keep=admit(f);if(!keep)return false;auto state=atomic(handle,f);if(!state)return false;
    if(!state->geometry.empty()&&!geometry(state->geometry,f))return false;
    //219EE0 ->219860 ->21AFE0: after source checks, backend is identity.
    return true;
}
bool NativeRetailSkinResources::rights(NativeRetailSkinAtomicHandle handle,std::uint32_t,RetailSkinPluginFailure& f)const noexcept{
    const auto keep=admit(f);if(!keep)return false;auto state=atomic(handle,f);if(!state)return false;
    if(!state->geometry.empty()&&!geometry(state->geometry,f))return false;
    //219F70 forwards rightsExtra; the selected21AFE0 ignores it and returns
    // the Atomic unchanged. No pipeline assignment is fabricated.
    return true;
}
void NativeRetailSkinResources::retire()noexcept{
    active_=false;if(busy_)return;
    for(auto& row:atomics_){row->alive=false;row->hierarchy={};row->geometry={};}
    for(auto& row:geometries_){row->alive=false;row->binding.reset();}
    for(auto& row:data_){row->alive=false;row->parent.reset();}
    atomics_.clear();geometries_.clear();data_.clear();
}
} // namespace mka::retail
