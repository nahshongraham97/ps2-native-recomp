#include "mka/retail_scene_lighting.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstring>
#include <limits>
#include <new>
#include <stdexcept>

namespace mka::retail {
namespace {
struct LightingReader {
    std::span<const std::byte> bytes;
    RetailSceneLightingFailure& failure;
    std::size_t cursor{};
    bool fail(RetailSceneLightingError kind, const char* operation) noexcept {
        if (failure.kind == RetailSceneLightingError::none) failure = {kind, operation};
        return false;
    }
    bool range(std::size_t n) noexcept {
        return cursor <= bytes.size() && n <= bytes.size() - cursor ? true :
            fail(RetailSceneLightingError::bounds, "native lighting truncated resource");
    }
    bool word(std::uint32_t& value) noexcept {
        if (!range(4)) return false;
        value = 0;
        for (unsigned i=0;i<4;++i)
            value |= std::uint32_t(std::to_integer<std::uint8_t>(bytes[cursor++])) << (i*8);
        return true;
    }
    bool wide(std::uint64_t& value) noexcept {
        std::uint32_t lo{},hi{};
        if (!word(lo) || !word(hi)) return false;
        value = std::uint64_t(lo) | (std::uint64_t(hi)<<32);
        return true;
    }
    bool scalar(float& value, bool nonnegative) noexcept {
        std::uint32_t bits{};
        if (!word(bits)) return false;
        value = std::bit_cast<float>(bits);
        return std::isfinite(value) && (!nonnegative || value >= 0) ? true :
            fail(RetailSceneLightingError::invalid_value, "native lighting nonfinite or negative color input");
    }
    bool key(std::string& value) {
        std::uint32_t n{};
        if (!word(n) || !range(n)) return false;
        if (!n) return fail(RetailSceneLightingError::invalid_value, "native lighting empty owner key");
        for (std::size_t i=0;i<n;++i) {
            const auto c = std::to_integer<std::uint8_t>(bytes[cursor+i]);
            if (c<32 || c>126)
                return fail(RetailSceneLightingError::invalid_value, "native lighting key is not printable ASCII");
        }
        value.assign(reinterpret_cast<const char*>(bytes.data()+cursor), n);
        cursor += n;
        return true;
    }
};
bool group_bit(std::uint64_t mask) noexcept { return mask && !(mask&(mask-1)); }
}

std::optional<RetailSceneLightingAsset> decode_retail_scene_lighting_asset(
    std::span<const std::byte> bytes, RetailSceneLightingFailure& failure) noexcept try {
    failure={};
    LightingReader reader{bytes,failure};
    if (!reader.range(28)) return {};
    if (std::memcmp(bytes.data(),"MKARLIT1",8)) {
        reader.fail(RetailSceneLightingError::format,"native lighting unknown format/version");return {};
    }
    reader.cursor=8;
    std::uint32_t lights{},groups{},required{};
    RetailSceneLightingAsset asset;
    if (!reader.word(lights) || !reader.word(groups) || !reader.word(required) ||
        !reader.wide(asset.background_mask)) return {};
    // A minimum serialized extent is established before any count allocation.
    const auto minimum=std::uint64_t(lights)*48+std::uint64_t(groups)*12+std::uint64_t(required)*8;
    if (minimum>bytes.size()-reader.cursor || std::uint64_t(lights)>asset.definitions.max_size() ||
        std::uint64_t(groups)>asset.groups.max_size() || std::uint64_t(required)>asset.required_common_groups.max_size()) {
        reader.fail(RetailSceneLightingError::bounds,"native lighting count exceeds resource or host extent");return {};
    }
    asset.definitions.reserve(lights);
    for (std::uint32_t i=0;i<lights;++i) {
        RetailSceneLightDefinition light;
        std::uint32_t kind{},behavior{};
        if (!reader.word(kind) || !reader.word(behavior) || !reader.wide(light.object_light_mask)) return {};
        if (kind!=std::uint32_t(RetailWorldLightType::ambient) &&
            kind!=std::uint32_t(RetailWorldLightType::directional)) {
            reader.fail(RetailSceneLightingError::unsupported_kind,"native lighting point or unknown light kind unsupported");return {};
        }
        if (behavior>std::uint32_t(RetailSceneLightBehavior::oppose_player_zero) ||
            (kind==std::uint32_t(RetailWorldLightType::ambient) && behavior)) {
            reader.fail(RetailSceneLightingError::unsupported_behavior,"native lighting unknown or incompatible update behavior");return {};
        }
        light.kind=static_cast<RetailWorldLightType>(kind);
        light.behavior=static_cast<RetailSceneLightBehavior>(behavior);
        for (auto& component:light.color) if (!reader.scalar(component,true)) return {};
        for (auto& component:light.initial_euler) if (!reader.scalar(component,false)) return {};
        if (light.kind==RetailWorldLightType::ambient &&
            std::any_of(light.initial_euler.begin(),light.initial_euler.end(),[](float x){return x!=0;})) {
            reader.fail(RetailSceneLightingError::invalid_value,"native ambient lighting cannot carry a frame");return {};
        }
        if (!reader.key(light.key)) return {};
        if (std::any_of(asset.definitions.begin(),asset.definitions.end(),
                [&](const auto& prior){return prior.key==light.key;})) {
            reader.fail(RetailSceneLightingError::duplicate_key,"native lighting duplicate owner key");return {};
        }
        asset.definitions.push_back(std::move(light));
    }
    std::uint64_t available_masks{};
    asset.groups.reserve(groups);
    for (std::uint32_t i=0;i<groups;++i) {
        RetailSceneLightGroup group;
        std::uint32_t slots{};
        if (!reader.wide(group.mask) || !reader.word(slots)) return {};
        if (!group_bit(group.mask) || (available_masks&group.mask)) {
            reader.fail(RetailSceneLightingError::invalid_group,"native lighting unknown or repeated group identity");return {};
        }
        if (std::uint64_t(slots)*4>bytes.size()-reader.cursor || std::uint64_t(slots)>group.definitions.max_size()) {
            reader.fail(RetailSceneLightingError::bounds,"native lighting group slot count exceeds resource");return {};
        }
        group.definitions.reserve(slots);
        for (std::uint32_t slot=0;slot<slots;++slot) {
            std::uint32_t index{};
            if (!reader.word(index)) return {};
            if (index>asset.definitions.size()) {
                reader.fail(RetailSceneLightingError::invalid_group,"native lighting definition reference out of range");return {};
            }
            group.definitions.push_back(index ? std::optional<std::size_t>(index-1) : std::nullopt);
        }
        available_masks|=group.mask;
        asset.groups.push_back(std::move(group));
    }
    asset.required_common_groups.reserve(required);
    for (std::uint32_t i=0;i<required;++i) {
        std::uint64_t mask{};
        if (!reader.wide(mask)) return {};
        if (!group_bit(mask) || (available_masks&mask)) {
            reader.fail(RetailSceneLightingError::invalid_group,"native lighting conflicting required common group");return {};
        }
        available_masks|=mask;
        asset.required_common_groups.push_back(mask);
    }
    if (!asset.background_mask || (asset.background_mask&~available_masks)) {
        reader.fail(RetailSceneLightingError::unbound_common,"native lighting background requests an undeclared group");return {};
    }
    if (reader.cursor!=bytes.size()) {
        reader.fail(RetailSceneLightingError::format,"native lighting trailing or overlapping resource data");return {};
    }
    return asset;
} catch (const std::bad_alloc&) {
    failure={RetailSceneLightingError::allocation,"native lighting asset allocation"};return {};
} catch (const std::length_error&) {
    failure={RetailSceneLightingError::bounds,"native lighting asset host extent"};return {};
} catch (...) {
    failure={RetailSceneLightingError::native_exception,"native lighting asset exception"};return {};
}

std::optional<RetailSceneLightingAsset> load_retail_scene_lighting_asset(
    const content::NativeContentVolume& volume,std::string_view key,
    RetailSceneLightingFailure& failure) noexcept try {
    failure={};
    auto file=volume.open_resource(key,failure.content);
    const auto length=file ? file->length(failure.content) : std::optional<std::uint64_t>{};
    if (!length || failure.content.kind!=content::ContentVolumeError::none) {
        failure.kind=RetailSceneLightingError::content;
        failure.operation="native lighting resource open/length";return {};
    }
    std::vector<std::byte> bytes;
    if (*length<28 || *length>bytes.max_size()) {
        failure.kind=RetailSceneLightingError::bounds;
        failure.operation="native lighting resource length outside host extent";return {};
    }
    bytes.resize(static_cast<std::size_t>(*length));
    const auto result=file->read(bytes.data(),bytes.size(),failure.content);
    if (failure.content.kind!=content::ContentVolumeError::none || result.bytes!=bytes.size()) {
        failure.kind=RetailSceneLightingError::content;
        failure.operation="native lighting resource truncated read";return {};
    }
    return decode_retail_scene_lighting_asset(bytes,failure);
} catch (const std::bad_alloc&) {
    failure={RetailSceneLightingError::allocation,"native lighting resource allocation"};return {};
} catch (...) {
    failure={RetailSceneLightingError::native_exception,"native lighting resource exception"};return {};
}
} // namespace mka::retail
