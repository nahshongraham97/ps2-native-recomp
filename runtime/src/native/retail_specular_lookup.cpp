#include "mka/retail_specular_lookup.hpp"
#include <bit>
#include <cmath>
namespace mka::retail {
std::optional<std::span<const std::uint8_t,16384>> NativeRetailSpecularLookupData::indices(RetailSpecularLookup lookup)const noexcept{
    switch(lookup){
    case RetailSpecularLookup::power10:return std::span<const std::uint8_t,16384>(indices_[0]);
    case RetailSpecularLookup::power25:return std::span<const std::uint8_t,16384>(indices_[1]);
    case RetailSpecularLookup::power40:return std::span<const std::uint8_t,16384>(indices_[2]);
    }
    return {};
}
std::optional<NativeRetailSpecularLookupData> generate_retail_specular_lookups(RetailSpecularLookupFailure& f)noexcept{
    f={};NativeRetailSpecularLookupData data;
    constexpr std::array<float,3> powers{10.0f,25.0f,40.0f};
    const float quantization_scale=std::bit_cast<float>(std::uint32_t{0x437efd71});
    for(std::size_t k=0;k<powers.size();++k){
        const float sum=2.0f+powers[k];
        const float exponent=0.5f*sum;
        for(std::uint32_t y=0;y<128;++y){
            const float y_fraction=static_cast<float>(y)/127.0f;
            const float y_scaled=2.0f*y_fraction;
            const float y_centered=y_scaled-1.0f;
            const float y_squared=y_centered*y_centered;
            for(std::uint32_t x=0;x<128;++x){
                const float x_fraction=static_cast<float>(x)/127.0f;
                const float x_scaled=2.0f*x_fraction;
                const float x_centered=x_scaled-1.0f;
                const float x_squared=x_centered*x_centered;
                const float horizontal=1.0f-x_squared;
                float base=horizontal-y_squared;
                if(base<=0.0f)base=0.0f;
                const float intensity=std::pow(base,exponent);
                const float scaled=quantization_scale*intensity;
                if(!std::isfinite(scaled)||scaled<0.0f||scaled>256.0f){
                    f.kind=RetailSpecularLookupError::math_domain;f.operation="Specular finite lookup calculation";return {};
                }
                const auto quantized=static_cast<std::int32_t>(scaled)+1;
                data.indices_[k][std::size_t(y)*128+x]=quantized<256?
                    static_cast<std::uint8_t>(quantized):std::uint8_t{255};
            }
        }
    }
    for(std::uint32_t i=0;i<256;++i){const auto c=static_cast<std::uint8_t>(i);data.palette_[i]={c,c,c,255};}
    return data;
}
}
