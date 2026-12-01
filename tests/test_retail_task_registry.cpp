#include "mka/retail_task_registry.hpp"
#include "../runtime/src/native/retail_main_control.hpp"

#include <cstdio>
#include <cstdlib>
#include <functional>
#include <memory>
#include <new>
#include <stdexcept>
#include <thread>
#include <vector>

using namespace mka::retail;
namespace {
bool count_allocations=false;
long allocation_attempts=0, fail_allocation_at=-1;
void check(bool good,const char* message) {
    if(!good) throw std::runtime_error(message);
}
struct TestBody final: NativeRetailTaskBody {
    explicit TestBody(std::vector<int>& events,int label):events(events),label(label) {}
    NativeTaskStep run() override {
        events.push_back(100+label);
        return NativeTaskStep::returned(1.0f);
    }
    void cleanup(bool release_allowed) override {
        ++cleanup_calls;
        if(!release_allowed) return;
        events.push_back(label);
        if(throw_main) throw detail::NativeMainReentry{nullptr,7};
        if(throw_ordinary) throw std::runtime_error("ordinary cleanup failure");
        if(registry) {
            RetailTaskRegistryFailure f;
            const auto attempted=registry->find_first_live(77,f);
            observed_callout_refusal=!attempted&&
                f.kind==RetailTaskRegistryError::callout_active;
        }
    }
    std::vector<int>& events;
    int label;
    bool throw_main{},throw_ordinary{},observed_callout_refusal{};
    int cleanup_calls{};
    NativeRetailTaskRegistry* registry{};
};
struct RetainedObserved final: NativeRetailObservedObject {
    std::uint32_t source_cookie() const noexcept override { return 1; }
    void cleanup_from_12fa00() override {}
};
struct CallbackBody final: NativeRetailTaskBody {
    NativeTaskStep run() override { ++runs; return action ? action() : NativeTaskStep::returned(1); }
    void cleanup(bool allowed) override {
        ++cleanups;
        if(on_cleanup) on_cleanup(allowed);
    }
    std::function<NativeTaskStep()> action;
    std::function<void(bool)> on_cleanup;
    int runs{},cleanups{};
};
struct RockData final: NativeRetailArmoryRockTaskData {
    explicit RockData(std::uint32_t value):cookie(value) {}
    std::uint32_t source_cookie() const noexcept override { return cookie; }
    void cleanup_from_12fa00() override {
        ++cleanups; cookie=0;
        if(on_cleanup) on_cleanup();
    }
    std::uint32_t cookie;
    int cleanups{};
    std::function<void()> on_cleanup;
};
struct Context final: NativeRetailTaskScriptContext {
    std::uint32_t source_cookie() const noexcept override { return 7; }
    void cleanup_from_12fa00() override {}
};
void check_live_dispatch_mutations() {
    RetailTaskRegistryFailure f;
    NativeRetailTaskScriptContextState context;
    auto registry=NativeRetailTaskRegistry::create(f);
    std::vector<int> order;
    auto first=std::make_shared<CallbackBody>();
    auto tail=std::make_shared<CallbackBody>();
    auto before=std::make_shared<CallbackBody>();
    auto between=std::make_shared<CallbackBody>();
    bool inserted=false;
    before->action=[&] { order.push_back(0); return NativeTaskStep::returned(1); };
    between->action=[&] { order.push_back(2); return NativeTaskStep::returned(1); };
    tail->action=[&] { order.push_back(3); return NativeTaskStep::returned(1); };
    first->action=[&] {
        order.push_back(1);
        if(!inserted) {
            inserted=true;
            check(bool(registry->publish_task(20,0,2,before,f)),"callback inserts before current");
            check(bool(registry->publish_task(21,20,3,between,f)),"callback inserts after current");
        }
        return NativeTaskStep::returned(1);
    };
    check(bool(registry->publish_task(10,10,1,first,f))&&
          bool(registry->publish_task(30,30,4,tail,f)),"mutation fixture tasks published");
    check(registry->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          order==std::vector<int>({1,2,3}),
          "live next after callback includes inserted successor and defers new predecessor");
    order.clear();
    check(registry->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          order==std::vector<int>({0,1,2,3}),"next pass uses actual updated task order");

    auto tail_registry=NativeRetailTaskRegistry::create(f);
    auto only=std::make_shared<CallbackBody>();
    auto appended=std::make_shared<CallbackBody>();
    only->action=[&] {
        check(bool(tail_registry->publish_task(2,20,22,appended,f)),"last callback appends successor");
        return NativeTaskStep::returned(1);
    };
    check(bool(tail_registry->publish_task(1,10,21,only,f))&&
          tail_registry->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          appended->runs==1,"live last link reads newly appended next in same pass");

    auto removals=NativeRetailTaskRegistry::create(f);
    auto remover=std::make_shared<CallbackBody>();
    auto removed=std::make_shared<CallbackBody>();
    auto survivor=std::make_shared<CallbackBody>();
    auto r0=removals->publish_task(1,0,31,remover,f);
    auto r1=removals->publish_task(2,1,32,removed,f);
    auto r2=removals->publish_task(3,2,33,survivor,f);
    remover->action=[&] {
        check(removals->retire_link(r1,f),"callback unlinks its next neighbor");
        return NativeTaskStep::returned(1);
    };
    check(r0&&r1&&r2&&removals->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          removed->runs==0&&removed->cleanups==1&&survivor->runs==1,
          "live successor removal follows new next and does not treat saved next as failure");

    auto stale=NativeRetailTaskRegistry::create(f);
    auto writer=std::make_shared<CallbackBody>();
    auto invalidated=std::make_shared<CallbackBody>();
    auto after=std::make_shared<CallbackBody>();
    auto s0=stale->publish_task(1,0,41,writer,f);
    auto s1=stale->publish_task(2,1,42,invalidated,f);
    auto s2=stale->publish_task(3,2,43,after,f);
    writer->action=[&] {
        check(stale->store_object_cookie_from_source(s1,1,f),"body invalidates next source cookie");
        return NativeTaskStep::returned(1);
    };
    check(s0&&s1&&s2&&stale->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          invalidated->runs==0&&invalidated->cleanups==1&&after->runs==1,
          "stale next saves its successor before cookie-one cleanup and continues");

    auto self=NativeRetailTaskRegistry::create(f);
    auto self_body=std::make_shared<CallbackBody>();
    auto skipped=std::make_shared<CallbackBody>();
    auto self_task=self->publish_task(1,0,51,self_body,f);
    check(bool(self->publish_task(2,1,52,skipped,f)),"self unlink successor prepared");
    self_body->action=[&] {
        check(self->retire_link(self_task,f),"current unlink performs source current guard");
        return NativeTaskStep::returned(1);
    };
    check(!self->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          f.kind==RetailTaskRegistryError::after_effect_unknown&&
          self->observe(f)->after_effect_unknown&&skipped->runs==0&&self_body->cleanups==0,
          "self-unlinked current link refuses recycled-link correspondence after source effects");
    check(!self->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          f.kind==RetailTaskRegistryError::after_effect_unknown,"self unlink refusal cannot replay task");

    auto recursive=NativeRetailTaskRegistry::create(f);
    auto recursive_body=std::make_shared<CallbackBody>();
    auto recursive_task=recursive->publish_task(1,0,61,recursive_body,f);
    NativeRetailTaskExecution execution(*recursive);
    recursive_body->action=[&] {
        RetailTaskExecutionFailure ef;
        const auto before=execution.observe(recursive_task,ef);
        RetailTaskRegistryFailure nested;
        check(before&&!recursive->dispatch_first_root_zero_flags_from_12e670(false,false,context,nested)&&
              nested.kind==RetailTaskRegistryError::callout_active,
              "recursive dispatcher refuses before source state mutation");
        const auto after=execution.observe(recursive_task,ef);
        check(after&&after->stored_wait==before->stored_wait&&after->running==before->running,
              "recursive refusal preserves current wait and execution state");
        return NativeTaskStep::returned(1);
    };
    check(recursive_task&&recursive->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          recursive_body->runs==1&&!recursive->observe(f)->after_effect_unknown,
          "guarded recursive dispatch leaves ordinary outer dispatch usable");
}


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

void check_armory_required_data() {
    RetailTaskRegistryFailure f;
    RetailGamePoolFailure pf;
    RetailObserverListFailure of;
    NativeRetailTaskScriptContextState context;
    auto no_pool=NativeRetailTaskRegistry::create(f);
    auto body=std::make_shared<CallbackBody>();
    auto data=std::make_shared<RockData>(71);
    check(!no_pool->publish_armory_rocks_task_from_12de80(72,body,data,f)&&
          f.kind==RetailTaskRegistryError::game_pool,
          "A010 required data cannot bypass real owned observer pool");
    std::shared_ptr<NativeRetailGamePool> pool(NativeRetailGamePool::initialize(2,pf));
    auto registry=NativeRetailTaskRegistry::create(pool,f);
    check(registry&&!registry->publish_armory_rocks_task_from_12de80(72,body,{},f)&&
          f.kind==RetailTaskRegistryError::invalid_body&&
          !registry->publish_armory_rocks_task_from_12de80(0,body,data,f)&&
          f.kind==RetailTaskRegistryError::unsupported_source_branch,
          "A010 missing data and unproved zero source cookie refuse without publication");
    std::shared_ptr<NativeRetailObserverList> actual_e8;
    body->action=[&] {
        actual_e8=registry->current_task_observers_from_158080(f);
        const auto actual=actual_e8 ? actual_e8->first_live_from_130860(of) :
            std::optional<std::shared_ptr<NativeRetailObservedObject>>{};
        check(actual&&*actual==data,"A010 body resolves actual owned E8 data identity");
        return NativeTaskStep::returned(1);
    };
    auto task=registry->publish_armory_rocks_task_from_12de80(72,body,data,f);
    auto observed=registry->observe(f);
    check(task&&observed&&observed->ordered.size()==1&&observed->ordered[0].kind==0xa010&&
          observed->ordered[0].priority==32&&observed->ordered[0].program_class==RetailTaskProgramClass::plain_12ec50,
          "A010 publication fixes only proved plain kind and priority");
    check(registry->store_link_flags_from_source(task,0x80,f)&&
          !registry->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          f.kind==RetailTaskRegistryError::unsupported_source_branch&&body->runs==0&&
          registry->store_link_flags_from_source(task,0,f),
          "A010 publication does not admit unknown later task-link flags");
    check(registry->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&body->runs==1&&
          registry->dispatch_first_root_zero_flags_from_12e670(true,false,context,f)&&body->runs==1&&
          registry->dispatch_first_root_zero_flags_from_12e670(false,true,context,f)&&body->runs==1&&
          registry->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&body->runs==2,
          "A010 required-data policy preserves fixed-one readiness and both live pause gates");
    std::vector<int> cleanup_order;
    data->on_cleanup=[&] { cleanup_order.push_back(1); };
    body->on_cleanup=[&](bool allowed) { check(allowed,"A010 source cleanup release permitted");cleanup_order.push_back(2); };
    body->action=[] { return NativeTaskStep::returned(-1); };
    check(registry->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          cleanup_order==std::vector<int>({1,2})&&data->cleanups==1&&body->cleanups==1,
          "A010 negative return drains owned E8 data before plain body cleanup");
    check(registry->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          registry->observe(f)->ordered.empty()&&body->cleanups==1&&data->cleanups==1,
          "later stale wrapper recycling never repeats required data or body cleanup");

    auto expired=NativeRetailTaskRegistry::create(pool,f);
    auto expired_body=std::make_shared<CallbackBody>();
    auto expired_data=std::make_shared<RockData>(81);
    auto expired_task=expired->publish_armory_rocks_task_from_12de80(82,expired_body,expired_data,f);
    auto source_context=std::make_shared<Context>();
    RetailTaskScriptContextFailure cf;
    check(context.publish_matched_context_from_2168f0(source_context,cf),"pre-existing typed context prepared");
    expired_data->cookie=0;
    check(expired_task&&expired->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          expired_body->runs==0&&expired_body->cleanups==1&&expired_data->cleanups==0&&
          context.active_context(cf)&&*context.active_context(cf)==source_context,
          "expired required data cleans task before body and skips normal-return context clear");
    check(expired->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          expired->observe(f)->ordered.empty()&&expired_body->cleanups==1,
          "expired required data task wrapper is recycled only on later stale pass");

    auto stale=NativeRetailTaskRegistry::create(pool,f);
    auto stale_body=std::make_shared<CallbackBody>();
    auto stale_data=std::make_shared<RockData>(91);
    auto stale_task=stale->publish_armory_rocks_task_from_12de80(92,stale_body,stale_data,f);
    std::vector<int> expired_order;
    stale_data->on_cleanup=[&] {
        expired_order.push_back(1);
        RetailTaskRegistryFailure nested;
        check(!stale->find_first_live(0xa010,nested)&&
              nested.kind==RetailTaskRegistryError::callout_active,
              "required-data stale cleanup cannot introduce unproved registry mutation");
    };
    stale_body->on_cleanup=[&](bool) { expired_order.push_back(2); };
    stale_data->cookie=1;
    check(stale_task&&stale->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          stale_body->runs==0&&expired_order==std::vector<int>({1,2}),
          "required-data stale cookie-one traversal performs actual observer cleanup before task cleanup");

    auto replaced=NativeRetailTaskRegistry::create(pool,f);
    auto replacement_body=std::make_shared<CallbackBody>();
    auto original_data=std::make_shared<RockData>(101);
    auto other_data=std::make_shared<RockData>(102);
    replacement_body->action=[&] {
        auto root=replaced->current_task_observers_from_158080(f);
        check(root&&root->insert_owned_argument_from_12fee0(other_data,of),"fixture inserts unbound first data");
        return NativeTaskStep::returned(1);
    };
    auto replacement_task=replaced->publish_armory_rocks_task_from_12de80(103,replacement_body,original_data,f);
    check(replacement_task&&replaced->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          !replaced->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          f.kind==RetailTaskRegistryError::unsupported_source_branch&&replacement_body->runs==1,
          "A010 replacement first live data refuses without captured-data fallback");

    auto rebound=NativeRetailTaskRegistry::create(pool,f);
    auto rebound_body=std::make_shared<CallbackBody>();
    auto rebound_data=std::make_shared<RockData>(104);
    rebound_body->action=[&] {
        auto root=rebound->current_task_observers_from_158080(f);
        rebound_data->cookie=105;
        check(root&&root->insert_owned_argument_from_12fee0(rebound_data,of),
              "fixture relinks same data object with different source lifetime");
        return NativeTaskStep::returned(1);
    };
    auto rebound_task=rebound->publish_armory_rocks_task_from_12de80(106,rebound_body,rebound_data,f);
    check(rebound_task&&rebound->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          !rebound->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          f.kind==RetailTaskRegistryError::unsupported_source_branch&&rebound_body->runs==1,
          "A010 born data policy refuses same-object relink into an unproved new lifetime");

    auto transfer=NativeRetailTaskRegistry::create(pool,f);
    auto transfer_body=std::make_shared<CallbackBody>();
    auto transfer_data=std::make_shared<RockData>(111);
    auto transfer_task=transfer->publish_armory_rocks_task_from_12de80(112,transfer_body,transfer_data,f);
    transfer_data->cookie=0;
    transfer_body->on_cleanup=[](bool) { throw detail::NativeMainReentry{nullptr,19}; };
    bool transferred=false;
    try { transfer->dispatch_first_root_zero_flags_from_12e670(false,false,context,f); }
    catch(const detail::NativeMainReentry& why) {transferred=why.owner==nullptr&&why.value==19;}
    check(transfer_task&&transferred&&transfer_body->cleanups==1&&transfer_body->runs==0&&
          transfer->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          transfer_body->cleanups==1,"required-data cleanup preserves Main transfer without replay");

    auto failure=NativeRetailTaskRegistry::create(pool,f);
    auto failure_body=std::make_shared<CallbackBody>();
    auto failure_data=std::make_shared<RockData>(121);
    auto failure_task=failure->publish_armory_rocks_task_from_12de80(122,failure_body,failure_data,f);
    failure_data->cookie=0;
    failure_body->on_cleanup=[](bool) { throw std::runtime_error("required cleanup failure"); };
    check(failure_task&&!failure->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          f.kind==RetailTaskRegistryError::native_exception&&failure_body->cleanups==1&&
          !failure->dispatch_first_root_zero_flags_from_12e670(false,false,context,f)&&
          f.kind==RetailTaskRegistryError::after_effect_unknown&&failure_body->cleanups==1,
          "required-data cleanup failure latches partial effect and cannot replay");

    // Publication is transactional native staging. The actual data producer
    // retains rollback responsibility until the task becomes observable.
    std::shared_ptr<NativeRetailGamePool> measured_pool(NativeRetailGamePool::initialize(2,pf));
    auto measured=NativeRetailTaskRegistry::create(measured_pool,f);
    auto measured_body=std::make_shared<CallbackBody>();
    auto measured_data=std::make_shared<RockData>(131);
    allocation_attempts=0;fail_allocation_at=-1;count_allocations=true;
    auto measured_task=measured->publish_armory_rocks_task_from_12de80(132,measured_body,measured_data,f);
    count_allocations=false;
    const auto cuts=allocation_attempts;
    check(measured_task&&cuts>0,"A010 publication measures owned-root/data/task staging allocations");
    for(long cut=0;cut<cuts;++cut) {
        std::shared_ptr<NativeRetailGamePool> fault_pool(NativeRetailGamePool::initialize(2,pf));
        auto fault_registry=NativeRetailTaskRegistry::create(fault_pool,f);
        auto fault_body=std::make_shared<CallbackBody>();
        auto fault_data=std::make_shared<RockData>(141);
        allocation_attempts=0;fail_allocation_at=cut;count_allocations=true;
        auto refused=fault_registry->publish_armory_rocks_task_from_12de80(142,fault_body,fault_data,f);
        count_allocations=false;fail_allocation_at=-1;
        check(!refused&&f.kind!=RetailTaskRegistryError::none&&
              fault_registry->observe(f)->ordered.empty()&&
              fault_pool->observe(pf)->active_records==0&&fault_data->cookie==141&&
              fault_data->cleanups==0&&fault_body->cleanups==0,
              "each A010 staging cut leaves roots empty and unpublished producer data owned by caller");
    }
}
std::shared_ptr<NativeRetailTaskObject> publish(NativeRetailTaskRegistry& registry,
    std::uint32_t kind,std::int32_t priority,std::uint32_t cookie,
    const std::shared_ptr<TestBody>& body) {
    RetailTaskRegistryFailure f;
    auto task=registry.publish_task(kind,priority,cookie,body,f);
    check(task&&f.kind==RetailTaskRegistryError::none,"real native task body published");
    return task;
}
}
void* operator new(std::size_t size) {
    if(count_allocations&&allocation_attempts++==fail_allocation_at)
        throw std::bad_alloc();
    if(void* p=std::malloc(size?size:1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p,std::size_t) noexcept { std::free(p); }

int main() {
    try {
        std::puts("SOURCE_ARMORY_TASK_BOUNDARY_READY");
        check_live_dispatch_mutations();
        check_armory_required_data();
        check_armory_data_accessor();
        RetailTaskRegistryFailure f;
        auto registry=NativeRetailTaskRegistry::create(f);
        check(bool(registry),"native dynamic task registry born");
        check(!registry->publish_task(1,4,1,{},f)&&
              f.kind==RetailTaskRegistryError::invalid_body,
              "kind metadata alone cannot become a live task");
        std::vector<int> events;
        auto b0=std::make_shared<TestBody>(events,0);
        auto b1=std::make_shared<TestBody>(events,1);
        auto b2=std::make_shared<TestBody>(events,2);
        auto b3=std::make_shared<TestBody>(events,3);
        auto t0=publish(*registry,17,4,11,b0);
        auto t1=publish(*registry,17,-2,12,b1);
        auto t2=publish(*registry,17,4,13,b2);
        auto t3=publish(*registry,19,32,14,b3);
        auto order=registry->observe(f);
        check(order&&order->ordered.size()==4&&
              order->ordered[0].object==t1&&order->ordered[1].object==t0&&
              order->ordered[2].object==t2&&order->ordered[3].object==t3,
              "signed priority ascends, and equal-priority publication follows equals");
        auto first=registry->find_first_live(17,f);
        check(first&&*first==t1,"lookup returns first actual matching object in link order");
        const auto direct_step=b0->run();
        check(direct_step.kind==NativeTaskStepKind::returned_float,
              "test body supplies a typed native result");
        check(events.size()==1&&events[0]==100,"published body is executable native code");
        check(registry->store_object_cookie_from_source(t1,8,f),
              "source cookie writer may replace identity with arbitrary value");
        first=registry->find_first_live(17,f);
        order=registry->observe(f);
        check(first&&*first==t0&&order&&order->ordered.size()==3&&
              order->retained_links==1&&events.size()==1,
              "stale lookup saves next, writes cached one, and skips cleanup for cookie eight");
        check(events.size()==1&&registry->observe(f)->retained_links==1,
              "unlinked stale task remains owned with no invented cleanup caller");

        // Source 12ED10 writes cached identity one before 12FA00. If the
        // object's real cookie is one, virtual cleanup still runs.
        auto one=publish(*registry,23,5,9,std::make_shared<TestBody>(events,4));
        check(registry->store_object_cookie_from_source(one,1,f),
              "source cookie one is admitted without monotonic generation rule");
        auto absent=registry->find_first_live(23,f);
        check(absent&&!*absent&&events.back()==4&&
              registry->observe(f)->recycled_links>=1,
              "stale cached one equals object cookie one and reaches cleanup");

        auto guarded=publish(*registry,31,6,15,std::make_shared<TestBody>(events,5));
        check(registry->store_link_flags_from_source(guarded,2,f)&&
              registry->retire_link(guarded,f)&&
              registry->observe(f)->ordered.size()==4,
              "12FA00 flag bit1 skips unlink and recycle");
        check(registry->store_link_flags_from_source(guarded,1,f)&&
              registry->retire_link(guarded,f)&&
              registry->observe(f)->retained_links==2&&events.back()!=5,
              "flag bit0 suppresses immediate virtual cleanup");

        auto current_body=std::make_shared<TestBody>(events,6);
        auto current=publish(*registry,37,7,16,current_body);
        check(registry->set_current_task(current,f)&&
              registry->store_object_retention_flag2_from_source(current,true,f)&&
              registry->retire_link(current,f)&&
              current_body->cleanup_calls==0&&events.back()!=6&&
              registry->observe(f)->retained_links==3,
              "12FA00 reaches stock12EFB0 current/flag2 guard before native body release");
        check(registry->clear_current_task(f)&&
              registry->store_object_retention_flag2_from_source(current,false,f)&&
              registry->observe(f)->retained_links==3&&events.back()!=6,
              "clearing guards does not invent a second cleanup source point");

        auto reentrant=std::make_shared<TestBody>(events,7);
        reentrant->registry=registry.get();
        auto t7=publish(*registry,41,8,17,reentrant);
        check(registry->retire_link(t7,f)&&reentrant->observed_callout_refusal&&
              events.back()==7,
              "unknown cleanup-time registry mutation is refused by name");

        bool wrong_thread=false;
        std::thread worker([&] {
            RetailTaskRegistryFailure off;
            wrong_thread=!registry->find_first_live(17,off)&&
                off.kind==RetailTaskRegistryError::wrong_thread&&
                !registry->observe(off)&&
                off.kind==RetailTaskRegistryError::wrong_thread;
        });
        worker.join();
        check(wrong_thread&&registry->find_first_live(17,f),
              "foreign thread refusal does not change ordered source links");

        auto insertion=NativeRetailTaskRegistry::create(f);
        auto stale_predecessor=publish(*insertion,60,-5,20,
                                       std::make_shared<TestBody>(events,10));
        auto later=publish(*insertion,61,7,21,
                           std::make_shared<TestBody>(events,11));
        check(insertion->store_object_cookie_from_source(stale_predecessor,22,f),
              "source producer changes predecessor cookie before insertion scan");
        auto between=publish(*insertion,62,4,23,
                             std::make_shared<TestBody>(events,12));
        auto inserted=insertion->observe(f);
        check(inserted&&inserted->ordered.size()==2&&
              inserted->ordered[0].object==between&&
              inserted->ordered[1].object==later&&inserted->retained_links==1,
              "12F260 saves next, retires stale predecessor, then inserts by signed priority");
        check(insertion->observe(f)->retained_links==1,
              "unlinked predecessor remains owned without fabricated cleanup");

        auto throwing=std::make_shared<TestBody>(events,8);
        throwing->throw_main=true;
        auto t8=publish(*registry,43,9,18,throwing);
        bool transferred=false;
        try { registry->retire_link(t8,f); }
        catch(const detail::NativeMainReentry& transfer) {
            transferred=transfer.owner==nullptr&&transfer.value==7;
        }
        order=registry->observe(f);
        check(transferred&&order&&order->pending_links==1&&
              !order->after_effect_unknown&&throwing->cleanup_calls==1&&
              registry->find_first_live(17,f)&&
              f.kind==RetailTaskRegistryError::none,
              "main transfer propagates, retains detached object, and resumes lookup");
        auto resumed=publish(*registry,44,10,19,
                             std::make_shared<TestBody>(events,13));
        check(resumed&&throwing->cleanup_calls==1&&
              registry->observe(f)->pending_links==1,
              "next source publication succeeds without replaying transferred cleanup");

        auto ordinary_registry=NativeRetailTaskRegistry::create(f);
        auto ordinary_body=std::make_shared<TestBody>(events,14);
        ordinary_body->throw_ordinary=true;
        auto ordinary_task=publish(*ordinary_registry,45,11,20,ordinary_body);
        bool ordinary_threw=false;
        try { ordinary_registry->retire_link(ordinary_task,f); }
        catch(const std::runtime_error&) { ordinary_threw=true; }
        auto ordinary_state=ordinary_registry->observe(f);
        check(ordinary_threw&&ordinary_state&&ordinary_state->pending_links==1&&
              ordinary_state->after_effect_unknown&&
              !ordinary_registry->find_first_live(45,f)&&
              f.kind==RetailTaskRegistryError::after_effect_unknown,
              "ordinary callback failure retains pending object and names unknown effect");

        RetailGamePoolFailure pf;
        std::shared_ptr<NativeRetailGamePool> pool(
            NativeRetailGamePool::initialize(2,pf));
        auto failed_scan=NativeRetailTaskRegistry::create(pool,f);
        auto stale_body=std::make_shared<TestBody>(events,15);
        auto stale_task=publish(*failed_scan,61,5,17,stale_body);
        check(failed_scan->set_current_task(stale_task,f),
              "source current task exposes its real nested +E8 list");
        auto nested=failed_scan->current_task_observers_from_158080(f);
        check(bool(nested),"source task owns real +E8 observer root");
        RetailObserverListFailure of;
        auto stubborn=nested->insert_head_from_12f870(
            std::make_shared<RetainedObserved>(),of);
        check(stubborn&&failed_scan->clear_current_task(f)&&
              failed_scan->store_object_cookie_from_source(stale_task,1,f),
              "real source cookie-one stale path with retained nested observer");
        auto refused=failed_scan->publish_task(
            62,6,20,std::make_shared<TestBody>(events,16),f);
        check(!refused&&f.kind==RetailTaskRegistryError::observer_list&&
              failed_scan->observe(f)->after_effect_unknown,
              "12F260 stale cleanup failure cannot still publish a task");

        auto fault_body=std::make_shared<TestBody>(events,9);
        auto measured=NativeRetailTaskRegistry::create(f);
        allocation_attempts=0;fail_allocation_at=-1;count_allocations=true;
        auto measured_task=measured->publish_task(50,4,1,fault_body,f);
        count_allocations=false;
        const auto cuts=allocation_attempts;
        check(measured_task&&cuts>0,"publication has actual native object/link allocations");
        for(long cut=0;cut<cuts;++cut) {
            auto fault_registry=NativeRetailTaskRegistry::create(f);
            allocation_attempts=0;fail_allocation_at=cut;count_allocations=true;
            auto failed=fault_registry->publish_task(50,4,1,fault_body,f);
            count_allocations=false;fail_allocation_at=-1;
            check(!failed&&f.kind==RetailTaskRegistryError::allocation&&
                  fault_registry->observe(f)->ordered.empty(),
                  "each pre-publication allocation cut leaves source root empty");
        }
        std::puts("PASS_NATIVE_ARMORY_TASK_BOUNDARY");
        std::printf("PASS native retail ordered task registry: %ld publication allocation cuts; actual task producers/dispatch/main gate open\n",cuts);
        return 0;
    } catch(const std::exception& e) {
        count_allocations=false;fail_allocation_at=-1;
        std::fprintf(stderr,"FAIL native retail task registry: %s\n",e.what());
        return 1;
    }
}
