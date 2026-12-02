#pragma once
#include "mka/retail_renderer_core.hpp"
#include <atomic>
#include <cstdint>
#include <memory>
#include <optional>
#include <thread>
namespace mka::retail {
class NativeRetailSsfAtomic;
class NativeRetailSsfClump;
class NativeRetailRendererCameraModule;
class NativeRetailCameraWorldLink;
class NativeRetailRenderWorld;
class NativeRetailWorldObjectServices;
struct NativeRetailWorldObjectEngineLifetime;
namespace renderer_required {
bool construct_world_plugin_0509(NativeRetailRendererCore&,RetailRendererCoreFailure&);
void destroy_world_plugin_0509(NativeRetailRendererCore&)noexcept;
}
enum class RetailWorldObjectServiceError {
 none,owner,wrong_thread,retired,reentrant,engine_required,allocation,allocator,
 native_exception,foreign_owner,bsp_world_required,camera_base_required,
 unknown_clump_context
};
struct RetailWorldObjectServiceFailure {
 RetailWorldObjectServiceError kind{};const char* operation{""};
 RetailRendererAllocatorFailure allocator{};
};
enum class RetailWorldClumpCapturedContext { source_null };
class NativeRetailWorldObjectBirthContext final {
public:
 NativeRetailWorldObjectBirthContext(const NativeRetailWorldObjectBirthContext&)=default;
 NativeRetailWorldObjectBirthContext& operator=(const NativeRetailWorldObjectBirthContext&)=default;
 bool validate(RetailWorldObjectServiceFailure&)const noexcept;
 std::uint16_t atomic_stale_serial()const noexcept{return atomic_stale_serial_;}
 RetailWorldClumpCapturedContext captured_clump_context()const noexcept{return clump_context_;}
private:
 friend class NativeRetailWorldObjectServices;
 NativeRetailWorldObjectBirthContext(std::weak_ptr<const NativeRetailWorldObjectServices>,
  std::weak_ptr<NativeRetailWorldObjectEngineLifetime>,std::weak_ptr<NativeRetailRendererCore>,
  std::uint16_t,RetailWorldClumpCapturedContext)noexcept;
 std::weak_ptr<const NativeRetailWorldObjectServices> owner_;
 std::weak_ptr<NativeRetailWorldObjectEngineLifetime> lifetime_;
 std::weak_ptr<NativeRetailRendererCore> core_;
 std::uint16_t atomic_stale_serial_;
 RetailWorldClumpCapturedContext clump_context_;
};
struct RetailWorldObjectServiceObservation {
 bool engine_constructed{};
 std::uint32_t source_live_count{};
 std::uint16_t camera_sync_serial{};
 bool has_current_world{};
 std::optional<RetailWorldClumpCapturedContext> clump_context;
 std::size_t atomic_sector_ties{},light_sector_ties{};
};
// Source Core0509 service, not a World factory or BSP substitute. Its two
// actual typed native arenas are born by1CDD50 and retired in reverse order.
// Frame/Camera/Atomic/Clump object callbacks use the same actual Core owner.
class NativeRetailWorldObjectServices final:
 public std::enable_shared_from_this<NativeRetailWorldObjectServices> {
public:
 ~NativeRetailWorldObjectServices();
 std::optional<RetailWorldObjectServiceObservation> observe(RetailWorldObjectServiceFailure&)const noexcept;
private:
 friend class NativeRetailRendererCore;
 friend class NativeRetailSsfAtomic;
 friend class NativeRetailSsfClump;
 friend class NativeRetailRendererCameraModule;
 friend class NativeRetailWorldObjectBirthContext;
 friend bool renderer_required::construct_world_plugin_0509(NativeRetailRendererCore&,RetailRendererCoreFailure&);
 friend void renderer_required::destroy_world_plugin_0509(NativeRetailRendererCore&)noexcept;
 struct Engine;
 struct Lease {
  std::shared_ptr<NativeRetailGameSession> session;
  std::shared_ptr<NativeRetailRendererCore> core;
  std::shared_ptr<const NativeRetailWorldObjectServices> self;
 };
 NativeRetailWorldObjectServices(std::weak_ptr<NativeRetailGameSession>,
  std::weak_ptr<NativeRetailRendererCore>,std::shared_ptr<NativeRetailRendererAllocatorService>)noexcept;
 static std::shared_ptr<NativeRetailWorldObjectServices> create(
  const std::shared_ptr<NativeRetailGameSession>&,const std::shared_ptr<NativeRetailRendererCore>&,
  const std::shared_ptr<NativeRetailRendererAllocatorService>&,RetailWorldObjectServiceFailure&)noexcept;
 std::optional<Lease> admit(RetailWorldObjectServiceFailure&,bool own_operation=false)const noexcept;
 bool construct_engine(RetailWorldObjectServiceFailure&)noexcept;
 void destroy_engine()noexcept;
 void retire()noexcept;
 std::optional<NativeRetailWorldObjectBirthContext> birth_context(RetailWorldObjectServiceFailure&)const noexcept;
 // Prefix/suffix of the real0509 wrappers ONLY. Calling these does not bind
 // inherited1A6100/1A60B0/1A6040 platform/matrix bodies, which remain required.
 bool before_camera_begin_from_1cdee0(const NativeRetailCameraWorldLink&,RetailWorldObjectServiceFailure&)noexcept;
 bool before_camera_end_from_1cdf20(RetailWorldObjectServiceFailure&)noexcept;
 bool after_camera_sync_from_1cdf40(const NativeRetailCameraWorldLink&,RetailWorldObjectServiceFailure&)const noexcept;
 std::weak_ptr<NativeRetailGameSession> session_;
 std::weak_ptr<NativeRetailRendererCore> core_;
 std::shared_ptr<NativeRetailRendererAllocatorService> allocator_;
 std::unique_ptr<Engine> engine_;
 std::shared_ptr<NativeRetailWorldObjectEngineLifetime> engine_lifetime_;
 // Actual source globals: once-born empty cache, while serial is explicitly
 // set1 by every successful engine constructor. EngineClose does not clearcache.
 std::weak_ptr<NativeRetailRenderWorld> current_world_;
 bool current_world_assigned_{};
 std::uint16_t serial_{};
 std::uint32_t source_live_count_{};
 bool active_{true},busy_{},engine_cancelled_{};
 const std::thread::id thread_{std::this_thread::get_id()};
};
} // namespace mka::retail

