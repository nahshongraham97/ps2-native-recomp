#pragma once

#include "mka/retail_game_session.hpp"
#include "mka/retail_renderer_core.hpp"
#include <array>
#include <cstdint>
#include <memory>
#include <optional>
#include <thread>
#include <vector>

namespace mka::retail {

// Neutral identities for the proved startup recipes. No source pointer,
// executable callback address or guest pipeline graph is retained.
enum class RetailRenderDefinitionKind { source_kind_one,source_kind_two };
enum class RetailRenderDefinitionTemplate { startup_a,startup_b,startup_c,startup_d };
struct RetailPendingRenderDefinition {
    std::uint32_t key{},parent_key{};
    RetailRenderDefinitionKind kind{RetailRenderDefinitionKind::source_kind_one};
    RetailRenderDefinitionTemplate recipe_template{RetailRenderDefinitionTemplate::startup_a};
    bool operator==(const RetailPendingRenderDefinition&)const=default;
};

enum class RetailRenderRightsProfile { material,atomic,world_leaf_sector };
enum class RetailRenderRightsBinding { required_unbound };
struct RetailRenderRightsRegistration {
    RetailRenderRightsProfile profile;
    RetailRenderRightsBinding binding{RetailRenderRightsBinding::required_unbound};
    bool operator==(const RetailRenderRightsRegistration&)const=default;
};
struct RetailRenderDefinitionsObservation {
    // Pending values only. There is no built resource or invented GPU token.
    std::vector<RetailPendingRenderDefinition> definitions;
    std::array<RetailRenderRightsRegistration,3> rights;
};

enum class RetailRenderDefinitionsError {
    none,owner,foreign_owner,wrong_thread,retired,reentrant,allocation,
    native_exception,core,duplicate_key,unknown_kind,unknown_template,
    unsupported_definition,unknown_rights_profile,unbound_rights
};
struct RetailRenderDefinitionsFailure {
    RetailRenderDefinitionsError kind{RetailRenderDefinitionsError::none};
    const char* operation{""};
    RetailGameSessionFailure session;
    RetailRendererCoreFailure core;
};

// Actual Core owns one catalogue. Session/Core backlinks are weak, so keeping
// an observation owner cannot extend the game/context or form an ownership cycle.
// This supplies pending definition data only; source engine activation must
// construct real native capabilities or refuse at its required factory.
class NativeRetailRenderDefinitions final
    :public std::enable_shared_from_this<NativeRetailRenderDefinitions> {
public:
    ~NativeRetailRenderDefinitions()=default;
    NativeRetailRenderDefinitions(const NativeRetailRenderDefinitions&)=delete;
    NativeRetailRenderDefinitions& operator=(const NativeRetailRenderDefinitions&)=delete;

    // Bounded inner30E8D0 insertion status, not generic30E690 return semantics.
    // Copies the complete pending value and rejects duplicates by key, not by
    // shared recipe. Inactive insertion never calls a capability factory.
    // After Core construction starts, active insertion behavior is unbound;
    // append refuses with a nested Core registration_closed error.
    bool append(const RetailPendingRenderDefinition&,RetailRenderDefinitionsFailure&) noexcept;
    std::optional<RetailRenderDefinitionsObservation> observe(RetailRenderDefinitionsFailure&)const noexcept;
    // Missing key returns no value with kind==none; refusal sets a named error.
    std::optional<RetailPendingRenderDefinition> find(std::uint32_t,RetailRenderDefinitionsFailure&)const noexcept;
    // Records the three required rights callbacks without claiming their object
    // assignments. Actual use is unbound until separately implemented.
    bool require_rights(RetailRenderRightsProfile,RetailRenderDefinitionsFailure&)const noexcept;

private:
    friend class NativeRetailRendererCore;
    static std::shared_ptr<NativeRetailRenderDefinitions> create(
        const std::shared_ptr<NativeRetailGameSession>&,
        const std::shared_ptr<NativeRetailRendererCore>&,
        RetailRenderDefinitionsFailure&) noexcept;
    NativeRetailRenderDefinitions(const std::shared_ptr<NativeRetailGameSession>&,
        const std::shared_ptr<NativeRetailRendererCore>&) noexcept;
    // No game callout or GPU work. Retirement during an allocation marks the
    // owner immediately; active operations defer value clearing until unwind.
    void retire() noexcept;

    struct Retained {
        std::shared_ptr<const NativeRetailRenderDefinitions> self;
        std::shared_ptr<NativeRetailGameSession> session;
        std::shared_ptr<NativeRetailRendererCore> core;
    };
    std::optional<Retained> retain(RetailRenderDefinitionsFailure&)const noexcept;
    bool validate(const Retained&,RetailRenderDefinitionsFailure&)const noexcept;
    static bool validate_owners(const std::shared_ptr<NativeRetailGameSession>&,
        const std::shared_ptr<NativeRetailRendererCore>&,RetailRenderDefinitionsFailure&) noexcept;

    std::weak_ptr<NativeRetailGameSession> session_;
    std::weak_ptr<NativeRetailRendererCore> core_;
    mutable std::vector<RetailPendingRenderDefinition> definitions_;
    const std::array<RetailRenderRightsRegistration,3> rights_{{
        {RetailRenderRightsProfile::material},
        {RetailRenderRightsProfile::atomic},
        {RetailRenderRightsProfile::world_leaf_sector}}};
    const std::thread::id thread_{std::this_thread::get_id()};
    mutable bool busy_{};
    bool retired_{};
};
} // namespace mka::retail
