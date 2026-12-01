#include "mka/retail_initial_game_tasks.hpp"

#include <cstdio>
#include <cstdlib>
#include <memory>
#include <new>
#include <thread>

namespace {
bool fail_allocations=false;
void check(bool okay,const char* label) {
    if(!okay) {
        std::fprintf(stderr,"retail initial game tasks: %s\n",label);
        std::abort();
    }
}

struct SeenObject final:mka::retail::NativeRetailObservedObject {
    std::uint32_t source_cookie()const noexcept override{return 55;}
    void cleanup_from_12fa00()override{}
};
struct SeenCallback final:mka::retail::NativeRetailObserverCallback {
    unsigned calls{};
    void invoke(const std::shared_ptr<mka::retail::NativeRetailObservedObject>&)override{++calls;}
};
void check_exclusive_callbacks(){
    using namespace mka::retail;RetailGamePoolFailure pf;RetailGameTaskListFailure lf;RetailInitialGameTaskFailure f;RetailObserverListFailure of;
    std::shared_ptr<NativeRetailGamePool> pool(NativeRetailGamePool::initialize(2,pf));
    auto lists=NativeRetailGameTaskLists::create(pool,lf);auto tasks=NativeRetailInitialGameTasks::create(lists,pool,f);
    auto root=lists->root(RetailGameTaskListRoot::e024,lf);auto object=std::make_shared<SeenObject>();
    auto link=root->insert_head_from_12f870(object,of);check(bool(link),"lease actual populated camera callback root");
    auto old=std::make_shared<SeenCallback>();auto ours=std::make_shared<SeenCallback>();auto later=std::make_shared<SeenCallback>();
    check(tasks->bind_callback_from_native_source(RetailInitialGameTaskCallback::camera_13c540,old,f),"lease preexisting actual generic target");
    check(!tasks->bind_callback_if_empty_from_native_source(RetailInitialGameTaskCallback::camera_13c540,ours,f)&&f.kind==RetailInitialGameTaskError::callback_occupied,"lease occupied callback refuses without replacement");
    check(tasks->run_source_body(RetailInitialGameTaskBodyKind::camera_13c220,{},f)&&old->calls==1&&ours->calls==0,"lease failed publication preserves exact preexisting callback behavior");
    check(tasks->release_callback_if_same_from_native_source(RetailInitialGameTaskCallback::camera_13c540,ours,f)&&tasks->run_source_body(RetailInitialGameTaskBodyKind::camera_13c220,{},f)&&old->calls==2,"lease rollback cannot clear another producer target");
    check(tasks->release_callback_if_same_from_native_source(RetailInitialGameTaskCallback::camera_13c540,old,f),"lease exact old target release");
    fail_allocations=true;const bool bound=tasks->bind_callback_if_empty_from_native_source(RetailInitialGameTaskCallback::camera_13c540,ours,f);fail_allocations=false;
    check(bound&&tasks->run_source_body(RetailInitialGameTaskBodyKind::camera_13c220,{},f)&&ours->calls==1,"lease final bind commits without allocation");
    check(tasks->bind_callback_from_native_source(RetailInitialGameTaskCallback::camera_13c540,later,f),"lease generic bind remains unchanged");
    fail_allocations=true;const bool released=tasks->release_callback_if_same_from_native_source(RetailInitialGameTaskCallback::camera_13c540,ours,f);fail_allocations=false;
    check(released&&tasks->run_source_body(RetailInitialGameTaskBodyKind::camera_13c220,{},f)&&later->calls==1,"lease conditional allocation-free release preserves subsequent replacement");
    check(!tasks->bind_callback_if_empty_from_native_source(static_cast<RetailInitialGameTaskCallback>(99),ours,f)&&f.kind==RetailInitialGameTaskError::missing_callback,"lease invalid callback slot named refusal");
    check(!tasks->release_callback_if_same_from_native_source(RetailInitialGameTaskCallback::camera_13c540,{},f)&&f.kind==RetailInitialGameTaskError::missing_callback,"lease absent expected release target refuses");
    bool wrong=false;std::thread other([&]{RetailInitialGameTaskFailure tf;wrong=!tasks->bind_callback_if_empty_from_native_source(RetailInitialGameTaskCallback::camera_13c540,ours,tf)&&tf.kind==RetailInitialGameTaskError::wrong_thread;});other.join();check(wrong,"lease owner-thread boundary");
    check(tasks->release_callback_if_same_from_native_source(RetailInitialGameTaskCallback::camera_13c540,later,f),"lease exact subsequent owner release");
    check(!tasks->run_source_body(RetailInitialGameTaskBodyKind::camera_13c220,{},f)&&f.kind==RetailInitialGameTaskError::missing_callback,"lease released slot cannot call a retained stale target");
    check(root->retire_link_from_12fa00(link,of),"lease actual observer link cleanup");
}
}
void* operator new(std::size_t n){if(fail_allocations)throw std::bad_alloc();if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}

int main() {
    check_exclusive_callbacks();
    using namespace mka::retail;
    RetailGamePoolFailure pf;
    std::shared_ptr<NativeRetailGamePool> pool(
        NativeRetailGamePool::initialize(3,pf));
    check(bool(pool),"real shared 12DA70 pool");
    RetailGameTaskListFailure lf;
    auto lists=NativeRetailGameTaskLists::create(pool,lf);
    check(bool(lists),"real persistent source callback heads");
    check(lists->clear_from_228b90(lf)&&
          lists->clear_first_pair_from_13c180(lf)&&
          lists->clear_later_pair_from_13c180(lf)&&
          lists->clear_from_139a30(lf)&&lists->clear_from_16c1b0(lf),
          "source constructor head-clear order");
    RetailInitialGameTaskFailure tf;
    auto tasks=NativeRetailInitialGameTasks::create(lists,pool,tf);
    check(bool(tasks),"same pool and callback-head owner");
    RetailGameControlsFailure cf;
    auto controls=NativeRetailGameControls::create(cf);
    check(bool(controls),"real game-info gate owner");
    RetailTaskDomainFailure df;
    auto domain=NativeRetailTaskDomain::create(controls,df);
    check(bool(domain)&&domain->seed_counter_from_185ee0(df)&&
          domain->reset_task_roots_from_12f0d0(pool,df),
          "one source task domain and root birth");
    const auto camera=tasks->publish_source_task(
        RetailInitialGameTaskBodyKind::camera_13c220,*domain,tf);
    const auto actors=tasks->publish_source_task(
        RetailInitialGameTaskBodyKind::actors_13a7a0,*domain,tf);
    const auto scene=tasks->publish_source_task(
        RetailInitialGameTaskBodyKind::scene_16c1f0,*domain,tf);
    const auto per_task=tasks->publish_source_task(
        RetailInitialGameTaskBodyKind::per_task_158080,*domain,tf);
    check(camera&&actors&&scene&&per_task,
          "four executable source task bodies published with real cookies");
    auto* registry=domain->registry(df);
    RetailTaskRegistryFailure rf;
    const auto order=registry->observe(rf);
    check(order&&order->ordered.size()==4&&
          order->ordered[0].kind==0x5001&&
          order->ordered[1].kind==0x500b&&
          order->ordered[2].kind==0x5006&&
          order->ordered[3].kind==0x5003,
          "12F260 signed priority order after source publication order");
    check(domain->dispatch_first_root_zero_flags_from_12e4e0(df),
          "12E670 invokes all four real bodies on source empty-head first frame");
    const auto observation=tasks->observe_camera(tf);
    check(observation&&observation->basis==std::array<float,9>{
              1.0f,0.0f,0.0f,0.0f,1.0f,0.0f,0.0f,0.0f,1.0f}&&
          observation->position==std::array<float,3>{0.0f,0.0f,0.0f}&&
          observation->flags==0x00020003u,
          "127120 no-actor BSS branch writes identity camera and source flags");
    check(domain->cancel_first_root_from_12f030(df)&&
          pool->observe(pf)->active_records==0,
          "12F030 retires four bodies and both per-task nested roots");
    std::puts("native retail initial game tasks: PASS");
}
