#pragma once
#include "mka/retail_game_session.hpp"
#include "mka/retail_renderer_core.hpp"
#include <array>
#include <atomic>
#include <functional>
#include <memory>
#include <optional>
#include <span>
#include <thread>
#include <vector>

namespace mka::retail {
class NativeRetailHAnimHierarchy;
class NativeAnimationTypeRegistry;
class NativeAnimationInterpolator;
struct NativeAnimationTypeEntry;

enum class NativeAnimationError {
 none,owner,wrong_thread,retired,reentrant,duplicate_type,unsupported_type,
 invalid_definition,range,allocation,allocator,native_exception,malformed_stream,
 after_effect_refusal
};
struct NativeAnimationFailure {
 NativeAnimationError kind{NativeAnimationError::none};const char* operation{""};
 RetailRendererAllocatorFailure allocator;
 RetailGameSessionFailure session;
 RetailRendererCoreFailure core;
};
// Logical stream data; the eight real fields have no inferred pose meaning.
struct NativeAnimationHAnimKeyframe {
 std::uint32_t previous_index{};
 std::array<float,8> source_reals;
};
struct NativeAnimationRecord {std::vector<NativeAnimationHAnimKeyframe> keyframes;};
using NativeAnimationStreamRead=std::function<
 std::optional<std::vector<NativeAnimationHAnimKeyframe>>(
  std::span<const std::uint8_t>,std::uint32_t,NativeAnimationFailure&)>;
using NativeAnimationStreamSize=std::function<std::uint32_t(std::uint32_t)>;
struct NativeAnimationSchemeDefinition {
 std::int32_t source_type_id{};
 std::uint32_t interpolation_frame_bytes{},animation_frame_bytes{},custom_data_bytes{};
 NativeAnimationStreamRead stream_read;
 NativeAnimationStreamSize stream_size;
};
struct NativeAnimationSchemeObservation {
 std::int32_t source_type_id{};
 std::uint32_t interpolation_frame_bytes{},animation_frame_bytes{},custom_data_bytes{};
 bool stream_read_bound{},stream_size_bound{};
};
class NativeAnimationTypeHandle final {
public:
 NativeAnimationTypeHandle()noexcept=default;
 bool empty()const noexcept{return !assigned_;}
private:
 friend class NativeAnimationTypeRegistry;
 NativeAnimationTypeHandle(std::weak_ptr<NativeAnimationTypeRegistry> owner,
  std::weak_ptr<const NativeAnimationTypeEntry> entry)noexcept
  :owner_(std::move(owner)),entry_(std::move(entry)),assigned_(true){}
 std::weak_ptr<NativeAnimationTypeRegistry> owner_;
 std::weak_ptr<const NativeAnimationTypeEntry> entry_;
 bool assigned_{};
};
struct NativeAnimationInterpolatorObservation {
 std::uint32_t count{},max_frame_size{};
};
// No source producer has populated these interpolation slots. Their native
// state is explicit; no bytes, default matrices or fabricated keyframe links.
struct NativeAnimationUnproducedInterpolationFrameState {
 enum class Kind {unproduced};
 Kind kind{Kind::unproduced};
};
class NativeAnimationInterpolator final:
 public std::enable_shared_from_this<NativeAnimationInterpolator> {
public:
 ~NativeAnimationInterpolator();
 NativeAnimationInterpolator(const NativeAnimationInterpolator&)=delete;
 NativeAnimationInterpolator& operator=(const NativeAnimationInterpolator&)=delete;
 std::optional<NativeAnimationInterpolatorObservation> observe(NativeAnimationFailure&)const noexcept;
 bool retire(NativeAnimationFailure&)noexcept;
private:
 friend class NativeAnimationTypeRegistry;
 friend class NativeRetailHAnimHierarchy;
 NativeAnimationInterpolator(std::weak_ptr<NativeAnimationTypeRegistry>,
  std::uint32_t,std::uint32_t,
  std::vector<NativeAnimationUnproducedInterpolationFrameState>&&)noexcept;
 // Exact owned-child revocation, never a public lifetime bypass. No callbacks.
 void retire_owned()noexcept;
 void finish_retirement()noexcept;
 std::weak_ptr<NativeAnimationTypeRegistry> owner_;
 const std::uint32_t count_,max_frame_size_;
 std::vector<NativeAnimationUnproducedInterpolationFrameState> frames_;
 std::atomic<bool> active_{true};
 bool operation_active_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
struct NativeAnimationRegistryObservation {
 std::size_t registered_types{},live_interpolators{},initial_record_reserve{};
};
// Authored growing native backend. Source sixteen-entry exhaustion is a
// retained comparison case, not a native registry capacity or guest layout.
class NativeAnimationTypeRegistry final:
 public std::enable_shared_from_this<NativeAnimationTypeRegistry> {
public:
 ~NativeAnimationTypeRegistry();
 NativeAnimationTypeRegistry(const NativeAnimationTypeRegistry&)=delete;
 NativeAnimationTypeRegistry& operator=(const NativeAnimationTypeRegistry&)=delete;
 bool register_scheme(const NativeAnimationSchemeDefinition&,NativeAnimationFailure&)noexcept;
 std::optional<NativeAnimationTypeHandle> find(std::int32_t,NativeAnimationFailure&)const noexcept;
 std::optional<NativeAnimationSchemeObservation> observe(
  const NativeAnimationTypeHandle&,NativeAnimationFailure&)const noexcept;
 std::optional<std::vector<NativeAnimationHAnimKeyframe>> read(
  const NativeAnimationTypeHandle&,std::span<const std::uint8_t>,std::uint32_t,
  NativeAnimationFailure&)noexcept;
 std::optional<std::uint32_t> stream_size(
  const NativeAnimationTypeHandle&,std::uint32_t,NativeAnimationFailure&)noexcept;
 std::shared_ptr<NativeAnimationInterpolator> create_interpolator(
  std::uint32_t count,std::uint32_t max_frame_size,NativeAnimationFailure&)noexcept;
 std::optional<NativeAnimationRegistryObservation> observe(NativeAnimationFailure&)const noexcept;
 std::optional<RetailRendererErrorRecord> take_source_error(NativeAnimationFailure&)noexcept;
 bool retire(NativeAnimationFailure&)noexcept;
private:
 friend class NativeRetailRendererCore;
 friend class NativeAnimationInterpolator;
 struct RecordSlot {std::optional<NativeAnimationRecord> record;};
 struct Operation;
 NativeAnimationTypeRegistry(std::weak_ptr<NativeRetailGameSession>,
  std::weak_ptr<NativeRetailRendererCore>,std::shared_ptr<NativeRetailRendererAllocatorService>,
  std::shared_ptr<NativeRetailRendererErrorDomain>)noexcept;
 // Core source-constructor wiring is required before this D proposal is a
 // production binding; callers cannot supply an arbitrary Session token.
 static std::shared_ptr<NativeAnimationTypeRegistry> create(
  std::shared_ptr<NativeRetailGameSession>,
  std::shared_ptr<NativeRetailRendererAllocatorService>,
  std::shared_ptr<NativeRetailRendererErrorDomain>,NativeAnimationFailure&)noexcept;
 std::shared_ptr<NativeRetailGameSession> admit(NativeAnimationFailure&,bool allow_busy=false)const noexcept;
 std::shared_ptr<const NativeAnimationTypeEntry> entry(
  const NativeAnimationTypeHandle&,NativeAnimationFailure&)const noexcept;
 bool retire_interpolator(NativeAnimationInterpolator*,NativeAnimationFailure&)noexcept;
 void retire_owned()noexcept;
 void finish_retirement()noexcept;
 std::weak_ptr<NativeRetailGameSession> session_;
 std::weak_ptr<NativeRetailRendererCore> core_;
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator_;
 std::shared_ptr<NativeRetailRendererErrorDomain> errors_;
 std::vector<std::shared_ptr<const NativeAnimationTypeEntry>> entries_;
 std::vector<std::weak_ptr<NativeAnimationInterpolator>> interpolators_;
 std::vector<RecordSlot> record_reserve_;
 std::atomic<bool> active_{true};
 bool busy_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
}
