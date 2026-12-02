#pragma once
#include "mka/retail_renderer_textures.hpp"
#include <array>
#include <cstdint>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

namespace mka::retail {

class NativeRetailRendererTextureDictionaries;
struct NativeRetailTextureDictionaryRecord;

enum class RetailRendererTextureDictionaryError {
    none,
    owner,
    wrong_thread,
    retired,
    foreign_owner,
    invalid_handle,
    retired_dictionary,
    reentrant,
    allocator,
    allocation,
    after_effect_unknown,
    native_exception,
    texture,
    context_required,
    closing
};

struct RetailRendererTextureDictionaryFailure {
    RetailRendererTextureDictionaryError kind{RetailRendererTextureDictionaryError::none};
    const char* operation{""};
    std::uint32_t source_code{0};
    RetailRendererAllocatorFailure allocator{};
    RetailRendererTextureFailure texture{};
};

class NativeRetailTextureDictionaryHandle final {
public:
    NativeRetailTextureDictionaryHandle() noexcept = default;
    bool empty() const noexcept { return !assigned_; }
    bool same_identity(const NativeRetailTextureDictionaryHandle& x) const noexcept {
        return assigned_ && x.assigned_ && !record_.owner_before(x.record_) && !x.record_.owner_before(record_);
    }

private:
    friend class NativeRetailRendererTextureDictionaries;
    NativeRetailTextureDictionaryHandle(
        std::weak_ptr<NativeRetailRendererTextureDictionaries> o,
        std::weak_ptr<NativeRetailTextureDictionaryRecord> r)
        : owner_(std::move(o)), record_(std::move(r)), assigned_(true) {}
    std::weak_ptr<NativeRetailRendererTextureDictionaries> owner_;
    std::weak_ptr<NativeRetailTextureDictionaryRecord> record_;
    bool assigned_{false};
};

struct RetailRendererTextureDictionaryDescription {
    std::string name;
};

struct RetailRendererTextureDictionaryObservation {
    std::string name;
    bool is_current{false};
    bool destroying{false};
};

// Actual0408 (1A9E80/1A9CC0) dictionary arena/current dictionary and
// 1A9520/1A95F0/1A99E0 membership. Actual0409 is the separate pipeline service.
// Native vectors replace source intrusive lists; reverse iteration preserves
// head insertion. Membership owns no extra Texture reference.
class NativeRetailRendererTextureDictionaries final
    : public std::enable_shared_from_this<NativeRetailRendererTextureDictionaries> {
public:
    ~NativeRetailRendererTextureDictionaries();
    NativeRetailRendererTextureDictionaries(const NativeRetailRendererTextureDictionaries&) = delete;
    NativeRetailRendererTextureDictionaries& operator=(const NativeRetailRendererTextureDictionaries&) = delete;
    NativeRetailRendererTextureDictionaries(NativeRetailRendererTextureDictionaries&&) = delete;
    NativeRetailRendererTextureDictionaries& operator=(NativeRetailRendererTextureDictionaries&&) = delete;

    static std::shared_ptr<NativeRetailRendererTextureDictionaries> create(
        NativeRetailRendererCore& core,
        RetailRendererTextureDictionaryFailure& f) noexcept;

    std::optional<NativeRetailTextureDictionaryHandle> create_dictionary(
        RetailRendererTextureDictionaryDescription desc,
        RetailRendererTextureDictionaryFailure& f) noexcept;

    bool destroy_dictionary(
        NativeRetailTextureDictionaryHandle handle,
        RetailRendererTextureDictionaryFailure& f);

    bool set_current_dictionary(
        NativeRetailTextureDictionaryHandle handle,
        RetailRendererTextureDictionaryFailure& f) noexcept;

    NativeRetailTextureDictionaryHandle current_dictionary() const noexcept;

    std::optional<RetailRendererTextureDictionaryObservation> observe(
        NativeRetailTextureDictionaryHandle dict_handle,
        RetailRendererTextureDictionaryFailure& f) const noexcept;

    std::size_t active_count() const noexcept;

    bool add_texture(NativeRetailTextureDictionaryHandle, NativeRetailTextureHandle,
        RetailRendererTextureDictionaryFailure&) noexcept;
    bool remove_texture(NativeRetailTextureHandle, RetailRendererTextureDictionaryFailure&) noexcept;
    std::optional<NativeRetailTextureDictionaryHandle> dictionary_of(
        NativeRetailTextureHandle, RetailRendererTextureDictionaryFailure&) const noexcept;
    std::optional<NativeRetailTextureHandle> find_texture(NativeRetailTextureDictionaryHandle,
        std::string_view, RetailRendererTextureDictionaryFailure&) const noexcept;
    std::optional<NativeRetailTextureHandle> find_current_or_all(
        std::string_view, RetailRendererTextureDictionaryFailure&) const noexcept;
    NativeRetailTextureDictionaryHandle default_dictionary() const noexcept;

    void retire() noexcept;

private:
    friend class NativeRetailRendererCore;
    friend class NativeRetailRendererTextures;
    bool construct_default(const std::shared_ptr<NativeRetailRendererTextures>&,
        RetailRendererTextureDictionaryFailure&);
    bool close_default(RetailRendererTextureDictionaryFailure&);
    bool close_default_internal(RetailRendererTextureDictionaryFailure&, bool allow_expired_session);
    bool destroy_dictionary_internal(NativeRetailTextureDictionaryHandle,
        RetailRendererTextureDictionaryFailure&, bool allow_expired_session);
    void unlink_final_texture(NativeRetailTextureHandle) noexcept;
    NativeRetailRendererTextureDictionaries(
        std::weak_ptr<NativeRetailGameSession> session,
        std::shared_ptr<NativeRetailRendererAllocatorService> allocator);

    bool access(RetailRendererTextureDictionaryFailure& f, bool allow_expired_session = false) const noexcept;
    std::shared_ptr<NativeRetailTextureDictionaryRecord> validate(
        NativeRetailTextureDictionaryHandle handle,
        RetailRendererTextureDictionaryFailure& f,
        bool allow_expired_session = false) const noexcept;

    std::weak_ptr<NativeRetailGameSession> session_;
    std::shared_ptr<NativeRetailRendererAllocatorService> allocator_;

    std::vector<std::shared_ptr<NativeRetailTextureDictionaryRecord>> records_;
    std::weak_ptr<NativeRetailRendererTextures> textures_;
    std::shared_ptr<NativeRetailTextureDictionaryRecord> default_record_;
    NativeRetailTextureDictionaryHandle default_handle_;
    std::shared_ptr<NativeRetailTextureDictionaryRecord> current_record_;
    NativeRetailTextureDictionaryHandle current_handle_;

    void finish_retire() noexcept;
    bool retire_pending_{false};
    bool retired_{false};
    bool busy_{false};
    std::size_t destroy_cursor_{0};
    const std::thread::id thread_{std::this_thread::get_id()};
};

} // namespace mka::retail
