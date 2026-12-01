import pathlib,difflib,json,hashlib
E=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');B=E/'task-helpers01';P=B/'proposal';F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
files=['runtime/include/mka/retail_initial_game_tasks.hpp','runtime/src/native/retail_initial_game_tasks.cpp','runtime/include/mka/retail_task_registry.hpp','runtime/src/native/retail_task_registry.cpp']
base={n:(F/n).read_text() for n in files};changes={}
s=base[files[0]].replace('allocation, native_exception\n','allocation, native_exception, callback_occupied\n')
needle='    std::optional<RetailInitialCameraObservation> observe_camera('
addition='''    // Native Scene publication lease: never overwrite an existing target.
    // This operation performs no allocation; stage all observer/Scene owners
    // before this final callback-slot commit. Generic bind remains unchanged.
    bool bind_callback_if_empty_from_native_source(
        RetailInitialGameTaskCallback,
        std::shared_ptr<NativeRetailObserverCallback>,
        RetailInitialGameTaskFailure&) noexcept;
    // Clear only this exact expected target. Already absent or replaced is
    // successful no-effect release; another producer's target is preserved.
    bool release_callback_if_same_from_native_source(
        RetailInitialGameTaskCallback,
        const std::shared_ptr<NativeRetailObserverCallback>& expected,
        RetailInitialGameTaskFailure&) noexcept;
'''
assert needle in s;s=s.replace(needle,addition+needle);changes[files[0]]=s
s=base[files[1]];needle='std::optional<RetailInitialCameraObservation>\nNativeRetailInitialGameTasks::observe_camera('
addition='''bool NativeRetailInitialGameTasks::bind_callback_if_empty_from_native_source(
    RetailInitialGameTaskCallback which,
    std::shared_ptr<NativeRetailObserverCallback> callback,
    RetailInitialGameTaskFailure& f) noexcept {
    if(!access(f)) return false;
    const auto index=callback_index(which);
    if(index>=callbacks_.size() || !callback)
        return fail(f,RetailInitialGameTaskError::missing_callback,
                    "initial game task exclusive callback target absent");
    if(callbacks_[index])
        return fail(f,RetailInitialGameTaskError::callback_occupied,
                    "initial game task callback slot already bound");
    callbacks_[index]=std::move(callback);
    return true;
}

bool NativeRetailInitialGameTasks::release_callback_if_same_from_native_source(
    RetailInitialGameTaskCallback which,
    const std::shared_ptr<NativeRetailObserverCallback>& expected,
    RetailInitialGameTaskFailure& f) noexcept {
    if(!access(f)) return false;
    const auto index=callback_index(which);
    if(index>=callbacks_.size() || !expected)
        return fail(f,RetailInitialGameTaskError::missing_callback,
                    "initial game task exact callback release target absent");
    if(callbacks_[index]==expected) callbacks_[index].reset();
    return true;
}

'''
assert needle in s;s=s.replace(needle,addition+needle);changes[files[1]]=s
s=base[files[2]];needle='    bool store_object_cookie_from_source('
addition='''    // 292030's actual task/saved-cookie guard precedes effectful12E930.
    // Engaged null is normal absent/stale/retired/zero/mismatched life. A live
    // foreign owner is refused. Only the actual born A010 required-data
    // producer and FIRST liveE8 identity are admitted; no cached fallback.
    std::optional<std::shared_ptr<NativeRetailArmoryRockTaskData>>
    armory_rocks_data_from_12e930(
        const std::shared_ptr<NativeRetailTaskObject>&,
        std::uint32_t expected_source_cookie,RetailTaskRegistryFailure&);
'''
assert needle in s;s=s.replace(needle,addition+needle);changes[files[2]]=s
s=base[files[3]];needle='bool NativeRetailTaskRegistry::store_object_cookie_from_source('
addition='''std::optional<std::shared_ptr<NativeRetailArmoryRockTaskData>>
NativeRetailTaskRegistry::armory_rocks_data_from_12e930(
    const std::shared_ptr<NativeRetailTaskObject>& task,
    std::uint32_t expected_source_cookie,RetailTaskRegistryFailure& f) {
    if(!access(f)) return {};
    // Retain actual lifetime across effectful cleanup, including a caller
    // callback resetting the public shared_ptr supplied as this argument.
    const auto retained=task;
    if(!retained || retained->retired_ || retained->cookie_==0 ||
       retained->cookie_!=expected_source_cookie)
        return std::shared_ptr<NativeRetailArmoryRockTaskData>{};
    if(!owns(retained)) {
        fail(f,RetailTaskRegistryError::foreign_task,
             "292030 live matching-cookie A010 task has foreign native owner");
        return {};
    }
    if(!retained->armory_rocks_required_data_ || retained->kind_!=0xa010 ||
       retained->priority_!=0x20 ||
       retained->program_class_!=RetailTaskProgramClass::plain_12ec50 ||
       !retained->observers_e8_ || !retained->observers_ec_ ||
       retained->required_data_cookie_==0) {
        fail(f,RetailTaskRegistryError::unsupported_source_branch,
             "12E930 actual born A010 required-data policy unavailable");
        return {};
    }
    std::optional<std::shared_ptr<NativeRetailObservedObject>> first;
    try {
        const bool prior=in_callout_;
        in_callout_=true;
        struct ResolutionGuard {
            bool& active;bool prior;
            ~ResolutionGuard(){active=prior;}
        } guard{in_callout_,prior};
        first=retained->observers_e8_->first_live_from_130860(f.observer);
    } catch(const detail::NativeMainReentry&) {
        throw; // Preserve the existing native nonlocal-transfer contract.
    } catch(const std::bad_alloc&) {
        after_effect_unknown_=true;
        fail(f,RetailTaskRegistryError::allocation,
             "12E930 A010 first-live data cleanup allocation failure");return {};
    } catch(...) {
        after_effect_unknown_=true;
        fail(f,RetailTaskRegistryError::native_exception,
             "12E930 A010 first-live data cleanup exception");return {};
    }
    if(!first) {
        after_effect_unknown_=true;
        fail(f,RetailTaskRegistryError::observer_list,
             "12E930 A010 effectful first-live data resolution failed");return {};
    }
    if(after_effect_unknown_ || selective_failure_latched_ || !owns(retained) ||
       retained->retired_ || retained->cookie_!=expected_source_cookie) {
        after_effect_unknown_=true;
        fail(f,RetailTaskRegistryError::after_effect_unknown,
             "12E930 A010 task lifetime or nested cleanup changed during resolution");return {};
    }
    if(!*first) return std::shared_ptr<NativeRetailArmoryRockTaskData>{};
    const auto expected=retained->required_data_.lock();
    if(!expected || *first!=expected || expected->source_cookie()==0 ||
       expected->source_cookie()!=retained->required_data_cookie_) {
        fail(f,RetailTaskRegistryError::unsupported_source_branch,
             "12E930 A010 first live data replaced or unbound");return {};
    }
    return expected;
}

'''
assert needle in s;s=s.replace(needle,addition+needle);changes[files[3]]=s
patch=''
for n,s in changes.items():
 p=P/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,newline='\n');patch+=''.join(difflib.unified_diff(base[n].splitlines(True),s.splitlines(True),fromfile='a/'+n,tofile='b/'+n))
(B/'TASK_HELPERS.patch').write_text(patch,newline='\n')
(B/'BASE.json').write_text(json.dumps({'scope':'D-only narrow native callback-slot lifecycle and bornA010 data accessor; no generic bind/flags/FX changes','files':[{'path':str(F/n),'sha256':hashlib.sha256((F/n).read_bytes()).hexdigest()}for n in files]},indent=2)+'\n')
