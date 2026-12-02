#include "mka/retail_hanim.hpp"
#include <bit>
#include <new>
#include <stdexcept>
namespace mka::retail {
std::uint32_t hanim_keyframe_stream_size(std::uint32_t count)noexcept{
 return count*std::uint32_t{36}; // Actual21B0D0 lowword result, not a host allocation size.
}
std::optional<std::vector<NativeAnimationHAnimKeyframe>> read_hanim_keyframes(
 std::span<const std::uint8_t> bytes,std::uint32_t count,NativeAnimationFailure& f)noexcept{
 f={};
 // Actual21AFF0 BLEZ and subsequent signed SLT: no stream read for a
 // nonpositive signed count. This pure decoder has no actual object address.
 if(std::bit_cast<std::int32_t>(count)<=0)return std::vector<NativeAnimationHAnimKeyframe>{};
 if(count>bytes.size()/36){f.kind=NativeAnimationError::malformed_stream;f.operation="21AFF0 complete typed keyframe records required";return {};}
 const auto word=[&](std::size_t at)noexcept{return std::uint32_t(bytes[at])|
  (std::uint32_t(bytes[at+1])<<8)|(std::uint32_t(bytes[at+2])<<16)|(std::uint32_t(bytes[at+3])<<24);};
 try{
  std::vector<NativeAnimationHAnimKeyframe> result;result.reserve(count);
  for(std::uint32_t i=0;i<count;++i){
   const auto at=std::size_t(i)*36;NativeAnimationHAnimKeyframe row;
   for(std::size_t j=0;j<8;++j)row.source_reals[j]=std::bit_cast<float>(word(at+j*4));
   // Source unsigned quotient floors nonmultiples; zero refers to firstrow.
   row.previous_index=word(at+32)/36u;
   if(row.previous_index>=count){f.kind=NativeAnimationError::malformed_stream;f.operation="21AFF0 previous keyframe ordinal outside actual animation";return {};}
   result.push_back(row);
  }
  return result;
 }catch(const std::bad_alloc&){f.kind=NativeAnimationError::allocation;f.operation="21AFF0 typed keyframe allocation";}
 catch(const std::length_error&){f.kind=NativeAnimationError::range;f.operation="21AFF0 native host keyframe capacity";}
 catch(...){f.kind=NativeAnimationError::native_exception;f.operation="21AFF0 native keyframe decoding";}
 return {};
}
} // namespace mka::retail
