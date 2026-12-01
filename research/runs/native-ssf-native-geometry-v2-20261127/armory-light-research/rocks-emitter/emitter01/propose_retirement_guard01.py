"""D-only read-only guard and known-root component reset proposal; no build."""
from pathlib import Path
import hashlib,json,shutil
E=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
O=E/'emitter01/task-retirement-proposal01';O.mkdir();P=O/'proposal'
names=['runtime/include/mka/retail_task_registry.hpp','runtime/src/native/retail_task_registry.cpp',
 'runtime/src/native/retail_armory_rocks_emitter.cpp','tests/test_retail_armory_rocks_emitter.cpp']
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
before=[pin(F/n)for n in names]
for n in names:
 for dst in [P/n,O/'before'/n]:dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(F/n,dst)
def replace(name,old,new):
 p=P/name;raw=p.read_bytes();nl=b'\r\n'if b'\r\n'in raw else b'\n'
 a=old.encode().replace(b'\n',nl);b=new.encode().replace(b'\n',nl);assert raw.count(a)==1,(name,old)
 p.write_bytes(raw.replace(a,b))
replace(names[0],'    bool clear_current_task(RetailTaskRegistryFailure&) noexcept;',
'''    // Read-only native safety preflight for exact ACTIVE task identity.
    // Exposes12EE70's current/retentionbit2 guard BEFORE caller unlink; it
    // neither clearscurrent nor substitutes an inactive/retained task.
    std::optional<bool> task_payload_release_allowed_from_12ee70(
        const std::shared_ptr<NativeRetailTaskObject>&,
        RetailTaskRegistryFailure&) const noexcept;
    bool clear_current_task(RetailTaskRegistryFailure&) noexcept;''')
replace(names[1],'bool NativeRetailTaskRegistry::clear_current_task(RetailTaskRegistryFailure& f) noexcept {',
'''std::optional<bool> NativeRetailTaskRegistry::task_payload_release_allowed_from_12ee70(
    const std::shared_ptr<NativeRetailTaskObject>& task,
    RetailTaskRegistryFailure& f) const noexcept {
    if(!access(f)) return {};
    if(!task || !owns(task)) {
        fail(f,RetailTaskRegistryError::foreign_task,"12EE70 native retirement task owner");return {};
    }
    for(const auto& link:active_) if(link.object==task) {
        if(!task->cookie_ || task->retired_ || !task->body_ || link.cached_cookie!=task->cookie_) {
            fail(f,RetailTaskRegistryError::invalid_body,"12EE70 native retirement active lifetime");return {};
        }
        return current_!=task && !task->retain_flag2_;
    }
    fail(f,RetailTaskRegistryError::foreign_task,"12EE70 native retirement requires active link");return {};
}
bool NativeRetailTaskRegistry::clear_current_task(RetailTaskRegistryFailure& f) noexcept {''')
replace(names[2],''' if(!registry)return fail(f,RetailArmoryRocksEmitterError::task_domain,"A010 retirement actual registry unavailable");
 auto found=registry->armory_rocks_data_from_12e930(task,saved_task_cookie_,f.registry);''',
''' if(!registry)return fail(f,RetailArmoryRocksEmitterError::task_domain,"A010 retirement actual registry unavailable");
 // Native safety divergence: original12FA00 may unlink before the virtual
 //12EE70 guard returns. Preserve this actual active task for the explicit
 // later12F030 source reset instead of losing cleanup reachability.
 const auto releasable=registry->task_payload_release_allowed_from_12ee70(task,f.registry);
 if(!releasable)return fail(f,RetailArmoryRocksEmitterError::task_registry,"A010 retirement exact active lifetime preflight failed");
 if(!*releasable)return fail(f,RetailArmoryRocksEmitterError::cleanup,"A010 current/retention source guard blocks retirement before unlink");
 auto found=registry->armory_rocks_data_from_12e930(task,saved_task_cookie_,f.registry);''')
replace(names[3],' static auto required_data(NativeRetailArmoryRocksEmitter& e){return e.data_.lock();}',
''' static auto required_data(NativeRetailArmoryRocksEmitter& e){return e.data_.lock();}
 static auto task(NativeRetailArmoryRocksEmitter& e){return e.task_.lock();}''')
replace(names[3],''' check(x.emitter->retire_task(f),"emitter actualA010 data and body retirement");''',
''' // Direct close is not source-current release. Prove refusal preserves the
 // exact live link/body/resources before the genuine component reset phase.
 RetailTaskDomainFailure retirement_df;RetailTaskRegistryFailure retirement_rf;
 auto* registry=x.domain->registry(retirement_df);auto source_task=NativeRetailArmoryRocksEmitterTestAccess::task(e);
 const auto before_guard=registry?registry->observe(retirement_rf):std::nullopt;
 check(before_guard&&source_task&&before_guard->ordered.size()==2&&before_guard->retained_links==0&&before_guard->pending_links==0,
   "emitter preclose has only actual5001 andA010 live source links");
 check(std::all_of(before_guard->ordered.begin(),before_guard->ordered.end(),[&](const auto& row){
   return (row.object==x.camera_task&&row.kind==0x5001)||(row.object==source_task&&row.kind==0xa010);}),
   "emitter explicit12F030 component root contains no unrelated tasks");
 check(!x.emitter->retire_task(f)&&f.kind==RetailArmoryRocksEmitterError::cleanup,
   "emitter current source guard refuses direct retirement before destructive unlink");
 const auto after_guard=registry->observe(retirement_rf);
 check(after_guard&&after_guard->ordered.size()==before_guard->ordered.size()&&after_guard->retained_links==0&&after_guard->pending_links==0&&
   !after_guard->after_effect_unknown&&std::equal(before_guard->ordered.begin(),before_guard->ordered.end(),after_guard->ordered.begin(),
    [](const auto& a,const auto& b){return a.object==b.object&&a.object_cookie==b.object_cookie&&a.cached_cookie==b.cached_cookie;}),
   "emitter guarded refusal preserves exact active task lifetimes and links");
 check(bool(x.emitter->observe(f)),"emitter guarded direct close preserves live body/data");
 // Explicit source186328/12F030 COMPONENT preclose only. This does not
 // pretend125D60 itself cancels tasks or implement full1861B0 owner order.
 check(x.domain->cancel_first_root_from_12f030(retirement_df),"emitter explicit source12F030 component preclose");
 const auto cancelled=registry->observe(retirement_rf);
 check(cancelled&&cancelled->ordered.empty()&&!cancelled->retained_links&&!cancelled->pending_links,
   "emitter actual5001 cleanup");
 x.camera_task.reset(); // Completed source cleanup is not retried as stale.
 check(!x.emitter->observe(f)&&f.kind==RetailArmoryRocksEmitterError::retired,
   "emitter source12F030 actually retiresA010 body/data before resource cleanup");
 check(x.emitter->retire_task(f),"emitter actualA010 data and body retirement");''')
assert before==[pin(F/n)for n in names]
receipt=dict(schema='mkar.emitter-retirement-preflight-proposal.v1',status='D_ONLY_NOT_COMPILED',controller=pin(Path(__file__)),
 source_contract=pin(E/'emitter01/task-retirement-source01/TASK_RETIREMENT_SOURCE_CONTRACT.json'),canonical_before=before,
 files=[pin(P/n)for n in names],scope='Read-only active-task source guard, emitter preflight safety divergence, explicit known-only-root12F030 component fixture boundary. No125D60universal cancel.',
 builds=0,runs=0,canonical_edits=0)
(O/'PROPOSAL01.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(pin(O/'PROPOSAL01.json')))
