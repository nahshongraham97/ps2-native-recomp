import pathlib
B=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\task-helpers01');F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp');P=B/'proposal/tests';P.mkdir(exist_ok=True,parents=True)
s=(F/'tests/test_retail_task_registry.cpp').read_text()
addition=r'''
void check_armory_data_accessor() {
    RetailTaskRegistryFailure f;RetailGamePoolFailure pf;RetailObserverListFailure of;
    std::shared_ptr<NativeRetailGamePool> pool(NativeRetailGamePool::initialize(4,pf));
    auto registry=NativeRetailTaskRegistry::create(pool,f);
    auto body=std::make_shared<CallbackBody>();auto data=std::make_shared<RockData>(201);
    auto task=registry->publish_armory_rocks_task_from_12de80(202,body,data,f);
    check(bool(task),"accessor actual born A010 fixture");
    auto absent=registry->armory_rocks_data_from_12e930({},202,f);
    check(absent&&!*absent&&f.kind==RetailTaskRegistryError::none,"accessor null source pointer normal absence");
    absent=registry->armory_rocks_data_from_12e930(task,203,f);
    check(absent&&!*absent&&f.kind==RetailTaskRegistryError::none,"accessor stale saved task cookie normal absence");
    allocation_attempts=0;fail_allocation_at=0;count_allocations=true;
    auto actual=registry->armory_rocks_data_from_12e930(task,202,f);
    count_allocations=false;fail_allocation_at=-1;
    check(actual&&*actual==data&&allocation_attempts==0,"accessor actual first-live required data is allocation-free");
    auto foreign=NativeRetailTaskRegistry::create(pool,f);
    absent=foreign->armory_rocks_data_from_12e930(task,203,f);
    check(absent&&!*absent,"accessor stale foreign source pointer is absence before ownership selection");
    check(!foreign->armory_rocks_data_from_12e930(task,202,f)&&f.kind==RetailTaskRegistryError::foreign_task,"accessor live matching-cookie foreign owner refuses");
    auto generic=registry->publish_task(0xa010,32,204,std::make_shared<CallbackBody>(),f);
    check(generic&&!registry->armory_rocks_data_from_12e930(generic,204,f)&&f.kind==RetailTaskRegistryError::unsupported_source_branch,"accessor kind and priority cannot fabricate actual required-data birth");
    check(registry->retire_link(generic,f),"accessor generic fixture retirement");
    check(registry->set_current_task(task,f),"accessor exact actual E8 fixture selection");
    auto e8=registry->current_task_observers_from_158080(f);check(bool(e8)&&registry->clear_current_task(f),"accessor actual E8 root obtained");
    auto replacement=std::make_shared<RockData>(205);auto replacement_link=e8->insert_owned_argument_from_12fee0(replacement,of);
    check(replacement_link&&!registry->armory_rocks_data_from_12e930(task,202,f)&&f.kind==RetailTaskRegistryError::unsupported_source_branch,"accessor refuses different actual first data without captured-data fallback");
    check(e8->retire_link_from_12fa00(replacement_link,of),"accessor replacement first object removal");
    actual=registry->armory_rocks_data_from_12e930(task,202,f);check(actual&&*actual==data,"accessor original actual first data returns after foreign head removed");
    data->cookie=206;auto relink=e8->insert_owned_argument_from_12fee0(data,of);
    check(relink&&!registry->armory_rocks_data_from_12e930(task,202,f)&&f.kind==RetailTaskRegistryError::unsupported_source_branch,"accessor same pointer in unproved new data lifetime refuses");
    data->cookie=0;
    absent=registry->armory_rocks_data_from_12e930(task,202,f);
    check(absent&&!*absent&&body->cleanups==0,"accessor missing first data is normal absence and never invents task cleanup");
    check(registry->retire_link(task,f),"accessor original fixture retirement");
    absent=foreign->armory_rocks_data_from_12e930(task,202,f);
    check(absent&&!*absent,"accessor already retired foreign native task is normal stale absence");

    // Cookie-one stale-header cleanup is effectful. This callback also resets
    // the caller's aliased shared_ptr, requiring actual invocation retention.
    auto cleanup=NativeRetailTaskRegistry::create(pool,f);
    auto cleanup_body=std::make_shared<CallbackBody>();auto cleanup_data=std::make_shared<RockData>(211);
    auto cleanup_task=cleanup->publish_armory_rocks_task_from_12de80(212,cleanup_body,cleanup_data,f);
    auto kept_task=cleanup_task;bool guarded=false;
    cleanup_data->cookie=1;cleanup_data->on_cleanup=[&]{
        RetailTaskRegistryFailure nested;guarded=!cleanup->find_first_live(0xa010,nested)&&nested.kind==RetailTaskRegistryError::callout_active;
        cleanup_task.reset();
    };
    absent=cleanup->armory_rocks_data_from_12e930(cleanup_task,212,f);
    check(absent&&!*absent&&guarded&&!cleanup_task&&cleanup_data->cleanups==1&&cleanup_body->cleanups==0,"accessor exact first-live cleanup guarded once and retains actual task across argument reset");
    absent=cleanup->armory_rocks_data_from_12e930(kept_task,212,f);
    check(absent&&!*absent&&cleanup_data->cleanups==1,"accessor empty E8 does not replay completed cleanup");
    check(cleanup->retire_link(kept_task,f),"accessor cleanup fixture retirement");

    auto failing=NativeRetailTaskRegistry::create(pool,f);
    auto failure_data=std::make_shared<RockData>(221);auto failure_body=std::make_shared<CallbackBody>();
    auto failure_task=failing->publish_armory_rocks_task_from_12de80(222,failure_body,failure_data,f);
    failure_data->cookie=1;failure_data->on_cleanup=[]{throw std::runtime_error("constructed actual E8 cleanup failure");};
    check(!failing->armory_rocks_data_from_12e930(failure_task,222,f)&&f.kind==RetailTaskRegistryError::observer_list&&failure_data->cleanups==1,"accessor named effectful E8 cleanup failure");
    check(!failing->armory_rocks_data_from_12e930(failure_task,222,f)&&f.kind==RetailTaskRegistryError::after_effect_unknown&&failure_data->cleanups==1,"accessor ordinary cleanup failure latches actual registry and cannot replay");

    auto transfer=NativeRetailTaskRegistry::create(pool,f);
    auto transfer_data=std::make_shared<RockData>(231);auto transfer_body=std::make_shared<CallbackBody>();
    auto transfer_task=transfer->publish_armory_rocks_task_from_12de80(232,transfer_body,transfer_data,f);
    transfer_data->cookie=1;transfer_data->on_cleanup=[]{throw detail::NativeMainReentry{nullptr,37};};
    bool escaped=false;try{transfer->armory_rocks_data_from_12e930(transfer_task,232,f);}catch(const detail::NativeMainReentry& t){escaped=t.owner==nullptr&&t.value==37;}
    check(escaped&&transfer_data->cleanups==1,"accessor preserves exact Main transfer from actual E8 cleanup");
    check(!transfer->armory_rocks_data_from_12e930(transfer_task,232,f)&&f.kind==RetailTaskRegistryError::observer_list&&transfer_data->cleanups==1,"accessor pending transferred E8 is refusal rather than invented empty success");
    check(!transfer->armory_rocks_data_from_12e930(transfer_task,232,f)&&f.kind==RetailTaskRegistryError::after_effect_unknown,"accessor unresolved prior transfer refusal latches safely");
    bool wrong=false;std::thread other([&]{RetailTaskRegistryFailure tf;wrong=!registry->armory_rocks_data_from_12e930({},0,tf)&&tf.kind==RetailTaskRegistryError::wrong_thread;});other.join();
    check(wrong,"accessor thread boundary precedes source pointer handling");
}
'''
needle='void check_armory_required_data() {';assert needle in s;s=s.replace(needle,addition+'\n'+needle)
s=s.replace('        check_armory_required_data();','        check_armory_required_data();\n        check_armory_data_accessor();')
(P/'test_retail_task_registry.cpp').write_text(s,newline='\n')
s=(F/'tests/test_retail_initial_game_tasks.cpp').read_text();s=s.replace('#include <memory>','#include <memory>\n#include <new>\n#include <thread>')
s=s.replace('namespace {\nvoid check','namespace {\nbool fail_allocations=false;\nvoid check')
needle='}\n\nint main() {'
addition=r'''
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
    check_exclusive_callbacks();'''
assert needle in s;s=s.replace(needle,addition)
(P/'test_retail_initial_game_tasks.cpp').write_text(s,newline='\n')
