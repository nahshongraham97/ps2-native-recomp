#pragma once
#include <cstddef>
#include <limits>
#include <functional>
#include <span>

namespace mka::retail {
// Native CPU pixels: one index per pixel and256 ordinaryRGBA8 entries. This
// does not model a device palette, swizzle, GS alpha, or a source callback.
inline bool expand_native_indexed8_rgba(std::size_t width,std::size_t height,
 std::size_t stride,std::span<const std::byte> indices,std::span<const std::byte> palette,
 std::span<std::byte> output)noexcept{
 const auto maximum=std::numeric_limits<std::size_t>::max();
 if(!width||!height||stride<width||palette.size()!=1024||width>maximum/4||
  height>maximum/(width*4)||height-1>maximum/stride)return false;
 const auto prior=(height-1)*stride;
 if(prior>indices.size()||width>indices.size()-prior||output.size()!=width*height*4)return false;
 const auto overlaps=[](std::span<const std::byte> a,std::span<const std::byte> b)noexcept{
  const std::less<const std::byte*> less;
  return less(a.data(),b.data()+b.size())&&less(b.data(),a.data()+a.size());
 };
 if(overlaps(indices,output)||overlaps(palette,output))return false;
 for(std::size_t y=0;y<height;++y)for(std::size_t x=0;x<width;++x){
  const auto i=std::to_integer<unsigned>(indices[y*stride+x]);
  for(unsigned c=0;c<4;++c)output[(y*width+x)*4+c]=palette[4*i+c];
 }
 return true;
}
}
