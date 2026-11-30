#include "mka/retail_armory_lighting.hpp"
#include "mka/retail_ssf_geometry.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <limits>
namespace mka::retail {
namespace {
static_assert(sizeof(float)==4&&std::numeric_limits<float>::is_iec559);
float word(std::uint32_t bits) noexcept {return std::bit_cast<float>(bits);}
// Explicit binary32 operation boundaries. This is native vertex arithmetic,
// not an instruction/register model. Exceptional PS2 float fidelity is not
// admitted by the component policy.
float mul(float a,float b) noexcept {volatile float value=a*b;return value;}
float add(float a,float b) noexcept {volatile float value=a+b;return value;}
bool nonnegative(float x) noexcept {return std::isfinite(x)&&x>=0;}
bool finite(RetailRendererPoint3 p) noexcept {return std::isfinite(p.x)&&std::isfinite(p.y)&&std::isfinite(p.z);}
}
std::optional<RetailArmoryRasterState> bind_retail_armory_source_raster(
    const RetailArmorySourceRasterDescriptor& descriptor,std::uint8_t live_material_alpha,
    RetailArmoryLightingFailure& failure) noexcept {
    failure={};
    if(descriptor.depth_bias!=0.0f){failure.operation="Armory source raster nonzero or nonfinite material depth bias is unsupported";return {};}
    if(descriptor.disable_depth_write||descriptor.disable_depth_test){failure.operation="Armory source raster descriptor depth overrides are unsupported";return {};}
    if(descriptor.extra_control){failure.operation="Armory source raster descriptor extra control is unsupported";return {};}
    if(descriptor.direct_callback){failure.operation="Armory source raster direct object callback is unsupported";return {};}
    if(descriptor.fog_override){failure.operation="Armory source raster descriptor fog override is unsupported";return {};}
    if(descriptor.alternate_cull){failure.operation="Armory source raster descriptor alternate culling is unsupported";return {};}
    if(descriptor.special_priority){failure.operation="Armory source raster special priority pass is unsupported";return {};}
    if(descriptor.blend!=RetailArmorySourceBlendBinding::inherited_source_over){failure.operation="Armory source raster custom or overridden blend is unsupported";return {};}
    if(descriptor.texture_alpha_class!=RetailSsfTextureAlphaClass::rgb&&
       descriptor.texture_alpha_class!=RetailSsfTextureAlphaClass::rgba){failure.operation="Armory source raster unknown source texture alpha class";return {};}
    const bool texture_alpha=descriptor.texture_alpha_class==RetailSsfTextureAlphaClass::rgba;
    // 31AAD0 selects ATE from source raster alpha capability and ABE from
    // that capability OR live material alpha!=255.126940/333B30 supply the
    // inherited source-over equation.21F840 masks framebuffer alpha writes.
    // With ATE>=1, zero-alpha FB_ONLY failure leaves RGB unchanged under
    // source-over and cannot write depth; native discard is equivalent here.
    return RetailArmoryRasterState{true,texture_alpha||live_material_alpha!=255?
        RetailArmoryBlend::source_over:RetailArmoryBlend::opaque,texture_alpha,
        true,RetailArmoryDepthComparison::less_or_equal,false};
}
bool admit_retail_armory_geometry(const RetailSsfGeometryData& data,RetailArmoryLightingFailure& failure) noexcept {
    failure={};
                if(data.skin){failure.operation="Armory lit skinned geometry is unsupported";return false;}
                if(!data.is_native_ps2_vif||data.atomic_flags!=5||data.atomic_plugin_words[3]!=135u||!data.has_normals||!data.has_colors) {
                    failure.operation="Armory lit requires source atomic ID135 and native normal/prelit attributes";return false;
                }
                for(const auto& m:data.materials) {
                    const auto& extension=m.source_extension;
                    if(extension.tail_word!=137u&&extension.tail_word!=141u) {
                        failure.operation="Armory lit unknown material ID; only137/141 source bindings admitted";return false;
                    }
                    if(extension.version!=5u||m.flags||!m.mask_name.empty()||
                       (extension.control_bits&~0x10000000u)!=0u) {
                        failure.operation="Armory lit unknown material flags or mask";return false;
                    }
                    // Source141 registers a material-effect owner even with
                    // zero rates. Missing live ownership is not inactivity.
                    if(extension.tail_word==141u||extension.vector_14||extension.control_bits) {
                        failure.operation="Armory lit UV-matrix selection requires separately verified owner binding";return false;
                    }
                    if(extension.storage_flags!=0u){failure.operation="Armory lit unsupported material storage flags";return false;}
                    if(!m.textured){failure.operation="Armory lit untextured pipeline selection remains unbound";return false;}
                }
                for(const auto& vertex:data.vertices)if(!vertex.quantized_normal) {
                    failure.operation="Armory lit signed source normal attribute missing";return false;
                }
    return true;
}
std::optional<std::array<std::uint8_t,4>> shade_retail_armory_unskinned(
    const RetailArmoryLightingVertex& vertex,const RetailArmoryLightingMaterial& material,
    const RetailArmoryLightingEnvironment& environment,RetailArmoryLightingFailure& failure) noexcept {
    failure={};
    const auto& inverse=environment.inverse_object_frame;
    if(!finite(inverse.right)||!finite(inverse.up)||!finite(inverse.at)||!finite(environment.directional_at)||
       !nonnegative(material.ambient)||!nonnegative(material.diffuse)||
       !std::all_of(environment.ambient.begin(),environment.ambient.end(),nonnegative)||
       !std::all_of(environment.directional_color.begin(),environment.directional_color.end(),nonnegative)) {
        failure.operation="Armory lit finite frame/direction and nonnegative light/surface inputs required";return {};
    }
    // Original5818D0 00B8..00F8/0158: inverse frame direction /128,
    // negated. Neither normal nor direction is normalized. No inverse-scale
    // factor is applied to this directional slot.
    const auto& d=environment.directional_at;
    const std::array<float,3> direction{
        -mul(add(add(mul(inverse.right.x,d.x),mul(inverse.up.x,d.y)),mul(inverse.at.x,d.z)),word(0x3c000000u)),
        -mul(add(add(mul(inverse.right.y,d.x),mul(inverse.up.y,d.y)),mul(inverse.at.y,d.z)),word(0x3c000000u)),
        -mul(add(add(mul(inverse.right.z,d.x),mul(inverse.up.z,d.y)),mul(inverse.at.z,d.z)),word(0x3c000000u))};
    const float dot=std::max(0.0f,add(add(mul(float(vertex.normal[0]),direction[0]),
        mul(float(vertex.normal[1]),direction[1])),mul(float(vertex.normal[2]),direction[2])));
    if(!std::isfinite(dot)){failure.operation="Armory lit directional arithmetic overflow";return {};}
    // 1CFD00/1CFE10 and5818D0 00A0/0120..0140/0160..0180.
    const float rgb_scale=word(material.textured?0x3b011b50u:0x3b808081u);
    const float alpha_scale=word(0x3b011b50u);
    const float ambient=mul(mul(material.ambient,word(0x437f0001u)),word(0x3b808081u));
    const float diffuse=mul(mul(material.diffuse,word(0x437f0001u)),word(0x3b808081u));
    const float clamp=word(0x4300199au);
    std::array<std::uint8_t,4> result{};
    for(unsigned channel=0;channel<4;++channel) {
        const float uploaded=mul(float(material.color[channel]),channel==3?alpha_scale:rgb_scale);
        // 0180 reloads material;01A0 uses prior I=2.0 before LOI255.
        float value=mul(float(vertex.color[channel]),mul(uploaded,2.0f));
        if(channel<3) {
            const float color_weight=mul(uploaded,255.0f);
            const float ambient_term=mul(mul(color_weight,environment.ambient[channel]),ambient);
            const float directional_term=mul(mul(color_weight,environment.directional_color[channel]),diffuse);
            value=add(add(value,ambient_term),mul(directional_term,dot));
        }
        if(!nonnegative(value)){failure.operation="Armory lit color arithmetic outside admitted finite domain";return {};}
        // Original common setup2870..28B0 defines this clamp before kernels.
        // Positive FTOI0 truncation is defined here after explicit bounds.
        result[channel]=static_cast<std::uint8_t>(std::min(value,clamp));
    }
    return result;
}
} // namespace mka::retail
