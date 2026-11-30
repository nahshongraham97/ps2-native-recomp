#include "mka/retail_armory_lighting.hpp"
#include <cstdio>
#include <limits>
using namespace mka::retail;
int main(){
 std::puts("SOURCE_RASTER_VECTOR_READY");std::fflush(stdout);
 unsigned checks=0;
 const auto check=[&](bool value){++checks;if(!value){std::fprintf(stderr,"source raster vector failure %u\n",checks);return false;}return true;};
 // Expectations come from SOURCE_RASTER_VECTORS.json producer equations,
 // independently derived before this native factory executes.
 const unsigned alphas[]{0,1,128,254,255};
 for(const auto cls:{RetailSsfTextureAlphaClass::rgb,RetailSsfTextureAlphaClass::rgba})
  for(unsigned alpha:alphas){
   RetailArmorySourceRasterDescriptor d;d.texture_alpha_class=cls;RetailArmoryLightingFailure f;
   const auto state=bind_retail_armory_source_raster(d,static_cast<unsigned char>(alpha),f);
   const bool ta=cls==RetailSsfTextureAlphaClass::rgba;
   if(!check(state&&state->depth_test&&state->depth_write&&!state->write_alpha&&
       state->depth_comparison==RetailArmoryDepthComparison::less_or_equal&&state->alpha_test_ge_one==ta&&
       state->blend==((ta||alpha!=255)?RetailArmoryBlend::source_over:RetailArmoryBlend::opaque)))return 1;
  }
 for(unsigned variant=0;variant<12;++variant){
  RetailArmorySourceRasterDescriptor d;d.texture_alpha_class=RetailSsfTextureAlphaClass::rgba;
  switch(variant){
   case 0:d.disable_depth_write=true;break;case 1:d.disable_depth_test=true;break;
   case 2:d.extra_control=true;break;case 3:d.direct_callback=true;break;
   case 4:d.fog_override=true;break;case 5:d.alternate_cull=true;break;
   case 6:d.special_priority=true;break;case 7:d.blend=RetailArmorySourceBlendBinding::unsupported_override;break;
   case 8:d.texture_alpha_class=RetailSsfTextureAlphaClass::unknown;break;
   case 9:d.depth_bias=1.0f;break;case 10:d.depth_bias=std::numeric_limits<float>::quiet_NaN();break;
   case 11:d.texture_alpha_class=static_cast<RetailSsfTextureAlphaClass>(123);break;
  }
  RetailArmoryLightingFailure f;const auto state=bind_retail_armory_source_raster(d,255,f);
  if(!check(!state&&f.operation&&*f.operation))return 1;
 }
 const RetailArmoryRasterState old_test{true,RetailArmoryBlend::opaque,true};
 if(!check(old_test.depth_test&&old_test.write_alpha&&old_test.depth_comparison==RetailArmoryDepthComparison::less))return 1;
 std::printf("{\"status\":\"PASS\",\"native_factory_vectors\":%u,\"original_program_comparisons\":0}\n",checks);
}
