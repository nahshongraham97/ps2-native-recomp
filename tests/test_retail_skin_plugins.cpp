#include "mka/retail_skin_plugins.hpp"
#include "mka/retail_skin_resources.hpp"
#include "mka/retail_ssf_objects.hpp"
#include "mka/retail_ssf_object_store.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_memory_owners.hpp"
#include <bit>
#include <cfenv>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <stdexcept>
#include <thread>
#include <utility>

using namespace mka::retail;
namespace {
thread_local int fail_cut=-1,probe_cut=-1;
thread_local void(*allocation_probe)(){};
thread_local void(*deallocation_probe)(){};
thread_local unsigned allocations{};
unsigned checks{},allocation_failures{},observers{};
void check(bool okay,const char* why){
    ++checks;if(okay)return;
    // A planted broken cleanup path may be impossible to unwind safely.
    // Report its actual assertion as normal failure before any secondary
    // destructor invariant failure can mask it. Mutant cleanup earns no credit.
    std::fprintf(stderr,"FAIL native Skin resources: %s\n",why);
    std::exit(EXIT_FAILURE);
}
}
void* operator new(std::size_t size){
    ++allocations;if(fail_cut==0){fail_cut=-1;throw std::bad_alloc();}if(fail_cut>0)--fail_cut;
    auto* p=std::malloc(size?size:1);if(!p)throw std::bad_alloc();
    if(allocation_probe&&probe_cut--==0){auto callback=std::exchange(allocation_probe,nullptr);callback();}return p;
}
void operator delete(void* p)noexcept{const auto probe=std::exchange(deallocation_probe,nullptr);if(probe)probe();deallocation_probe=probe;std::free(p);}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
namespace {
constexpr RetailRendererPluginCallbacks geometry_callbacks{renderer_required::construct_world_plugin_0503,renderer_required::destroy_world_plugin_0503};
constexpr std::array<float,16> identity{1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};
struct Fixture {
    std::shared_ptr<NativeRetailGameSession> session;
    std::unique_ptr<NativeRetailMemoryOwners> memory;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator;
    std::shared_ptr<NativeRetailRendererCore> core;
    std::shared_ptr<NativeRetailSkinPlugins> skin;
    std::shared_ptr<NativeRetailSkinResources> resources;
    std::shared_ptr<NativeRetailRendererGeometry> geometry;
    std::shared_ptr<NativeRetailSsfObjects> object_store;
    explicit Fixture(const std::filesystem::path& path,bool construct=true){
        RetailGameSessionFailure sf;session=NativeRetailGameSession::create(sf);check(bool(session),"actual Session birth");
        RetailMemoryOwnerFailure mf;memory=NativeRetailMemoryOwners::create(mf);check(bool(memory),"actual native memory owners");
        RetailRendererAllocatorFailure af;allocator=NativeRetailRendererAllocatorService::create(*memory,af);check(bool(allocator),"actual Permanent service");
        mka::content::ContentVolumeFailure vf;auto volume=mka::content::NativeContentVolume::open(path,vf);check(bool(volume),"actual read-only volume");
        RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(session,allocator,*volume,cf);check(bool(core),"actual Session Core");
        // Actual callbacks in an explicitly bare component registry. There is
        // no fake successful14-factory prefix and no EngineStart assertion.
        check(bool(core->register_factory({0x503,4},geometry_callbacks,cf)),"actual source Geometry constructor registration");
        check(bool(core->register_factory({0x403,4},{renderer_required::construct_core_plugin_0403,renderer_required::destroy_core_plugin_0403},cf)),"actual Frame component callback registration");
        check(bool(core->register_factory({0x504,8},{renderer_required::construct_world_plugin_0504,renderer_required::destroy_world_plugin_0504},cf)),"actual Atomic/Clump source store callback registration");
        check(core->initialize_skin_plugins(cf),"actual Skin registration appends its source callback");skin=core->skin_plugins(cf);check(bool(skin),"actual Core-owned Skin definition/service owner");
        if(construct)start();
    }
    void start(){
        RetailRendererCoreFailure cf;check(core->construct_registered(cf),"actual0503 and0116 callback construction");
        RetailSkinPluginFailure f;resources=skin->resources(f);check(bool(resources),"actual Skin typed data service");geometry=core->geometry(cf);check(bool(geometry),"actual Geometry store");
        object_store=core->ssf_objects(cf);check(bool(object_store),"actual0504 Core-owned Atomic/Clump store");
    }
    std::size_t live(){RetailMemoryOwnerFailure f;auto s=memory->observe(RetailMemoryRole::permanent,f);check(bool(s),"actual Permanent allocation observation");return s->heap.actual_live_allocations;}
    NativeRetailSkinGeometryHandle state(bool native=false,std::int32_t vertices=2){
        RetailRendererGeometryFailure gf;auto base=geometry->create_geometry({native?0x01000000u:0u,0,vertices},gf);check(bool(base),"actual base Geometry handle");
        auto state=geometry->skin_state(*base,gf);check(state&&!state->empty(),"actual Geometry birth owns its Skin state");return *state;
    }
    bool destroy_state(NativeRetailSkinGeometryHandle handle,RetailSkinPluginFailure& f){
        auto row=resources->observe_geometry(handle,f);if(!row)return false;
        RetailRendererGeometryFailure gf;const bool okay=geometry->destroy_geometry(row->geometry,gf);if(!okay)f=gf.skin;return okay;
    }
    bool copy_state(NativeRetailSkinGeometryHandle dst,NativeRetailSkinGeometryHandle src,RetailSkinPluginFailure& f){
        auto d=resources->observe_geometry(dst,f),s=resources->observe_geometry(src,f);if(!d||!s)return false;
        RetailRendererGeometryFailure gf;const bool okay=geometry->copy_skin(d->geometry,s->geometry,gf);if(!okay)f=gf.skin;return okay;
    }
};
RetailSkinBindingDescription simple(){
    RetailSkinBindingDescription d;d.vertex_count=2;d.inverse_bind_matrices={identity,identity};
    d.vertices={{{1,0,0,0},{1,0,0,0}},{{0,1,0,0},{.5f,.5f,0,0}}};return d;
}
struct Bytes {
    std::vector<std::byte> value;
    void word(std::uint32_t x){for(unsigned i=0;i<4;++i)value.push_back(std::byte(x>>(8*i)&255));}
    void scalar(float f){word(std::bit_cast<std::uint32_t>(f));}
    void matrix(){for(float f:identity)scalar(f);}
    void vertex_data(){word(1);word(0x100);for(float f:{1.f,0.f,0.f,0.f,.5f,.5f,0.f,0.f})scalar(f);}
};
Bytes modern(){
    // Source21A060 ordered reads: header,used bytes,index words,weights,
    // inverse matrices,then219680's three split header words.
    Bytes b;b.word(2|2u<<8|2u<<16);b.value.push_back(std::byte{1});b.value.push_back(std::byte{0});
    b.vertex_data();b.matrix();b.matrix();b.word(0);b.word(0);b.word(0);return b;
}
Bytes legacy(bool atomic){
    Bytes b;b.word(2);if(atomic)b.word(0xabcdef01);b.vertex_data();
    for(unsigned i=0;i<2;++i){b.word(0x12345678);if(atomic){b.word(0x55);b.word(0x66);}b.matrix();}return b;
}
Bytes native(bool split=false,std::uint32_t stamp=0x1803ffff){
    Bytes payload;payload.word(4);payload.word(2|1u<<8|2u<<16);payload.value.push_back(std::byte{0});payload.matrix();payload.matrix();
    for(unsigned n:{1,2,3,4})payload.word(n);
    payload.word(split?12:0);payload.word(split?1:0);payload.word(split?2:0);
    if(split)for(unsigned byte:{1,0,3,4,5,6,7,8})payload.value.push_back(std::byte(byte));
    Bytes result;result.word(1);result.word(static_cast<std::uint32_t>(payload.value.size()));result.word(stamp);
    result.value.insert(result.value.end(),payload.value.begin(),payload.value.end());return result;
}
void registration(Fixture& fixture){
    RetailSkinPluginFailure f;auto s=fixture.skin->observe(f);check(bool(s),"actual immutable Skin profiles");
    using K=RetailSkinObjectKind;using L=RetailSkinObjectLifecycle;using C=RetailSkinObjectCopy;using S=RetailSkinStreamSize;
    constexpr std::array<RetailSkinObjectPluginSpec,2> expected{{
        {K::atomic,0x116,4,L::atomic_binding,C::shallow_atomic_binding,S::zero,true,false,true,true},
        {K::geometry,0x116,4,L::owned_geometry_binding,C::preserve_destination,S::geometry_binding_required,true,false,false,false}}};
    check(s->core_profile==RetailRendererPluginSpec{0x116,0}&&s->object_profiles==expected&&s->source_registration_operations==7,"independent source0116 registration roles and exact7operations");
    check(!fixture.core->native_plugins_constructed()&&!fixture.core->diagnostic_services_constructed(),"bare callback component cannot claim whole Core EngineStart");
}
void ownership(const std::filesystem::path& path){
    Fixture f(path);registration(f);RetailSkinPluginFailure e;
    const auto g1=f.state(),g2=f.state();auto d1=f.resources->create_binding(simple(),e),d2=f.resources->create_binding(simple(),e);check(d1&&d2,"two actual owned Skin bindings");
    check(f.resources->set_geometry_binding(g1,*d1,e)&&f.resources->set_geometry_binding(g2,*d2,e),"actual Geometry owns its Skin data");
    auto d=f.resources->observe_binding(*d1,e);check(d&&d->attached&&d->binding.maximum_weights==2&&d->binding.used_bones==std::vector<std::size_t>{1,0},"source raw-prefix width and first-occurrence used-bone order");
    check(d->binding.vertices_by_secondary_influences==std::array<std::size_t,4>{1,1,0,0}&&d->prepared_vertices.size()==2,"source per-vertex influence classification");
    check(d->prepared_vertices[0].influences[0].bone==1&&std::bit_cast<std::uint32_t>(d->prepared_vertices[0].influences[0].weight)==0x3f800000u,"native bone reference and weight remain separate fields");
    check(f.resources->geometry_stream_size(g1,e)==186,"source non-native Skin size arithmetic");
    check(!f.resources->destroy_binding(*d1,e)&&e.kind==RetailSkinPluginError::data,"attached owned Skin data cannot be destroyed behind Geometry");
    check(!f.resources->set_geometry_binding(g2,*d1,e)&&e.kind==RetailSkinPluginError::data,"single-owner Skin data cannot acquire second Geometry");
    check(f.copy_state(g2,g1,e),"source Geometry copy has no Skin effect");
    auto g=f.resources->observe_geometry(g2,e);check(g&&g->binding.same_identity(*d2),"Geometry copy preserves destination binding");
    auto a=f.resources->create_atomic_state(g1,e),b=f.resources->create_atomic_state(g2,e);check(a&&b,"real Atomic Skin states");
    check(f.resources->set_atomic_geometry(*b,{},e)&&f.resources->copy_atomic_state(*b,*a,e),"Atomic copy executes only plugin hierarchy-field copy");
    auto observed=f.resources->observe_atomic(*b,e);check(observed&&observed->geometry.empty()&&observed->hierarchy.empty(),"Atomic copy preserves destination base Geometry relation");
    check(f.resources->set_atomic_hierarchy(*a,{},e),"source nullable hierarchy clear");
    for(std::uint32_t rights:{0u,1u,2u,3u,0xffffffffu})check(f.resources->rights(*a,rights,e),"original identity backend ignores rights selection value");
    check(f.resources->post_stream(*a,e)&&f.resources->post_stream(*b,e),"actual ALWAYS checks permit bound and null Geometry");
    check(f.resources->atomic_stream_size(*a,e)==0,"Atomic source size is literal zero");
    check(f.resources->set_geometry_binding(g1,{},e),"source null binding assignment");
    d=f.resources->observe_binding(*d1,e);check(d&&!d->attached,"replaced or cleared source Skin data is retained as caller-owned allocation");
    check(f.resources->destroy_binding(*d1,e),"displaced Skin data explicit destruction");
    check(f.destroy_state(g2,e)&&!f.resources->observe_binding(*d2,e),"Geometry teardown destroys only its actual owned binding");
    check(f.resources->post_stream(*a,e),"unskinned still-live Geometry ALWAYS is a real no-effect");
    check(f.destroy_state(g1,e),"actual Geometry Skin state teardown");
    check(!f.resources->post_stream(*a,e)&&e.kind==RetailSkinPluginError::invalid_handle,"retired Geometry relation fails by identity");
    check(f.resources->destroy_atomic_state(*a,e)&&f.resources->destroy_atomic_state(*b,e),"Atomic cleanup clears borrowed binding without freeing Geometry");
    auto counts=f.resources->observe(e);check(counts&&counts->data==0&&counts->geometries==0&&counts->atomics==0,"real Skin resources fully released");
}
void readers(const std::filesystem::path& path){
    Fixture f(path);RetailSkinPluginFailure e;const auto g=f.state();auto bytes=modern();
    check(bytes.value.size()==186&&f.resources->read_geometry(g,bytes.value,e)==186,"source modern Geometry reader consumes exact typed payload");
    auto go=f.resources->observe_geometry(g,e);check(go&&!go->binding.empty(),"Geometry reader publishes actual binding");auto d=f.resources->observe_binding(go->binding,e);
    check(d&&d->binding.used_bones==std::vector<std::size_t>{1,0}&&d->binding.maximum_weights==2&&d->prepared_vertices.size()==2,"modern reader fields independent expected values");
    const auto legacy_g=f.state();auto old=legacy(false);check(old.value.size()==180&&f.resources->read_geometry(legacy_g,old.value,e)==180,"legacy Geometry reader skips one4byte sentinel per matrix");
    const auto ag=f.state();auto atomic=f.resources->create_atomic_state(ag,e);check(bool(atomic),"legacy Atomic reader actual state");old=legacy(true);
    check(old.value.size()==200&&f.resources->read_atomic(*atomic,old.value,e)==200,"legacy Atomic reader skips leading4 and per-matrix12bytes");
    Bytes ignored;ignored.word(0xffffffffu);ignored.word(0xabcdefu);
    check(f.resources->read_atomic(*atomic,ignored.value,e)==4,"already-skinned Atomic source callback skips registered size4 not whole chunk");
    const auto ng=f.state(true);auto nb=native(true);
    check(nb.value.size()==185&&f.resources->read_geometry(ng,nb.value,e)==185,"native reader follows struct/platform/counts/split source order");
    auto no=f.resources->observe_geometry(ng,e);check(bool(no),"native Geometry binding");d=f.resources->observe_binding(no->binding,e);
    check(d&&d->binding.native_geometry&&d->binding.vertices.empty()&&d->prepared_vertices.empty(),"native format preserves Geometry-owned vertex data boundary");
    check(d->binding.vertices_by_secondary_influences==std::array<std::size_t,4>{1,2,3,4}&&d->binding.split.bone_limit==12&&d->binding.split.bone_remap==std::vector<std::uint8_t>{1,0},"native influence counts and split remap retained");
    check(d->binding.split.mesh_entries==std::vector<std::array<std::uint8_t,2>>{{3,4}}&&d->binding.split.run_entries==std::vector<std::array<std::uint8_t,2>>{{5,6},{7,8}},"native split pair arrays retain serialized order");
    check(f.resources->geometry_stream_size(ng,e)==185,"native size callback includes actual split storage");
    auto compact=native(false);compact.value.resize(compact.value.size()-12);
    const auto compact_body=static_cast<std::uint32_t>(compact.value.size()-12);
    for(unsigned i=0;i<4;++i)compact.value[4+i]=std::byte(compact_body>>(8*i)&255);
    const auto cg=f.state(true);
    check(compact.value.size()==165&&f.resources->read_compact_geometry(cg,compact.value,e)==165,"actual22AEB0 compact ingress has no generic split trailer");
    auto co=f.resources->observe_geometry(cg,e);check(bool(co),"actual compact reader Geometry owner");
    auto cd=f.resources->observe_binding(co->binding,e);
    check(cd&&cd->binding.vertices_by_secondary_influences==std::array<std::size_t,4>{1,2,3,4}&&cd->binding.split.mesh_entries.empty(),"compact counts are four influence counters not guessed split metadata");
    const auto original=no->binding;const auto counts=f.resources->observe(e);
    for(std::size_t size=0;size<nb.value.size();++size){
        check(!f.resources->read_geometry(ng,std::span(nb.value).first(size),e),"every native truncation refuses");
        auto current=f.resources->observe_geometry(ng,e);check(current&&current->binding.same_identity(original),"failed reader cannot replace prior actual binding");
    }
    auto after=f.resources->observe(e);check(after&&after->data==counts->data,"malformed-reader rollback releases all staged data");
    auto wrong=native(false,0);check(!f.resources->read_geometry(ng,wrong.value,e)&&e.kind==RetailSkinPluginError::version,"native version failure is named");
    wrong=native(false);wrong.value[12]=std::byte{5};check(!f.resources->read_geometry(ng,wrong.value,e)&&e.kind==RetailSkinPluginError::data,"native platform failure is named");
}
void weight_words(const std::filesystem::path& path){
    Fixture f(path);RetailSkinPluginFailure e;const auto g=f.state(false,1);
    RetailSkinBindingDescription d;d.vertex_count=1;d.inverse_bind_matrices.assign(4,identity);
    d.vertices.push_back({{0,1,2,3},{1,std::bit_cast<float>(0x80000000u),std::bit_cast<float>(1u),std::bit_cast<float>(0x3f000003u)}});
    const auto old_round=std::fegetround();
    for(int mode:{FE_TONEAREST,FE_DOWNWARD,FE_UPWARD,FE_TOWARDZERO}){
        check(std::fesetround(mode)==0,"set component host rounding mode");auto data=f.resources->create_binding(d,e);check(bool(data),"source raw-bit weight input");
        check(f.resources->set_geometry_binding(g,*data,e),"source native weight preparation");auto result=f.resources->observe_binding(*data,e);check(bool(result),"prepared weight observation");
        check(result->binding.maximum_weights==4&&result->binding.used_bones==std::vector<std::size_t>{0,1,2,3},"raw -0/subnormal words contribute to source prefix and used list");
        const auto& out=result->prepared_vertices[0].influences;
        check(out[0].present&&!out[1].present&&!out[2].present&&out[3].present&&std::bit_cast<std::uint32_t>(out[3].weight)==0x3f000000u,"retained-AOT source C.EQ zero policy differs from raw prefix and quantizes weight");
        check(result->binding.vertices_by_secondary_influences==std::array<std::size_t,4>{0,1,0,0},"source secondary influence group index");
        check(f.resources->set_geometry_binding(g,{},e)&&f.resources->destroy_binding(*data,e),"rounding-vector actual cleanup");
    }
    check(std::fesetround(old_round)==0,"restore component host rounding mode");
    d.inverse_bind_matrices.assign(300,identity);d.vertices={{{255,0,0,0},{.5f,0,0,0}}};auto data=f.resources->create_binding(d,e);check(bool(data),"native dynamic matrices are not limited by console scratch size");
    check(f.resources->set_geometry_binding(g,*data,e),"source index255 weight preparation");auto result=f.resources->observe_binding(*data,e);
    check(result&&result->binding.inverse_bind_matrices.size()==300&&std::bit_cast<std::uint32_t>(result->prepared_vertices[0].influences[0].weight)==0x3f000400u,"source index255 carry survives as weight value without packed address");
}
unsigned measured_birth(const std::filesystem::path& path){
    Fixture f(path);RetailSkinPluginFailure e;const auto input=simple();const auto before=allocations;auto d=f.resources->create_binding(input,e);const auto count=allocations-before;
    check(d&&count>0&&count<64,"measured bounded actual Skin binding allocation denominator");return count;
}
RetailSsfGeometryData source_mesh(bool compact=true){
    RetailSsfGeometryData mesh;mesh.geometry_index=7;mesh.geometry_flags=compact?0x01000100u:0u;
    mesh.is_native_ps2_vif=compact;mesh.native_declared_vertex_count=2;mesh.native_declared_triangle_count=1;
    mesh.morph_count=1;mesh.source_morph_bounds.push_back({{1,2,3},4});
    mesh.vertices.resize(2);mesh.triangles.push_back({{0,1,0},0});mesh.materials.resize(1);
    if(compact){
        auto bytes=native();bytes.value.resize(bytes.value.size()-12); // four counts, no219680 trailer.
        const auto length=std::uint32_t(bytes.value.size()-12);
        for(unsigned byte=0;byte<4;++byte)bytes.value[4+byte]=std::byte((length>>(byte*8))&255u);
        mesh.compact_skin_stream=std::move(bytes.value);
    }else mesh.geometry_skin_stream=modern().value;
    return mesh;
}
void source_objects(const std::filesystem::path& path){
    Fixture f(path);RetailSsfObjectFailure e;RetailRendererCoreFailure cf;RetailRendererGeometryFailure gf;RetailRendererFrameFailure ff;RetailSkinPluginFailure sf;
    auto frames=f.core->frames(cf);check(bool(frames),"actual Frame service for source Atomic membership");
    auto frame=frames->create_base_frame(ff);check(bool(frame),"actual source Atomic Frame");
    auto mesh=source_mesh();std::shared_ptr<NativeRetailSsfGeometry> pending_geometry;
    auto geometry=NativeRetailSsfGeometry::create(f.session,f.core,mesh,pending_geometry,e);
    check(geometry&&!pending_geometry,"actual SSF Geometry producer commits paired base/Skin state");
    auto state=f.geometry->skin_state(geometry->geometry(),gf);check(state&&!state->empty(),"source Geometry automatically owns registered Skin state");
    auto binding=f.resources->observe_geometry(*state,sf);check(binding&&!binding->binding.empty(),"22AEB0 source callback attached actual owned data");
    auto data=f.resources->observe_binding(binding->binding,sf);
    check(data&&data->binding.inverse_bind_matrices.size()==2&&data->binding.vertices_by_secondary_influences==std::array<std::size_t,4>{1,2,3,4},"compact source preserves all four influence-count words");
    check(f.geometry->observe(geometry->geometry(),gf)->ref_count==1,"Geometry-list creator starts with one actual reference");
    std::shared_ptr<NativeRetailSsfAtomic> pending_atomic;
    const auto rights=std::array<std::uint32_t,2>{0x116u,3u};
    auto a=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*frame,0x105u,{},rights,pending_atomic,e);
    check(a&&!pending_atomic,"22B7B0 actual Atomic birth/frame/Geometry/Skin post-stream and rights");
    auto b=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*frame,5u,{},rights,pending_atomic,e);
    check(b&&!pending_atomic,"second source Atomic shares the real Geometry lifetime");
    auto observed=a->observe(e);check(observed&&observed->source_flags==5u&&observed->frame.same_identity(*frame),"source byte-width flags and actual Frame binding");
    check(observed->local_bounds_dirty&&frames->synchronize_dirty(ff),"actual dirty Frame dispatches source Atomic synchronization");
    observed=a->observe(e);check(observed&&!observed->local_bounds_dirty&&observed->local_center==RetailRendererPoint3{1,2,3}&&observed->local_radius==4,"one-morph base synchronization copies source sphere before clearing morph dirty state");
    auto moved_frame=frames->create_base_frame(ff);check(bool(moved_frame),"second actual source Frame for live retargeting");
    check(frames->set_modelling(*moved_frame,{{{1,0,0},{0,1,0},{0,0,1},{5,0,0}},0u},ff),"actual Frame modelling change");
    {
        auto draw=a->begin_draw(0,e);check(draw&&draw->vertices().size()==3&&draw->frame().same_identity(*frame),"draw lease reads real owned Geometry group and Atomic Frame");
        check(!mesh.skin&&draw->requires_skin_pose(),"CPU source draw requires pose from actual SkinData without decoded mesh optional");
        check(!a->set_frame(*moved_frame,e)&&e.kind==RetailSsfObjectError::reentrant,"draw lease excludes Atomic Frame mutation");
        check(draw->validate(e),"live source draw ownership validation");
    }
    // Actual Skin binding mutation, not a caller-provided readiness flag.
    const auto original_binding=binding->binding;
    check(f.resources->set_geometry_binding(*state,{},sf),"clear actual Geometry binding before unskinned CPU borrow");
    {
        auto draw=a->begin_draw(0,e);
        check(draw&&!draw->requires_skin_pose()&&draw->validate(e),"CPU source draw does not require pose when actual Skin binding is empty");
        auto moved=std::move(*draw);
        check(!moved.requires_skin_pose()&&moved.validate(e),"moved CPU source borrow preserves derived pose requirement");
        check(f.resources->set_geometry_binding(*state,original_binding,sf),"restore actual SkinData while CPU input borrow remains held");
        check(!moved.validate(e)&&e.kind==RetailSsfObjectError::skin,"CPU source borrow refuses actual Skin binding requirement change");
    }
    check(a->set_frame(*moved_frame,e)&&frames->synchronize_dirty(ff),"1CA300 actual retarget and dirty object synchronization");
    {
        auto draw=a->begin_draw(0,e);check(draw&&draw->frame().same_identity(*moved_frame),"draw consumes current Atomic Frame rather than import snapshot");
        const auto current=frames->observe(draw->frame(),ff);check(current&&current->world.affine.translation==RetailRendererPoint3{5,0,0},"actual current Frame LTM reaches draw input");
    }
    check(a->set_frame(*frame,e)&&frames->destroy_leaf(*moved_frame,ff),"actual Frame membership retarget cleanup");
    auto members=frames->objects(*frame,ff);check(members&&members->size()==2,"one actual Frame membership per source Atomic, independent of materials");
    check(f.geometry->observe(geometry->geometry(),gf)->ref_count==3,"two Atomics add two real Geometry references");
    check(!frames->destroy_leaf(*frame,ff)&&ff.kind==RetailRendererFrameError::attached_objects_required,"source Atomic membership prevents premature Frame destruction");
    check(a->copy_skin_from(*b,e)&&a->set_hierarchy({},e),"actual Atomic copy and nullable hierarchy assignment");
    bool foreign{};std::thread other([&]{RetailSsfObjectFailure q;foreign=!a->observe(q)&&q.kind==RetailSsfObjectError::wrong_thread;});other.join();check(foreign,"actual Atomic rejects foreign thread");
    const auto allocation_count=allocations;
    auto unknown=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*frame,5,{},std::array<std::uint32_t,2>{0x131,1},pending_atomic,e);
    check(!unknown&&!pending_atomic&&e.kind==RetailSsfObjectError::unsupported_rights&&allocations==allocation_count,"other registered rights require their actual native dispatcher before any effects");
    const std::array<std::byte,3> truncated{};
    auto bad=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*frame,5,truncated,rights,pending_atomic,e);
    check(!bad&&!pending_atomic&&e.kind==RetailSsfObjectError::skin,"truncated Atomic Skin callback fails with complete native rollback");
    auto counts=f.resources->observe(sf);check(counts&&counts->atomics==2&&f.geometry->observe(geometry->geometry(),gf)->ref_count==3,"failed Atomic publication preserves prior refs and extensions");
    check(geometry->retire(e)&&f.geometry->observe(geometry->geometry(),gf)->ref_count==2,"1C9270 releases Geometry-list reference after Atomic publication");
    check(a->observe(e)&&b->observe(e),"Atomic-owned references stay valid after Geometry-list creator retirement");
    auto c=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*frame,5,{},rights,pending_atomic,e);
    check(c&&!pending_atomic,"a live borrowed Geometry can acquire a later Atomic reference");
    check(c->retire(e)&&a->retire(e)&&a->retire(e),"source Atomic cleanup drops exactly its own reference and is retry-idempotent");
    check(b->observe(e)&&f.geometry->observe(geometry->geometry(),gf)->ref_count==1,"remaining Atomic is still live after aliases retire");
    check(b->retire(e),"last Atomic reference executes actual Geometry/Skin destruction");
    check(!f.geometry->observe(geometry->geometry(),gf),"last Atomic release retires the exact base Geometry");
    counts=f.resources->observe(sf);check(counts&&counts->atomics==0&&counts->geometries==0&&counts->data==0,"source resource graph drains without stale Skin data");
    members=frames->objects(*frame,ff);check(members&&members->empty()&&frames->destroy_leaf(*frame,ff),"all Atomic memberships detach before Frame cleanup");
    auto plain=source_mesh(false);auto nonnative=NativeRetailSsfGeometry::create(f.session,f.core,plain,pending_geometry,e);
    check(nonnative&&!pending_geometry,"actual generic21A060 Geometry callback is connected to the producer");
    auto native_state=f.geometry->skin_state(nonnative->geometry(),gf);check(native_state&&!native_state->empty(),"generic producer owns actual Skin state");
    auto generic=f.resources->observe_geometry(*native_state,sf);check(generic&&!generic->binding.empty(),"generic producer callback attaches actual binding");
    auto prepared=f.resources->observe_binding(generic->binding,sf);check(prepared&&prepared->prepared_vertices.size()==2,"generic producer performs source native weight preparation");
    check(nonnative->retire(e),"generic source Geometry cleanup");
}
void source_object_failures(const std::filesystem::path& path){
    const auto mesh=source_mesh();unsigned geometry_cuts{},atomic_cuts{};
    {
        Fixture f(path);RetailSsfObjectFailure e;std::shared_ptr<NativeRetailSsfGeometry> pending;
        const auto before=allocations;auto g=NativeRetailSsfGeometry::create(f.session,f.core,mesh,pending,e);geometry_cuts=allocations-before;
        check(g&&!pending&&geometry_cuts>0&&geometry_cuts<256,"measure actual SSF Geometry producer allocation positions");check(g->retire(e),"measured Geometry creator cleanup");
    }
    for(unsigned cut=0;cut<geometry_cuts;++cut){
        Fixture f(path);RetailSsfObjectFailure e;RetailSkinPluginFailure sf;std::shared_ptr<NativeRetailSsfGeometry> pending;const auto before=f.live();
        fail_cut=static_cast<int>(cut);auto g=NativeRetailSsfGeometry::create(f.session,f.core,mesh,pending,e);fail_cut=-1;
        check(!g&&!pending&&e.kind!=RetailSsfObjectError::none,"every SSF Geometry birth allocation refuses without a lost pending owner");
        auto counts=f.resources->observe(sf);check(counts&&counts->data==0&&counts->geometries==0&&counts->atomics==0&&f.geometry->active_count()==0&&f.live()==before,"paired Geometry/Skin allocation rollback preserves native owners");
    }
    {
        Fixture f(path);RetailSsfObjectFailure e;RetailRendererCoreFailure cf;RetailRendererFrameFailure ff;
        std::shared_ptr<NativeRetailSsfGeometry> pg;std::shared_ptr<NativeRetailSsfAtomic> pa;
        auto g=NativeRetailSsfGeometry::create(f.session,f.core,mesh,pg,e);auto frames=f.core->frames(cf);auto frame=frames->create_base_frame(ff);check(g&&frame,"measured Atomic dependencies");
        const auto before=allocations;auto a=NativeRetailSsfAtomic::create(f.session,f.core,g,*frame,5,{},std::array<std::uint32_t,2>{0x116,1},pa,e);atomic_cuts=allocations-before;
        check(a&&!pa&&atomic_cuts>0&&atomic_cuts<64,"measure actual SSF Atomic producer allocation positions");
        check(a->retire(e)&&g->retire(e)&&frames->destroy_leaf(*frame,ff),"measured Atomic and dependencies cleanup");
    }
    for(unsigned cut=0;cut<atomic_cuts;++cut){
        Fixture f(path);RetailSsfObjectFailure e;RetailRendererCoreFailure cf;RetailRendererFrameFailure ff;RetailRendererGeometryFailure gf;RetailSkinPluginFailure sf;
        std::shared_ptr<NativeRetailSsfGeometry> pg;std::shared_ptr<NativeRetailSsfAtomic> pa;
        auto g=NativeRetailSsfGeometry::create(f.session,f.core,mesh,pg,e);auto frames=f.core->frames(cf);auto frame=frames->create_base_frame(ff);check(g&&frame,"Atomic failure dependencies");const auto before=f.live();
        fail_cut=static_cast<int>(cut);auto a=NativeRetailSsfAtomic::create(f.session,f.core,g,*frame,5,{},std::array<std::uint32_t,2>{0x116,1},pa,e);fail_cut=-1;
        check(!a&&!pa&&e.kind!=RetailSsfObjectError::none,"every SSF Atomic birth allocation refuses without lost cleanup authority");
        auto counts=f.resources->observe(sf);auto members=frames->objects(*frame,ff);
        check(counts&&counts->data==1&&counts->geometries==1&&counts->atomics==0&&members&&members->empty()&&f.geometry->observe(g->geometry(),gf)->ref_count==1&&f.live()==before,"Atomic allocation rollback preserves Geometry and Frame identities");
        check(g->retire(e)&&frames->destroy_leaf(*frame,ff),"Atomic rollback fixture cleanup");
    }
    std::printf("source_geometry_allocation_positions=%u source_atomic_allocation_positions=%u\n",geometry_cuts,atomic_cuts);
}
void source_clump_pending(const std::filesystem::path& path){
    Fixture f(path);RetailSsfObjectFailure e;RetailRendererCoreFailure cf;RetailRendererFrameFailure ff;RetailSsfObjectStoreFailure pf;
    auto frames=f.core->frames(cf);auto root=frames->create_base_frame(ff),child=frames->create_base_frame(ff);
    check(root&&child&&frames->add_child(*root,*child,ff),"actual Clump source Frame hierarchy");
    std::vector<NativeRetailRendererFrameHandle> journal{*root,*child};
    auto clump=NativeRetailSsfClump::create(f.session,f.core,*root,journal,0,0,e);
    check(clump&&journal.empty(),"Clump adopts actual Frame ownership after allocation/readmission");
    std::shared_ptr<NativeRetailSsfGeometry> pg;std::shared_ptr<NativeRetailSsfAtomic> pa;auto geometry=NativeRetailSsfGeometry::create(f.session,f.core,source_mesh(),pg,e);check(bool(geometry),"Clump actual Geometry");
    auto owned=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*child,5,{},std::array<std::uint32_t,2>{0x116,1},pa,e);
    auto borrower=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*root,5,{},std::array<std::uint32_t,2>{0x116,1},pa,e);
    check(owned&&borrower&&clump->append_atomic(owned,e),"1CA110 actual Clump child plus independent Frame borrower");
    check(!owned->retire(e)&&e.kind==RetailSsfObjectError::owner,"independent Atomic deletion requires actual Clump detach");
    check(clump->detach_atomic(owned,e)&&clump->append_atomic(owned,e),"1CA140 actual membership removal and reinsertion");
    check(geometry->retire(e),"Clump Geometry-list reference release");
    check(!clump->retire(e)&&e.kind==RetailSsfObjectError::frame,"live independent Frame membership retains pending Clump cleanup");
    auto pool=f.object_store->observe(pf);check(pool&&pool->live_clumps==1&&pool->live_atomics==1,"Core504 keeps the real pending Clump and live borrower");
    check(!clump->observe(e)&&!owned->observe(e)&&borrower->observe(e),"failed Clump close is one-way while independent owner survives");
    check(borrower->retire(e)&&clump->retire(e),"explicit borrower cleanup allows exact Clump retry");
    pool=f.object_store->observe(pf);check(pool&&pool->live_clumps==0&&pool->live_atomics==0&&!pool->pending_cleanup,"actual Core504 stores drain without forgotten resource rows");
    check(!frames->observe(*root,ff)&&!frames->observe(*child,ff),"Clump closes only its actual owned Frame graph");
}
NativeRetailSsfObjects* pending_store_probe{};bool saw_ordered_pending{};
void during_core_deallocation()noexcept{
    if(!pending_store_probe)return;
    RetailSsfObjectStoreFailure f;const auto observed=pending_store_probe->observe(f);
    if(observed&&observed->pending_cleanup&&observed->closing&&observed->live_clumps==1&&observed->live_atomics==1)
        saw_ordered_pending=true;
}
void source_core_pending_finish(const std::filesystem::path& path){
    Fixture f(path);RetailSsfObjectFailure e;RetailRendererCoreFailure cf;RetailRendererFrameFailure ff;RetailSsfObjectStoreFailure pf;
    auto frames=f.core->frames(cf);auto root=frames->create_base_frame(ff),child=frames->create_base_frame(ff);
    check(root&&child&&frames->add_child(*root,*child,ff),"Core pending fixture source Frame graph");
    std::vector<NativeRetailRendererFrameHandle> journal{*root,*child};auto clump=NativeRetailSsfClump::create(f.session,f.core,*root,journal,0,0,e);
    std::shared_ptr<NativeRetailSsfGeometry> pg;std::shared_ptr<NativeRetailSsfAtomic> pa;auto geometry=NativeRetailSsfGeometry::create(f.session,f.core,source_mesh(),pg,e);
    check(clump&&geometry,"Core pending fixture actual Clump and Geometry");
    auto owned=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*child,5,{},std::array<std::uint32_t,2>{0x116,1},pa,e);
    auto borrower=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*root,5,{},std::array<std::uint32_t,2>{0x116,1},pa,e);
    check(owned&&borrower&&clump->append_atomic(owned,e)&&geometry->retire(e),"Core pending fixture actual owned and independent Atomics");
    // Observe the real deallocation boundary, without changing a callback or
    // expected source order:504 refuses first,0403 later retires Frame records.
    saw_ordered_pending=false;pending_store_probe=f.object_store.get();deallocation_probe=during_core_deallocation;
    const bool closed=f.core->destroy_constructed(cf);deallocation_probe=nullptr;pending_store_probe=nullptr;
    check(closed&&saw_ordered_pending,"actual Core preserves504 pending stores until ordered Frame teardown resolves retry");
    const auto pool=f.object_store->observe(pf);check(pool&&!pool->engine_constructed&&!pool->pending_cleanup&&pool->live_clumps==0&&pool->live_atomics==0,"Core finish retry drains actual arenas and clears pending state");
    check(owned->retire(e)&&borrower->retire(e)&&clump->retire(e),"ordered Core cleanup completed actual child destructors, not just store-vector clearing");
    check(!owned->observe(e)&&!borrower->observe(e)&&!clump->observe(e),"Core teardown revokes all held source object aliases");
    const auto metadata=f.object_store;f.start();check(f.object_store==metadata,"actual504 metadata persists while engine generation reconstructs");
}
Fixture* object_birth_fixture{};bool birth_close_pending{},birth_reconstruct_refused{};
void close_during_object_birth(){
    RetailRendererCoreFailure f;birth_close_pending=!object_birth_fixture->core->destroy_constructed(f)&&f.kind==RetailRendererCoreError::pending_cleanup;
    birth_reconstruct_refused=!object_birth_fixture->core->construct_registered(f)&&f.kind==RetailRendererCoreError::pending_cleanup;
}
void source_core_close_during_birth(const std::filesystem::path& path){
    Fixture f(path);RetailSsfObjectFailure e;RetailRendererCoreFailure cf;RetailRendererFrameFailure ff;RetailSsfObjectStoreFailure pf;
    auto frames=f.core->frames(cf);auto frame=frames->create_base_frame(ff);std::shared_ptr<NativeRetailSsfGeometry> pg;std::shared_ptr<NativeRetailSsfAtomic> pa;
    auto geometry=NativeRetailSsfGeometry::create(f.session,f.core,source_mesh(),pg,e);check(frame&&geometry,"active object-birth close dependencies");
    object_birth_fixture=&f;birth_close_pending=birth_reconstruct_refused=false;probe_cut=0;allocation_probe=close_during_object_birth;
    auto atomic=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*frame,5,{},std::array<std::uint32_t,2>{0x116,1},pa,e);
    allocation_probe=nullptr;probe_cut=-1;object_birth_fixture=nullptr;
    check(birth_close_pending&&birth_reconstruct_refused&&!atomic&&!pa&&e.kind==RetailSsfObjectError::pending_cleanup,"active504 object birth defers Core cleanup and cannot publish/reconstruct revoked lifetime");
    auto pool=f.object_store->observe(pf);check(pool&&pool->pending_cleanup&&pool->closing&&pool->live_atomics==0&&pool->live_clumps==0,"actual stores retain pending engine while birth guard unwinds");
    check(f.core->destroy_constructed(cf),"explicit Core close retry after birth guard release");
    pool=f.object_store->observe(pf);check(pool&&!pool->engine_constructed&&!pool->pending_cleanup,"birth-close retry releases the actual typed arenas");
    check(geometry->retire(e),"already-retired exact Geometry creator cleanup");
    f.start();
}
void source_core_close_during_draw(const std::filesystem::path& path){
    Fixture f(path);RetailSsfObjectFailure e;RetailRendererCoreFailure cf;RetailRendererFrameFailure ff;RetailSsfObjectStoreFailure pf;
    auto frames=f.core->frames(cf);auto frame=frames->create_base_frame(ff);std::shared_ptr<NativeRetailSsfGeometry> pg;std::shared_ptr<NativeRetailSsfAtomic> pa;
    auto geometry=NativeRetailSsfGeometry::create(f.session,f.core,source_mesh(),pg,e);check(frame&&geometry,"busy draw close dependencies");
    auto atomic=NativeRetailSsfAtomic::create(f.session,f.core,geometry,*frame,5,{},std::array<std::uint32_t,2>{0x116,1},pa,e);
    check(atomic&&geometry->retire(e)&&frames->synchronize_dirty(ff),"busy draw close actual source object");
    auto draw=atomic->begin_draw(0,e);check(bool(draw),"actual source draw borrow");
    const bool closed=f.core->destroy_constructed(cf);auto pool=f.object_store->observe(pf);
    check(!closed&&cf.kind==RetailRendererCoreError::pending_cleanup&&pool&&pool->pending_cleanup&&pool->live_atomics==1,"busy source draw retains actual504 row until explicit close retry");
    check(!f.core->ssf_objects(cf)&&cf.kind==RetailRendererCoreError::pending_cleanup&&!f.core->construct_registered(cf)&&cf.kind==RetailRendererCoreError::pending_cleanup,"pending Core refuses public504 getter and reconstruction");
    check(!atomic->observe(e)&&e.kind==RetailSsfObjectError::retired&&!draw->validate(e)&&e.kind==RetailSsfObjectError::retired,"revoked504 engine epoch rejects a still-registered busy Atomic and draw");
    draw.reset();check(f.core->destroy_constructed(cf),"draw release permits actualCore pending cleanup retry");
    pool=f.object_store->observe(pf);check(pool&&!pool->engine_constructed&&!pool->pending_cleanup&&pool->live_atomics==0,"draw retry releases exact source row and arenas");
    check(atomic->retire(e),"Core retry completed actual Atomic destructor");
}
void failures(const std::filesystem::path& path,unsigned count){
    const auto input=simple();
    for(unsigned cut=0;cut<count;++cut){
        Fixture f(path);RetailSkinPluginFailure e;const auto live=f.live();fail_cut=static_cast<int>(cut);auto d=f.resources->create_binding(input,e);fail_cut=-1;
        check(!d&&e.kind!=RetailSkinPluginError::none,"Skin data allocation refusal is named");++allocation_failures;
        auto state=f.resources->observe(e);check(state&&state->data==0&&f.live()==live,"Skin data allocation rollback retains no record or Permanent leak");
        check(bool(f.resources->create_binding(input,e)),"Skin data allocation retry");
    }
}
Fixture* active{};bool seen{},nested_refused{},session_held{},closed{};std::weak_ptr<NativeRetailGameSession> weak_session;
RetailSkinBindingDescription observer_input;
enum class Probe{nested,release_session,retire};Probe probe{};
void during_allocation(){
    seen=true;RetailSkinPluginFailure e;
    if(probe==Probe::nested){auto child=active->resources->create_binding(observer_input,e);nested_refused=!child&&e.kind==RetailSkinPluginError::reentrant;}
    else if(probe==Probe::release_session){active->session.reset();session_held=!weak_session.expired();}
    else {RetailRendererCoreFailure cf;closed=active->core->destroy_constructed(cf);}
}
void leases(const std::filesystem::path& path,unsigned count){
    observer_input=simple();
    for(auto mode:{Probe::nested,Probe::release_session,Probe::retire})for(unsigned cut=0;cut<count;++cut){
        Fixture f(path);active=&f;probe=mode;seen=nested_refused=session_held=closed=false;weak_session=f.session;
        RetailSkinPluginFailure e;probe_cut=static_cast<int>(cut);allocation_probe=during_allocation;auto d=f.resources->create_binding(observer_input,e);allocation_probe=nullptr;probe_cut=-1;active=nullptr;++observers;
        check(seen,"each measured Skin data allocation receives the one-shot observer");
        if(mode==Probe::retire){
            check(closed&&!d&&e.kind==RetailSkinPluginError::retired,"actual Core teardown during allocation prevents Skin data publication");
            auto held=f.resources;f.start();check(f.resources!=held,"Core teardown observation permits a fresh same-profile service after guard unwind");
        }else {
            check(bool(d),"admitted outer Skin data creation survives actual allocator observation");
            if(mode==Probe::nested)check(nested_refused,"Skin resource birth excludes nested publication");
            else {check(session_held&&weak_session.expired(),"Skin resource operation retains actual Session through all allocations");check(!f.resources->observe(e)&&e.kind==RetailSkinPluginError::owner,"expired Session refuses resource access after lease unwind");}
        }
    }
    observer_input={};
}
void teardown(const std::filesystem::path& path){
    Fixture f(path);RetailSkinPluginFailure e;auto state=f.state();auto data=f.resources->create_binding(simple(),e);check(data&&f.resources->set_geometry_binding(state,*data,e),"teardown live Skin allocation");
    auto atomic=f.resources->create_atomic_state(state,e);check(bool(atomic),"teardown live Atomic");
    bool refused{};std::thread foreign([&]{RetailSkinPluginFailure q;refused=!f.resources->observe(q)&&q.kind==RetailSkinPluginError::wrong_thread;});foreign.join();check(refused,"Skin service rejects foreign thread");
    RetailRendererCoreFailure cf;auto held=f.resources;check(f.core->destroy_constructed(cf),"actual Skin and Geometry reverse Core teardown");
    check(!held->observe(e)&&e.kind==RetailSkinPluginError::retired,"held Skin service alias is tombstoned on real teardown");
    check(!f.skin->resources(e)&&e.kind==RetailSkinPluginError::engine_required,"metadata remains but data service ownership ended");
    f.start();check(f.resources!=held,"same source profile reconstructs a new actual resource lifetime");
    check(!f.resources->observe_binding(*data,e),"new engine cannot acquire old resource identity");
}
}
int main(int argc,char** argv)try{
    check(argc==2,"existing native asset volume required");std::puts("NATIVE_SKIN_PLUGIN_RESOURCES_READY");const std::filesystem::path path=argv[1];
    ownership(path);readers(path);source_objects(path);source_object_failures(path);source_clump_pending(path);source_core_pending_finish(path);source_core_close_during_birth(path);source_core_close_during_draw(path);weight_words(path);const auto count=measured_birth(path);failures(path,count);leases(path,count);teardown(path);
    std::printf("PASS_NATIVE_SKIN_PLUGIN_RESOURCES checks=%u binding_allocation_positions=%u rollback_paths=%u allocation_observers=%u; actual resource effects; whole EngineStart/render/gameplay not claimed\n",checks,count,allocation_failures,observers);return 0;
}catch(const std::exception& e){fail_cut=probe_cut=-1;allocation_probe=deallocation_probe=nullptr;std::fprintf(stderr,"FAIL native Skin resources: %s\n",e.what());return 1;}
