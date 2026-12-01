#pragma once
#include "mka/retail_task_execution.hpp"
#include "mka/retail_game_pool.hpp"
#include "mka/retail_observer_list.hpp"
#include "mka/retail_input_task_argument.hpp"
#include "mka/retail_task_script_context.hpp"

#include <cstddef>
#include <cstdint>
#include <list>
#include <memory>
#include <optional>
#include <thread>
#include <utility>
#include <vector>

namespace mka::retail {

enum class RetailTaskRegistryError {
    none, wrong_thread, invalid_body, foreign_task, already_linked,
    retired_task, retention_guard, callout_active, after_effect_unknown,
    unsupported_source_branch, game_pool, observer_list, execution, allocation,
    native_exception, input_argument, script_context
};
struct RetailTaskRegistryFailure {
    RetailTaskRegistryError kind{RetailTaskRegistryError::none};
    const char* operation{""};
    RetailGamePoolFailure pool{};
    RetailObserverListFailure observer{};
    RetailTaskExecutionFailure execution{};
    RetailInputTaskArgumentFailure argument{};
    RetailTaskScriptContextFailure script_context{};
};

// Set by the original constructor path, never inferred from task kind.
enum class RetailTaskProgramClass { plain_12ec50, retained_frame_12ea90 };

// A published task must have executable native code and a real retirement
// capability. Test clients provide explicit CPU-only bodies. The retail body
// producers (18E100, 2800F0 and others) remain separate source work.
class NativeRetailTaskBody : public NativeRetailTaskContinuation {
public:
    virtual ~NativeRetailTaskBody() = default;
    // Native lifetime hook for task-body owned state, not an extra retail
    // virtual call. Stock 12EC50 task vtable+0xC is 12EFB0; the selective
    // route performs its current/bit2 guard and cookie writes. Stock 12EC50
    // drains nested lists before native release; retained-frame 12EA90
    // releases its native frame first. This hook is not a game callback.
    virtual void cleanup(bool release_allowed) = 0;
};

// Capability for the actual owned 291C00/12DE80 A010 data producer. The
// emitter supplies its typed fields, source cookie and real retirement;
// this marker neither creates an emitter nor interprets a source layout.
class NativeRetailArmoryRockTaskData : public NativeRetailObservedObject {};

class NativeRetailTaskObject final {
public:
    ~NativeRetailTaskObject() = default;
    NativeRetailTaskObject(const NativeRetailTaskObject&) = delete;
    NativeRetailTaskObject& operator=(const NativeRetailTaskObject&) = delete;
private:
    friend class NativeRetailTaskRegistry;
    friend class NativeRetailTaskExecution;
    NativeRetailTaskObject(RetailTaskProgramClass program_class,
        std::uint32_t kind, std::int32_t priority,
        std::uint32_t cookie, std::shared_ptr<NativeRetailTaskBody> body) noexcept
        : kind_(kind), priority_(priority), cookie_(cookie),
          program_class_(program_class), body_(body),
          continuation_(std::move(body)) {}
    std::uint32_t kind_{}, cookie_{};
    std::int32_t priority_{};
    const RetailTaskProgramClass program_class_;
    std::shared_ptr<NativeRetailTaskBody> body_;
    // Both constructors clear distinct E8 and EC observer heads.
    std::shared_ptr<NativeRetailObserverList> observers_e8_, observers_ec_;
    // Only the separately proved 12EC50(1) A010 birth requires this data.
    // E8 owns it; this weak identity never substitutes an expired/replaced
    // first live observer with a captured body pointer.
    bool armory_rocks_required_data_{};
    std::weak_ptr<NativeRetailArmoryRockTaskData> required_data_;
    std::uint32_t required_data_cookie_{};
    std::shared_ptr<NativeRetailTaskContinuation> continuation_, wait_resume_;
    float stored_wait_{};
    bool resume_pending_{}, execution_active_{}, execution_transfer_pending_{};
    bool linked_{}, retired_{}, retain_flag2_{};
};

struct RetailTaskLinkObservation {
    std::shared_ptr<NativeRetailTaskObject> object;
    std::uint32_t kind, object_cookie, cached_cookie;
    std::int32_t priority;
    std::uint8_t link_flags;
    RetailTaskProgramClass program_class;
};
struct RetailTaskRegistryObservation {
    std::vector<RetailTaskLinkObservation> ordered;
    std::size_t retained_links{}, recycled_links{}, pending_links{};
    bool after_effect_unknown{};
};

// Native owned ordered links for the source 12ED10 lookup and 12F260 insert
// subset. No source task kind is born here. Publication requires an actual
// native body. The zero-flag 12E670 branch and separately typed born A010
// required-data branch are available; others and the second root need their
// real producers. The source cookie
// is supplied by its real producer; this owner never manufactures a
// monotonic generation or a 32-bit task capacity.
class NativeRetailTaskRegistry final {
public:
    static std::unique_ptr<NativeRetailTaskRegistry> create(
        RetailTaskRegistryFailure&) noexcept;
    static std::unique_ptr<NativeRetailTaskRegistry> create(
        std::shared_ptr<NativeRetailGamePool>, RetailTaskRegistryFailure&) noexcept;
    NativeRetailTaskRegistry(const NativeRetailTaskRegistry&) = delete;
    NativeRetailTaskRegistry& operator=(const NativeRetailTaskRegistry&) = delete;
    std::shared_ptr<NativeRetailGamePool> retained_pool(
        RetailTaskRegistryFailure&) const noexcept;

    // Existing publication is explicitly source 12EC50 plain-task birth.
    std::shared_ptr<NativeRetailTaskObject> publish_task(
        std::uint32_t kind, std::int32_t priority, std::uint32_t source_cookie,
        std::shared_ptr<NativeRetailTaskBody> body,
        RetailTaskRegistryFailure&);
    // A source body with a per-task +E8 list prepares that same native list
    // before publication, then gives the registry its retained identity.
    std::shared_ptr<NativeRetailTaskObject> publish_task(
        std::uint32_t kind, std::int32_t priority, std::uint32_t source_cookie,
        std::shared_ptr<NativeRetailTaskBody> body,
        std::shared_ptr<NativeRetailObserverList> observers_e8,
        std::shared_ptr<NativeRetailObserverList> observers_ec,
        RetailTaskRegistryFailure&);
    // Fixed born A010/plain/priority32 policy, requiring the real source
    // cookie, executable body, owned data and pool. The producer retains
    // rollback responsibility on publication failure; success attaches data
    // to a distinct E8 root before exposing the task. No later flags/hooks,
    // scaled waits, script context or emitter success binding is inferred.
    std::shared_ptr<NativeRetailTaskObject> publish_armory_rocks_task_from_12de80(
        std::uint32_t source_cookie, std::shared_ptr<NativeRetailTaskBody>,
        std::shared_ptr<NativeRetailArmoryRockTaskData>,
        RetailTaskRegistryFailure&);
    // Source 12EA90 retained-frame birth. A real native body owns its typed
    // continuation/frame; no guest-sized stack is allocated by this owner.
    std::shared_ptr<NativeRetailTaskObject> publish_retained_task_from_12ea90(
        std::uint32_t kind, std::int32_t priority, std::uint32_t source_cookie,
        std::shared_ptr<NativeRetailTaskBody> body,
        RetailTaskRegistryFailure&);
    std::shared_ptr<NativeRetailTaskObject> publish_retained_task_from_12ea90(
        std::uint32_t kind, std::int32_t priority, std::uint32_t source_cookie,
        std::shared_ptr<NativeRetailTaskBody> body,
        std::shared_ptr<NativeRetailObserverList> observers_e8,
        std::shared_ptr<NativeRetailObserverList> observers_ec,
        RetailTaskRegistryFailure&);
    // Engaged null means the original not-found result. This lookup may
    // retire stale links and invoke real cleanup; control transfers propagate.
    std::optional<std::shared_ptr<NativeRetailTaskObject>> find_first_live(
        std::uint32_t kind, RetailTaskRegistryFailure&);
    // 12EDC0 stores a persistent kind/mask query, then visits this same
    // first root with callback 12EDE0. Matching cleanup happens under the
    // live link's temporary bit1 guard, before later stale-link recycling.
    bool retire_matching_from_12edc0(
        std::uint32_t full_kind, RetailTaskRegistryFailure&);
    std::optional<std::shared_ptr<NativeRetailInputTaskArgument>>
    input_argument_from_12e930(const std::shared_ptr<NativeRetailTaskObject>&,
                             RetailTaskRegistryFailure&);
    // 292030's actual task/saved-cookie guard precedes effectful12E930.
    // Engaged null is normal absent/stale/retired/zero/mismatched life. A live
    // foreign owner is refused. Only the actual born A010 required-data
    // producer and FIRST liveE8 identity are admitted; no cached fallback.
    std::optional<std::shared_ptr<NativeRetailArmoryRockTaskData>>
    armory_rocks_data_from_12e930(
        const std::shared_ptr<NativeRetailTaskObject>&,
        std::uint32_t expected_source_cookie,RetailTaskRegistryFailure&);
    bool store_object_cookie_from_source(
        const std::shared_ptr<NativeRetailTaskObject>&, std::uint32_t,
        RetailTaskRegistryFailure&) noexcept;
    bool store_link_flags_from_source(
        const std::shared_ptr<NativeRetailTaskObject>&, std::uint8_t,
        RetailTaskRegistryFailure&) noexcept;
    bool store_object_retention_flag2_from_source(
        const std::shared_ptr<NativeRetailTaskObject>&, bool,
        RetailTaskRegistryFailure&) noexcept;
    bool set_current_task(const std::shared_ptr<NativeRetailTaskObject>&,
        RetailTaskRegistryFailure&) noexcept;
    // Read-only native safety preflight for exact ACTIVE task identity.
    // Exposes12EE70's current/retentionbit2 guard BEFORE caller unlink; it
    // neither clearscurrent nor substitutes an inactive/retained task.
    std::optional<bool> task_payload_release_allowed_from_12ee70(
        const std::shared_ptr<NativeRetailTaskObject>&,
        RetailTaskRegistryFailure&) const noexcept;
    bool clear_current_task(RetailTaskRegistryFailure&) noexcept;
    std::shared_ptr<NativeRetailObserverList> current_task_observers_from_158080(
        RetailTaskRegistryFailure&) noexcept;
    // Source 12F030 clears selected/current, then 130AC0 retires first-root
    // live tasks through their actual virtual cleanup before link recycling.
    bool cancel_first_root_from_12f030(RetailTaskRegistryFailure&);
    // Historical name includes only the separately typed A010 data policy;
    // no generic source task flags/hooks or game-step wait branch is exposed.
    // These booleans are explicit stable-pass component inputs. Original
    // 12E670 reloads both gates for each live node; the actual live-control
    // provider is still required before mixed callbacks may change them.
    bool dispatch_first_root_zero_flags_from_12e670(
        bool source_bit5_inhibited, bool source_root_wait_inhibited,
        NativeRetailTaskScriptContextState&,
        RetailTaskRegistryFailure&);
    // Explicit 12FA00 link retirement. A flag-bit1 link is left unchanged.
    bool retire_link(const std::shared_ptr<NativeRetailTaskObject>&,
        RetailTaskRegistryFailure&);
    std::optional<RetailTaskRegistryObservation> observe(
        RetailTaskRegistryFailure&) const noexcept;

private:
    friend class NativeRetailTaskExecution;
    struct Link {
        std::shared_ptr<NativeRetailTaskObject> object;
        std::uint32_t cached_cookie{};
        std::uint8_t flags{};
        std::optional<NativeRetailGamePoolLink> pool_lease;
    };
    NativeRetailTaskRegistry() = default;
    bool access(RetailTaskRegistryFailure&) const noexcept;
    bool owner_thread(RetailTaskRegistryFailure&) const noexcept;
    bool owns(const std::shared_ptr<NativeRetailTaskObject>&) const noexcept;
    std::list<Link>::iterator find_active(
        const std::shared_ptr<NativeRetailTaskObject>&) noexcept;
    bool retire_active(std::list<Link>::iterator, RetailTaskRegistryFailure&);
    bool release_pool_link(Link&, RetailTaskRegistryFailure&) noexcept;
    bool drain_task_observers_from_130ac0(
        NativeRetailTaskObject&, RetailTaskRegistryFailure&);
    // Caller has already applied source current/bit2 guard, published the
    // first cookie zero, and established the callback guard. Pointers are
    // dropped by that caller only after this returns normally.
    bool release_task_payload(NativeRetailTaskObject&,
        RetailTaskRegistryFailure&);
    bool cleanup_missing_required_data(NativeRetailTaskObject&,
        RetailTaskRegistryFailure&);
    std::shared_ptr<NativeRetailTaskObject> publish_task_class(
        RetailTaskProgramClass, std::uint32_t, std::int32_t, std::uint32_t,
        std::shared_ptr<NativeRetailTaskBody>,
        std::shared_ptr<NativeRetailObserverList>,
        std::shared_ptr<NativeRetailObserverList>, RetailTaskRegistryFailure&);

    std::shared_ptr<NativeRetailGamePool> pool_;
    std::list<Link> active_, retained_, pending_, recycled_;
    std::shared_ptr<NativeRetailTaskObject> selected_, current_;
    std::uint32_t selective_kind_{}; // 64DF44, source BSS zero.
    std::uint32_t selective_mask_{}; // 64DF40, source BSS zero.
    bool selective_failure_latched_{}; // Nested after-effect refusal survives outer return.
    bool in_callout_{}, after_effect_unknown_{}, execution_call_active_{}, dispatch_active_{};
    const std::thread::id owner_thread_{std::this_thread::get_id()};
};

} // namespace mka::retail
