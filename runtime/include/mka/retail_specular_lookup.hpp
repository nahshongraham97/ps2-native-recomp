#pragma once
#include <array>
#include <cstdint>
#include <optional>
#include <span>
namespace mka::retail {
enum class RetailSpecularLookup {power10,power25,power40};
enum class RetailSpecularLookupError {none,math_domain};
struct RetailSpecularLookupFailure {
    RetailSpecularLookupError kind{RetailSpecularLookupError::none};
    const char* operation{""};
};
class NativeRetailSpecularLookupData;
std::optional<NativeRetailSpecularLookupData> generate_retail_specular_lookups(RetailSpecularLookupFailure&) noexcept;
// Fixed authored CPU image data; no serialized input, provider, or public mint.
class NativeRetailSpecularLookupData final {
public:
    std::optional<std::span<const std::uint8_t,16384>> indices(RetailSpecularLookup)const noexcept;
    std::span<const std::array<std::uint8_t,4>,256> palette()const noexcept{return palette_;}
private:
    friend std::optional<NativeRetailSpecularLookupData> generate_retail_specular_lookups(RetailSpecularLookupFailure&)noexcept;
    NativeRetailSpecularLookupData()=default;
    std::array<std::array<std::uint8_t,16384>,3> indices_{};
    std::array<std::array<std::uint8_t,4>,256> palette_{};
};
}
