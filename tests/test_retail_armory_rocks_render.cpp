#include "mka/retail_armory_rocks_render.hpp"
#include "mka/retail_main.hpp"
#include "native_retail_startup.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <limits>
#include <new>
#include <stdexcept>
#include <string_view>
#include <thread>
using namespace mka::retail;
namespace {
thread_local int fail_after=-1;
thread_local void(*allocation_hook)()=nullptr;
thread_local void* allocation_context=nullptr;
std::size_t checks{};
void check(bool value,const char* why){++checks;if(!value)throw std::runtime_error(why);}
}
void* operator new(std::size_t n){
    if(allocation_hook){auto hook=allocation_hook;allocation_hook=nullptr;hook();}
    if(fail_after==0)throw std::bad_alloc();
    if(fail_after>0)--fail_after;
    if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();
}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
namespace {
struct Fixture{
    NativeRetailStartupState startup;
    mka::input::ControllerInput input;
    std::unique_ptr<NativeRetailMainState> main;
    std::shared_ptr<NativeRetailRendererCore> core;
    std::shared_ptr<NativeRetailRendererRasters> rasters;
    std::shared_ptr<NativeRetailRendererTextures> textures;
    std::shared_ptr<NativeRetailRendererMaterials> materials;
    std::shared_ptr<NativeRetailRendererFrames> frames;
    std::shared_ptr<NativeRetailRendererWorldModule> worlds;
    NativeRetailWorldHandle handle;
    std::shared_ptr<NativeRetailWorld> world;
    static mka::content::NativeContentVolume open(const std::filesystem::path& root){
        mka::content::ContentVolumeFailure f;auto v=mka::content::NativeContentVolume::open(root,f);
        check(bool(v),"rock actual content volume");return std::move(*v);
    }
    explicit Fixture(const std::filesystem::path& root):startup(open(root),{}){
        StartupFailure sf;check(initialize_native_retail_game_session(startup,sf)&&initialize_retail_memory_owners(startup,sf),
            "rock actual Session and memory owners");
        main=std::make_unique<NativeRetailMainState>(startup,input);
        RetailRendererAllocatorFailure af;auto allocator=NativeRetailRendererAllocatorService::create(*startup.memory_owners,af);
        RetailRendererCoreFailure cf;core=NativeRetailRendererCore::for_session(startup.game_session,allocator,startup.content,cf);
        check(bool(core),"rock actual Core owner");auto initialized=core->initialize_core(cf);
        check(initialized&&*initialized&&core->construct_diagnostic_services(cf),"rock actual resource modules");
        rasters=core->rasters(cf);textures=core->textures(cf);materials=core->materials(cf);frames=core->frames(cf);worlds=core->world_module(cf);
        RetailRendererWorldFailure wf;auto made=worlds->create_world(wf);check(bool(made),"rock actual World");handle=*made;
        world=worlds->resolve_world(handle,wf);check(bool(world),"rock resolved actual World");
    }
    std::shared_ptr<NativeRetailArmoryRockRenderOwner> create(std::shared_ptr<NativeRetailArmoryRockRenderOwner>& pending,
        RetailArmoryRockRenderFailure& f,RetailArmoryRockRenderPolicy policy=RetailArmoryRockRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8,
        RetailArmoryRockRenderCapacities capacity={7,85}){
        return NativeRetailArmoryRockRenderOwner::create(startup.content,policy,capacity,0x10000,rasters,textures,materials,frames,world,pending,f);
    }
};
RetailRendererMatrixValue matrix(float x){
    return {{{1,0,0},{0,1,0},{0,0,1},{x,2,3}},0};
}
void verify_real_owner(const std::filesystem::path& root){
    Fixture x(root);RetailArmoryRockRenderFailure f;std::shared_ptr<NativeRetailArmoryRockRenderOwner> pending;
    {
        RetailSsfSceneSelection invalid;invalid.render_policy=RetailSsfSceneRenderPolicy::retail_armory_unskinned;
        invalid.diagnostic_initial_visibility=false;
        RetailSceneArchiveFailure af;RetailSceneResources journal(x.rasters,x.textures,x.materials,x.frames,x.world);
        check(!load_retail_ssf_scene_from_archive(x.startup.content,invalid,500,*x.rasters,*x.textures,*x.materials,*x.frames,*x.world,{},af,journal)&&
            af.kind==RetailSceneArchiveError::render_policy&&std::string_view(af.operation)=="SSF diagnostic initial visibility cannot override retail-lit source submission"&&journal.empty(),
            "rock diagnostic initial visibility cannot bypass retail source admission");
    }
    check(!x.create(pending,f,static_cast<RetailArmoryRockRenderPolicy>(99))&&f.kind==RetailArmoryRockRenderError::unbound_policy&&!pending,
        "rock unknown shader policy refuses before resource creation");
    check(!x.create(pending,f,RetailArmoryRockRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8,{6,85})&&
        f.kind==RetailArmoryRockRenderError::invalid_capacity&&!pending,"rock unproved birth capacities refuse");
    auto owner=x.create(pending,f);check(bool(owner)&&!pending,"rock authentic six primary and secondary resource owner");
    bool refused_foreign=false;
    std::thread foreign([&]{RetailArmoryRockRenderFailure wrong;refused_foreign=!owner->observe(wrong)&&wrong.kind==RetailArmoryRockRenderError::wrong_thread;});foreign.join();
    check(refused_foreign,"rock foreign thread cannot observe mutable resource owner");
    const auto born=owner->observe(f);
    check(born&&born->primary_batches==6&&born->world_objects==127&&!born->primary_active&&!born->secondary_active,
        "rock source birth has six batches and zero active instances");
    check(x.world->scene_objects().size()==127&&std::none_of(x.world->scene_objects().begin(),x.world->scene_objects().end(),
        [](const auto& o){return o.visible||o.source_queue_key.has_value();}),"rock real geometry is hidden until explicit publication");
    // Independently decoded asset geometry counts. Source stream/list joins
    // prove geometry0..5 order, with secondary selector1 using geometry0.
    constexpr std::array<std::size_t,6> triangles{22,40,24,38,16,20};
    RetailRendererFrameFailure ff;
    for(std::size_t batch=0;batch<6;++batch)for(std::size_t slot=0;slot<7;++slot){
        const auto& object=x.world->scene_objects()[batch*7+slot];
        check(object.triangles.size()==triangles[batch]*3,"rock source primary order preserves each actual geometry");
        auto frame=x.frames->observe(object.frame,ff);
        check(frame&&frame->parent.empty()&&frame->first_child.empty()&&frame->root.same_identity(object.frame),
            "rock instance owns isolated actual native root");
    }
    for(std::size_t i=42;i<127;++i)
        check(x.world->scene_objects()[i].triangles.size()==triangles[0]*3,"rock secondary selector1 preserves geometry0");
    std::array<RetailArmoryRockRenderInstance,2> first{{{matrix(11),true},{matrix(12),false}}};
    std::array<RetailArmoryRockRenderInstance,1> second{{{matrix(21),true}}};
    std::array<RetailArmoryRockRenderInstance,2> secondary{{{matrix(31),true},{matrix(32),true}}};
    std::array<RetailArmoryRockRenderBatch,6> batches{};batches[0].active=first;batches[1].active=second;
    fail_after=0;const bool published=owner->publish(batches,{secondary},f);fail_after=-1;
    check(published,"rock actual instance publication is allocation free");
    check(x.world->scene_objects()[0].visible&&!x.world->scene_objects()[1].visible&&x.world->scene_objects()[7].visible&&
        x.world->scene_objects()[42].visible&&x.world->scene_objects()[43].visible,"rock flags publish source active prefixes without template draws");
    check(x.frames->observe(x.world->scene_objects()[0].frame,ff)->modelling.affine==first[0].modelling.affine&&
        x.frames->observe(x.world->scene_objects()[7].frame,ff)->modelling.affine==second[0].modelling.affine&&
        x.frames->observe(x.world->scene_objects()[43].frame,ff)->modelling.affine==secondary[1].modelling.affine,
        "rock primary and secondary actual frames receive independent matrices");
    const auto before=owner->observe(f);
    secondary[1].modelling.affine.at.y=std::numeric_limits<float>::quiet_NaN();first[0].modelling=matrix(999);first[0].draw_enabled=false;
    check(!owner->publish(batches,{secondary},f)&&x.world->scene_objects()[0].visible&&
        x.frames->observe(x.world->scene_objects()[0].frame,ff)->modelling.affine.translation.x==11&&
        owner->observe(f)->primary_active==before->primary_active,"rock invalid late secondary matrix preserves all primary publication");
    secondary[1].modelling=matrix(32);
    RetailRendererWorldFailure wf;auto borrow=x.world->begin_scene_submission(x.world,wf);check(bool(borrow),"rock real World submission borrow");
    check(!owner->publish(batches,{secondary},f)&&x.world->scene_objects()[0].visible,
        "rock active submission refuses frame and visibility changes");
    check(!owner->retire(f)&&f.kind==RetailArmoryRockRenderError::cleanup&&owner->observe(f)->retiring&&
        x.world->scene_objects().size()==127,"rock cleanup refusal retains real journal and one-way retirement");
    borrow.reset();
    check(!owner->publish(batches,{secondary},f)&&f.kind==RetailArmoryRockRenderError::retired,
        "rock failed cleanup cannot resume publication");
    check(owner->retire(f)&&owner->observe(f)->retired&&x.world->scene_objects().empty(),"rock retained owner retries complete cleanup after borrow release");
    auto module_state=x.frames->observe_module(ff);
    check(module_state&&module_state->live_base_frames==0,"rock cleanup releases templates and all instance roots");
    check(x.worlds->destroy_world(x.handle,wf),"rock actual World retirement");
    check(!x.create(pending,f)&&f.kind==RetailArmoryRockRenderError::world&&!pending,
        "rock retired actual World refuses before resource staging");
}
struct BorrowDuringAllocation{
    std::shared_ptr<NativeRetailWorld> world;
    std::optional<NativeRetailWorldSceneSubmissionScope> borrow;
    bool acquired{};
};
void take_real_borrow(){
    auto& context=*static_cast<BorrowDuringAllocation*>(allocation_context);
    if(!context.world->scene_objects().empty()){
        RetailRendererWorldFailure f;auto borrow=context.world->begin_scene_submission(context.world,f);
        if(borrow){context.borrow=std::move(borrow);context.acquired=true;return;}
    }
    allocation_hook=take_real_borrow;
}
void verify_failed_creation_owner(const std::filesystem::path& root){
    Fixture x(root);RetailArmoryRockRenderFailure f;std::shared_ptr<NativeRetailArmoryRockRenderOwner> pending;
    BorrowDuringAllocation context{x.world};allocation_context=&context;allocation_hook=take_real_borrow;
    auto owner=x.create(pending,f);allocation_hook=nullptr;allocation_context=nullptr;
    check(context.acquired&&!owner&&pending&&f.kind==RetailArmoryRockRenderError::cleanup,
        "rock allocation callout creates actual borrow and returns mandatory retained failed cleanup owner");
    check(!x.world->scene_objects().empty()&&pending->observe(f)->retiring,"rock failed creation journal retains actual hidden objects");
    auto unchanged=pending;
    check(!x.create(pending,f)&&pending==unchanged&&f.kind==RetailArmoryRockRenderError::cleanup,
        "rock nonempty failed cleanup out owner refuses replacement");
    check(!pending->retire(f),"rock retained failed creation cleanup refuses while borrowed");
    context.borrow.reset();
    check(pending->retire(f)&&x.world->scene_objects().empty(),"rock caller releases borrow and retries actual failed creation journal");
    pending.reset();unchanged.reset();
    RetailRendererFrameFailure ff;auto remaining=x.frames->observe_module(ff);
    check(remaining&&remaining->live_base_frames==0,"rock failed creation retry releases all actual roots");
    // Retire resources first, then revoke the actual Session owner. Creation
    // must refuse before acquiring new resources, despite retained modules.
    std::weak_ptr<NativeRetailGameSession> actual_session=x.startup.game_session;
    x.main.reset();x.startup.game_record_reset.reset();x.startup.game_session.reset();
    check(actual_session.expired(),"rock Session expiration releases the real persistent game-record-reset owner too");
    check(!x.create(pending,f)&&f.kind==RetailArmoryRockRenderError::world&&!pending&&x.world->scene_objects().empty(),
        "rock expired actual Session refuses new resource staging");
}
void verify_completed_owner_aba(const std::filesystem::path&); void verify_allocation_refusal(const std::filesystem::path& root){
    Fixture x(root);RetailArmoryRockRenderFailure f;std::shared_ptr<NativeRetailArmoryRockRenderOwner> pending;
    fail_after=0;auto owner=x.create(pending,f);fail_after=-1;
    check(!owner&&!pending&&x.world->scene_objects().empty()&&f.kind==RetailArmoryRockRenderError::allocation,
        "rock first staging allocation failure leaves no resource or hidden owner");
}
}
int main(int argc,char** argv){
    if(argc!=2){std::fprintf(stderr,"usage: test_native_retail_armory_rocks_render ORIGINAL_CONTENT_VOLUME\n");return 2;}
    try{
        const std::filesystem::path root(argv[1]);verify_real_owner(root);verify_failed_creation_owner(root);verify_allocation_refusal(root);verify_completed_owner_aba(root);
        std::printf("PASS: test_native_retail_armory_rocks_render %zu checks (explicit diagnostic83 scope)\n",checks);return 0;
    }catch(const std::exception& e){fail_after=-1;allocation_hook=nullptr;std::fprintf(stderr,"FAIL rocks render: %s\n",e.what());return 1;}
}


namespace {
void verify_completed_owner_aba(const std::filesystem::path& root){
    Fixture x(root);RetailArmoryRockRenderFailure f;RetailRendererWorldFailure wf;RetailRendererFrameFailure ff;
    std::shared_ptr<NativeRetailArmoryRockRenderOwner> pending;
    auto owner=x.create(pending,f);check(owner&&!pending,"rock completed ABA real authentic resource owner");
    auto replacement=x.world->scene_objects().front();const auto old=replacement.identity;
    const auto id=replacement.id;auto external=x.frames->create_base_frame(ff);check(bool(external),"rock ABA replacement owns separate actual root");
    replacement.frame=*external;replacement.material={};
    check(x.world->remove_scene_object(id,wf)&&x.world->add_scene_object(std::move(replacement),wf),
        "rock original instance removed and same native numeric ID reused");
    const auto fresh=x.world->scene_objects().back().identity;
    check(!fresh.same_identity(old)&&owner->retire(f)&&owner->observe(f)->retired&&x.world->scene_objects().size()==1&&
        x.world->scene_objects().front().identity.same_identity(fresh),"completed rock teardown preserves foreign replacement lifetime");
    auto remaining=x.frames->observe_module(ff);
    check(remaining&&remaining->live_base_frames==1,"completed ABA cleanup releases every owned root and keeps replacement root");
    check(x.world->remove_scene_object(fresh,wf)&&x.frames->destroy_leaf(*external,ff)&&
        x.frames->observe_module(ff)->live_base_frames==0,"foreign replacement actual owner performs final zero-leak cleanup");
}
} // namespace
